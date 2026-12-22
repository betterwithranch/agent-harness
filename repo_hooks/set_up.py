"""Which of a checkout's SessionStart hooks have run in a session, and what they said."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from hook_settings import CommandHook, Rejected
from report import Report
from repos import Repo
from session_file import SessionFile


class RepoSetUp:
    """One repository's SessionStart state in this session: the hooks that have succeeded,
    and what they said that no edit has passed on yet.
    """

    def __init__(self, file: SessionFile) -> None:
        self._file = file
        state = file.load()
        self._done = _strings(state.get("done"))
        self._context = _strings(state.get("context"))

    def done(self, hook: CommandHook | Rejected) -> bool:
        return hook.key in self._done

    def add(self, hook: CommandHook | Rejected, said: Report) -> None:
        self._context += said.context
        if not said.failed:
            self._done.append(hook.key)
        self._save()

    def take_context(self) -> list[str]:
        context, self._context = self._context, []
        self._save()
        return context

    def _save(self) -> None:
        self._file.save({"done": self._done, "context": self._context})


@contextmanager
def locked(repo: Repo, session_id: str) -> Iterator[RepoSetUp]:
    """`repo`'s state. This session's other hooks for `repo` wait until the block ends."""
    import fcntl  # POSIX only: the script must still load, and do nothing, on Windows.

    # In the checkout's git directory, so a checkout removed and made again is set up again.
    file = SessionFile(repo.git_dir() / "agent-harness-set-up", session_id)
    file.path.parent.mkdir(exist_ok=True)
    with file.path.with_suffix(".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield RepoSetUp(file)


def _strings(value: object) -> list[str]:
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []
