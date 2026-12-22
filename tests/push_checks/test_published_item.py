import gzip

import pytest
from published_item import PublishedItem


@pytest.mark.parametrize("encoding", ["utf-16", "utf-16-le", "utf-16-be", "utf-32"])
def test_reads_a_wide_encoding(encoding):
    item = PublishedItem("a.txt", "a value".encode(encoding))

    assert any(reading.endswith(b"a value") for reading in item.readings)


def test_reads_what_an_archive_holds():
    content = gzip.compress(b"inside", mtime=0)

    assert PublishedItem("a.gz", content).readings[-1] == b"inside"
