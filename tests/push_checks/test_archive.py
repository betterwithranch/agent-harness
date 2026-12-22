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

    assert found == [b"a.txt", b"inside"]


def test_unpacks_an_archive_inside_an_archive():
    inner = zipped("a.txt", b"inside")

    found = Archive(zipped("inner.zip", inner)).unpacked()

    assert found == [b"inner.zip", inner, b"a.txt", b"inside"]


@pytest.mark.parametrize("content", [b"plain text", b"PK\x03\x04 damaged", b"\x1f\x8b damaged"])
def test_unpacked_is_empty_for_what_it_cannot_read(content):
    assert Archive(content).unpacked() == []
