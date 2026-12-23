from pathlib import Path

from target_repository.answer import Answer
from target_repository.hook import Hook
from target_repository.hooks import Hooks
from target_repository.repository import Repository


def forward_event(project_directory: Path, event: str, stdin: str) -> Answer:
    answer = Answer(block_reasons=[], system_messages=[])
    for repository in Repository.all_in(project_directory):
        for hook in Hooks.from_repository(repository).for_event(event):
            result = hook.run(repository, stdin)
            if result.block_reason is not None:
                answer.block_reasons.append(_attributed(repository, hook, result.block_reason))
            if result.system_message is not None:
                answer.system_messages.append(_attributed(repository, hook, result.system_message))
    return answer


def _attributed(repository: Repository, hook: Hook, text: str) -> str:
    return f"[{repository.path}] `{hook.command}`:\n{text}"
