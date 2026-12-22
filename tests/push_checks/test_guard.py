import pytest
from guard import may_push
from shell_command import ShellCommand


@pytest.mark.parametrize(
    "line",
    [
        "git push",
        "git -C dir push origin main",
        "echo start\ngit push",
        "bash -lc 'git push'",
        "echo \"it's\" # don't stop\ngit push",
        "sudo /usr/bin/git send-pack origin main",
        "gh pr create --fill",
        "gh repo create name --source . --push",
    ],
)
def test_finds_anything_that_may_push(line):
    assert any(map(may_push, ShellCommand.all_in(line)))


@pytest.mark.parametrize(
    "line",
    [
        "git status",
        "git stash push -m wip",
        'git commit -m "add push button"',
        "bundle exec push --no-verify",
        "gh pr view 1",
    ],
)
def test_passes_over_what_cannot_push(line):
    assert not any(map(may_push, ShellCommand.all_in(line)))
