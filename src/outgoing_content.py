import subprocess
from collections.abc import Iterator


def parse_pushed_object_ids(pre_push_input: str) -> tuple[str, ...]:
    # Read from the end of the line: a local ref such as `HEAD@{1 day ago}` holds spaces.
    object_ids = (line.split()[-3] for line in pre_push_input.splitlines())
    return tuple(object_id for object_id in object_ids if object_id.strip("0"))


def compose_outgoing_listing_command(remote_name: str, object_ids: tuple[str, ...]) -> list[str]:
    return ["git", "rev-list", "--objects", *object_ids, "--not", f"--remotes={remote_name}"]


def parse_outgoing_content(batch_output: bytes) -> Iterator[tuple[str, bytes]]:
    offset = 0
    while offset < len(batch_output):
        content_start = batch_output.index(b"\n", offset) + 1
        header = batch_output[offset : content_start - 1].decode(errors="replace")
        object_id, object_type, size, path = header.split(" ", 3)
        content = batch_output[content_start : content_start + int(size)]
        offset = content_start + int(size) + 1
        if object_type == "blob":
            yield path, content
        # A renamed or copied file adds no blob, so its new name shows only in a tree.
        elif object_type == "tree":
            yield f"the file names in {path or 'the top folder'}", content
        else:
            # The message only: a commit's headers always carry its author's email.
            yield f"the message of {object_type} {object_id[:7]}", content.partition(b"\n\n")[2]


def read_outgoing_content(
    remote_name: str, object_ids: tuple[str, ...]
) -> Iterator[tuple[str, bytes]]:
    listing_command = compose_outgoing_listing_command(remote_name, object_ids)
    listing = subprocess.run(listing_command, stdout=subprocess.PIPE, check=True).stdout
    header_format = "--batch=%(objectname) %(objecttype) %(objectsize) %(rest)"
    batch_output = subprocess.run(
        ["git", "cat-file", header_format], input=listing, stdout=subprocess.PIPE, check=True
    ).stdout
    return parse_outgoing_content(batch_output)
