from pathlib import Path

from target_repository.answer import Answer
from target_repository.hook_event import HookEvent
from target_repository.hooks import Hooks
from target_repository.repository import Repository


def run_hooks(project_directory: Path, event: HookEvent) -> Answer:
    answer = Answer()
    for repository in Repository.all_in(project_directory):
        if not event.applies_to(repository.path):
            continue
        for hook in Hooks.from_repository(repository).for_event(event):
            result = hook.run(repository, event.input_json)
            label = f"[{repository.path}] `{hook.command}`"
            answer = answer.merge(result.to_answer(event, label))
    return answer
