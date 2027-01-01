"""Create an immutable compact sibling. The ordinary verifier calls check for compact packs."""
import argparse
import hashlib
import json
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def strings(items, label):
    require(isinstance(items, list) and items and all(isinstance(x, str) and x.strip() for x in items)
            and len(set(items)) == len(items), 'missing or duplicate ' + label)
    return set(items)


def selection(source, plan, issue=None):
    require('compact' not in source and source['schemaVersion'] == 1, 'expected original full pack')
    for key in ('environment', 'dependencies', 'configuration', 'reproduce', 'review', 'limitations',
                'waivers', 'performance', 'regression', 'lessons'):
        require(isinstance(plan[key], str) and plan[key].strip(), 'empty ' + key)
    issues = plan['criteria']
    require(isinstance(issues, dict) and issues and (not issue or issue in issues), 'missing issue coverage')
    keep = strings(plan['retain'], 'retention paths')
    for ident, criteria in issues.items():
        require(re.fullmatch(r'IMP-\d+', ident), 'invalid issue ID')
        expected = strings(criteria, 'criteria')
        rows = [c for c in plan['checks'] if c['issue'] == ident]
        require(strings([c['criterion'] for c in rows], 'checks') == expected, 'criterion coverage mismatch')
    for row in plan['checks']:
        require(row['issue'] in issues and all(isinstance(row[k], str) and row[k].strip()
                for k in ('expected', 'observed')), 'invalid observation')
        require(strings(row['evidence'], 'evidence') <= keep, 'missing retained proof')
    keep.update(j['retainedPath'] for j in source['jars'])
    for group in source['tests']['groups']:
        keep.update(group['reports'])
    files = [f for f in source['files'] if f['retainedPath'] in keep]
    require(len(files) == len(keep) and 'original-manifest.json' not in keep, 'invalid selection')
    return files


def child(root, name):
    path = root
    for part in name.split('/'):
        require(part not in ('', '.', '..') and not re.search(r'[:\\]', part), 'unsafe path')
        path = path / part
        require(not path.is_symlink(), 'linked path')
        if path.exists():
            require(not getattr(path.lstat(), 'st_file_attributes', 0) & 0x400, 'reparse point')
    require(path.resolve().is_relative_to(root.resolve()), 'escaped pack')
    return path


def compose(original, plan, issue=None):
    require(sha(original) == plan['sourceManifestSha256'].lower(), 'wrong original digest')
    source = load(original)
    files = selection(source, plan, issue)
    files.append(dict(role='lineage', retainedPath='original-manifest.json',
                      bytes=original.stat().st_size, sha256=sha(original)))
    return dict(source, files=files, compact=plan)


def verify(path):
    script = Path(__file__).with_name('evidence-pack.ps1')
    subprocess.run(['pwsh', '-NoProfile', '-File', str(script), 'verify', '-Manifest', str(path)],
                   env=dict(os.environ, WORKFLOW_PYTHON=sys.executable), check=True)


def create(path, plan):
    root = path.parent
    require(path.name == 'manifest.json' and root == root.resolve() and not root.name.startswith('compact-'),
            'use original pack path')
    result = compose(path, plan)
    verify(path)
    dest = root.with_name('compact-' + root.name)
    require(not dest.exists(), 'destination already exists')
    with tempfile.TemporaryDirectory(dir=root.parent) as temp:
        out = Path(temp) / dest.name
        out.mkdir()
        for entry in result['files'][:-1]:
            name = entry['retainedPath']
            target = child(out, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(child(root, name), target)
        shutil.copyfile(path, out / 'original-manifest.json')
        manifest = out / 'manifest.json'
        manifest.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
        (out / 'manifest.sha256').write_text(sha(manifest) + '  manifest.json\n', encoding='ascii')
        verify(manifest)
        require(not dest.exists(), 'destination already exists')
        out.rename(dest)
    print(dest, sha(dest / 'manifest.json'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('create', 'check'))
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--spec', type=Path)
    parser.add_argument('--issue')
    args = parser.parse_args()
    path = args.manifest.absolute()
    if args.action == 'create':
        require(args.spec, 'create requires --spec')
        create(path, load(args.spec))
    else:
        data = load(path)
        original = child(path.parent, 'original-manifest.json')
        require(data == compose(original, data['compact'], args.issue), 'altered lineage or selection')
        for entry in data['files']:
            child(path.parent, entry['retainedPath'])


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f'Compact pack rejected: {error}')
