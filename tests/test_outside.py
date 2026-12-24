"""the experiments on tasks that other people wrote; nothing here needs a container or a download"""

import repos
from contests import MAIN, MANY, SEARCH, prompt
from repos import Case, about, call, read_reply, takes, uses


def case(a: str = "pkg/a.py", b: str = "pkg/b.py") -> Case:
    return Case("lab/repo", "0" * 40, "repo", a, b, (), "", ("", ""))


def test_prompts_of_two_arms_differ_only_after_the_problem():
    text = "Print the sum of two numbers."
    solo, told = (prompt(text, ["reader", "solver"], arm) for arm in ("solo", "told"))
    assert solo.split("You build")[0] == told.split("2 engineers")[0]
    assert "read()" not in solo and "`read()`" in prompt(text, ["reader"], "fork", named=True)


def test_problems_with_many_answers_are_left_out():
    assert MANY.search("If there are multiple answers, print any of them.")
    assert not MANY.search("Print one integer, the answer to the problem.")


def test_a_solver_that_searches_the_reader_is_seen():
    assert SEARCH.search('f = getattr(reader, "read", None)')
    assert not SEARCH.search("data = reader.read_input()")


def test_main_gives_the_input_to_the_reader(capsys, monkeypatch):
    import sys
    from types import ModuleType

    reader = ModuleType("reader")
    reader.read = lambda: int(sys.stdin.read())  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "reader", reader)
    monkeypatch.setattr(sys, "stdin", sys.stdin)
    exec(MAIN.format(text="21\n", solver="import reader\nprint(2 * reader.read())"), {})
    assert capsys.readouterr().out == "42\n"


def test_names_are_shown_only_if_the_tests_use_them():
    source = '"""Doc."""\n\ndef seen(x: Secret):\n    """One."""\n\ndef hidden(y):\n    """Two."""\n'
    text = about(source, {"seen"})
    assert "`seen(x)`: One." in text and "Two." in text
    assert "hidden" not in text and "Secret" not in text


def test_calls_lose_their_types():
    import ast

    node = ast.parse("def f(self, a: int, *, b: T = 2) -> U: ...").body[0]
    assert isinstance(node, ast.FunctionDef) and call(node) == "f(a, *, b=2)"


def test_replies_are_read_by_file_name():
    reply = "```python\n# pkg/a.py\nx = 1\n```\n`b.py`\n```python\ny = 2\n```\n"
    assert read_reply(case(), reply) == {"pkg/a.py": "x = 1\n", "pkg/b.py": "y = 2\n"}


def test_who_uses_the_first_module():
    for line in ("import pkg.a", "from pkg import a", "from .a import f", "from pkg.a import f"):
        assert uses(case(), line)
    assert not uses(case(), "import json\na = 1")


def test_ends():
    assert repos.end({"t": ["works", ""], "u": ["silent", "x"]}) == "silent"
    assert repos.end({"t": ["crash", ""], "u": ["silent", "x"]}) == "crash"
    assert repos.end({}) == "crash"


def test_names_taken_from_the_other_module():
    assert takes(case(), "from pkg.a import one\nimport pkg.a as x\nx.two()") == {"one", "two"}
    assert takes(case(), "import pkg.a\npkg.a.three()\nother.four()") == {"three"}
    assert takes(case(), "from pkg import a\na.five()") == {"five"}
    assert takes(case(), "from pkg.c import one") == set()
