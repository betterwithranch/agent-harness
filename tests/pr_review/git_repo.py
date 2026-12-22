import subprocess


def git(directory, *args):
    subprocess.run(["git", "-C", str(directory), *args], check=True, capture_output=True)


def commit(directory, name):
    (directory / name).write_text(name)
    git(directory, "add", name)
    git(directory, "commit", "-qm", name)
