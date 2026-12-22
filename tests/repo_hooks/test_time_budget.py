import json

from time_budget import budget_seconds


def test_the_budget_leaves_time_to_report_within_the_dispatchers_timeout(tmp_path, monkeypatch):
    other = {"args": ["gate.py"], "timeout": 100}
    dispatcher = {"args": ["${CLAUDE_PLUGIN_ROOT}/repo_hooks/dispatch.py"], "timeout": 1800}
    hooks = tmp_path / "hooks.json"
    hooks.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [other, dispatcher]}]}}))
    monkeypatch.setattr("time_budget.HOOKS_FILE", hooks)

    assert budget_seconds("Stop") == 1740


def test_the_plugins_own_hooks_file_gives_each_event_a_budget():
    events = ["PostToolUse", "Stop", "SubagentStop"]

    assert [budget_seconds(event) for event in events] == [1740, 1740, 1740]
