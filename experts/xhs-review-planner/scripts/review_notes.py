"""Validate and merge evidence-backed note snapshots; no network or browser access."""
import argparse
import copy
import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

METRICS = ('impressions', 'reads', 'likes', 'comments', 'saves', 'shares', 'follows', 'inquiries')
PUBLIC_METRICS = {'likes', 'comments', 'saves', 'shares'}


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError('Timestamp must be an ISO string with timezone')
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Timestamp must include timezone')
    return parsed.astimezone(timezone.utc).isoformat(timespec='microseconds').replace('+00:00', 'Z')


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Missing text: ' + field)
    return value


def safe_url(value):
    """Keep stable paths, never persist signed query parameters or userinfo."""
    parsed = urlsplit(required_text(value, 'url'))
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Expected an HTTP(S) URL without credentials')
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, '', ''))


def identity(row):
    return (row['kind'], row['account_id'], row['note_id'])


def snapshot_key(row):
    return identity(row) + (row['captured_at'], row['metric_scope'],
                            row.get('period_start', ''), row.get('period_end', ''))


def series_key(row):
    return identity(row) + (row['metric_scope'], row.get('period_start', ''), row.get('period_end', ''))


def normalize(data):
    if not isinstance(data, dict) or data.get('schema_version') != 1:
        raise ValueError('Expected schema_version 1')
    required_text(data.get('goal'), 'goal')
    owner = required_text(data.get('owner_account_id'), 'owner_account_id')
    for field in ('notes', 'snapshots'):
        if not isinstance(data.get(field), list):
            raise ValueError(field + ' must be a list')
    # Explicit allowlists keep accidental top-level credential fields out of outputs.
    result = {key: copy.deepcopy(data[key]) for key in ('schema_version', 'goal', 'owner_account_id', 'notes', 'snapshots')}
    notes = []
    for row in result['notes']:
        if not isinstance(row, dict):
            raise ValueError('Note must be an object')
        n = {key: row[key] for key in ('kind', 'account_id', 'note_id', 'title', 'url',
             'observed_at', 'published_at', 'content_summary', 'content_status', 'topic', 'format') if key in row}
        if n.get('kind') not in ('own', 'benchmark'):
            raise ValueError('Note kind must be own or benchmark')
        for key in ('account_id', 'note_id', 'title'):
            required_text(n.get(key), key)
        if n['kind'] == 'own' and n['account_id'] != owner:
            raise ValueError('Own note account does not match owner_account_id')
        if n['kind'] == 'benchmark' and n['account_id'] == owner:
            raise ValueError('Owner cannot be a benchmark account')
        n['url'] = safe_url(n.get('url'))
        n['observed_at'] = timestamp(n.get('observed_at'))
        if n.get('published_at') is not None:
            n['published_at'] = timestamp(n['published_at'])
        if n.get('content_status') not in ('reviewed', 'partial', 'unread'):
            raise ValueError('Expected content_status reviewed, partial or unread')
        for key in ('content_summary', 'topic', 'format'):
            if key in n and not isinstance(n[key], str):
                raise ValueError(key + ' must be text')
        notes.append(n)
    result['notes'] = notes
    snapshots = []
    for row in result['snapshots']:
        if not isinstance(row, dict):
            raise ValueError('Snapshot must be an object')
        s = {key: row[key] for key in ('kind', 'account_id', 'note_id', 'captured_at',
             'metric_scope', 'period_start', 'period_end', 'source_url', 'evidence_file',
             'metrics', 'raw_metrics') if key in row}
        if s.get('kind') not in ('own', 'benchmark'):
            raise ValueError('Snapshot kind must be own or benchmark')
        for key in ('account_id', 'note_id'):
            required_text(s.get(key), key)
        if s['kind'] == 'own' and s['account_id'] != owner:
            raise ValueError('Own snapshot account mismatch')
        s['captured_at'] = timestamp(s.get('captured_at'))
        scope = s.get('metric_scope')
        if scope not in ('cumulative', 'daily'):
            raise ValueError('Expected cumulative or daily metric_scope')
        if scope == 'daily':
            for key in ('period_start', 'period_end'):
                s[key] = timestamp(s.get(key))
            if s['period_start'] >= s['period_end'] or s['period_end'] > s['captured_at']:
                raise ValueError('Invalid daily period')
        elif 'period_start' in s or 'period_end' in s:
            raise ValueError('Cumulative snapshots must not contain a daily period')
        if s.get('source_url'):
            s['source_url'] = safe_url(s['source_url'])
        if s.get('evidence_file'):
            required_text(s['evidence_file'], 'evidence_file')
        if not s.get('source_url') and not s.get('evidence_file'):
            raise ValueError('Snapshot needs source_url or evidence_file')
        metrics = s.get('metrics')
        if not isinstance(metrics, dict) or set(metrics) - set(METRICS):
            raise ValueError('Unknown or invalid metrics')
        for key, value in metrics.items():
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError('Metrics must be exact nonnegative integers or null: ' + key)
            if s['kind'] == 'benchmark' and key not in PUBLIC_METRICS and value is not None:
                raise ValueError('Private benchmark metric is not supported: ' + key)
        s['metrics'] = {key: metrics.get(key) for key in METRICS}
        raw = s.get('raw_metrics', {})
        if not isinstance(raw, dict) or set(raw) - set(METRICS) or any(not isinstance(v, str) for v in raw.values()):
            raise ValueError('raw_metrics must contain known metric names and text')
        if s['kind'] == 'benchmark' and set(raw) - PUBLIC_METRICS:
            raise ValueError('Private benchmark metric in raw_metrics')
        if any(s['metrics'][key] is not None for key in raw):
            raise ValueError('Approximate metrics must not also have exact values')
        s['raw_metrics'] = raw
        snapshots.append(s)
    result['snapshots'] = snapshots
    coverage = data.get('coverage')
    if coverage is not None:
        if not isinstance(coverage, dict):
            raise ValueError('coverage must be an object')
        coverage = {key: coverage[key] for key in ('scope', 'total_visible', 'enumerated',
                    'content_reviewed', 'metrics_reviewed', 'reached_end', 'stop_reason') if key in coverage}
        required_text(coverage.get('scope'), 'coverage.scope')
        required_text(coverage.get('stop_reason'), 'coverage.stop_reason')
        if type(coverage.get('reached_end')) is not bool:
            raise ValueError('coverage.reached_end must be boolean')
        for key in ('total_visible', 'enumerated', 'content_reviewed', 'metrics_reviewed'):
            value = coverage.get(key)
            if key == 'total_visible' and value is None:
                continue
            if type(value) is not int or value < 0:
                raise ValueError('Invalid coverage count: ' + key)
        if any(coverage[key] > coverage['enumerated'] for key in ('content_reviewed', 'metrics_reviewed')):
            raise ValueError('Coverage detail count exceeds enumerated count')
        if coverage.get('total_visible') is not None and coverage['enumerated'] > coverage['total_visible']:
            raise ValueError('Enumerated count exceeds visible total; recheck source')
        result['coverage'] = coverage
    return result


def merge(data, previous=None):
    current = normalize(data)
    old = normalize(previous) if previous is not None else None
    if old and old['owner_account_id'] != current['owner_account_id']:
        raise ValueError('Cannot merge histories from different own accounts')
    merged = {key: current[key] for key in ('schema_version', 'goal', 'owner_account_id')}
    # Coverage is the current collection only; a past complete scan cannot mask failure now.
    if 'coverage' in current:
        merged['coverage'] = current['coverage']
    for field, key_func in (('notes', lambda row: identity(row) + (row['observed_at'],)),
                             ('snapshots', snapshot_key)):
        rows = {}
        for source in ([old, current] if old else [current]):
            for row in source[field]:
                key = key_func(row)
                if key in rows and rows[key] != row:
                    raise ValueError('Conflicting ' + field + ' record; verify source before merging: ' + str(key))
                rows[key] = row
        current_keys = {key_func(row) for row in current[field]}
        merged[field] = [dict(rows[key], in_current_batch=key in current_keys) for key in sorted(rows)]
    note_ids = {identity(row) for row in merged['notes']}
    if any(identity(s) not in note_ids for s in merged['snapshots']):
        raise ValueError('Snapshot has no matching note identity')
    return merged


def ratio(numerator, denominator):
    return round(numerator / denominator, 6) if numerator is not None and denominator is not None and denominator > 0 else None


def analyze(history, previous_history=None):
    warnings, latest_notes, series = [], {}, {}
    prior_keys = {snapshot_key(s) for s in normalize(previous_history)['snapshots']} if previous_history else set()
    batch_notes = {}
    for note in history['notes']:
        key = identity(note)
        if key not in latest_notes or note['observed_at'] > latest_notes[key]['observed_at']:
            latest_notes[key] = note
        if note.get('in_current_batch', True) and note['kind'] == 'own':
            if key not in batch_notes or note['observed_at'] > batch_notes[key]['observed_at']:
                batch_notes[key] = note
    batch_metrics = set()
    new_own = 0
    for snapshot in history['snapshots']:
        series.setdefault(series_key(snapshot), []).append(snapshot)
        if snapshot.get('in_current_batch', True) and snapshot['kind'] == 'own':
            if snapshot['raw_metrics'] or any(v is not None for v in snapshot['metrics'].values()):
                batch_metrics.add(identity(snapshot))
                if snapshot_key(snapshot) not in prior_keys:
                    new_own += 1
    batch = {'enumerated': len(batch_notes),
             'content_reviewed': sum(n['content_status'] == 'reviewed' for n in batch_notes.values()),
             'metrics_reviewed': len(batch_metrics), 'new_own_snapshots': new_own}
    if not new_own:
        warnings.append('本轮没有新增自有笔记指标，历史数据仅供参考。')
    rows = []
    for key, snapshots in sorted(series.items()):
        snapshots.sort(key=lambda row: row['captured_at'])
        now = snapshots[-1]
        note = latest_notes[identity(now)]
        metrics = now['metrics']
        previous = snapshots[-2] if len(snapshots) > 1 else None
        delta = {m: (metrics[m] - previous['metrics'][m])
                 if previous and metrics[m] is not None and previous['metrics'][m] is not None else None
                 for m in METRICS}
        decreases = [m for m, value in delta.items() if value is not None and value < 0]
        if decreases:
            warnings.append('Metric decrease; verify source/corrections: ' + str(key) + ' ' + ','.join(decreases))
        age = None
        if note.get('published_at'):
            age = round((datetime.fromisoformat(now['captured_at'].replace('Z', '+00:00')) -
                         datetime.fromisoformat(note['published_at'].replace('Z', '+00:00'))).total_seconds() / 3600, 2)
            if age < 0:
                warnings.append('Snapshot predates publication: ' + str(identity(now)))
        numerator = [metrics[m] for m in ('likes', 'comments', 'saves', 'shares')]
        interaction = sum(numerator) if all(value is not None for value in numerator) else None
        rows.append({
            'kind': key[0], 'account_id': key[1], 'note_id': key[2], 'title': note['title'], 'url': note['url'],
            'in_current_batch': now.get('in_current_batch', True),
            'new_snapshot': now.get('in_current_batch', True) and snapshot_key(now) not in prior_keys,
            'metric_scope': key[3], 'period_start': now.get('period_start'), 'period_end': now.get('period_end'),
            'captured_at': now['captured_at'], 'published_age_hours': age, 'metrics': metrics,
            'raw_metrics': now['raw_metrics'], 'missing_metrics': [m for m in METRICS if metrics[m] is None],
            'save_rate_per_read': ratio(metrics['saves'], metrics['reads']),
            'interaction_rate_per_read': ratio(interaction, metrics['reads']),
            'inquiry_rate_per_read': ratio(metrics['inquiries'], metrics['reads']),
            'delta_since': previous['captured_at'] if previous else None,
            'delta': delta, 'decreased_metrics': decreases,
        })
    coverage = history.get('coverage')
    if not coverage:
        warnings.append('No current coverage record; full collection cannot be claimed.')
    else:
        if not coverage['reached_end']:
            warnings.append('Collection incomplete: ' + coverage['stop_reason'])
        if coverage.get('total_visible') is not None and coverage['enumerated'] != coverage['total_visible']:
            warnings.append('Enumerated count differs from visible total.')
        for field in ('content_reviewed', 'metrics_reviewed'):
            if coverage[field] < coverage['enumerated']:
                warnings.append('Coverage gap: ' + field)
    own_notes = [n for n in latest_notes.values() if n['kind'] == 'own']
    if coverage:
        for field in ('enumerated', 'content_reviewed', 'metrics_reviewed'):
            if batch[field] != coverage[field]:
                warnings.append(f'本轮 {field} 实际记录 {batch[field]} 篇，申报 {coverage[field]} 篇，请核对范围。')
        if batch_metrics - batch_notes.keys():
            warnings.append('部分本轮指标仅匹配到历史笔记，请核对本轮索引。')
    for note in latest_notes.values():
        if note['content_status'] != 'reviewed':
            warnings.append('Content not fully reviewed: ' + str(identity(note)))
    return {'goal': history['goal'], 'owner_account_id': history['owner_account_id'],
            'unique_own_notes': len(own_notes), 'unique_benchmark_notes': len(latest_notes) - len(own_notes),
            'snapshot_count': len(history['snapshots']), 'coverage': coverage, 'current_batch': batch, 'warnings': warnings,
            'rows': rows, 'limits': ['No automatic collection or causality inference.',
            'Rows are separated by account, cumulative/daily scope and daily period.',
            'Compare similar publication-age windows; no cross-window ranking is computed.']}


def csv_text(report):
    output = io.StringIO(newline='')
    fields = ('kind', 'account_id', 'note_id', 'title', 'url', 'metric_scope', 'period_start',
              'period_end', 'captured_at', 'published_age_hours', 'in_current_batch', 'new_snapshot') + METRICS + (
              'save_rate_per_read', 'interaction_rate_per_read', 'inquiry_rate_per_read')
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in report['rows']:
        record = {key: row.get(key) for key in fields}
        record.update(row['metrics'])
        # Titles and other external strings must not execute as spreadsheet formulas.
        for key, value in record.items():
            if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
                record[key] = "'" + value
        writer.writerow(record)
    return output.getvalue()


def write_outputs(history, destination, previous_history=None):
    report = analyze(history, previous_history)
    target = Path(destination)
    target.mkdir(parents=True, exist_ok=False)
    for filename, value in (('history.json', history), ('analysis.json', report)):
        (target / filename).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (target / 'metrics.csv').write_text(csv_text(report), encoding='utf-8-sig')
    batch = report['current_batch']
    text = ['# 小红薯账号运营官 · 数据核对', '',
            f"本轮清点了 {batch['enumerated']} 篇自有笔记，完整审阅 {batch['content_reviewed']} 篇，"
            f"取得 {batch['metrics_reviewed']} 篇的指标，新增 {batch['new_own_snapshots']} 条自有指标快照。", '',
            '合并历史后共有 %s 篇自有笔记、%s 篇公开对标笔记和 %s 条去重快照。' % (
                report['unique_own_notes'], report['unique_benchmark_notes'], report['snapshot_count']), '',
            '缺失保留为空；比率使用阅读作分母；不同统计区间不混算。', '', '## 数据提示', '']
    text += ['- ' + item for item in report['warnings']] or ['- 未发现结构层面的覆盖警告，仍须核对原始页面与证据。']
    text += ['', '请结合来源完成内容地图、对标分析、三条行动与下一篇原创草稿。',
             'history.json 可在下一轮用 --history 合并；它不包含证据文件本身，保留原 evidence 目录。', '']
    (target / 'data-check.md').write_text('\n'.join(text), encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--history', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding='utf-8-sig'))
        old = json.loads(args.history.read_text(encoding='utf-8-sig')) if args.history else None
        history = merge(data, old)
        report = write_outputs(history, args.output, old)
    except (ValueError, OSError, TypeError) as error:
        parser.exit(2, 'Data check failed: ' + str(error) + '\n')
    print(json.dumps({'output': str(args.output), 'snapshot_count': report['snapshot_count'],
                      'warnings': len(report['warnings'])}, ensure_ascii=False))


if __name__ == '__main__':
    main()
