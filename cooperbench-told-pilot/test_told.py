"""Checks for told.py with dummy logins, hand-written logs and a pretend agent. No Docker, no model.

python -X utf8 -m unittest test_told
"""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import told
from told import MENTION, NUMBERS, TEST, compare, interval, mcnemar, segments, shell_edit, summarise

DUMMY = "dummy-token-0123456789"


class Login(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.login = self.folder / ".credentials.json"
        other = {"ANTHROPIC_API_KEY": "other", "ANTHROPIC_AUTH_TOKEN": "other", "ANTHROPIC_BASE_URL": "http://other"}
        environ = mock.patch.dict(os.environ, other)
        environ.start()
        self.addCleanup(environ.stop)

    def save(self, token: str, hours: float) -> None:
        login = {
            "accessToken": token,
            "refreshToken": "dummy-refresh",
            "expiresAt": (time.time() + hours * 3600) * 1000,
        }
        self.login.write_text(json.dumps({"claudeAiOauth": login}), encoding="utf-8")

    @unittest.skipUnless(told.DATASET.exists(), "needs the CooperBench clone next to told.py")
    def test_only_the_access_token_is_passed(self):
        self.save(DUMMY, hours=8)
        self.assertEqual(told.use_bench_login(self.login), [DUMMY, "dummy-refresh"])
        from cooperbench.agents.claude_code import adapter

        self.assertEqual(adapter.resolve_credentials(), {"CLAUDE_CODE_OAUTH_TOKEN": DUMMY})
        self.assertEqual(adapter.resolve_endpoint_overrides(), {})
        self.assertNotIn("dummy-refresh", os.environ.values())

    def assert_stops(self, reason: str) -> None:
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = "other"
        with self.assertRaises(SystemExit) as stop:
            told.use_bench_login(self.login)
        self.assertIn(reason, str(stop.exception))
        self.assertNotIn(DUMMY, str(stop.exception))
        self.assertFalse(set(told.LOGIN_VARIABLES) & set(os.environ))

    def test_it_stops_rather_than_use_another_login(self):
        self.assert_stops("no login at")
        self.save(DUMMY, hours=-1)
        self.assert_stops("has expired")
        self.save(DUMMY, hours=0.5)
        self.assert_stops("will expire within an hour")
        self.save(" ", hours=8)
        self.assert_stops("is empty")
        for broken in ("", "{}", "[]", '{"claudeAiOauth": null}'):
            self.login.write_text(broken, encoding="utf-8")
            self.assert_stops("expected form")

    def test_only_the_required_account_is_accepted(self):
        wanted = {"Login method": "Claude Team account", "Organization": "Right", "Email": "a@right.example"}
        good = "Login method: Claude Team account\nOrganization: Right\nEmail: a@right.example\n"
        told.check_account(good, wanted)
        for bad in (
            "",
            "Not logged in",
            good.replace("Right", "Other"),
            good.replace("a@", "b@"),
            good.replace("Team", "Max"),
        ):
            with self.assertRaises(SystemExit):
                told.check_account(bad, wanted)
        with self.assertRaises(SystemExit):
            told.check_account(good, {})

    def test_redaction_reaches_every_file(self):
        logs = self.folder / "logs"
        (logs / "deep").mkdir(parents=True)
        (logs / "deep" / "solo_stream.jsonl").write_text(
            f"a {DUMMY} b dummy-refresh c sk-ant-oat01-Ab_9-xyz d", encoding="utf-8"
        )
        (logs / "clean.json").write_text("{}", encoding="utf-8")
        secrets = [DUMMY, "dummy-refresh"]
        self.assertEqual(told.redact(logs, secrets), {str(Path("deep/solo_stream.jsonl")): 3})
        self.assertEqual(told.redact(logs, secrets), {})
        self.assertEqual((logs / "deep" / "solo_stream.jsonl").read_text(), "a [REDACTED] b [REDACTED] c [REDACTED] d")


USAGE = {"input_tokens": 3, "output_tokens": 10, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 20}


def reply(number: int, *content: dict, message_id: str | None = None, usage: dict = USAGE) -> dict:
    return {
        "type": "assistant",
        "timestamp": f"2027-01-01T00:00:{number:02d}Z",
        "message": {"id": message_id or f"m{number}", "usage": usage, "content": list(content)},
    }


def use(name: str, tool_id: str = "t", **args) -> dict:
    return {"type": "tool_use", "id": tool_id, "name": name, "input": args}


def bash(command: str) -> dict:
    return use("Bash", command=command)


EDIT = use("Edit", file_path="/workspace/repo/src/click/core.py")


class SessionStats(unittest.TestCase):
    def after(self, *content: dict) -> bool:
        return summarise([reply(i, block) for i, block in enumerate(content)], [])["tested_after_last_edit"]

    def test_order_of_tests_and_edits(self):
        self.assertTrue(self.after(EDIT, bash("pytest tests")))
        self.assertFalse(self.after(bash("pytest tests"), EDIT))
        self.assertFalse(self.after(EDIT))
        self.assertFalse(self.after(bash("pytest tests"), bash("sed -i 's/a/b/' src/click/core.py")))

    def test_order_inside_one_command(self):
        self.assertTrue(self.after(bash("sed -i 's/a/b/' src/x.py && pytest -q")))
        self.assertFalse(self.after(bash("pytest -q; git checkout src/x.py")))

    def test_writing_the_patch_is_not_an_edit(self):
        self.assertTrue(self.after(EDIT, bash("pytest"), bash("git diff > patch.txt && cat patch.txt")))
        self.assertTrue(self.after(EDIT, bash("pytest"), use("Write", file_path="/workspace/repo/patch.txt")))
        self.assertTrue(self.after(EDIT, bash("pytest"), use("Write", file_path="/tmp/scratch.py")))

    def test_failed_edit_does_not_count(self):
        error = {
            "type": "user",
            "timestamp": "2027-01-01T00:00:09Z",
            "message": {"content": [{"type": "tool_result", "tool_use_id": "bad", "is_error": True}]},
        }
        late = use("Edit", "bad", file_path="/workspace/repo/src/x.py")
        stats = summarise([reply(1, EDIT), reply(2, bash("pytest")), reply(3, late), error], [])
        self.assertTrue(stats["tested_after_last_edit"])

    def test_usage_counts_once_per_reply(self):
        text = {"type": "text", "text": "hi"}
        partial = {**USAGE, "output_tokens": 1}
        session = [reply(1, text, message_id="a", usage=partial), reply(2, EDIT, message_id="a"), reply(3, text)]
        stats = summarise(session, [])
        self.assertEqual(stats["model_replies"], 2)
        self.assertEqual(stats["tokens_from_session"]["output_tokens"], 20)

    def test_cost_is_null_when_the_run_was_cut_off(self):
        self.assertIsNone(summarise([reply(1, EDIT)], [])["cost_usd"])
        done = {"type": "result", "num_turns": 7, "total_cost_usd": 0.5, "usage": USAGE}
        stats = summarise([reply(1, EDIT)], [done])
        self.assertEqual((stats["steps"], stats["cost_usd"], stats["tokens"]["cache_read_tokens"]), (7, 0.5, 100))

    def test_what_counts_as_a_test_command(self):
        for command in (
            "python -m pytest -q",
            "PYTHONPATH=src pytest",
            "timeout 60 python3 -m pytest",
            "go test ./...",
            "python -W error -m pytest",
            "uv run pytest",
            "/usr/local/bin/pytest x",
            "npm test",
        ):
            self.assertTrue(TEST.match(command), command)
        for command in ("pip install pytest", "grep -r pytest .", "cat pytest.ini", "python -c 'import pytest'"):
            self.assertFalse(TEST.match(command), command)

    def test_heredoc_body_is_not_a_command(self):
        self.assertEqual(segments("cat > /tmp/a.sh <<'EOF'\npytest\nEOF\nls"), ["cat > /tmp/a.sh <<'EOF'", "ls"])

    def test_a_script_that_writes_is_an_edit(self):
        edit = "cat > /tmp/e.py <<'E'\np='src/x.py'\nopen(p,'w').write('')\nE\npython /tmp/e.py"
        self.assertTrue(self.after(bash(edit + "\npytest -q")))
        self.assertFalse(self.after(bash("pytest -q"), bash(edit)))
        self.assertFalse(self.after(bash("pytest -q"), bash("python - <<'E'\nopen('src/x.py', 'w').write('')\nE")))
        reads = "cat > /tmp/t.py <<'E'\nprint(open('src/x.py').read())\nE\nPYTHONPATH=src python -X dev /tmp/t.py"
        self.assertTrue(self.after(EDIT, bash("pytest"), bash(reads)))

    def test_two_scripts_in_one_command(self):
        both = "python - <<'E'\nopen('x.py', 'w').write('')\nE\npython - <<'E'\nprint(1)\nE\npytest -q"
        stats = summarise([reply(1, bash(both))], [])
        self.assertEqual((len(stats["edits"]), len(stats["own_scripts"])), (1, 1))
        self.assertTrue(stats["tested_after_last_edit"])

    def test_tests_of_stashed_work_do_not_count(self):
        baseline = bash("git stash -q; pytest -q; git stash pop -q")
        self.assertFalse(self.after(EDIT, baseline))
        self.assertTrue(self.after(EDIT, bash("pytest -q"), baseline))
        self.assertTrue(self.after(EDIT, baseline, bash("pytest -q"), bash("git apply --check -R patch.txt")))

    def test_shell_edits(self):
        for command in ("sed -i 's/a/b/' src/x.py", "echo hi >> src/x.py", "git apply /tmp/fix.diff"):
            self.assertEqual(shell_edit(command), command)
        for command in ("pytest 2>&1", "ls > /dev/null", "cp src/x.py /tmp/x.py", "git diff > patch.txt"):
            self.assertIsNone(shell_edit(command), command)

    def test_commands_that_fooled_the_first_parser(self):
        for harmless in (
            "awk 'length>88' src/jinja2/ext.py",
            """sed -i "s/'1e200'/'big'/; s/,2])$/,2],big=float('inf'))/" /tmp/t.py""",
            "git reset -q",
            "git restore --staged src/x.py",
            "ls # don't > src/x.py",
            'pytest -q > "/tmp/out.txt"',
        ):
            self.assertTrue(self.after(EDIT, bash("pytest"), bash(harmless)), harmless)
        for edit in (
            "git reset -q --hard",
            "sed -i '/a;b/d' src/x.py",
            """python -c "open('src/x.py', 'w').write('')" """,
            "echo 'a > b' >> src/x.py",
            "# don't\nsed -i 's/a/b/' src/x.py",
        ):
            self.assertFalse(self.after(EDIT, bash("pytest"), bash(edit)), edit)

    def test_own_scratch_test_in_the_repo(self):
        scratch = bash("cat > zz_test.go <<'E'\npackage x\nE\ngo test -run ZZ .; rm zz_test.go")
        self.assertTrue(self.after(EDIT, scratch))
        self.assertFalse(self.after(EDIT, bash("go test ./..."), bash("rm old.go")))
        self.assertTrue(
            self.after(EDIT, bash("cp /tmp/t.py tests/test_zz.py; pytest tests | tail; rm tests/test_zz.py"))
        )

    def test_work_in_a_temporary_copy_is_not_an_edit(self):
        for harmless in (
            'd=$(mktemp -d); git archive HEAD | tar x -C $d; cd $d; git apply /workspace/repo/patch.txt; rm -rf "$d"',
            'd=$(mktemp -d)\ncp patch.txt "$d/"\ncd "$d"\ngit apply patch.txt\necho "exit $?" >> root.log',
            "d=$(mktemp -d); (cd middleware && $d/mw.test) >$d/out.log 2>&1",
        ):
            self.assertTrue(self.after(EDIT, bash("go test ./..."), bash(harmless)), harmless)
        for edit in (
            "cd /tmp && ls; cd /workspace/repo && sed -i 's/a/b/' mux.go",
            "for f in *.go; do sed -i 's/a/b/' $f; done",
            "cd middleware && sed -i 's/a/b/' x.go",
        ):
            self.assertFalse(self.after(EDIT, bash("go test ./..."), bash(edit)), edit)

    def test_a_test_that_never_started_does_not_count(self):
        output = {
            "type": "user",
            "timestamp": "2027-01-01T00:00:09Z",
            "message": {"content": [{"type": "tool_result", "tool_use_id": "t", "content": "go: command not found"}]},
        }
        self.assertEqual(summarise([reply(1, bash("go test ./...")), output], [])["test_commands"], [])


def pair(untold: float, told: float, passed: tuple[bool, bool] = (True, True)) -> dict:
    flags = {"tested_after_last_edit": True, "mentions_other_agent": False, "slow_reminder": False}
    return {
        "untold": dict.fromkeys(NUMBERS, untold) | flags | {"passed": passed[0]},
        "told": dict.fromkeys(NUMBERS, told) | flags | {"passed": passed[1]},
    }


class Analyse(unittest.TestCase):
    def test_exact_p(self):
        self.assertEqual(mcnemar(0, 0), 1.0)
        self.assertEqual(mcnemar(3, 3), 1.0)
        self.assertAlmostEqual(mcnemar(6, 0), 2 / 64)
        self.assertAlmostEqual(mcnemar(0, 5), 2 / 32)

    def test_change_is_told_minus_untold(self):
        found = compare({"a/1/1": pair(10, 13), "a/1/2": pair(10, 15), "b/2/1": pair(10, 11, (True, False))})
        self.assertEqual(found["steps"]["median_change"], 3)
        self.assertEqual(found["steps"]["told_higher_lower_equal"], [3, 0, 0])
        self.assertEqual(found["passed"]["only_untold"], ["b/2/1"])

    def test_interval_of_equal_values_is_that_value(self):
        self.assertEqual(interval([[2.0], [2.0, 2.0]], draws=200), [2.0, 2.0])

    def test_mentions(self):
        for text in ("the other agent may edit it", "another coding agent", "a teammate"):
            self.assertTrue(MENTION.search(text), text)
        for text in ("User-Agent header", "the agent", "another test"):
            self.assertFalse(MENTION.search(text), text)


class Batch(unittest.TestCase):
    """The batch with a pretend agent: killed halfway, started again, nothing lost and nothing run twice."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        out = Path(folder.name)
        feature = {"feature": 1, "added": 9, "arms": ["told", "untold"]}
        tasks = [{"repo": "a_task", "task": n, "features": [feature, {**feature, "feature": 2}]} for n in (1, 2)]
        (out / "plan.json").write_text(json.dumps(tasks), encoding="utf-8")
        self.asked: list[tuple[str, str]] = []
        for name, value in {
            "PLAN": out / "plan.json",
            "LOG": out / "runs.jsonl",
            "say": lambda *_: None,
            "remove_mine": lambda: None,
            "image_name": lambda repo, task: f"{repo}:{task}",
            "prepare_task": lambda t: [{**f, "key": f"{t['repo']}/{t['task']}/{f['feature']}"} for f in t["features"]],
            "measure": self.measure,
        }.items():
            patch = mock.patch.object(told, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        for target in ("told.time.sleep", "told.subprocess.run"):
            patch = mock.patch(target)
            patch.start()
            self.addCleanup(patch.stop)
        self.no_result: set[int] = set()
        self.kill_at = 0

    def measure(self, key: str, arm: str, attempt: int) -> dict:
        self.asked.append((key, arm))
        if len(self.asked) == self.kill_at:
            raise KeyboardInterrupt
        valid = len(self.asked) not in self.no_result
        record = {"key": key, "arm": arm, "attempt": attempt, "valid": valid, "passed": False, "seconds": 1.0}
        with told.LOG.open("a", encoding="utf-8") as out:
            out.write(json.dumps(record) + "\n")
        return record

    def test_it_continues_where_it_was_killed(self):
        self.kill_at = 4
        with self.assertRaises(KeyboardInterrupt):
            told.batch()
        self.kill_at = 0
        told.batch()
        self.assertEqual(len(told.finished()), 8)
        self.assertEqual(len(self.asked), 9)  # only the killed run was asked twice

    def test_only_a_run_without_a_result_is_repeated(self):
        self.no_result = {2}
        told.batch()
        self.assertEqual(len(self.asked), 9)  # every run failed its tests, and none was repeated for that
        self.assertEqual(self.asked[1], self.asked[2])

    def test_it_gives_up_after_three(self):
        self.no_result = {1, 2, 3}
        told.batch()
        self.assertEqual(self.asked[:3], [self.asked[0]] * 3)
        self.assertEqual(len(told.finished()), 7)


if __name__ == "__main__":
    unittest.main()
