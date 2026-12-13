import copy
import csv
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'experts/xhs-review-planner'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


review = module('review_notes', PACKAGE / 'scripts/review_notes.py')
builder = module('build_expert', ROOT / 'tools/build_expert.py')


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((PACKAGE / 'examples/review-input.json').read_text())

    def report(self, data=None):
        return review.analyze(review.merge(data if data is not None else self.data))

    def own_a(self, report=None):
        return next(row for row in (report or self.report())['rows'] if row['note_id'] == 'demo-note-a')

    def test_reimport_is_idempotent_and_increment_is_not_sum_of_totals(self):
        first = review.merge(self.data)
        second = review.merge(self.data, first)
        self.assertEqual(first, second)
        report = review.analyze(second)
        self.assertEqual(report['snapshot_count'], 4)
        row = self.own_a(report)
        self.assertEqual(row['metrics']['reads'], 3000)
        self.assertEqual(row['delta']['reads'], 2000)
        self.assertEqual(row['delta']['saves'], 60)
        self.assertEqual(row['save_rate_per_read'], 0.04)

    def test_missing_metrics_are_not_zero_or_invented_private_data(self):
        report = self.report()
        public = next(row for row in report['rows'] if row['kind'] == 'benchmark')
        self.assertIsNone(public['metrics']['reads'])
        self.assertIsNone(public['metrics']['likes'])
        self.assertEqual(public['raw_metrics']['likes'], '1.2万')
        self.assertIsNone(public['save_rate_per_read'])
        self.assertIsNone(self.own_a()['inquiry_rate_per_read'])

    def test_zero_denominator_does_not_crash_or_return_zero_rate(self):
        self.data['snapshots'][1]['metrics']['reads'] = 0
        row = self.own_a()
        self.assertIsNone(row['save_rate_per_read'])
        self.assertIn('reads', row['decreased_metrics'])

    def test_conflicting_duplicate_is_rejected_before_history_overwrite(self):
        first = review.merge(self.data)
        self.data['snapshots'][1]['metrics']['reads'] = 9999
        with self.assertRaisesRegex(ValueError, 'Conflicting snapshots'):
            review.merge(self.data, first)

    def test_title_change_keeps_identity_and_content_versions(self):
        first = review.merge(self.data)
        self.data['notes'][0]['title'] = '新版标题'
        self.data['notes'][0]['observed_at'] = '2026-12-13T10:00:00+08:00'
        combined = review.merge(self.data, first)
        report = review.analyze(combined)
        self.assertEqual(report['unique_own_notes'], 2)
        self.assertEqual(len(combined['notes']), 4)
        self.assertEqual(self.own_a(report)['title'], '新版标题')

    def test_private_benchmark_metrics_rejected(self):
        self.data['snapshots'][-1]['metrics']['reads'] = 1000
        with self.assertRaisesRegex(ValueError, 'Private benchmark'):
            review.merge(self.data)

    def test_private_estimates_and_false_precision_rejected(self):
        public = self.data['snapshots'][-1]
        public['raw_metrics']['reads'] = '5万'
        with self.assertRaisesRegex(ValueError, 'Private benchmark'):
            review.merge(self.data)
        del public['raw_metrics']['reads']
        public['metrics']['likes'] = 12000
        with self.assertRaisesRegex(ValueError, 'Approximate'):
            review.merge(self.data)

    def test_owner_cannot_be_mistaken_for_public_peer(self):
        self.data['notes'][-1]['account_id'] = self.data['owner_account_id']
        with self.assertRaisesRegex(ValueError, 'benchmark account'):
            review.merge(self.data)

    def test_empty_collection_cannot_borrow_coverage_from_old_notes(self):
        previous = review.merge(self.data)
        self.data.update(notes=[], snapshots=[])
        report = review.analyze(review.merge(self.data, previous), previous)
        self.assertEqual(report['unique_own_notes'], 2)
        self.assertEqual(report['current_batch']['enumerated'], 0)
        self.assertTrue(any('enumerated' in message for message in report['warnings']))
        self.assertTrue(all(not row['in_current_batch'] for row in report['rows']))
        self.assertEqual(report['current_batch']['new_own_snapshots'], 0)

    def test_partial_scan_counts_unique_current_records_only(self):
        previous = review.merge(self.data)
        self.data['notes'][0].update(content_status='partial', observed_at='2026-12-13T00:00:00Z')
        snapshot = self.data['snapshots'][1]
        snapshot.update(captured_at='2026-12-13T00:00:00Z')
        snapshot['metrics']['reads'] = 3500
        self.data['snapshots'] = [snapshot, snapshot, self.data['snapshots'][-1]]
        report = review.analyze(review.merge(self.data, previous), previous)
        self.assertEqual(report['current_batch'], dict(enumerated=2, content_reviewed=1,
                                                       metrics_reviewed=1, new_own_snapshots=1))
        self.assertEqual(self.own_a(report)['delta']['reads'], 500)
        self.assertTrue(self.own_a(report)['new_snapshot'])
        self.assertTrue(any('metrics_reviewed' in warning for warning in report['warnings']))
        self.assertFalse(next(r for r in report['rows'] if r['note_id'] == 'demo-note-b')['in_current_batch'])

    def test_negative_approximate_bool_and_float_counts_rejected(self):
        for invalid in (-1, '1.2万', True, 1.5):
            data = copy.deepcopy(self.data)
            data['snapshots'][0]['metrics']['reads'] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                review.merge(data)

    def test_different_accounts_never_merge(self):
        other = copy.deepcopy(self.data)
        other['owner_account_id'] = 'other-owner'
        other['notes'] = []
        other['snapshots'] = []
        with self.assertRaisesRegex(ValueError, 'different own accounts'):
            review.merge(other, self.data)

    def test_daily_data_is_not_mixed_with_cumulative_or_another_day(self):
        for day in ('09', '10'):
            snapshot = copy.deepcopy(self.data['snapshots'][0])
            snapshot.update(metric_scope='daily', captured_at='2026-12-12T10:00:00+08:00',
                            period_start='2026-12-' + day + 'T00:00:00+08:00',
                            period_end='2026-12-' + day + 'T23:59:59+08:00')
            snapshot['metrics']['reads'] = 100
            self.data['snapshots'].append(snapshot)
        rows = [row for row in self.report()['rows'] if row['note_id'] == 'demo-note-a']
        self.assertEqual(len(rows), 3)
        daily = [row for row in rows if row['metric_scope'] == 'daily']
        self.assertTrue(all(row['delta']['reads'] is None for row in daily))
        self.assertEqual(self.own_a({'rows': [r for r in rows if r['metric_scope'] == 'cumulative']})['delta']['reads'], 2000)

    def test_timezone_equivalent_snapshots_deduplicate(self):
        equivalent = copy.deepcopy(self.data['snapshots'][0])
        equivalent['captured_at'] = '2026-12-09T02:00:00Z'
        self.data['snapshots'].append(equivalent)
        self.assertEqual(len(review.merge(self.data)['snapshots']), 4)

    def test_fractional_seconds_are_chronological(self):
        extra = copy.deepcopy(self.data['snapshots'][1])
        extra['captured_at'] = '2026-12-11T02:00:00.1Z'
        extra['metrics']['reads'] = 3100
        self.data['snapshots'].append(extra)
        self.assertEqual(self.own_a()['delta']['reads'], 100)

    def test_naive_times_and_future_daily_intervals_rejected(self):
        self.data['snapshots'][0]['captured_at'] = '2026-12-12T10:00:00'
        with self.assertRaisesRegex(ValueError, 'timezone'):
            review.merge(self.data)
        self.setUp()
        self.data['snapshots'][0].update(metric_scope='daily',
            period_start='2026-12-12T00:00:00Z', period_end='2026-12-13T00:00:00Z')
        with self.assertRaisesRegex(ValueError, 'daily period'):
            review.merge(self.data)

    def test_current_failure_not_hidden_by_previous_complete_coverage(self):
        old = review.merge(self.data)
        self.data['coverage'].update(reached_end=False, stop_reason='captcha', content_reviewed=1)
        report = review.analyze(review.merge(self.data, old))
        self.assertIn('Collection incomplete: captcha', report['warnings'])
        self.assertIn('Coverage gap: content_reviewed', report['warnings'])
        del self.data['coverage']
        report = review.analyze(review.merge(self.data, old))
        self.assertTrue(any('No current coverage' in item for item in report['warnings']))

    def test_missing_note_identity_and_impossible_coverage_rejected(self):
        self.data['snapshots'][0]['note_id'] = 'missing'
        with self.assertRaisesRegex(ValueError, 'no matching note'):
            review.merge(self.data)
        self.setUp()
        self.data['coverage']['content_reviewed'] = 3
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            review.merge(self.data)

    def test_signed_urls_are_removed_and_credential_fields_not_copied(self):
        self.data['cookie'] = 'secret-fixture-do-not-copy'
        self.data['notes'][0]['url'] += '?xsec_token=secret-fixture-do-not-copy#fragment'
        self.data['snapshots'][0]['source_url'] += '?token=secret-fixture-do-not-copy'
        normalized = review.merge(self.data)
        self.assertNotIn('secret-fixture', json.dumps(normalized))

    def test_csv_external_text_cannot_become_spreadsheet_formula(self):
        self.data['notes'][0]['title'] = '=HYPERLINK("https://example.com","test")'
        rows = list(csv.DictReader(io.StringIO(review.csv_text(self.report()))))
        own = next(row for row in rows if row['note_id'] == 'demo-note-a')
        self.assertTrue(own['title'].startswith("'="))

    def test_cli_generates_files_reimports_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            first, second = Path(temp) / 'first', Path(temp) / 'second'
            base = [sys.executable, str(PACKAGE / 'scripts/review_notes.py'), str(PACKAGE / 'examples/review-input.json')]
            result = subprocess.run(base + ['--output', str(first)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run(base + ['--history', str(first / 'history.json'), '--output', str(second)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((first / 'history.json').read_bytes(), (second / 'history.json').read_bytes())
            report = json.loads((second / 'analysis.json').read_text())
            self.assertEqual(report['current_batch']['new_own_snapshots'], 0)
            self.assertTrue(all(r['in_current_batch'] and not r['new_snapshot'] for r in report['rows']))
            self.assertEqual(set(p.name for p in first.iterdir()), {'history.json', 'analysis.json', 'metrics.csv', 'data-check.md'})
            result = subprocess.run(base + ['--output', str(first)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


class PackageTests(unittest.TestCase):
    def test_both_experts_validate_and_review_zip_contains_runtime_resources(self):
        builder.validate(ROOT / 'experts/xhs-tool-promoter')
        self.assertEqual(builder.validate(PACKAGE)['version'], '0.1.1')
        with tempfile.TemporaryDirectory() as temp:
            built = builder.build(PACKAGE, Path(temp))
            with zipfile.ZipFile(built['archive']) as archive:
                self.assertIsNone(archive.testzip())
                self.assertIn('xhs-review-planner/.codebuddy-plugin/plugin.json', archive.namelist())
                self.assertIn('xhs-review-planner/scripts/review_notes.py', archive.namelist())
                self.assertTrue(all(name.startswith('xhs-review-planner/') for name in archive.namelist()))


if __name__ == '__main__':
    unittest.main()
