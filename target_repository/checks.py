from pathlib import Path

from target_repository.hooks import Hooks
from target_repository.repository import Repository


def run_checks(project_directory: Path, stdin: str) -> list[str]:
    failures = []
    for repository in Repository.all_in(project_directory):
        hooks = Hooks.from_repository(repository)
        if not hooks.stop:
            continue
        for hook in hooks.session_start:
            hook.run(repository, stdin)
        for hook in hooks.stop:
            block_reason = hook.run(repository, stdin).block_reason
            if block_reason is not None:
                failures.append(f"[{repository.path}] `{hook.command}`:\n{block_reason}")
    return failures
