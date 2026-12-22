import subprocess
import textwrap

from conftest import commit, git
from git_output import GitObject


def test_the_published_text_includes_a_merged_tags_name_and_message(repo, tmp_path):
    key = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    git(repo, "config", "gpg.format", "ssh")
    git(repo, "config", "user.signingkey", str(key))
    git(repo, "checkout", "-q", "-b", "side")
    commit(repo, "side.txt", "side")
    git(repo, "tag", "-s", "v1", "-m", "inside the tag")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge message", "v1")
    batch = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        input=b"HEAD\n",
        capture_output=True,
        check=True,
    )

    [merge] = GitObject.from_batch(batch.stdout)

    start = textwrap.dedent(
        """\
        merge message

        v1
        """
    )
    signed_message = git(repo, "cat-file", "tag", "v1").partition("\n\n")[2]
    assert merge.published_text == (start + signed_message.removesuffix("\n")).encode()
