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
import subprocess
import sys
import tempfile
import time
from pathlib import Path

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


def rust(line):
    """compile the crate, then run it; `err` starts with `compile` if it never got to run"""
    job = json.loads(line)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for name, source in job["files"].items():
            Path(tmp, f"{name}.rs").write_text(source)
        Path(tmp, "main.rs").write_text(
            "".join(f"mod {m};\n" for m in job["files"]) + f"fn main() {{ {job['main']}::main() }}\n"
        )
        build = [
            "rustc",
            "--edition",
            "2021",
            "-A",
            "warnings",
            "-C",
            "debuginfo=0",
            "-o",
            f"{tmp}/run",
            f"{tmp}/main.rs",
        ]
        try:
            done = subprocess.run(build, capture_output=True, text=True, timeout=60)
            if done.returncode:
                first = next((x for x in done.stderr.splitlines() if x.startswith("error")), "error")
                return json.dumps({"out": "", "err": f"compile: {first}"[:300]})
            done = subprocess.run([f"{tmp}/run"], capture_output=True, text=True, timeout=SECONDS)
        except subprocess.TimeoutExpired:
            return json.dumps({"out": "", "err": "Killed: out of time"})
    return json.dumps({"out": done.stdout[-1000:], "err": done.stderr[-300:] if done.returncode else ""})


if __name__ == "__main__":
    with multiprocessing.Pool(int(sys.argv[1])) as pool:
        for answer in pool.imap(rust if sys.argv[2] == "rust" else run, sys.stdin, chunksize=8):
            print(answer, flush=True)
