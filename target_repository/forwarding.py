from pathlib import Path

from target_repository.hooks import Hooks
from target_repository.repository import Repository


def forward_event(project_directory: Path, event: str, stdin: str) -> list[str]:
    block_reasons = []
    for repository in Repository.all_in(project_directory):
        for hook in Hooks.from_repository(repository).for_event(event):
            block_reason = hook.run(repository, stdin).block_reason
            if block_reason is not None:
                block_reasons.append(f"[{repository.path}] `{hook.command}`:\n{block_reason}")
    return block_reasons
