from dataclasses import dataclass
from enum import Enum

from betterleaks import NOT_ON_PATH
from notice import Notice
from refusal import Refusal

# The first version that runs a hook named in configuration. Older ones ignore it silently.
MINIMUM_GIT = (2, 54)


class Prerequisite(Enum):
    GIT = (
        f"git is older than {MINIMUM_GIT[0]}.{MINIMUM_GIT[1]} "
        "(until it is upgraded, repositories' own git hooks don't run either)"
    )
    SCANNER = NOT_ON_PATH


@dataclass(frozen=True)
class MissingPrerequisites:
    missing: tuple[Prerequisite, ...]

    @property
    def message(self) -> str:
        missing = " and ".join(tool.value for tool in self.missing)
        return (
            f"Pushes from this session are refused, because {missing}. To fix "
            "it, run the commands in agent-harness's scripts/install-prerequisites.sh (on "
            "claude.ai, add them to the environment's setup script), then start a new session."
        )

    def refuse(self, notice: Notice) -> str:
        """What a git hook prints, leaving the user's copy for a Claude Code hook to show."""
        notice.leave(self.message)
        return Refusal(self.message).message_to_pass_on
