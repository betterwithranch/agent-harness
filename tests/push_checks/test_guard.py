import pytest
from guard import may_push, skips_the_hook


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


@pytest.mark.parametrize(
    "command",
    [
        "git push --no-verify",
        "git push -u origin HEAD --no-verify 2>&1 | tail -3",
        "git push --no-veri origin main",
        "git push 2>&1 --no-verify",
        'git -C "my dir" push origin main --no-verify',
        "cd repo && git push \\\n  --no-verify",
        'git commit -m "it\'s done" && git push --no-verify',
    ],
)
def test_finds_a_push_that_skips_the_hook(command):
    assert skips_the_hook(command)


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin HEAD",
        "git push -n",
        "git commit --no-verify -m x && git push",
        "git commit --no-verify -m push-fix",
        "git push; git commit --no-verify -m x",
        "git push\ngit commit --no-verify -m x",
        'git commit -m "never git push --no-verify" && git push',
        "git commit -m \"$(cat <<'EOF'\nDeny git push --no-verify\nEOF\n)\" && git push",
        "grep -r -- --no-verify . && git push",
    ],
)
def test_passes_over_a_push_that_runs_the_hook(command):
    assert not skips_the_hook(command)
