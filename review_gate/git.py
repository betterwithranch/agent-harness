import re
import subprocess
from functools import cached_property

FIRST_VERSION_WITH_CONFIG_HOOKS = (2, 54)


def _version_text(version: tuple[int, ...]) -> str:
    return ".".join(map(str, version))


class Git:
    @cached_property
    def version(self) -> tuple[int, ...] | None:
        try:
            output = subprocess.run(
                ["git", "--version"], capture_output=True, text=True, check=False
            ).stdout
        except OSError:
            return None
        match = re.match(r"git version (\d+(?:\.\d+)+)", output)
        return tuple(map(int, match[1].split("."))) if match else None

    @property
    def supports_config_hooks(self) -> bool:
        return self.version is not None and self.version >= FIRST_VERSION_WITH_CONFIG_HOOKS

    @property
    def upgrade_required_message(self) -> str:
        needed = _version_text(FIRST_VERSION_WITH_CONFIG_HOOKS)
        found = f"git {_version_text(self.version)}" if self.version else "no readable git version"
        return (
            f"Upgrade required: agent-harness needs git {needed} or later. Found {found}. "
            "Upgrade git, then start a new session."
        )
