from pathlib import Path

from target_repository.hook import Hook
from target_repository.hooks import Hooks
from target_repository.repository import Repository


def run_checks(project_directory: Path, session_start_stdin: str, stop_stdin: str) -> list[str]:
    failures = []
    for repository in Repository.all_in(project_directory):
        hooks = Hooks.from_repository(repository)
        if not hooks.stop:
            continue
        for hook in hooks.session_start:
            result = hook.run(repository, session_start_stdin)
            if result.exit_code != 0:
                failures.append(_failure(repository, hook, result.stderr.strip()))
        for hook in hooks.stop:
            block_reason = hook.run(repository, stop_stdin).block_reason
            if block_reason is not None:
                failures.append(_failure(repository, hook, block_reason))
    return failures


def _failure(repository: Repository, hook: Hook, reason: str) -> str:
    return f"[{repository.path}] `{hook.command}`:\n{reason}"
