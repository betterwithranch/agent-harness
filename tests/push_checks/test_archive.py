import io
import tarfile
import zipfile
from typing import Literal

import pytest
from archive import Archive


def zipped(name, content):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, content)
    return stream.getvalue()


def tarred(name, content, mode: Literal["w:", "w:gz", "w:bz2", "w:xz"]):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode=mode) as archive:
        member = tarfile.TarInfo(name)
        member.size = len(content)
        archive.addfile(member, io.BytesIO(content))
    return stream.getvalue()


@pytest.mark.parametrize("mode", ["w:", "w:gz", "w:bz2", "w:xz"])
def test_unpacks_a_tar(mode):
    found = Archive(tarred("a.txt", b"inside", mode)).unpacked()

    assert found[-2:] == [b"a.txt", b"inside"]


def test_unpacks_an_archive_inside_an_archive():
    inner = zipped("a.txt", b"inside")

    found = Archive(zipped("inner.zip", inner)).unpacked()

    assert found == [b"inner.zip", inner, b"a.txt", b"inside"]


@pytest.mark.parametrize("content", [b"plain text", b"PK\x03\x04 damaged", b"\x1f\x8b damaged"])
def test_unpacked_is_empty_for_what_it_cannot_read(content):
    assert Archive(content).unpacked() == []


def test_a_member_that_cannot_be_read_does_not_hide_the_next():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("locked.txt", b"locked")
        archive.writestr("plain.txt", b"inside")
    content = bytearray(stream.getvalue())
    content[8] = content[content.index(b"PK\x01\x02") + 10] = 99

    assert Archive(bytes(content)).unpacked() == [b"locked.txt", b"plain.txt", b"inside"]


def test_a_tar_that_ends_in_a_zip_is_unpacked_as_a_tar():
    content = tarred("a.zip", zipped("a.txt", b"inside"), "w:")

    assert Archive(content).unpacked()[0] == b"a.zip"


@pytest.mark.parametrize("mode", ["w:gz", "w:bz2", "w:xz"])
def test_the_headers_of_a_compressed_tar_are_unpacked(mode):
    found = Archive(tarred("a.txt", b"inside", mode)).unpacked()

    assert found[0].startswith(b"a.txt\0")


def test_a_zip_that_follows_zeros_is_unpacked():
    content = bytes(512) + zipped("a.txt", b"inside")

    assert Archive(content).unpacked() == [b"a.txt", b"inside"]
