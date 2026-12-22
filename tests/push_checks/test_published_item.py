import gzip
import json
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


def laid_out(layout):
    header = split_to_pass_this_check("-----BEGIN ", "PRIVATE KEY-----")
    body = "q7Rk2LmZ9xVb4Tn8Wc1Yh6Jd3Fs5Gp0AaEe1Kk2Mm3Nn4Pp5"
    return layout.format(header=header, body=body)


@pytest.mark.parametrize(
    "layout",
    [
        textwrap.dedent(
            """\
            {header}
            {body}
            """
        ),
        textwrap.dedent(
            """\
            key: |
              {header}
              {body}
            """
        ),
        textwrap.dedent(
            """\
            {header}
            Proc-Type: 4,ENCRYPTED
            DEK-Info: AES-128-CBC,0011

            {body}
            """
        ),
    ],
)
@pytest.mark.parametrize(
    "written",
    [str, lambda text: text.replace("\n", "\r\n"), json.dumps],
    ids=["as is", "with CRLF", "in a JSON string"],
)
def test_holds_a_private_key_whose_header_is_followed_by_a_base64_line(layout, written):
    text = written(laid_out(layout))

    assert PublishedItem("a.txt", text.encode()).holds_private_key


@pytest.mark.parametrize(
    "layout",
    [
        textwrap.dedent(
            """\
            HEADER = "{header}"
            PATH = "/usr/share/{body}"
            """
        ),
        textwrap.dedent(
            """\
            looks for {header}
            see commit 3f2b8c1a9d4e4f6ab1c27e8f9a0b1c2d3e4f5a6b
            """
        ),
        textwrap.dedent(
            """\
            {header}
            see /usr/share/{body} for it
            """
        ),
        textwrap.dedent(
            """\
            {header}
            {body} and more words
            """
        ),
        "{header} {body}",
    ],
)
def test_a_header_with_no_following_line_of_only_base64_is_no_private_key(layout):
    assert not PublishedItem("a.txt", laid_out(layout).encode()).holds_private_key
