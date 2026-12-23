import pytest

from push_hook_bypass import skips_push_hooks


@pytest.mark.parametrize(
    "command",
    [
        "git push --no-verify",
        "git -C repo push origin main --no-verify",
        'git -C "my dir" push --no-verify',
        "/usr/bin/git push --no-verify",
        "out=`git push --no-verify`",
        "cd repo && git push --no-verify 2>&1 | tail -3",
        "git push 2>&1 --no-verify",
        "git push \\\n  --no-verify",
        "git push -o '' --no-verify",
        "git push -o ';' --no-verify",
        'git commit -m "it\'s done" && git push --no-verify',
        "git status  # don't forget\ngit push --no-verify",
    ],
)
def test_finds_a_push_that_skips_the_hooks(command):
    assert skips_push_hooks(command)


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git commit --no-verify -m push",
        "git commit -m push --no-verify",
        "git push && git commit --no-verify -m x",
        "git push\ngit commit --no-verify -m x",
        "git push  # never --no-verify",
        "git push  # don't pass --no-verify",
        'git commit -m "block git push --no-verify" && git push',
        "cat > notes.md <<'E'\ndon't use --no-verify\nE",
    ],
)
def test_passes_over_a_command_that_keeps_the_hooks(command):
    assert not skips_push_hooks(command)
