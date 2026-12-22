from dataclasses import dataclass

from betterleaks import SCANNER

# The first version that runs a hook named in configuration. Older ones ignore it silently.
MINIMUM_GIT = (2, 54)


@dataclass(frozen=True)
class Shortfall:
    """Something the push checks need that this environment lacks."""

    problem: str

    @property
    def message(self) -> str:
        return (
            f"Pushes from this session are refused, because {self.problem}. To fix it, run the "
            "commands in agent-harness's scripts/install-prerequisites.sh (on claude.ai, add them "
            "to the environment's setup script), then start a new session."
        )


OLD_GIT = Shortfall(f"git is older than {MINIMUM_GIT[0]}.{MINIMUM_GIT[1]}")
NO_SCANNER = Shortfall(f"`{SCANNER}` is not on PATH")
