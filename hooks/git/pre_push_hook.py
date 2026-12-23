import shlex
import sys
from collections.abc import Mapping
from pathlib import Path

from review_gate.plugin_options import load_plugin_options, option_variables
from review_gate.run_counts import DATA_DIRECTORY_VARIABLE

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
BLOCK_UNREVIEWED_PUSH_MODULE = "hooks.git.block_unreviewed_push"
HOOK_SETTING_PREFIX = "hook.block-unreviewed-push"
HOOK_EVENT = "pre-push"
OVERRIDES_OF_A_REPOSITORY_DISABLING_THE_HOOK = {
    f"hook.{HOOK_EVENT}.enabled": "true",
    f"{HOOK_SETTING_PREFIX}.enabled": "true",
}
IGNORE_THE_SHELL_PYTHONPATH_FLAG = "-E"


class PrePushHook:
    def __init__(self, session_id: str, environ: Mapping[str, str]) -> None:
        self._session_id = session_id
        self._environ = environ

    def git_settings(self) -> dict[str, str]:
        return {
            **OVERRIDES_OF_A_REPOSITORY_DISABLING_THE_HOOK,
            f"{HOOK_SETTING_PREFIX}.command": self._command(),
            f"{HOOK_SETTING_PREFIX}.event": HOOK_EVENT,
        }

    def _command(self) -> str:
        return shlex.join(
            [
                "env",
                *self._assignments_fixing_every_option(),
                sys.executable,
                IGNORE_THE_SHELL_PYTHONPATH_FLAG,
                str(PLUGIN_ROOT),
                BLOCK_UNREVIEWED_PUSH_MODULE,
                self._session_id,
            ]
        )

    def _assignments_fixing_every_option(self) -> list[str]:
        variables = {
            DATA_DIRECTORY_VARIABLE: self._environ[DATA_DIRECTORY_VARIABLE],
            **option_variables(load_plugin_options(self._environ)),
        }
        return [f"{name}={value}" for name, value in variables.items()]
