import gzip
import textwrap

import pytest
from conftest import split_to_pass_this_check
from published_item import PublishedItem


@pytest.mark.parametrize("encoding", ["utf-16", "utf-16-le", "utf-16-be", "utf-32"])
def test_reads_a_wide_encoding(encoding):
    item = PublishedItem("a.txt", "a value".encode(encoding))

    assert any(reading.endswith(b"a value") for reading in item.readings)


def test_reads_what_an_archive_holds():
    content = gzip.compress(b"inside", mtime=0)

    assert PublishedItem("a.gz", content).readings[-1] == b"inside"


@pytest.mark.parametrize("kind", ["PRIVATE KEY", "PGP PRIVATE KEY BLOCK"])
@pytest.mark.parametrize("lines", [1, 5_000])
def test_holds_a_private_key_however_long(kind, lines):
    header = split_to_pass_this_check("-----BEGIN ", f"{kind}-----")
    body = textwrap.dedent(
        """\
        q7Rk2LmZ9xVb4Tn8Wc1Yh6Jd3Fs5Gp0AaEe1Kk2Mm3Nn4Pp5
        """
    )
    text = textwrap.dedent(
        f"""\
        {header}

        """
    )

    assert PublishedItem("key.asc", (text + body * lines).encode()).holds_private_key


def test_a_header_without_a_key_is_not_a_private_key():
    header = split_to_pass_this_check("-----BEGIN ", "PRIVATE KEY-----")

    assert not PublishedItem("README.md", f"Starts with {header}".encode()).holds_private_key
