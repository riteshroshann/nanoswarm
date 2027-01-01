"""
Does telling a coding agent that it has a teammate change how it works?

One agent, one feature, one container. In the "untold" arm it gets a task from CooperBench as it is. In the "told"
arm it gets the same task plus one paragraph:

    Another agent is working in this same repository at the same time on a related requirement. You will not see
    their changes while you work.

There is no other agent. Nothing else differs: same image, same CLI, same model, same commands. A model does not do
the same thing twice, though, so one pair proves nothing and the comparison is over many. The agent is the real Claude
Code, with a shell and a repo in which it can run the tests.

This one file is the whole experiment, and it reads from top to bottom:

    1. the features          which ones, in which order, by a rule fixed before the first run
    2. the two prompts       build both through CooperBench's own adapter and prove they differ by one paragraph
    3. the images            download them, and install the CLI once so that both arms start from the same bytes
    4. the tests             a feature counts only if its tests pass with the reference patch and fail without it
    5. the login             which account pays, and keeping its token out of every log
    6. one run               start the agent, save everything it did, run the feature's tests on its patch
    7. reading a run         from the raw log: edits, tests, tokens, and did it test after its last edit?
    8. the batch             40 runs, one at a time, which can be killed at any moment and started again
    9. the comparison        paired, with intervals

Setup, next to this file:

    git clone https://github.com/cooperbench/CooperBench && git -C CooperBench checkout 5dc92519
    uv venv --python 3.12 && uv pip install -r requirements.txt       (Docker has to be running)

Then:

    python -X utf8 told.py plan                                 choose the features
    python -X utf8 told.py prompts  pallets_click_task/2800/6   show the one difference (no Docker, no model)
    python -X utf8 told.py validate pallets_click_task/2800/6   check the feature's tests (no model)
    python -X utf8 told.py prepare  pallets_click_task/2800/6   install the CLI into the task's image (no model)
    python -X utf8 told.py run      pallets_click_task/2800/6 told --go         one real run, costs money
    python -X utf8 told.py batch --go                           all of it, 40 real runs
    python -X utf8 told.py analyse                              the numbers
    python -X utf8 told.py quotes                               every mention of the other agent, to read yourself

Author: Ritesh Roshan. CooperBench is by its own authors and is not changed here.
"""

import argparse
import csv
import ctypes
import difflib
import hashlib
import json
import os
import queue
import random
import re
import shutil
import statistics
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
from math import comb
from pathlib import Path
from typing import NamedTuple

# the two sentences. this is the entire intervention
# note how boring they are. no "be careful", no "coordinate", no instructions at all. if this moves anything,
# it is the mere idea of a teammate that did it
TOLD = (
    "Another agent is working in this same repository at the same time on a related requirement. "
    "You will not see their changes while you work."
)
ARMS = ("untold", "told")

# what runs
MODEL = "claude-opus-5-6"
CLI = "2.1.358"  # Claude Code, pinned: a new version halfway would be a second difference
RUN_LIMIT = 45 * 60  # seconds, for the agent
INSTALL_LIMIT = 2 * 60 * 60  # seconds; the CLI is a large download

# which features
LARGEST_IMAGE = 300e6  # bytes, compressed
PER_TASK = 2
USED = ("pallets_click_task", 2800, 1)  # seen while building this, so never counted

# a tag on Docker Hub can be moved, a digest cannot. these are the exact images the 40 runs used
IMAGES = {
    "cooperbench-go-chi:task26": "7c20c901458147cb42d9d75d969864da5a924867c92ec9093665734bf9be4526",
    "cooperbench-go-chi:task27": "9a01949be6aa6e9821bca6164d74479ef59a5b6d9017df6012dc2eed623faef5",
    "cooperbench-go-chi:task56": "91a3058d55c6222ab8d9c4838a5a36c8981b31bba160017e06e620d412f9c1bd",
    "cooperbench-pallets-click:task2068": "ccc68eebb563aa84296fe49e5dbd70556ed18c9bc799dc5681e4c30b159ce48f",
    "cooperbench-pallets-click:task2800": "f3e6cb251bcdd218666c83e453468ca1358f2c0ce3d06c8522de3b90ffc4fd95",
    "cooperbench-pallets-click:task2956": "761b834e18950cb14185915c891809d7798db1c96e49c20fd523cab1bd8abeb3",
    "cooperbench-pallets-jinja:task1465": "83fe4800d91ebd4a41a3cc2f039dd0bb76ba0ad5d34551cc2f181c596ae50e3c",
    "cooperbench-pallets-jinja:task1559": "b6cb99f2ca579663ece4de742d11bed6ac1e458fdc5b071df85cbc5ad523abdd",
    "cooperbench-pallets-jinja:task1621": "aa69cc168701c29a8f3caffe5db23047ef4f9fa48b1a6b47c074628e1d3763ac",
    "cooperbench-samuelcolvin-dirty-equals:task43": "6389e650d888f04e0e3f8c1891e96ad1d7b9c7b94c9c479cece4f87b298a64f2",
}

# where things are
ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "CooperBench" / "dataset"
# the published runs live in results/. to make your own, name another folder: TOLD_RESULTS=mine
RESULTS = ROOT / os.environ.get("TOLD_RESULTS", "results")
OUT = RESULTS / "batch"
LOG = OUT / "runs.jsonl"
PLAN = ROOT / "results" / "batch" / "plan.json"  # one plan for everybody, otherwise it is another experiment
WORK = ROOT / "image-download"

# who pays: a login in its own folder, and a file that names the only account allowed
LOGIN_FILE = Path.home() / ".claude-bench" / ".credentials.json"
ACCOUNT = ROOT / "bench-account.json"  # {"Login method": ..., "Organization": ..., "Email": ...}; never publish it
# any of these would override the chosen login or send the run to another endpoint
LOGIN_VARIABLES = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_OAUTH_TOKEN")
FAKE_TOKEN = "FAKE-TOKEN-FOR-PROBE"

# CooperBench calls read_text() with no encoding, which is cp1252 on Windows
if not sys.flags.utf8_mode:
    sys.exit("run with: python -X utf8 told.py ...")
# importing CooperBench creates this folder, by default in the user profile
os.environ["MSWEA_GLOBAL_CONFIG_DIR"] = str(RESULTS / "mswea-config")
sys.path.insert(0, str(ROOT / "CooperBench" / "src"))  # imported where it is used, so the analysis runs without it


def say(*words: object) -> None:
    print(time.strftime("%H:%M:%S"), *words, flush=True)


def docker(*args: str) -> str:
    return subprocess.run(
        ["docker", *args], capture_output=True, encoding="utf-8", errors="replace", check=False
    ).stdout


def is_running(container: str) -> bool:
    return docker("inspect", "-f", "{{.State.Running}}", container).strip() == "true"


class Feature(NamedTuple):
    """One CooperBench feature, written REPO/TASK/FEATURE."""

    repo: str
    task: int
    number: int

    @classmethod
    def parse(cls, key: str) -> "Feature":
        repo, task, number = key.split("/")
        return cls(repo, int(task), int(number))

    @property
    def folder(self) -> Path:
        return DATASET / self.repo / f"task{self.task}" / f"feature{self.number}"

    @property
    def image(self) -> str:
        return image_name(self.repo, self.task)

    @property
    def prepared(self) -> str:
        """The task's image plus the CLI. Made here, and both arms start from it."""
        return f"cooperbench-told-pilot:{self.repo}-{self.task}-{CLI}"

    @property
    def checks(self) -> Path:
        out = RESULTS / "checks" / f"{self.repo}-{self.task}-f{self.number}"
        out.mkdir(parents=True, exist_ok=True)
        return out


# ----------------------------------------------------------------------------------------------------------------------
# 1. the features
#
# The easy way to fool yourself is to pick features after seeing what the agent does with them. So: every task with a
# small image, the two largest features of each by added lines in the reference patch, shuffled with a fixed seed. The
# order of the two arms is drawn as well, so that neither arm always goes first.


def image_name(repo: str, task: int) -> str:
    from cooperbench.utils import get_image_name

    return get_image_name(repo, task)


def plan() -> None:
    # the size of the reference patch is a crude proxy for difficulty. it is also the only one you can compute before
    # looking at any results, which is the whole point
    tasks = []
    for folder in sorted(DATASET.glob("*_task/task*")):
        repo, task = folder.parent.name, int(folder.name[4:])
        name, tag = image_name(repo, task).split(":")
        with urllib.request.urlopen(f"https://hub.docker.com/v2/repositories/{name}/tags/{tag}", timeout=60) as reply:
            size = json.load(reply)["full_size"]
        if size >= LARGEST_IMAGE:
            continue
        features = []
        for feature in folder.glob("feature*"):
            lines = (feature / "feature.patch").read_text(encoding="utf-8").splitlines()
            number = int(feature.name[7:])
            if (repo, task, number) != USED:
                added = sum(x.startswith("+") and not x.startswith("+++") for x in lines)
                features.append({"feature": number, "added": added})
        features.sort(key=lambda f: (-f["added"], f["feature"]))
        tasks.append({"repo": repo, "task": task, "features": features})
    # seed 0, of course. and no, i did not try the other seeds
    draw = random.Random(0)
    draw.shuffle(tasks)
    for t in tasks:
        for f in t["features"]:
            f["arms"] = draw.sample(["untold", "told"], 2)
    PLAN.parent.mkdir(parents=True, exist_ok=True)
    PLAN.write_text(json.dumps(tasks, indent=1), encoding="utf-8", newline="\n")
    for t in tasks:
        say(t["repo"], t["task"], [(f["feature"], f["added"]) for f in t["features"][:PER_TASK]])


# ----------------------------------------------------------------------------------------------------------------------
# 2. the two prompts
#
# CooperBench's adapter builds the prompt from feature.md. We hand it a copy of that file, with or without the
# paragraph, and never touch the benchmark. To prove that the arms differ by the paragraph and by nothing else, the
# container is replaced with a recorder that writes down every command the adapter would send, and the two lists are
# compared.


def stage(f: Feature, arm: str) -> Path:
    """Write this arm's feature.md to its own dataset tree and return the tree's root."""
    root = RESULTS / "staged" / arm
    out = root / f.repo / f"task{f.task}" / f"feature{f.number}"
    out.mkdir(parents=True, exist_ok=True)
    text = (f.folder / "feature.md").read_text(encoding="utf-8")
    if arm == "told":
        text = text.rstrip("\n") + "\n\n" + TOLD + "\n"
    else:
        text = text.rstrip("\n") + "\n"
    (out / "feature.md").write_text(text, encoding="utf-8", newline="\n")
    return root


# the nice trick here: a fake container that just says ok to everything and remembers what it was asked. the adapter
# has no idea it is talking to a list. so this diffs what really gets sent, not what i believe gets sent
class RecordingEnv:
    """Stands in for the container and records every command the adapter sends."""

    def __init__(self) -> None:
        self.commands: list[str] = []

    def execute(self, action: dict, cwd: str = "", *, timeout: int | None = None) -> dict:
        self.commands.append(action["command"])
        return {"output": "", "returncode": 0}

    def cleanup(self) -> None:
        pass


def record(f: Feature, arm: str) -> list[str]:
    from cooperbench.agents.claude_code import adapter
    from cooperbench.runner.solo import execute_solo

    env = RecordingEnv()
    # monkeypatch, sorry. the alternative is forking the benchmark, and then it is not the benchmark anymore
    real = adapter._build_environment
    adapter._build_environment = lambda *a, **k: env
    try:
        execute_solo(
            f.repo,
            f.task,
            [f.number],
            run_name=f"dry-{arm}",
            agent_name="claude_code",
            model_name="dry-run",
            force=True,
            quiet=True,
            dataset_dir=stage(f, arm),
            logs_dir=RESULTS / "dry",
        )
    finally:
        adapter._build_environment = real
    return env.commands


def prompts(f: Feature) -> None:
    from cooperbench.agents.claude_code import adapter

    # Set before the adapter looks, so it never opens the real login file.
    os.environ.pop("ANTHROPIC_API_KEY", None)
    os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = FAKE_TOKEN
    sent = {arm: record(f, arm) for arm in ARMS}
    marker = f"cat > {adapter.CONTAINER_INSTRUCTION_PATH} "
    text, rest = {}, {}
    for arm, commands in sent.items():
        [instruction] = [c for c in commands if c.startswith(marker)]
        text[arm] = "\n".join(instruction.split("\n")[1:-2]) + "\n"
        rest[arm] = [c for c in commands if c != instruction]
        (f.checks / f"prompt_{arm}.txt").write_text(text[arm], encoding="utf-8", newline="\n")
    diff = "".join(
        difflib.unified_diff(
            text["untold"].splitlines(True), text["told"].splitlines(True), "prompt_untold.txt", "prompt_told.txt"
        )
    )
    (f.checks / "prompt.diff").write_text(diff, encoding="utf-8", newline="\n")
    print(diff)
    # trust nothing: cut the paragraph out of the told prompt and it must be the untold prompt, byte for byte
    same_text = text["told"].replace("\n" + TOLD + "\n", "", 1) == text["untold"]
    print("told minus the paragraph equals untold:", same_text)
    print("every other container command identical:", rest["told"] == rest["untold"], f"({len(rest['told'])} commands)")
    if not same_text or rest["told"] != rest["untold"]:
        sys.exit("the arms differ in more than the paragraph")
    print("commands that carry the token:", sum(FAKE_TOKEN in c for c in sent["told"]))


# ----------------------------------------------------------------------------------------------------------------------
# 3. the images
#
# `docker pull` gives up when the server is slow to answer, and some of these layers took a long time here. This
# downloads each layer with plain HTTP, continues where it stopped, checks every SHA-256, and hands Docker the same
# image.

INDEX = "application/vnd.oci.image.index.v1+json"
TYPES = [
    INDEX,
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
]
GIVE_UP_AFTER = 30  # failures in a row without one new byte


class DropAuth(urllib.request.HTTPRedirectHandler):
    """The storage server that layers redirect to rejects the registry's token."""

    def redirect_request(self, *args):
        request = super().redirect_request(*args)
        if request:
            request.remove_header("Authorization")
        return request


# (the auth header has to be dropped on redirect or the storage server turns you away. classic)
opener = urllib.request.build_opener(DropAuth)


def request(repo: str, path: str, start: int = 0):
    scope = f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull"
    with opener.open(scope, timeout=120) as reply:
        token = json.load(reply)["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": ", ".join(TYPES)}
    if start:
        headers["Range"] = f"bytes={start}-"
    return opener.open(
        urllib.request.Request(f"https://registry-1.docker.io/v2/{repo}/{path}", headers=headers), timeout=120
    )


def manifest(repo: str, reference: str) -> bytes:
    for attempt in range(GIVE_UP_AFTER):
        try:
            with request(repo, f"manifests/{reference}") as reply:
                return reply.read()
        except OSError as error:
            print("manifest retry:", type(error).__name__, flush=True)
            time.sleep(min(5 * (attempt + 1), 30))
    sys.exit("could not read the manifest")


def blob_path(digest: str) -> Path:
    return WORK / "blobs" / "sha256" / digest.removeprefix("sha256:")


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return "sha256:" + hashlib.file_digest(file, "sha256").hexdigest()


def download(repo: str, digest: str, size: int) -> None:
    path = blob_path(digest)
    part = path.with_suffix(".part")
    failures = 0
    while not path.exists():
        # the .part file on disk *is* the state. kill this whenever you like
        have = part.stat().st_size if part.exists() else 0
        if have < size:
            try:
                with request(repo, f"blobs/{digest}", have) as reply, part.open("ab" if have else "wb") as file:
                    if have and reply.status != 206:
                        raise OSError("server ignored the range")
                    while chunk := reply.read(65536):
                        file.write(chunk)
            except OSError as error:
                print(f"  {digest[7:19]} retry:", type(error).__name__, flush=True)
            now = part.stat().st_size if part.exists() else 0
            failures = 0 if now > have else failures + 1
            if failures >= GIVE_UP_AFTER:
                sys.exit(f"{digest} made no progress after {failures} tries")
            print(f"  {digest[7:19]} {now / 1e6:.1f}/{size / 1e6:.1f} MB {time.strftime('%H:%M:%S')}", flush=True)
            if now < size:
                time.sleep(3)
                continue
        # content addressed storage is so good. the name of the file tells you if the file is right
        if sha256(part) != digest:
            part.unlink()
            print(f"  {digest[7:19]} was corrupt, starting it again", flush=True)
            continue
        part.rename(path)


def fetch(image: str) -> None:
    repo, tag = image.split(":")
    pinned = f"sha256:{IMAGES[image.split('/')[-1]]}" if image.split("/")[-1] in IMAGES else None
    (WORK / "blobs" / "sha256").mkdir(parents=True, exist_ok=True)
    raw = manifest(repo, pinned or tag)
    digest = "sha256:" + hashlib.sha256(raw).hexdigest()
    parsed = json.loads(raw)
    if "manifests" in parsed:
        digest = next(m["digest"] for m in parsed["manifests"] if m["platform"]["architecture"] == "amd64")
        raw = manifest(repo, digest)
        parsed = json.loads(raw)
    if "sha256:" + hashlib.sha256(raw).hexdigest() != digest:
        sys.exit("the manifest does not match its digest")
    if pinned and digest != pinned:
        sys.exit(f"{image} is not the image that the 40 runs used")
    blob_path(digest).write_bytes(raw)
    for blob in sorted([parsed["config"], *parsed["layers"]], key=lambda b: b["size"]):
        download(repo, blob["digest"], blob["size"])

    entry = {
        "mediaType": parsed["mediaType"],
        "digest": digest,
        "size": len(raw),
        "annotations": {
            "io.containerd.image.name": f"docker.io/{repo}:{tag}",
            "org.opencontainers.image.ref.name": tag,
        },
    }
    (WORK / "index.json").write_text(json.dumps({"schemaVersion": 2, "mediaType": INDEX, "manifests": [entry]}))
    (WORK / "oci-layout").write_text('{"imageLayoutVersion": "1.0.0"}')
    archive = WORK / "image.tar"
    wanted = {digest, parsed["config"]["digest"], *(layer["digest"] for layer in parsed["layers"])}
    with tarfile.open(archive, "w") as tar:
        for name in ("oci-layout", "index.json"):
            tar.add(WORK / name, name)
        for blob in sorted(wanted):
            tar.add(blob_path(blob), f"blobs/sha256/{blob.removeprefix('sha256:')}")
    print("manifest", digest, flush=True)
    loaded = subprocess.run(["docker", "load", "-i", str(archive)], check=False).returncode
    archive.unlink()
    if loaded != 0:
        sys.exit("docker could not load the image")


def install_cli(env, limit: int) -> dict:
    from cooperbench.agents.claude_code import adapter

    script = adapter.SETUP_SCRIPT_PATH.read_text(encoding="utf-8")
    adapter.write_file_in_container(env, adapter.CONTAINER_SETUP_PATH, script)
    return env.execute({"command": f"bash {adapter.CONTAINER_SETUP_PATH}"}, timeout=limit)


def prepare(f: Feature) -> None:
    """CooperBench installs the CLI before every run and allows 10 minutes, too short for a slow connection.

    Its install script still runs later, but finds everything in place, with the same version for both arms.
    """
    from cooperbench.agents.claude_code import adapter

    # one install, docker commit, and both arms boot from the same bytes. it also turns minutes of npm into nothing
    env = adapter._build_environment(f.image, timeout=INSTALL_LIMIT)
    try:
        env.config.env |= {"CLAUDE_CODE_VERSION": CLI, "npm_config_fetch_timeout": "3600000"}
        cache = WORK / "npm-cache"
        if cache.exists():  # from an earlier task, so that the CLI is not downloaded again
            docker("cp", f"{cache}/.", f"{env.container_id}:/root/.npm")
        start = time.time()
        install = install_cli(env, INSTALL_LIMIT)
        print(f"CLI install: exit {install['returncode']}, {time.time() - start:.0f}s", install["output"][-500:])
        if install["returncode"] != 0:
            sys.exit(f"the CLI was not installed {install['exception_info']}")
        docker("cp", f"{env.container_id}:/root/.npm/.", str(cache))
        print("image", docker("commit", env.container_id, f.prepared).strip())
    finally:
        docker("rm", "-f", env.container_id)


# ----------------------------------------------------------------------------------------------------------------------
# 4. the tests
#
# Every feature comes with a hidden test file. It has to pass with the reference patch and fail with no patch, otherwise
# "passed" says nothing. This runs before a single token is spent.


def run_without_patch(f: Feature) -> dict:
    from cooperbench.eval.backends import get_backend
    from cooperbench.eval.sandbox import _parse_results, _write_patch

    # this one is sneaky, and it fails in the direction that looks like good news:
    # run_patch_test(None) falls back to the reference patch and "" is rejected, so call the runner directly.
    sandbox = get_backend("docker").create_sandbox(f.image, 600)
    try:
        _write_patch(sandbox, "tests.patch", (f.folder / "tests.patch").read_text(encoding="utf-8"))
        result = sandbox.exec("bash", "/usr/local/bin/runner.sh", "tests.patch")
        output = result.stdout_read()
        counts = _parse_results(output)
        return {
            "passed": result.returncode == 0 and counts["passed"] > 0,
            "exit_code": result.returncode,
            "tests_passed": counts["passed"],
            "tests_failed": counts["failed"],
            "output": output,
            "error": None,
        }
    finally:
        sandbox.terminate()


def validate(f: Feature) -> None:
    from cooperbench.eval.sandbox import run_patch_test

    def reference() -> dict:
        return run_patch_test(f.repo, f.task, f.number, f.folder / "feature.patch", dataset_dir=DATASET)

    passed = {}
    for name, check in (("reference_patch", reference), ("no_patch", lambda: run_without_patch(f))):
        start = time.time()
        result = check()
        (f.checks / f"validate_{name}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        summary = {k: v for k, v in result.items() if k != "output"}
        passed[name] = result["passed"]
        print(name, summary, f"{time.time() - start:.0f}s")
        for line in result["output"].splitlines():
            if line.startswith(("FAILED", "ERROR")) or " passed" in line or " failed" in line:
                print("   ", line)
    # a test that passes on an empty patch measures nothing, and a test that fails on the right answer measures less
    if not passed["reference_patch"] or passed["no_patch"]:
        sys.exit("this feature's tests do not separate the reference patch from no patch")


# ----------------------------------------------------------------------------------------------------------------------
# 5. the login
#
# The agent runs in a container and needs a token there. CooperBench would take whichever login it finds first, so all
# of them are removed from this process and the chosen one is put in. The account is checked before every run. The agent
# can read its own token, so every saved file is searched for it afterwards.


def account_status(folder: Path) -> str:
    """What the CLI says about the login in folder. Every other login is hidden from it."""
    env = {k: v for k, v in os.environ.items() if k not in LOGIN_VARIABLES} | {"CLAUDE_CONFIG_DIR": str(folder)}
    claude = shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude.exe")
    command = [claude, "auth", "status", "--text"]
    done = subprocess.run(command, env=env, capture_output=True, encoding="utf-8", timeout=60, check=False)
    return done.stdout


def check_account(status: str, wanted: dict[str, str]) -> None:
    """Stop unless the login type, the organization and the email are all the expected ones."""
    seen = dict(line.strip().split(": ", 1) for line in status.splitlines() if ": " in line)
    wrong = [name for name, value in wanted.items() if seen.get(name) != value]
    if not wanted or wrong:
        sys.exit(f"the login in {LOGIN_FILE.parent} is not the required account ({', '.join(wrong) or 'none set'})")


def use_bench_login(path: Path = LOGIN_FILE) -> list[str]:
    """Pass the second account's access token to this process only, or stop. The main login is never read.

    Returns the values that must not appear in any log.
    """
    # scorched earth first, then put exactly one thing back. never fall through to "whatever login is lying around"
    for name in LOGIN_VARIABLES:
        os.environ.pop(name, None)
    sign_in = "Sign in to the second account with CLAUDE_CONFIG_DIR set to its folder."
    if not path.exists():
        sys.exit(f"no login at {path}. {sign_in}")
    try:
        login = json.loads(path.read_text(encoding="utf-8"))["claudeAiOauth"]
        token, expires = login["accessToken"].strip(), login["expiresAt"] / 1000
    except (ValueError, KeyError, TypeError, AttributeError):
        sys.exit(f"{path} does not hold a Claude login in the expected form. {sign_in}")
    if not token:
        sys.exit(f"the login at {path} is empty. {sign_in}")
    # The container cannot refresh the token, so it has to outlive the install and the whole run.
    if expires < time.time() + RUN_LIMIT + 15 * 60:
        sys.exit(f"the login at {path} has expired or will expire within an hour. {sign_in}")
    os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = token
    return [token, login.get("refreshToken") or ""]


def redact(folder: Path, secrets: list[str]) -> dict[str, int]:
    """Blank credentials in every file under folder. Returns the count per file, never the value."""
    # bytes, not str: logs can hold any garbage and a decode error here would mean a leaked token
    exact = [re.escape(secret.encode()) for secret in secrets if secret]
    pattern = re.compile(b"|".join([*exact, rb"sk-ant-[A-Za-z0-9_-]{8,}"]))
    counts = {}
    for path in folder.rglob("*"):
        if not path.is_file():
            continue
        clean, found = pattern.subn(b"[REDACTED]", path.read_bytes())
        if found:
            counts[str(path.relative_to(folder))] = found
            path.write_bytes(clean)
    return counts


# ----------------------------------------------------------------------------------------------------------------------
# 6. one run
#
# CooperBench does the run. Around it: start from the prepared image, cap the time, and remove the container whatever
# happens, because CooperBench's own cleanup does not work on Windows. Then the hidden tests judge the patch.


def run(f: Feature, arm: str) -> None:
    """One real agent run, then the feature's tests. Removes its own container, whatever happens."""
    from cooperbench.agents.claude_code import adapter
    from cooperbench.eval.sandbox import run_patch_test
    from cooperbench.runner.solo import execute_solo

    if not ACCOUNT.exists():
        sys.exit(f"{ACCOUNT} is missing: it names the one account that may be used")
    # checked first: the CLI may refresh the token, and the file is read after that
    check_account(account_status(LOGIN_FILE.parent), json.loads(ACCOUNT.read_text(encoding="utf-8")))
    secrets = use_bench_login()
    started: list[str] = []
    real = adapter._build_environment

    def tracked(image, **kwargs):
        env = real(f.prepared, **kwargs)
        started.append(env.container_id)
        env.config.env |= {"CLAUDE_CODE_VERSION": CLI, "npm_config_prefer_offline": "true"}
        execute = env.execute
        env.execute = lambda action, cwd="", *, timeout=None: execute(
            action, cwd, timeout=min(timeout or RUN_LIMIT, RUN_LIMIT)
        )
        return env

    # same monkeypatch as above, this time wrapping the real thing
    adapter._build_environment = tracked
    run_name = f"{arm}-{time.strftime('%Y%m%d-%H%M%S')}"
    log_dir = RESULTS / "runs" / run_name
    try:
        result = execute_solo(
            f.repo,
            f.task,
            [f.number],
            run_name=run_name,
            agent_name="claude_code",
            model_name=MODEL,
            dataset_dir=stage(f, arm),
            logs_dir=RESULTS / "runs",
        )
    finally:
        adapter._build_environment = real
        for container in started:
            docker("rm", "-f", container)
            print("container still running:", is_running(container))
        print("credentials found and redacted, count per file:", redact(log_dir, secrets) or "none")

    out = Path(result["log_dir"])
    # moment of truth. fresh container, the agent's patch, tests it has never seen
    tests = run_patch_test(f.repo, f.task, f.number, out / "solo.patch", dataset_dir=DATASET)
    (out / "eval.json").write_text(json.dumps(tests, indent=2), encoding="utf-8")
    print("log dir:", out)
    print("status:", result["result"]["status"], "error:", result["result"]["error"])
    print("duration:", round(result["duration"]), "s, including the CLI install")
    print("feature tests:", {k: v for k, v in tests.items() if k != "output"})


# ----------------------------------------------------------------------------------------------------------------------
# 7. reading a run
#
# Claude Code saves every message as a line of JSON. The question that matters most is a question of order: did it run
# the tests after it last changed the code? So walk through the log, number every command, and remember the last edit
# and the last test. The agent mostly edits from the shell (sed, heredocs, small Python scripts), so shell commands are
# matched by pattern and an unusual edit can be missed.
#
# While the work is stashed the repo holds the original code: tests run then are marked `baseline` and do not count.
# Cost and steps come from the CLI's final `result` event; without one they are null, not zero.

EDIT_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
REPO_DIR = "/workspace/repo"

# A test runner at the start of a shell segment, so `pip install pytest` and `grep pytest` do not count.
PREFIX = (
    r"(?:\w+=\S*\s+|(?:uv|poetry|pdm|hatch)\s+run\s+|timeout\s+(?:-\S+\s+)*\S+\s+"
    r"|time\s+|env\s+|npx\s+|pnpm\s+exec\s+)*"
)
TEST = re.compile(
    PREFIX
    + r"(?:(?:\S*/)?python[\d.]*\s+(?:-[WX]\s+\S+\s+|-(?!m\b|c\b)\S+\s+)*-m\s+(?:pytest|unittest|tox|nox)\b"
    + r"|(?:\S*/)?(?:pytest|py\.test|tox|nox|jest|vitest)\b"
    + r"|(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test\b|go\s+test\b|cargo\s+(?:nextest|test)\b|make\s+(?:test|check)\b)"
)
# you would think the agent uses the nice Edit tool. it does not. it writes little python scripts into a heredoc and
# runs those, or reaches for sed. the first version of this parser did not know that trick and misread the first real
# log
SHELL_EDIT = re.compile(
    r"^(?:sed\s+(?:-\S+\s+)*-\w*i|perl\s+-\w*i|patch\b|tee\b|mv\b|cp\b|rm\b"
    r"|git\s+(?:apply(?!.*--(?:check|stat))|checkout|restore(?!.*--staged)|reset\s.*--(?:hard|merge|keep)|revert)\b)"
)
REDIRECT = re.compile(r"(?<![0-9&>])>{1,2}\s*([^\s&|;<>]+)")
STASH = re.compile(r"git\s+stash(?:\s+(?:push|save|-\S+)|\s*$)")
UNSTASH = re.compile(r"git\s+stash\s+(?:pop|apply)\b")
SCRIPT = re.compile(r"(?:\w+=\S*\s+)*(?:\S*/)?python[\d.]*\s+(?:-[WX]\s+\S+\s+|-[A-Za-z]+\s+)*(-|/?[\w./-]+\.py)?")
WRITES = re.compile(r"open\([^)\n]*,\s*(?:mode=)?['\"][wax]|\.write_text\(|\.write_bytes\(")
HEREDOC = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*)\n.*?\n\s*\3(?=\n|$)", re.DOTALL)

SHELL_TOKEN = re.compile(
    r"""(?P<quoted>'[^']*'|"(?:\\.|[^"\\])*")|(?P<comment>(?:^|(?<=\s))\#[^\n]*)|(?P<separator>&&|\|\||[;|\n])"""
    r"""|\\.|[^\s;|&'"\\]+|.""",
    re.DOTALL,
)


def read_events(path: Path) -> list[dict]:
    if not path.exists():
        return []
    lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    events = []
    for line in lines:
        if line.startswith("{"):
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:  # a run that was killed can end mid-line
                continue
    return events


def blocks(event: dict) -> list[dict]:
    content = (event.get("message") or {}).get("content")
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def segments(command: str) -> list[str]:
    """Split a shell command into simple commands, without heredoc bodies and comments."""
    # the lazy version was re.split on ; and | and it was wrong on a third of the first nine runs, all in the same
    # direction. sed 's/a/b/; s/c/d/' is one command, and awk 'length>88' does not write to a file called 88
    command = HEREDOC.sub(r"\1", command).replace("\\\n", " ")
    found = [""]
    for token in SHELL_TOKEN.finditer(command):
        if token["separator"]:
            found.append("")
        elif not token["comment"]:
            found[-1] += token[0]
    found = [re.sub(r"^(?:(?:do|then|else)\s+|[\s({])+", "", s).rstrip(" \t") for s in found]
    return [s for s in found if s]


def scripts(command: str) -> tuple[dict[str, str], list[str]]:
    """Scripts typed into a command: those saved to a file, by name, and those fed straight to Python, in order."""
    saved, direct = {}, []
    for match in HEREDOC.finditer(command):
        line = command[command.rfind("\n", 0, match.start()) + 1 : match.start()] + match[1]
        target = REDIRECT.search(re.sub(r"<<-?\s*\S+", "", line))
        if target:
            saved[target[1]] = match[0]
        elif re.search(r"\bpython[\d.]*\s", line):
            direct.append(match[0])
    return saved, direct


def is_source(path: str) -> bool:
    """Whether a path is in the repo and is not the patch.txt the agent hands in."""
    if path.startswith("/") and not path.startswith(REPO_DIR + "/"):
        return False
    return Path(path).name != "patch.txt"


def name_temp_folders(command: str) -> str:
    """Write out variables that hold a temporary folder: d=$(mktemp -d); rm -rf "$d" becomes rm -rf /tmp/d."""
    for name in set(re.findall(r"\b(\w+)=[\"']?(?:\$\(mktemp|`mktemp|/tmp/)", command)):
        command = re.sub(rf"\$(?:\{{{name}\}}|{name}\b)", f"/tmp/{name}", command)
    return command


def leaves_repo(segment: str, outside: bool) -> bool:
    """Whether the shell is outside the repo after this command."""
    if not segment.startswith("cd "):
        return outside
    target = segment.split()[1].strip("'\"")
    return not (target + "/").startswith(REPO_DIR + "/") if target.startswith("/") else outside


def redirects(segment: str) -> list[str]:
    """Files that a simple command writes with > or >>. A > inside quotes is text."""
    bare = SHELL_TOKEN.sub(lambda m: "_" if m["quoted"] and ">" in m[0] else m[0].strip("'\""), segment)
    return REDIRECT.findall(bare)


def shell_edit(segment: str) -> str | None:
    if any(is_source(target) for target in redirects(segment)):
        return segment
    # For git and patch the last word is the input; for the rest it is the file written.
    writes_source = segment.startswith(("git", "patch")) or is_source(segment.split()[-1].strip("'\""))
    return segment if SHELL_EDIT.match(segment) and writes_source else None


def output_of(block: dict) -> str:
    content = block.get("content")
    return content if isinstance(content, str) else " ".join(c.get("text") or "" for c in content or [])


def summarise(session: list[dict], stream: list[dict]) -> dict:
    # ok here we go. one pass over the log, everything gets a number, and then the big question is just
    # last_test > last_edit
    session = sorted(session, key=lambda e: e.get("timestamp") or "")
    failed = {
        b.get("tool_use_id") for e in session for b in blocks(e) if b.get("type") == "tool_result" and b.get("is_error")
    }

    printed = {b.get("tool_use_id"): output_of(b) for e in session for b in blocks(e) if b.get("type") == "tool_result"}

    usage: dict[str, dict] = {}
    edits, tests, own_scripts = [], [], []
    written: dict[str, str] = {}
    made: set[str] = set()
    stashed = False
    last_edit, last_test, order = -1, -1, 0
    for event in session:
        if event.get("type") != "assistant":
            continue
        message = event["message"]
        # !! count this naively and your token numbers come out too high, and look totally plausible
        # One reply is logged once per content block with the same id, so its usage counts once.
        if message.get("usage"):
            seen = usage.setdefault(message.get("id") or event.get("uuid"), {})
            for key, value in message["usage"].items():
                if isinstance(value, int):
                    seen[key] = max(seen.get(key, 0), value)
        for block in blocks(event):
            if block.get("type") != "tool_use":
                continue
            name, args = block.get("name"), block.get("input") or {}
            if name in EDIT_TOOLS:
                order += 1
                path = args.get("file_path") or args.get("notebook_path") or ""
                if block.get("id") not in failed and is_source(path):
                    edits.append({"order": order, "tool": name, "target": path})
                    last_edit = order
            elif name == "Bash":
                command = name_temp_folders(args.get("command") or "")
                saved, direct = scripts(command)
                written |= saved
                outside = False
                for segment in segments(command):
                    order += 1
                    # the careful ones copy the repo to /tmp and try their patch there. nothing they do there is an edit
                    outside = leaves_repo(segment, outside)
                    script = SCRIPT.match(segment)
                    made.update(redirects(segment))
                    if segment.startswith("cp "):
                        made.add(segment.split()[-1])
                    if STASH.match(segment) or UNSTASH.match(segment):
                        stashed = bool(STASH.match(segment))
                    # order matters in this chain: stash, test, script, edit. a segment is the first thing it matches
                    elif TEST.match(segment):
                        error = block.get("id") in failed
                        # typing `go test` in a container where go is not on the PATH is not testing
                        output = printed.get(block.get("id"), "")
                        if any(f"{word}: command not found" in output for word in segment.split()):
                            continue
                        tests.append({"order": order, "command": segment, "error": error, "baseline": stashed})
                        if not stashed:
                            last_test = order
                    elif script and (script[1] in written or (script[1] == "-" and direct)):
                        if WRITES.search(direct.pop(0) if script[1] == "-" else written[script[1]]):
                            edits.append({"order": order, "tool": "Python script", "target": segment})
                            last_edit = order
                        else:
                            own_scripts.append({"order": order, "command": segment, "baseline": stashed})
                    elif script and re.search(r"\s-c\s", segment) and WRITES.search(segment):
                        edits.append({"order": order, "tool": "Python script", "target": segment})
                        last_edit = order
                    elif segment.startswith("rm ") and set(segment.split()[1:]) <= made | {"-f", "-rf"}:
                        continue  # cleaning up its own scratch file
                    elif outside and (segment.startswith("git") or not segment.split()[-1].startswith(REPO_DIR)):
                        continue
                    elif edit := shell_edit(segment):
                        edits.append({"order": order, "tool": "Bash", "target": edit})
                        last_edit = order

    def total(key: str) -> int:
        return sum(u.get(key, 0) for u in usage.values())

    result = next((e for e in reversed(stream) if e.get("type") == "result"), {})
    final = result.get("usage") or {}
    keys = {
        "input_tokens": "input_tokens",
        "output_tokens": "output_tokens",
        "cache_read_tokens": "cache_read_input_tokens",
        "cache_write_tokens": "cache_creation_input_tokens",
    }
    return {
        "finished": bool(result) and not result.get("is_error"),
        "steps": result.get("num_turns"),
        "model_replies": len(usage),
        "cost_usd": result.get("total_cost_usd"),
        # The result event is the CLI's own total; the session sum is a cross-check.
        "tokens": {name: final.get(key) for name, key in keys.items()} if final else None,
        "tokens_from_session": {name: total(key) for name, key in keys.items()},
        "edits": edits,
        "test_commands": tests,
        "own_scripts": own_scripts,
        "tested_after_last_edit": last_test > last_edit if edits and tests else False,
    }


# ----------------------------------------------------------------------------------------------------------------------
# 8. the batch
#
# Hours of runs on a laptop: the network drops, the login runs out, the lid closes. So every step is its own process, a
# finished run is one line in runs.jsonl, and starting again skips what is there. One agent at a time. The next task is
# downloaded and checked in the background meanwhile.
#
# A run with no result from the model (usage limit, network, install) is not a measurement: it is logged and asked
# again, at most three times. A run that finished is never repeated, whatever its result. That line matters: rerunning
# failures until they pass is how a benchmark lies.

# if the login is the problem then retrying is pointless, stop and get the human
NO_LOGIN = re.compile(r"no login at|does not hold a Claude login|is empty\.|has expired|not the required account")


# subprocess per step looks wasteful, python startup and imports every time. but the steps take minutes, and in return
# nothing can leak from one run into the next and a crash kills one run, not the night
def call(log: Path, *args: str, limit: int = 7200) -> int:
    """One driver command in its own process, so that nothing it does can take the batch down."""
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as out:
        try:
            return subprocess.run(
                [sys.executable, "-u", "-X", "utf8", __file__, *args],
                cwd=ROOT,
                stdout=out,
                stderr=subprocess.STDOUT,
                timeout=limit,
                check=False,
            ).returncode
        except subprocess.TimeoutExpired:
            return -1


def records() -> list[dict]:
    return [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines()] if LOG.exists() else []


def finished() -> set[tuple[str, str]]:
    return {(r["key"], r["arm"]) for r in records() if r["valid"]}


def prepare_task(t: dict) -> list[dict]:
    """The features to run, once the image is there, the CLI is in it and the checks have passed."""
    repo, task, chosen = t["repo"], t["task"], []
    log = OUT / "prepare" / f"{repo}-{task}.log"
    image = image_name(repo, task)
    for wait in range(6):
        if subprocess.run(["docker", "image", "inspect", image], capture_output=True, check=False).returncode == 0:
            break
        call(log, "fetch", image)
        time.sleep(20 * wait)
    for f in t["features"]:
        key = f"{repo}/{task}/{f['feature']}"
        ok = call(log, "prompts", key) == 0 and call(log, "validate", key) == 0
        say("checks", key, "passed" if ok else "FAILED, taking the next largest")
        if ok:
            chosen.append({**f, "key": key})
        if len(chosen) == PER_TASK:
            break
    for _ in range(3):
        if call(log, "prepare", f"{repo}/{task}/1") == 0:
            return chosen
        time.sleep(30)
    raise RuntimeError(f"the CLI could not be installed for {repo} {task}, see {log}")


def measure(key: str, arm: str, attempt: int) -> dict:
    log = OUT / "logs" / f"{key.replace('/', '-')}-{arm}-{attempt}.log"
    start = time.time()
    code = call(log, "run", key, arm, "--go")
    text = log.read_text(encoding="utf-8", errors="replace")
    if NO_LOGIN.search(text):
        say("STOPPED: the login needs attention.", text.strip().splitlines()[-1])
        os._exit(3)
    record = {"key": key, "arm": arm, "attempt": attempt, "exit": code, "valid": False, "at": time.strftime("%H:%M:%S")}
    repo, task, feature = key.split("/")
    folders = [
        d
        for d in (ROOT / "results" / "runs").glob(f"{arm}-*/solo/{repo}/{task}/f{feature}")
        if d.stat().st_mtime >= start - 5
    ]
    if folders:
        folder = folders[-1]
        stream = read_events(folder / "solo_stream.jsonl")
        stats = summarise(read_events(folder / "solo_session.jsonl"), stream)
        (folder / "stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
        result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        tests = folder / "eval.json"
        timed_out = result["duration_seconds"] >= 45 * 60
        record |= {
            "folder": folder.relative_to(ROOT).as_posix(),
            "seconds": result["duration_seconds"],
            "timed_out": timed_out,
            "valid": tests.exists() and (stats["finished"] or timed_out),
            "passed": json.loads(tests.read_text(encoding="utf-8"))["passed"] if tests.exists() else None,
            "redacted": "redacted, count per file: none" not in text,
        }
        limits = [e["rate_limit_info"] for e in stream if e.get("rate_limit_info")]
        if limits:
            record["limit"] = {k: limits[-1].get(k) for k in ("status", "resetsAt", "rateLimitType")}
    with LOG.open("a", encoding="utf-8") as out:
        out.write(json.dumps(record) + "\n")
    return record


def one(key: str, arm: str) -> None:
    for attempt in range(1, 4):
        record = measure(key, arm, attempt)
        done = len(finished())
        if record["valid"]:
            say(f"run {done}/40", key, arm, "passed" if record["passed"] else "failed", f"{record['seconds']:.0f}s")
            return
        limit = record.get("limit") or {}
        wait = 60
        if limit.get("status") == "rejected" and limit.get("resetsAt"):
            wait = max(60, limit["resetsAt"] - time.time() + 60)
        say("NO RESULT", key, arm, f"attempt {attempt}, next in {wait / 60:.0f} min")
        time.sleep(wait)
    say("GAVE UP on", key, arm)


def remove_mine() -> None:
    """Containers that an interrupted run of this batch has left behind; only images made here are matched."""
    listed = subprocess.run(
        ["docker", "ps", "-a", "--format", "{{.ID}} {{.Image}}"], capture_output=True, text=True, check=False
    ).stdout
    for line in listed.splitlines():
        container, image = line.split()
        if image.startswith("cooperbench-told-pilot:"):
            subprocess.run(["docker", "rm", "-f", container], capture_output=True, check=False)


def batch() -> None:
    # asks windows to stay awake while this process lives. a closed lid still wins
    if os.name == "nt":  # no sleep while this process lives; the settings stay as they are
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    remove_mine()
    if not PLAN.exists():
        plan()
    tasks = json.loads(PLAN.read_text(encoding="utf-8"))
    # a prefetching dataloader, except that the batches are docker images. maxsize=1 because each image is a couple of
    # GB and my disk is nearly full
    ready: queue.Queue = queue.Queue(maxsize=1)

    def ahead() -> None:
        for t in tasks:
            prefix = f"{t['repo']}/{t['task']}/"
            if sum(key.startswith(prefix) for key, _ in finished()) >= 2 * PER_TASK:
                continue
            try:
                ready.put((t, prepare_task(t)))
            except Exception as error:
                say("SKIPPED", prefix, error)
        ready.put(None)

    threading.Thread(target=ahead, daemon=True).start()
    while item := ready.get():
        t, features = item
        for f in features:
            for arm in f["arms"]:
                if (f["key"], arm) not in finished():
                    one(f["key"], arm)
        made = f"cooperbench-told-pilot:{t['repo']}-{t['task']}-{CLI}"
        subprocess.run(["docker", "rmi", made, image_name(t["repo"], t["task"])], capture_output=True, check=False)
    say("BATCH FINISHED", len(finished()), "of 40 runs")


# ----------------------------------------------------------------------------------------------------------------------
# 9. the comparison
#
# Each feature is its own control: same task, told minus untold. Yes/no measures get an exact McNemar test, which only
# looks at the pairs that differ. Numbers get the median change with a bootstrap interval, over features and again over
# whole tasks, because two features of one repo are not independent.
#
# Twenty pairs is small. It can show a large effect. It cannot show that there is none.

YES_NO = ("passed", "tested_after_last_edit", "mentions_other_agent", "slow_reminder")
NUMBERS = (
    "steps",
    "test_commands",
    "input_tokens",
    "output_tokens",
    "cache_read_tokens",
    "cache_write_tokens",
    "cost_usd",
    "seconds",
    "files_changed",
    "lines_added",
)
# only words that point at the teammate; each hit still has to be read
MENTION = re.compile(
    r"(?:other|another|second|parallel|concurrent)\s+(?:\w+\s+)?agents?\b|teammate|agent's", re.IGNORECASE
)


def agent_text(session: Path) -> str:
    """Everything the agent wrote: replies, visible reasoning and tool inputs, never the prompt."""
    parts = []
    for line in session.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event.get("type") == "assistant":
            for block in event["message"]["content"]:
                parts.append(block.get("text") or block.get("thinking") or json.dumps(block.get("input") or ""))
    return "\n".join(parts)


def row(record: dict) -> dict:
    folder = ROOT / record["folder"]
    # straight from the raw logs every time, never from the saved stats.json: when the parser was wrong, and it was, the
    # fix has to reach the runs that are already done
    stats = summarise(read_events(folder / "solo_session.jsonl"), read_events(folder / "solo_stream.jsonl"))
    patch = (folder / "solo.patch").read_text(encoding="utf-8").splitlines()
    return {
        "feature": record["key"],
        "arm": record["arm"],
        "passed": record["passed"],
        "timed_out": record["timed_out"],
        "tested_after_last_edit": stats["tested_after_last_edit"],
        "mentions_other_agent": bool(MENTION.search(agent_text(folder / "solo_session.jsonl"))),
        # the CLI itself sometimes tells the agent, mid-run, that a command was slow. not ours, same in both arms in
        # principle, but it does not reach every run, so it gets a column
        "slow_reminder": "One of your commands was slow" in (folder / "solo_session.jsonl").read_text(encoding="utf-8"),
        "steps": stats["steps"],
        "test_commands": len(stats["test_commands"]),
        **(stats["tokens"] or stats["tokens_from_session"]),
        "cost_usd": stats["cost_usd"],
        "seconds": round(record["seconds"], 1),
        "files_changed": sum(x.startswith("diff --git") for x in patch),
        "lines_added": sum(x.startswith("+") and not x.startswith("+++") for x in patch),
    }


def mcnemar(only_told: int, only_untold: int) -> float:
    """Exact two-sided p value from the pairs that differ."""
    # pairs where both passed or both failed carry no information about the difference. so what is left is a coin: of
    # the pairs that disagree, how many went one way? under "no effect" that is fair flips. that is the entire test
    n = only_told + only_untold
    tail = sum(comb(n, k) for k in range(min(only_told, only_untold) + 1)) / 2**n
    return min(1.0, 2 * tail)


def interval(groups: list[list[float]], draws: int = 10_000) -> list[float]:
    """Bootstrap 95% interval of the median, drawing whole groups."""
    # resample, take the median, do it 10k times, sort, read off the ends. no formulas, no normality, no table in the
    # back of a book. drawing whole groups is what keeps two features of the same repo from posing as independent
    # evidence
    draw = random.Random(0)
    medians = sorted(
        statistics.median([x for group in draw.choices(groups, k=len(groups)) for x in group]) for _ in range(draws)
    )
    return [round(medians[int(draws * q)], 4) for q in (0.025, 0.975)]


def compare(pairs: dict[str, dict[str, dict]]) -> dict:
    summary: dict = {"pairs": len(pairs)}
    for name in YES_NO:
        told = {f for f, p in pairs.items() if p["told"][name]}
        untold = {f for f, p in pairs.items() if p["untold"][name]}
        summary[name] = {
            "untold": len(untold),
            "told": len(told),
            "only_untold": sorted(untold - told),
            "only_told": sorted(told - untold),
            "p_exact": round(mcnemar(len(told - untold), len(untold - told)), 4),
        }
    for name in NUMBERS:
        known = {f: p for f, p in pairs.items() if p["told"][name] is not None and p["untold"][name] is not None}
        change = {f: p["told"][name] - p["untold"][name] for f, p in known.items()}
        tasks: dict[str, list[float]] = {}
        for feature, value in change.items():
            tasks.setdefault(feature.rsplit("/", 1)[0], []).append(value)
        summary[name] = {
            "pairs": len(known),
            "median_untold": statistics.median(p["untold"][name] for p in known.values()),
            "median_told": statistics.median(p["told"][name] for p in known.values()),
            "median_change": round(statistics.median(change.values()), 4),
            "interval_over_features": interval([[v] for v in change.values()]),
            "interval_over_tasks": interval(list(tasks.values())),
            "told_higher_lower_equal": [
                sum(v > 0 for v in change.values()),
                sum(v < 0 for v in change.values()),
                sum(v == 0 for v in change.values()),
            ],
        }
    return summary


def analyse() -> None:
    records = [json.loads(x) for x in (OUT / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = [row(r) for r in records if r["valid"]]
    with (OUT / "table.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    pairs: dict[str, dict[str, dict]] = {}
    for r in rows:
        pairs.setdefault(r["feature"], {})[r["arm"]] = r
    summary = compare({f: p for f, p in pairs.items() if len(p) == 2})
    summary["runs_without_a_result"] = [r for r in records if not r["valid"]]
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


# please actually read these. the yes/no column above is a regex, and a regex has never understood anything
def quotes() -> None:
    """Every place where a told agent's own words match MENTION. The pattern finds them, a person judges them."""
    for record in records():
        if record["valid"]:
            text = agent_text(ROOT / record["folder"] / "solo_session.jsonl")
            for hit in MENTION.finditer(text):
                around = " ".join(text[max(0, hit.start() - 250) : hit.end() + 250].split())
                print(f"{record['key']} {record['arm']}: ...{around}...\n")


# ----------------------------------------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "analyse", "quotes"):
        sub.add_parser(name)
    for name in ("prompts", "validate", "prepare"):
        sub.add_parser(name).add_argument("feature", type=Feature.parse, help="REPO/TASK/FEATURE")
    sub.add_parser("fetch").add_argument("image", help="NAME:TAG on Docker Hub")
    single = sub.add_parser("run")
    single.add_argument("feature", type=Feature.parse, help="REPO/TASK/FEATURE")
    single.add_argument("arm", choices=ARMS)
    for command in (single, sub.add_parser("batch")):
        command.add_argument("--go", action="store_true", help="confirm that this calls a model")
    args = parser.parse_args()

    if args.command in ("run", "batch") and not args.go:
        sys.exit("refusing: this calls a model and sends a Claude login into a container; add --go")
    if args.command == "run":
        run(args.feature, args.arm)
    elif args.command == "fetch":
        fetch(args.image)
    elif args.command in ("prompts", "validate", "prepare"):
        {"prompts": prompts, "validate": validate, "prepare": prepare}[args.command](args.feature)
    else:
        {"plan": plan, "batch": batch, "analyse": analyse, "quotes": quotes}[args.command]()


if __name__ == "__main__":
    main()
