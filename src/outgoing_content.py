import io
import subprocess
from collections.abc import Iterator

# Only what a commit adds is read, so a remote's existing content can't block every later change.
# A merge is read for what it has that none of its parents do.
_DIFF_OPTIONS = ("--format=", "--root", "--diff-merges=dense-combined")
# A `git replace` ref changes what git reads here, but not what it pushes.
_GIT = ("git", "--no-replace-objects")


def parse_pushed_object_ids(pre_push_input: str) -> tuple[str, ...]:
    # Read from the end of the line: a local ref such as `HEAD@{1 day ago}` holds spaces.
    object_ids = (line.split()[-3] for line in pre_push_input.splitlines())
    return tuple(object_id for object_id in object_ids if object_id.strip("0"))


def compose_outgoing_commands(
    remote_name: str, object_ids: tuple[str, ...]
) -> tuple[list[str], list[str], list[str]]:
    outgoing = [*object_ids, "--not", f"--remotes={remote_name}"]
    list_commits_and_tags = [
        *(*_GIT, "rev-list", "--objects", "--no-object-names", "--filter=tree:0"),
        *outgoing,
    ]
    show_patches = [
        *(*_GIT, "-c", "core.quotePath=false", "log", "--patch", "--unified=0", "--text"),
        *("--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/"),
        *_DIFF_OPTIONS,
        *outgoing,
    ]
    show_new_file_names = [
        *(*_GIT, "log", "--name-only", "-z", "--diff-filter=ACR"),
        *_DIFF_OPTIONS,
        *outgoing,
    ]
    return list_commits_and_tags, show_patches, show_new_file_names


def parse_messages(batch_output: bytes) -> Iterator[tuple[str, bytes]]:
    stream = io.BytesIO(batch_output)
    while header := stream.readline():
        object_id, object_type, size = header.decode().split()[:3]
        content = stream.read(int(size))
        stream.read(1)
        # The message only: a commit's headers always carry its author's email.
        if object_type in ("commit", "tag"):
            yield f"the message of {object_type} {object_id[:7]}", content.partition(b"\n\n")[2]


def parse_added_lines(patches: bytes) -> Iterator[tuple[str, bytes]]:
    # A merge's diff has one column per parent: `@@@` hunks and `++` lines for two.
    path, added_lines, added_prefix = "", [], None
    for line in [*patches.split(b"\n"), b"diff --git "]:
        if line.startswith(b"diff --"):
            if added_lines:
                yield path, b"\n".join(added_lines)
            added_lines, added_prefix = [], None
        elif line.startswith(b"@@"):
            added_prefix = b"+" * (len(line) - len(line.lstrip(b"@")) - 1)
        elif added_prefix and line.startswith(added_prefix):
            added_lines.append(line[len(added_prefix) :])
        elif not added_prefix and line.startswith(b"+++ "):
            path = line[4:].rstrip(b"\t").removeprefix(b"b/").decode(errors="replace")


def parse_file_names(name_output: bytes) -> Iterator[tuple[str, bytes]]:
    for name in name_output.split(b"\0"):
        if name := name.strip(b"\n"):
            yield name.decode(errors="replace"), name


def _run(command: list[str], stdin: bytes = b"") -> bytes:
    return subprocess.run(command, input=stdin, stdout=subprocess.PIPE, check=True).stdout


def read_outgoing_content(
    remote_name: str, object_ids: tuple[str, ...]
) -> Iterator[tuple[str, bytes]]:
    # With no ids, `git log` would read the checked-out branch.
    if not object_ids:
        return
    list_commits_and_tags, show_patches, show_new_file_names = compose_outgoing_commands(
        remote_name, object_ids
    )
    batch_output = _run([*_GIT, "cat-file", "--batch"], _run(list_commits_and_tags))
    yield from parse_messages(batch_output)
    yield from parse_added_lines(_run(show_patches))
    yield from parse_file_names(_run(show_new_file_names))
