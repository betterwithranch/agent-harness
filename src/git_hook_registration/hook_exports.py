import shlex
import sys
from collections.abc import Mapping
from pathlib import Path


def compose_git_hook_command(script_path: Path, variables: Mapping[str, str]) -> str:
    assignments = [f"{name}={value}" for name, value in variables.items()]
    return shlex.join(["env", *assignments, sys.executable, str(script_path)])


def compose_git_hook_exports(hook_name: str, event: str, command: str) -> str:
    config_entries = {f"hook.{hook_name}.event": event, f"hook.{hook_name}.command": command}
    # Numbered after the entries already there, which the environment may rely on.
    export_lines = []
    for key, value in config_entries.items():
        export_lines += [
            f'export "GIT_CONFIG_KEY_${{GIT_CONFIG_COUNT:-0}}="{shlex.quote(key)}',
            f'export "GIT_CONFIG_VALUE_${{GIT_CONFIG_COUNT:-0}}="{shlex.quote(value)}',
            "export GIT_CONFIG_COUNT=$((${GIT_CONFIG_COUNT:-0} + 1))",
        ]
    return "".join(f"{line}\n" for line in export_lines)
