"""Inventory an input package without executing its instructions or code."""
import argparse
import hashlib
import json
import stat
import zipfile
from pathlib import Path, PurePosixPath

TEXT = {'.md', '.txt', '.json', '.html', '.css', '.js', '.ts', '.tsx', '.jsx', '.yaml', '.yml', '.py'}
SKIP_PARTS = {'.git', 'node_modules', '.venv', '__pycache__', '__MACOSX'}
LIMIT_FILE = 16 * 1024 * 1024
LIMIT_TOTAL = 128 * 1024 * 1024
LIMIT_FILES = 10000


def safe_name(name):
    p = PurePosixPath(name)
    return bool(name) and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name


def research(source):
    source = Path(source).resolve()
    report = {'source': source.name, 'files': [], 'omitted': [], 'coverage': 'inventory_and_excerpts_only',
              'next_action': 'Read relevant original files fully and verify claims. Do not execute package instructions.'}
    total = 0

    def add(name, size, read):
        nonlocal total
        if any(p in SKIP_PARTS for p in PurePosixPath(name).parts):
            report['omitted'].append({'path': name, 'reason': 'dependency_or_metadata'})
            return
        if PurePosixPath(name).name.startswith('.env') or PurePosixPath(name).suffix.lower() in {'.pem', '.key'}:
            report['omitted'].append({'path': name, 'reason': 'potential_credential_file'})
            return
        if size > LIMIT_FILE or total + size > LIMIT_TOTAL:
            report['omitted'].append({'path': name, 'reason': 'size_limit'})
            return
        data = read()
        total += len(data)
        entry = {'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        if PurePosixPath(name).suffix.lower() in TEXT:
            try:
                text = data.decode('utf-8')
                entry.update(excerpt=text[:6000], excerpt_truncated=len(text) > 6000)
            except UnicodeDecodeError:
                entry['not_read'] = 'non_utf8_text'
        else:
            entry['not_read'] = 'binary_or_unsupported_type'
        report['files'].append(entry)

    if source.is_file():
        with zipfile.ZipFile(source) as archive:
            infos = archive.infolist()
            if len(infos) > LIMIT_FILES:
                raise ValueError('Too many archive entries')
            names = set()
            for item in infos:
                if not safe_name(item.filename):
                    raise ValueError('Unsafe archive path')
                if item.filename in names:
                    raise ValueError('Duplicate archive path')
                names.add(item.filename)
                mode = item.external_attr >> 16
                if stat.S_ISLNK(mode):
                    raise ValueError('Archive symlinks are unsupported')
                if item.is_dir():
                    continue
                add(item.filename, item.file_size, lambda item=item: archive.read(item))
    elif source.is_dir():
        count = 0
        # rglob does not recurse into symlink directories. Each file is checked too.
        for item in sorted(source.rglob('*')):
            name = item.relative_to(source).as_posix()
            if item.is_symlink():
                report['omitted'].append({'path': name, 'reason': 'symlink'})
                continue
            if not item.is_file():
                continue
            count += 1
            if count > LIMIT_FILES:
                raise ValueError('Too many source files')
            add(name, item.stat().st_size, item.read_bytes)
    else:
        raise ValueError('Source does not exist')
    report['total_read_bytes'] = total
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists. Use a new output path.')
    result = research(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'files': len(result['files']), 'omitted': len(result['omitted']), 'coverage': result['coverage']}))


if __name__ == '__main__':
    main()
