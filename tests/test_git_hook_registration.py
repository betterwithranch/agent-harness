from git_hook_registration import format_pre_push_hook_registration_commands


def test_formats_the_shell_lines_that_register_a_pre_push_hook():
    commands = format_pre_push_hook_registration_commands(
        "a-hook", ["/a/program", "an argument with spaces"]
    )

    assert commands.split("\n") == [
        'export "GIT_CONFIG_KEY_${GIT_CONFIG_COUNT:-0}="hook.a-hook.event',
        'export "GIT_CONFIG_VALUE_${GIT_CONFIG_COUNT:-0}="pre-push',
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        'export "GIT_CONFIG_KEY_${GIT_CONFIG_COUNT:-0}="hook.a-hook.command',
        (
            """export "GIT_CONFIG_VALUE_${GIT_CONFIG_COUNT:-0}="'/a/program """
            """'"'"'an argument with spaces'"'"''"""
        ),
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        "",
    ]
