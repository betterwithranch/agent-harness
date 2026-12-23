import subprocess


def parse_pushed_commit_ids(pre_push_input: str) -> tuple[str, ...]:
    # Read from the end of the line: a local ref such as `HEAD@{1 day ago}` holds spaces.
    commit_ids = (line.split()[-3] for line in pre_push_input.splitlines())
    return tuple(commit_id for commit_id in commit_ids if commit_id.strip("0"))


def compose_outgoing_log_command(remote_name: str, commit_ids: tuple[str, ...]) -> list[str]:
    return [
        *("git", "log", "--patch", "--unified=0", "--text", "--diff-merges=remerge"),
        # Messages only, without authors, and indented so none looks like a removed line.
        "--format=%w(0,4,4)%B",
        *commit_ids,
        *("--not", f"--remotes={remote_name}"),
    ]


def remove_unpublished_lines(log: str) -> str:
    # A removed line isn't published again, and a hunk header repeats an unchanged line.
    return "\n".join(line for line in log.split("\n") if not line.startswith(("-", "@@")))


def read_outgoing_text(remote_name: str, commit_ids: tuple[str, ...]) -> str:
    # With no ids, `git log` would read the checked-out branch.
    if not commit_ids:
        return ""
    command = compose_outgoing_log_command(remote_name, commit_ids)
    log = subprocess.run(command, stdout=subprocess.PIPE, check=True).stdout
    return remove_unpublished_lines(log.decode(errors="replace"))
