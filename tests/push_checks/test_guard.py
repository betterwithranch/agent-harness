from textwrap import dedent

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
        "git push -u origin HEAD --no-verify 2>&1 | tail -3",
        "git push --no-veri origin main",
        "git push 2>&1 --no-verify",
        'git -C "my dir" push origin main --no-verify',
        dedent(
            r"""
            cd repo && git push --no-\
            verify"""
        ),
        "git push origin $(git branch | head -1) --no-verify",
        'git push origin "$(git branch | head -1)" --no-verify',
        'cd "$(git rev-parse --show-toplevel)/docs" && git push --no-verify origin "HEAD:$branch"',
        'echo "$(git branch --show-current) ready" && git push --no-verify',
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
        dedent(
            """\
            git push
            git commit --no-verify -m x"""
        ),
        "git commit -m push-fix --no-verify",
        "git commit push_checks/guard.py -m x --no-verify",
        "git -c push.default=current commit --no-verify -m x",
        'x="$(git rev-parse HEAD)" && git commit -m "git push --no-verify"',
        'cd "$(git rev-parse --show-toplevel)/docs" && git commit -m "Deny git push --no-verify"',
        'git commit -m "never git push --no-verify" && git push',
        dedent(
            """\
            git commit -m "$(cat <<'EOF'
            Deny git push --no-verify
            EOF
            )" && git push"""
        ),
        "grep -r -- --no-verify . && git push",
    ],
)
def test_passes_over_what_does_not_skip_the_hook(command):
    assert not skips_the_hook(command)
