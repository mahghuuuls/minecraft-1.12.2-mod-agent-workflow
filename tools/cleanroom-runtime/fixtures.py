"""Pinned inputs that apply only to one owned Minecraft process launch."""
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

from common import plain_path, relative, require, separate, sha256, verify_file


def validate_start_fixture(step):
    for key, side in (('configFixture', 'server'), ('resourcePack', 'client')):
        if key not in step:
            continue
        fixture = step[key]
        fields = {'path', 'sha256', 'target'} if side == 'server' else {'path', 'sha256'}
        require(step['action'] == 'start' and step['side'] == side and
                isinstance(fixture, dict) and set(fixture) == fields,
                f'{key} belongs on a {side} start with fields {", ".join(sorted(fields))}')
    if 'configFixture' in step:
        target = relative(step['configFixture']['target'])
        parts = tuple(part.casefold() for part in target.parts)
        require(len(parts) > 1 and parts[0] == 'config' and parts[1] != 'devtool',
                'A server fixture must target a file under config/ outside Toolkit-owned paths')


def pack_options(original, name):
    lines = original.decode('utf-8').splitlines()
    matches = [i for i, line in enumerate(lines) if line.startswith('resourcePacks:')]
    require(len(matches) <= 1, 'Duplicate resourcePacks settings in options.txt')
    index = matches[0] if matches else len(lines)
    packs = json.loads(lines[index].split(':', 1)[1]) if matches else []
    require(isinstance(packs, list) and all(isinstance(pack, str) for pack in packs),
            'resourcePacks must be a JSON list of pack names')
    require(name not in packs, f'Fixture pack is already enabled: {name}')
    lines[index:index + 1] = ['resourcePacks:' + json.dumps([*packs, name], separators=(',', ':'))]
    return ('\n'.join(lines) + '\n').encode('utf-8')


def replace_file(source, target):
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.fixture-', delete=False) as stream:
        temp = Path(stream.name)
    try:
        shutil.copyfile(source, temp)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


class LaunchFixture:
    def __init__(self, game):
        self.game = game
        self.files = []
        self.created_dir = None

    def stage(self, step):
        config = step.get('configFixture')
        spec = config or step.get('resourcePack')
        if spec is None:
            return
        source = verify_file(spec['path'], spec['sha256'])
        separate(self.game.session.root, source)
        digest = spec['sha256'].lower()
        receipt = self.game.evidence / 'fixture'
        receipt.mkdir()
        if config:
            target = plain_path(self.game.dir / relative(spec['target']))
            require(target.parent.is_dir(), f'Create the fixture config directory during preparation: {target.parent}')
            retained = receipt / 'server-config'
            shutil.copyfile(source, retained)
            verify_file(retained, digest)
            self.install(retained, target)
        else:
            require(source.suffix.lower() == '.zip', 'Resource pack fixture must be a ZIP')
            name = 'workflow-fixture-' + digest[:16] + '.zip'
            with zipfile.ZipFile(source) as archive:
                meta = json.loads(archive.read('pack.mcmeta'))
                require(meta.get('pack', {}).get('pack_format') == 3,
                        'Resource pack fixture must declare Minecraft 1.12.2 pack_format 3')
            folder = plain_path(self.game.dir / 'resourcepacks')
            target = plain_path(folder / name)
            require(not target.exists(), f'Fixture pack destination already exists: {target}')
            options = plain_path(self.game.dir / 'options.txt')
            updated = pack_options(options.read_bytes() if options.exists() else b'', name)
            retained = receipt / name
            shutil.copyfile(source, retained)
            verify_file(retained, digest)
            applied_options = receipt / 'options.txt'
            applied_options.write_bytes(updated)
            if not folder.exists():
                folder.mkdir()
                self.created_dir = folder
            self.install(retained, target, digest)
            self.install(applied_options, options)
        self.game.session.record('launch-fixture', side=self.game.side, label=self.game.label,
                                 target=target.relative_to(self.game.dir).as_posix(), sha256=digest)

    def install(self, source, target, generated_digest=None):
        original = self.game.evidence / 'before' / target.relative_to(self.game.dir)
        require(original.is_file() == target.is_file(), f'Fixture target changed after the before snapshot: {target}')
        if target.is_file():
            require(sha256(original) == sha256(target), f'Fixture base changed after the before snapshot: {target}')
        replace_file(source, target)
        self.files.append((target, original, generated_digest))
        require(sha256(source) == sha256(target), f'Fixture write changed: {target}')

    def restore(self):
        errors = []
        for target, original, generated_digest in reversed(self.files):
            try:
                plain_path(target)
                if original.is_file():
                    replace_file(original, target)
                    require(sha256(original) == sha256(target), f'Fixture restore changed: {target}')
                elif target.exists():
                    if generated_digest is not None:
                        verify_file(target, generated_digest)
                    target.unlink()
            except Exception as exc:
                errors.append(str(exc))
        if self.created_dir and self.created_dir.is_dir() and not any(self.created_dir.iterdir()):
            self.created_dir.rmdir()
        require(not errors, 'Fixture restoration failed: ' + '; '.join(errors))
        if self.files:
            self.game.session.record('launch-fixture-restored', side=self.game.side, label=self.game.label)
