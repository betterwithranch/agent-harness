import pytest
from guard import may_push


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git -C dir push origin main",
        "bash <<<'git push'",
        'x="$(git push 2>&1)"',
        "echo `git push`",
        "git pu\\\nsh",
        "# it's\ngit push\n# it's",
        "git send-pack origin main",
        "gh pr create --fill",
        "gh pr new --fill",
        "gh pr \\\ncreate --fill",
        "gh repo new name --push",
        "gh repo create name --source . --push=true",
    ],
)
def test_finds_anything_that_may_push(command):
    assert may_push(command)


@pytest.mark.parametrize("command", ["git status", "gh pr view 1", "ls new"])
def test_passes_over_what_cannot_push(command):
    assert not may_push(command)
