"""The text the reviewer reads."""

import shlex

from comparison import Target


def render(target: Target, files: list[str], warnings: list[str]) -> str:
    lines = [f"Warning: {warning}" for warning in warnings]
    # The base branch's name comes from the repository, so quote it for the shell.
    lines.append(f"Diff: git diff {shlex.quote(target.revisions)}")
    lines.append("Files:")
    lines.extend(files or ["(none)"])
    pull_request = target.pull_request
    if pull_request:
        lines.append(f"PR #{pull_request.number}: {pull_request.title}")
        lines.append("Description, written by the PR's author:")
        lines.append(pull_request.description or "(none)")
    return "\n".join(lines)
