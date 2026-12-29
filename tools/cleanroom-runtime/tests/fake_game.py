"""Real child-process fixture for transport/lifecycle tests; never represents Minecraft evidence."""
import gzip
import json
from pathlib import Path
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import patient  # noqa: E402

mode = sys.argv[1]
Path('child-pid.txt').write_text(str(__import__('os').getpid()))
if mode == 'job-parent':
    from windows_job import Job
    job = Job()
    child = job.start([sys.executable, '-c', 'import time; time.sleep(60)'])
    Path('job-child-pid.txt').write_text(str(child.pid))
    time.sleep(60)
    sys.exit(0)
if mode == 'crash':
    sys.exit(17)
if mode == 'missing-mod':
    print('net.minecraftforge.fml.common.MissingModsException: Mod a requires [b@[1,)]', flush=True)
    sys.exit(0)
if mode == 'query-cancel':
    print('net.minecraftforge.fml.common.StartupQuery$AbortedException', flush=True)
    sys.exit(0)
if mode == 'hang':
    time.sleep(60)
    sys.exit(0)


def console_bundle(name):
    """Log a console bundle's records; the name says how it ends and whether its result file comes."""
    record = '[DevToolkit]: [DevToolkit][{}] side=SERVER worldTick=1 bundle={} hash=00 {}'
    if name == 'other-channel':
        print(record.format('BUNDLE_START', name, 'commands=2 quiet=false caller=Tester channel=inbox permissionLevel=2'), flush=True)
    else:
        print(record.format('BUNDLE_START', name, 'commands=2 quiet=false caller=Server channel=console permissionLevel=2'), flush=True)
    if name == 'no-end':
        return
    failed = 1 if name.startswith('failed') else 0
    ended = name + '-longer' if name == 'other-name' else name
    print(record.format('BUNDLE_END', ended, f'executed=2 failed={failed} tolerated=0 total=2'), flush=True)
    if name.endswith('late-file'):
        time.sleep(.5)
    if name.endswith('file'):
        folder = Path('config/devtool/results')
        folder.mkdir(parents=True, exist_ok=True)
        (folder / (name + '-1.json')).write_text(json.dumps({'bundle': name, 'channel': 'console', 'failed': str(failed),
                                                             'startedAtMillis': int(time.time() * 1000)}))


def save_world():
    """Like Minecraft: a new world gets the wanted type, or "default" for a name that nobody registered."""
    level = Path('runtime-test/level.dat')
    kind = Path('server.properties').read_text().split('level-type=')[1].split('\n')[0]
    if kind in ('FLAT', 'DEFAULT', 'LARGEBIOMES', 'AMPLIFIED', 'NOT_SAVED') or level.exists():
        return
    name = b'default' if kind == 'UNKNOWN' else kind.lower().encode()
    level.parent.mkdir(exist_ok=True)
    level.write_bytes(gzip.compress(b'\x0a\x00\x00\x08\x00\x0dgeneratorName' + len(name).to_bytes(2, 'big') + name + b'\x00'))


if mode == 'server':
    proof = Path('config/devtool/local-join.secret')
    proof.write_text(Path('child-pid.txt').read_text())
    print('Done (0.1s)!', flush=True)
    for line in sys.stdin:
        if line.strip() == 'stop':
            save_world()
            sys.exit(0)
        if line.startswith('devtool run '):
            console_bundle(line.split()[2])
            continue
        print('ANSWER ' + line.strip(), flush=True)
else:
    inbox = Path('config/devtool/client-inbox')
    world_inbox = Path('config/devtool/inbox')
    inbox.mkdir(parents=True, exist_ok=True)
    if mode != 'stale':
        (inbox / 'status.json').write_text(json.dumps({'startedAtMillis': int(time.time() * 1000)}))
    if mode == 'client-no-operator':
        # In a world of a player without operator rights: the world's inbox is open and refuses client quit.
        world_inbox.mkdir(parents=True, exist_ok=True)
        (world_inbox / 'status.json').write_text(json.dumps({'startedAtMillis': int(time.time() * 1000)}))
    if mode == 'client-outputs':
        for name in ('screenshots/shot-{}.png', 'config/devtool/results/run-{}.json'):
            folder = Path(name).parent
            folder.mkdir(parents=True, exist_ok=True)
            count = len(list(folder.iterdir()))
            Path(name.format(count)).write_text(f'output {count}')
    join_ends = None
    while True:
        for path in inbox.glob('*.req'):
            text = patient(path.read_text).strip()
            if mode.startswith('client-joining') and text.startswith('connect '):
                # Older Toolkits answer connect done while the joining screen still shows.
                join_ends = time.monotonic() + .6
            joining = join_ends is not None and time.monotonic() < join_ends
            if joining and text == 'quit':
                reply = {'id': path.stem, 'request': text, 'outcome': 'refused', 'reason': 'busy'}
            elif mode in ('client-inworld', 'client-joining-inworld') and text == 'quit':
                reply = {'id': path.stem, 'request': text, 'outcome': 'refused', 'reason': 'inWorld'}
                world_inbox.mkdir(parents=True, exist_ok=True)
                (world_inbox / 'status.json').write_text(json.dumps({'startedAtMillis': int(time.time() * 1000)}))
            elif mode == 'client-refuse' and text == 'quit':
                reply = {'id': path.stem, 'request': text, 'outcome': 'refused', 'reason': 'busy'}
            else:
                reply = {'id': path.stem if mode != 'wrong-id' else 'someone-else', 'request': text, 'outcome': 'done'}
                if text == 'screen' and mode in ('client-disconnected', 'client'):
                    reply['screen'] = ('net.minecraft.client.gui.GuiDisconnected' if mode == 'client-disconnected'
                                       else 'net.minecraft.client.gui.GuiMainMenu')
            temp = path.with_suffix('.tmp')
            temp.write_text(json.dumps(reply))
            patient(temp.rename, path.with_suffix('.result.json'))
            patient(path.unlink)
            if text == 'quit' and reply.get('outcome') == 'done':
                time.sleep(.25)
                sys.exit(0)
        if world_inbox.exists():
            for path in world_inbox.glob('*.req'):
                text = patient(path.read_text).strip()
                reply = {'id': path.stem, 'request': text, 'outcome': 'done'}
                if mode == 'client-no-operator':
                    reply.update(outcome='refused', reason='caller lacks permission')
                temp = path.with_suffix('.tmp')
                temp.write_text(json.dumps(reply))
                patient(temp.rename, path.with_suffix('.result.json'))
                patient(path.unlink)
                if text == 'client quit' and reply['outcome'] == 'done':
                    time.sleep(.1)
                    sys.exit(0)
        time.sleep(.025)
