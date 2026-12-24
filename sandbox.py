"""
Runs small untrusted projects inside a container, one short-lived process each.
Reads jobs {"files": {module: source}, "main": module} as json lines, answers {"out", "err"} in the same order.
"""

import importlib.abc
import importlib.util
import io
import json
import multiprocessing
import os
import resource
import select
import signal
import sys
import time

SECONDS = 5


class Files(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """imports straight from a dict; nothing is ever written to disk"""

    def __init__(self, files):
        self.files = files

    def find_spec(self, name, path=None, target=None):
        return importlib.util.spec_from_loader(name, self) if name in self.files else None

    def exec_module(self, module):
        exec(compile(self.files[module.__name__], module.__name__ + ".py", "exec"), module.__dict__)


def child(job, pipe):
    signal.alarm(SECONDS)
    null = os.open(os.devnull, os.O_RDWR)
    for fd in 0, 1, 2:  # answers travel on the real stdout, so a job must not reach it
        os.dup2(null, fd)
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
    out, err = io.StringIO(), ""
    sys.stdout, sys.stderr, sys.stdin = out, io.StringIO(), io.StringIO()
    sys.meta_path.insert(0, Files(job["files"]))
    try:
        exec(compile(job["files"][job["main"]], job["main"] + ".py", "exec"), {"__name__": "__main__"})
    except SystemExit:
        pass
    except BaseException as e:
        err = f"{type(e).__name__}: {e}"[:300]
    os.write(pipe, json.dumps({"out": out.getvalue()[-1000:], "err": err}).encode())
    os._exit(0)


def run(line):
    job = json.loads(line)
    r, w = os.pipe()
    pid = os.fork()
    if not pid:
        os.close(r)
        child(job, w)
    os.close(w)
    data, end = b"", time.time() + SECONDS + 1
    while select.select([r], [], [], max(0, end - time.time()))[0] and (chunk := os.read(r, 65536)):
        data += chunk
    os.close(r)
    os.kill(pid, signal.SIGKILL)  # a zombie until we wait, so the pid is still ours
    os.waitpid(pid, 0)
    return data.decode() or json.dumps({"out": "", "err": "Killed: out of time or memory"})


if __name__ == "__main__":
    with multiprocessing.Pool(int(sys.argv[1])) as pool:
        for answer in pool.imap(run, sys.stdin, chunksize=8):
            print(answer, flush=True)
