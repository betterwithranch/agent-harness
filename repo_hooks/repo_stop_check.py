from dataclasses import dataclass

from repo_hooks.command_hook import CommandHook
from repo_hooks.hook_event import HookEvent
from repo_hooks.hook_outcome import HookOutcome
from repo_hooks.hook_settings import HookSettings
from repo_hooks.json_value import JsonValue
from repo_hooks.repository import Repository
from repo_hooks.set_up import SetUp
from repo_hooks.set_up_record import SetUpRecord

# The source that set-up stands in for.
SESSION_SOURCE = "startup"
# What failing git or files, and malformed settings, raise here.
EXPECTED_ERRORS = (OSError, ValueError, LookupError, TypeError, AttributeError)


@dataclass(frozen=True)
class RepoStopCheck:
    """One repository's `Stop` hooks at one stop."""

    repository: Repository
    record: SetUpRecord
    payload: dict[str, JsonValue]
    deadline: float

    def outcomes(self) -> list[HookOutcome]:
        try:
            return self._outcomes()
        except EXPECTED_ERRORS as error:  # one repository's bad setup must not hide the others
            return [self._not_run(str(error))]

    def _outcomes(self) -> list[HookOutcome]:
        ref = self.repository.default_ref()
        if ref is None:
            settings = HookSettings.from_text(self.repository.checked_out_settings())
            if not settings.command_hooks(HookEvent.STOP):
                return []
            return [
                self._not_run("no default branch. Set it with `git remote set-head origin --auto`.")
            ]
        if not self.repository.has_changes(ref):
            return []
        settings = HookSettings.from_text(self.repository.committed_settings(ref))
        stop_hooks = settings.command_hooks(HookEvent.STOP)
        if not stop_hooks:
            return []
        set_up = self._set_up(settings)
        return set_up + [self._run(hook, HookEvent.STOP, self.payload) for hook in stop_hooks]

    def _set_up(self, settings: HookSettings) -> list[HookOutcome]:
        payload = self.payload | {
            "hook_event_name": HookEvent.SESSION_START,
            "source": SESSION_SOURCE,
        }
        return SetUp(self.record).outcomes(
            settings.command_hooks(HookEvent.SESSION_START, SESSION_SOURCE),
            lambda hook: self._run(hook, HookEvent.SESSION_START, payload),
        )

    def _run(
        self, hook: CommandHook, event: HookEvent, payload: dict[str, JsonValue]
    ) -> HookOutcome:
        label = f"[{self.repository.path}] {event.value} hook"
        directory = self.repository.path
        payload = payload | {"cwd": str(directory)}
        return hook.run(label, directory, payload, self.deadline)

    def _not_run(self, why: str) -> HookOutcome:
        return HookOutcome.failure(f"[{self.repository.path}] hooks did not run: {why}")
