from notice import Notice
from refusal import Refusal

# The first version that runs a hook named in configuration. Older ones ignore it silently.
MINIMUM_GIT = (2, 54)

OLD_GIT_MESSAGE = (
    f"Pushes from this session are refused, because git is older than {MINIMUM_GIT[0]}."
    f"{MINIMUM_GIT[1]} (until it is upgraded, repositories' own git hooks don't run either). "
    "To fix it, upgrade git, then start a new session. On a Mac, run `brew install git`. On "
    "Ubuntu, run the commands in agent-harness's scripts/install-prerequisites.sh (on claude.ai, "
    "add them to the environment's setup script)."
)


def refuse_for_old_git(notice: Notice) -> str:
    """What a git hook prints, leaving the user's copy for a Claude Code hook to show."""
    notice.leave(OLD_GIT_MESSAGE)
    return Refusal(OLD_GIT_MESSAGE).message_to_pass_on
