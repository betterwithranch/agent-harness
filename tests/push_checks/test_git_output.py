from git_output import GitObject


def test_the_published_text_includes_a_merged_tags_message_without_its_headers():
    content = (
        b"tree 1111\n"
        b"mergetag object 2222\n"
        b" tagger Someone\n"
        b" \n"
        b" inside the tag\n"
        b"\n"
        b"custom merge message\n"
    )

    published = GitObject("3333", "commit", content).published_text

    assert published == b"custom merge message\n\ninside the tag"
