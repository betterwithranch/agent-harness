from collections.abc import Callable
from dataclasses import dataclass

from repo_hooks.command_hook import CommandHook
from repo_hooks.hook_outcome import HookOutcome
from repo_hooks.set_up_record import SetUpRecord


@dataclass(frozen=True)
class SetUp:
    """Runs each set-up hook until it has succeeded once in this session."""

    record: SetUpRecord

    def outcomes(
        self, hooks: list[CommandHook], run: Callable[[CommandHook], HookOutcome]
    ) -> list[HookOutcome]:
        outcomes = []
        for hook in hooks:
            if self.record.has(hook.command):
                continue
            outcome = run(hook)
            outcomes.append(outcome.as_set_up())
            if outcome.succeeded:
                self.record.add(hook.command)
        return outcomes
