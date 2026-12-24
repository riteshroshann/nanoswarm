"""
Runs upstream tests on merged files inside the container, one short-lived process and one folder per job.
Reads jobs {"files": {path: source}, "tests": [path], "code": [path]} as json lines, answers {test: [end, error]}.
"""

import json
import multiprocessing
import os
import shutil
import signal
import sys
import tempfile
from pathlib import Path

SECONDS = 30


class Ends:
    """a pytest plugin that keeps how every test ended"""

    def __init__(self, code):
        self.code = code
        self.ends = {}

    def judge(self, error):
        """silent: a test saw a wrong value and nothing else complained. An assert inside the modules is their own"""
        import pytest

        wrong = isinstance(error.value, (AssertionError, pytest.fail.Exception))
        inside = str(error.traceback[-1].path).endswith(tuple(self.code))
        return "silent" if wrong and not inside else "crash"

    def pytest_exception_interact(self, node, call):
        text = f"{call.excinfo.typename}: {call.excinfo.value}"
        if "\nE   " in text:  # a test file that could not be imported; the reason is in the last lines
            text = text.rpartition("\nE   ")[2]
        self.ends[node.nodeid] = [self.judge(call.excinfo), text[:300]]

    def pytest_runtest_logreport(self, report):
        if report.when == "call" and report.passed:
            self.ends.setdefault(report.nodeid, ["works", ""])


def child(job, folder, out):
    signal.alarm(SECONDS)
    null = os.open(os.devnull, os.O_RDWR)
    for fd in 0, 1, 2:  # answers travel on the real stdout, so a job must not reach it
        os.dup2(null, fd)
    os.chdir(folder)
    for name, source in job["files"].items():
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    sys.path.insert(0, folder)
    os.environ["HOME"] = folder
    import pytest

    plugin = Ends(job["code"])
    flags = ["--noconftest", "-q", "-p", "no:cacheprovider", "-o", "asyncio_mode=auto", "--import-mode=importlib"]
    code = pytest.main([*flags, f"--basetemp={folder}/tmp", f"--rootdir={folder}", *job["tests"]], plugins=[plugin])
    if code and all(end == "works" for end, _ in plugin.ends.values()):
        plugin.ends[""] = ["crash", f"pytest stopped with code {int(code)}"]
    out.write_text(json.dumps(plugin.ends))
    os._exit(0)


def run(line):
    folder = tempfile.mkdtemp()
    out = Path(folder, "ends.json")
    pid = os.fork()
    if not pid:
        try:
            child(json.loads(line), folder, out)
        finally:
            os._exit(1)
    os.waitpid(pid, 0)
    answer = out.read_text() if out.exists() else json.dumps({"": ["crash", "Killed: out of time or memory"]})
    shutil.rmtree(folder, ignore_errors=True)
    return answer


if __name__ == "__main__":
    with multiprocessing.Pool(int(sys.argv[1])) as pool:
        for answer in pool.imap(run, sys.stdin):
            print(answer, flush=True)
