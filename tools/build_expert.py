"""Validate and build the expert ZIP using the documented WorkBuddy format."""
import argparse
import hashlib
import json
import re
import struct
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'experts' / 'xhs-tool-promoter'


def validate(package=PACKAGE):
    data = json.loads((package / '.codebuddy-plugin/plugin.json').read_text(encoding='utf-8'))
    for field in ('name', 'version', 'description', 'expertType', 'agents', 'agentName', 'author',
                  'displayName', 'profession', 'displayDescription', 'avatar', 'categoryId',
                  'defaultInitPrompt', 'plugin', 'tags', 'quickPrompts'):
        if field not in data:
            raise ValueError('Missing manifest field: ' + field)
    assert re.fullmatch(r'[a-z]+(?:-[a-z]+)*', data['name']), 'Invalid plugin name'
    assert re.fullmatch(r'\d+\.\d+\.\d+', data['version']), 'Invalid version'
    assert data['expertType'] == 'agent', 'Must be an expert agent'
    assert data['plugin'] == data['name'], 'Plugin name mismatch'
    assert data['author']['name'].strip(), 'Missing author name'
    assert re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', data['author']['email']), 'Missing author email'
    assert data['categoryId'] == '05-MarketingGrowth', 'Unexpected category'
    assert len(data['tags']) == len(data['quickPrompts']) == 3, 'Require three tags and prompts'
    assert data['defaultInitPrompt'] == data['quickPrompts'][0], 'Default prompt mismatch'
    assert 40 <= len(data['displayDescription']['zh']) <= 50, 'Chinese description length must be 40 to 50'
    localized = [data[f] for f in ('displayName', 'profession', 'displayDescription', 'defaultInitPrompt')]
    for item in localized + data['tags'] + data['quickPrompts']:
        assert all(isinstance(item.get(k), str) and item[k].strip() for k in ('zh', 'en')), 'Missing localized text'
    assert not list(package.rglob('SKILL.md')), 'This deliverable must be an expert package'
    assert 'skills' not in data, 'No bundled Skill dependency expected'
    assert len(data['agents']) == 1, 'Expected one expert'
    for name in data['agents']:
        path = (package / name).resolve()
        assert path.is_relative_to(package.resolve()) and path.is_file(), 'Missing or unsafe agent file'
        assert path.stem == data['agentName'], 'Agent name mismatch'
        text = path.read_text(encoding='utf-8')
        assert text.startswith('---\n'), 'Missing YAML frontmatter'
        frontmatter = text.split('---', 2)[1]
        assert re.search(r'^name: ' + re.escape(path.stem) + r'$', frontmatter, re.M), 'Frontmatter name mismatch'
        for field in ('description', 'displayName', 'profession'):
            assert re.search(r'^' + field + ':', frontmatter, re.M), 'Missing frontmatter field'
        for field in ('displayName', 'profession'):
            block = re.search(r'^' + field + r':\n((?:[ \t]+[^\n]+\n)+)', frontmatter, re.M)
            assert block, 'Missing localized agent field: ' + field
            for lang in ('zh', 'en'):
                value = re.search(r'^\s*' + lang + r':\s*(.+)$', block[1], re.M)
                assert value and value[1].strip().strip('"\'') == data[field][lang], 'Agent/manifest mismatch: ' + field
        assert not re.search(r'^tools:', frontmatter, re.M), 'Tool permissions belong to the platform'
        for reference in re.findall(r'`(references/[^`]+|scripts/[^`]+|examples/[^`]+)`', text):
            assert (package / reference).is_file(), 'Missing agent resource: ' + reference
    avatar = package / data['avatar']
    raw = avatar.read_bytes()
    assert raw[:8] == b'\x89PNG\r\n\x1a\n', 'Avatar must be PNG'
    assert struct.unpack('>II', raw[16:24]) == (512, 512), 'Avatar dimensions must be 512 x 512'
    assert len(raw) <= 500 * 1024, 'Avatar exceeds size limit'
    return data


def build(package=PACKAGE, destination=None):
    package = Path(package).resolve()
    data = validate(package)
    assert data['name'] == package.name, 'Package directory/name mismatch'
    destination = Path(destination) if destination is not None else ROOT / 'dist'
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / (data['name'] + '-' + data['version'] + '.zip')
    included = []
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(package.rglob('*')):
            relative = path.relative_to(package)
            if not path.is_file() or '__pycache__' in relative.parts or path.suffix == '.pyc':
                continue
            assert not path.is_symlink(), 'Symlinks are unsupported'
            name = (Path(data['name']) / relative).as_posix()
            bundle.write(path, name)
            included.append(name)
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None, 'ZIP integrity check failed'
        assert len(bundle.namelist()) == len(set(bundle.namelist())), 'Duplicate archive entries'
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(digest + '  ' + archive.name + '\n', encoding='utf-8')
    return {'archive': str(archive), 'files': len(included), 'sha256': digest,
            'validation': 'local_documented_format_checks_only'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', default=PACKAGE.name,
                        help='Directory name under experts/ (default: %(default)s)')
    args = parser.parse_args()
    package = (ROOT / 'experts' / args.package).resolve()
    if package.parent != (ROOT / 'experts').resolve():
        parser.error('Package must be a direct child of experts/')
    print(json.dumps(build(package), indent=2))


if __name__ == '__main__':
    main()
