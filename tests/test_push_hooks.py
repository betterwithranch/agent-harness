import sys
from unittest.mock import Mock, call

import push_hooks


def test_registers_the_required_skills_and_outgoing_commits_checks(monkeypatch, pytestconfig):
    monkeypatch.setattr(sys, "executable", "/a/python3")
    format_hook = Mock(side_effect=["first hook\n", "second hook\n"])
    monkeypatch.setattr(push_hooks, "format_pre_push_hook_registration_commands", format_hook)

    commands = push_hooks.format_push_hook_registration_commands("/a data directory")

    assert commands == "first hook\nsecond hook\n"
    assert format_hook.call_args_list == [
        call(
            "check-required-skills",
            [
                "env",
                "CLAUDE_PLUGIN_DATA=/a data directory",
                "/a/python3",
                f"{pytestconfig.rootpath}/src/check_required_skills.py",
            ],
        ),
        call(
            "check-outgoing-commits",
            ["/a/python3", f"{pytestconfig.rootpath}/src/check_outgoing_commits.py"],
        ),
    ]
