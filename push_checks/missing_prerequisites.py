from betterleaks import NOT_ON_PATH
from notice import Notice
from refusal import Refusal

# The first version that runs a hook named in configuration. Older ones ignore it silently.
MINIMUM_GIT = (2, 54)


def _message(reason: str, fix: str, formula: str) -> str:
    return (
        f"Pushes from this session are refused, because {reason}. To fix it, {fix}, then start a "
        f"new session. On a Mac, run `brew install {formula}`. On Ubuntu, run the commands in "
        "agent-harness's scripts/install-prerequisites.sh (on claude.ai, add them to the "
        "environment's setup script)."
    )


OLD_GIT_MESSAGE = _message(
    f"git is older than {MINIMUM_GIT[0]}.{MINIMUM_GIT[1]} "
    "(until it is upgraded, repositories' own git hooks don't run either)",
    "upgrade git",
    "git",
)
MISSING_SCANNER_MESSAGE = _message(NOT_ON_PATH, "install Betterleaks", "betterleaks")


def refuse_for_old_git(notice: Notice) -> str:
    return _refuse_for(OLD_GIT_MESSAGE, notice)


def refuse_for_missing_scanner(notice: Notice) -> str:
    return _refuse_for(MISSING_SCANNER_MESSAGE, notice)


def _refuse_for(message: str, notice: Notice) -> str:
    """What a git hook prints, leaving the user's copy for a Claude Code hook to show."""
    notice.leave(message)
    return Refusal(message).message_to_pass_on
