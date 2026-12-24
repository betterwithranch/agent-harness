from pathlib import Path

from target_repository.answer import Answer
from target_repository.hook import Hook
from target_repository.hook_event import HookEvent
from target_repository.hooks import Hooks
from target_repository.repository import Repository


def run_hooks(project_directory: Path, event: HookEvent) -> Answer:
    answer = Answer()
    block_reasons = answer.block_reasons if event.can_block else answer.system_messages
    for repository in Repository.all_in(project_directory):
        if not event.concerns(repository.path):
            continue
        for hook in Hooks.from_repository(repository).for_event(event):
            result = hook.run(repository, event.stdin)
            plain_output = result.plain_output if event.takes_plain_output_as_context else None
            for texts, text in (
                (block_reasons, result.block_reason),
                (answer.system_messages, result.system_message),
                (answer.contexts, result.additional_context),
                (answer.contexts, plain_output),
            ):
                if text is not None:
                    texts.append(_attribute(repository, hook, text))
    return answer


def _attribute(repository: Repository, hook: Hook, text: str) -> str:
    return f"[{repository.path}] `{hook.command}`:\n{text}"
