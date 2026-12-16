"""Child process for disposable Windows writer tests only."""
import errno
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import manager
from store import Store
import storage_io


def signal(name):
    Path(name).touch()


def wait_for(name):
    deadline = time.monotonic()+25
    while not Path(name).exists():
        if time.monotonic()>deadline:
            raise TimeoutError(name)
        time.sleep(0.01)


def run(label,mode,policy,location,project):
    start = time.monotonic()
    cwd = Path.cwd()
    store = Store(cwd/project,manager.read(policy),{'local':cwd/'sources'},cwd/'shared')
    lock = storage_io.msvcrt.locking
    transfer = storage_io.transfer

    def observe(fd,kind,length):
        try:
            lock(fd,kind,length)
        except OSError as exc:
            if exc.errno in (errno.EACCES,errno.EAGAIN,errno.EDEADLK):
                signal(label+'.contended')
            raise

    def pause(stream,expected,out=None):
        if out is not None and Path(out.name).parent.name==expected['sha256'] and mode=='partial':
            out.write(stream.read(1))
            out.flush()
            signal(label+'.paused')
            wait_for(label+'.release')
            out.seek(0)
            stream.seek(0)
        transfer(stream,expected,out)

    storage_io.msvcrt.locking = observe
    storage_io.transfer = pause
    if mode=='activate':
        req = manager.read(location)
        prior = store.current('default')
        proposal = manager.plan(req,{},prior=prior,update=True,store=store)['preview']
        assert proposal['complete']
    signal(label+'.ready')
    wait_for(label+'.go')
    try:
        if mode=='activate':
            revision = store.activate(proposal,proposal['proposalDigest'],proposal['baseDigest'])
            result = dict(revision=revision,base=proposal['baseDigest'])
        else:
            result = store.ingest('sample',location)
    except storage_io.Busy:
        result = dict(busy=True)
    except storage_io.Integrity as exc:
        if 'source identity already' not in str(exc):
            raise
        result = dict(conflict=True)
    except storage_io.Invalid as exc:
        if 'stale base' not in str(exc):
            raise
        result = dict(stale=True,base=proposal['baseDigest'])
    result['ms'] = int((time.monotonic()-start)*1000)
    print(json.dumps(result))


if __name__=='__main__':
    run(*sys.argv[1:])
