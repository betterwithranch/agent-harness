from time_budget import within_timeout


def test_the_budget_leaves_time_to_report_within_the_dispatchers_timeout():
    other = {"args": ["gate.py"], "timeout": 100}
    dispatcher = {"args": ["${CLAUDE_PLUGIN_ROOT}/repo_hooks/dispatch.py"], "timeout": 1800}

    assert within_timeout([{"hooks": [other, dispatcher]}]) == 1740
