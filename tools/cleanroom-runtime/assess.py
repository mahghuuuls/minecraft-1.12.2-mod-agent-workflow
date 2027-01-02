"""Read-only decision for an explicitly named stopped installation. No launch or automatic refresh."""
import json
from pathlib import Path

from common import plain_path, read_json, relative, require, separate, sha256, verify_file
from prepare import contained_dependencies
from refresh import require_stopped
from session import read_manifest, verify_inventory


def canonical(profile):
    return json.dumps(profile, sort_keys=True, allow_nan=False)


def assess(root, profile, digest, state, project_jar=None):
    root = plain_path(root)
    require(state in ('continue', 'restored', 'fresh', 'independent'), 'Specify the state requirement')
    file = root / 'runtime.json'
    old = read_manifest(root)
    verify_file(file, digest)
    require(not (root / 'active.lock').exists(), 'Installation busy or stale lock')
    require_stopped(root)
    verify_inventory(root, old)
    before = read_json(root / 'profile.json')
    after = read_json(plain_path(profile))

    def verdict(action, reason, **details):
        require(not (root / 'active.lock').exists() and sha256(file) == digest.lower(),
                'Installation changed during assessment')
        return dict(status='assessed', recommendation=action, reason=reason,
                    root=str(root), manifestSha256=digest, **details)

    if state in ('fresh', 'independent'):
        return verdict('prepare', 'Test requires a new installation', allowSharing=state != 'independent')
    if 'profileSha256' not in old:
        return verdict('prepare', 'Older installation lacks the profile pin')
    if state == 'restored':
        for item in old['inputs']:
            if item['path'].startswith(('client/config/', 'server/config/', 'client/scripts/', 'server/scripts/')):
                verify_file(root / relative(item['path']), item['sha256'])
    if canonical(before) == canonical(after):
        return verdict('reuse', 'Matching profile and verified installed inputs')
    if project_jar:
        candidate = plain_path(project_jar)
        separate(root, candidate)
        require(candidate.suffix.lower() == '.jar', 'Expected a project JAR')
        def matches(cfg):
            return [m for m in cfg.get('mods', []) if Path(m['path']).name == candidate.name]
        prior, wanted = matches(before), matches(after)
        if len(prior) == len(wanted) == 1 and plain_path(wanted[0]['path']) == candidate:
            new_pin = wanted[0]['sha256'].lower()
            old_pin = prior[0]['sha256'].lower()
            verify_file(candidate, new_pin)
            prior[0].update(path=str(candidate), sha256=new_pin)
            targets = [root / item['path'] for item in old['inputs']
                       if item['path'] in ('client/mods/' + candidate.name, 'server/mods/' + candidate.name)]
            if (old_pin != new_pin and targets and canonical(before) == canonical(after)
                    and all(sha256(path) == old_pin for path in targets)
                    and contained_dependencies(targets[0]) == contained_dependencies(candidate)):
                return verdict('refresh', 'Only the selected project JAR changed',
                               previousSha256=old_pin, sha256=new_pin)
    return verdict('prepare', 'Incompatible profile, project placement or embedded dependencies')
