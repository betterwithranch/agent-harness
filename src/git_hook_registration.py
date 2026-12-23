import shlex


def _format_git_config_append_commands(key: str, value: str) -> str:
    return (
        f'export "GIT_CONFIG_KEY_${{GIT_CONFIG_COUNT:-0}}="{key}\n'
        f'export "GIT_CONFIG_VALUE_${{GIT_CONFIG_COUNT:-0}}="{shlex.quote(value)}\n'
        "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))\n"
    )


def format_pre_push_hook_registration_commands(hook_name: str, command_arguments: list[str]) -> str:
    return _format_git_config_append_commands(
        f"hook.{hook_name}.event", "pre-push"
    ) + _format_git_config_append_commands(
        f"hook.{hook_name}.command", shlex.join(command_arguments)
    )
