"""Names are compared with the sentences of the plan, not with its demo or its interface."""

import json

import names


def test_whose_words(tmp_path):
    stems, given = names.sentences()["library", "accounts"]
    assert "ow" in stems and "discount" not in stems  # "owes" and "owed" are the same word
    assert all(isinstance(g, str) for g in given)

    def run(arm, name):
        reply = f"```python\n# accounts.py\ndef {name}(member): pass\n```"
        return json.dumps({"plan": "library", "agents": 2, "mine": ["accounts"], "arm": arm, "reply": reply})

    log = tmp_path / "log.jsonl"
    log.write_text("\n".join([run("a", "owed"), run("a", "balance_due"), run("b", "owes")]), encoding="utf-8")
    assert names.borrowed([str(log)]) == {"a": {"library": 0.5}, "b": {"library": 1.0}}
