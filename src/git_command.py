import subprocess


def run_git(arguments: list[str], **options) -> str:
    return subprocess.run(
        ["git", *arguments], capture_output=True, text=True, check=True, **options
    ).stdout.strip()
