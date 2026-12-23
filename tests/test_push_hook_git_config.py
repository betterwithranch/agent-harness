import sys

from push_hook_git_config import compose_push_hook_registration


def test_composes_the_shell_lines_that_register_the_push_hooks(monkeypatch, pytestconfig):
    monkeypatch.setattr(sys, "executable", "/a/python3")

    registration = compose_push_hook_registration("/a data directory")

    assert registration.split("\n") == [
        'export "GIT_CONFIG_KEY_${GIT_CONFIG_COUNT:-0}="hook.check-required-skills.event',
        'export "GIT_CONFIG_VALUE_${GIT_CONFIG_COUNT:-0}="pre-push',
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        'export "GIT_CONFIG_KEY_${GIT_CONFIG_COUNT:-0}="hook.check-required-skills.command',
        (
            """export "GIT_CONFIG_VALUE_${GIT_CONFIG_COUNT:-0}="'env """
            """'"'"'CLAUDE_PLUGIN_DATA=/a data directory'"'"' /a/python3 """
            f"{pytestconfig.rootpath}/src/check_required_skills.py'"
        ),
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        'export "GIT_CONFIG_KEY_${GIT_CONFIG_COUNT:-0}="hook.check-outgoing-secrets.event',
        'export "GIT_CONFIG_VALUE_${GIT_CONFIG_COUNT:-0}="pre-push',
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        'export "GIT_CONFIG_KEY_${GIT_CONFIG_COUNT:-0}="hook.check-outgoing-secrets.command',
        (
            """export "GIT_CONFIG_VALUE_${GIT_CONFIG_COUNT:-0}="'/a/python3 """
            f"{pytestconfig.rootpath}/src/check_outgoing_secrets.py'"
        ),
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        'export "GIT_CONFIG_KEY_${GIT_CONFIG_COUNT:-0}="hook.check-outgoing-personal-details.event',
        'export "GIT_CONFIG_VALUE_${GIT_CONFIG_COUNT:-0}="pre-push',
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        'export "GIT_CONFIG_KEY_${GIT_CONFIG_COUNT:-0}="hook.check-outgoing-personal-details.command',
        (
            """export "GIT_CONFIG_VALUE_${GIT_CONFIG_COUNT:-0}="'/a/python3 """
            f"{pytestconfig.rootpath}/src/check_outgoing_personal_details.py'"
        ),
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        "",
    ]
