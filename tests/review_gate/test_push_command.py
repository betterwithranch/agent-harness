import pytest
from push_command import pushes


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git -C repo push origin HEAD",
        "git --no-pager push",
        "git -c core.x=1 push",
        "git push;ls",
        "cd x && git push --force-with-lease",
        "git status\ngit push",
        "FOO=1 git push",
        "(git push)",
        'echo "$(git push)"',
        "echo `git push`",
        'bash -c "git push origin main"',
        "sh -lc 'cd x && git push'",
        "bash -c \"bash -c 'git push'\"",
        "bash <<EOF\ngit push\nEOF",
        "/usr/bin/git push",
        "git -c alias.p=push p origin",
        "git -c 'alias.p=!git push' p",
        "git push -m 'unbalanced",
    ],
)
def test_sees_a_push(command):
    assert pushes(command)


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m x",
        'git commit -m "push fix"',
        'git commit -m "explain the git push gate"',
        'git commit -m "$(cat <<\'EOF\'\nexplain the "git push" gate\nEOF\n)"',
        "cat > notes.md <<EOF\nrun git push after review\nEOF",
        "git log --grep push",
        "git -c push.default=current status",
        "git -c alias.p=status p",
        'bash -c "git status"',
        "git pull",
        "gh pr ready 1",
        "ls",
    ],
)
def test_sees_no_push(command):
    assert not pushes(command)
