from target_repository.answer import Answer


def test_merge_keeps_the_texts_of_both_answers_in_order():
    first = Answer(["first block"], ["first message"], ["first context"])
    second = Answer(["second block"], ["second message"], ["second context"])

    assert first.merge(second) == Answer(
        ["first block", "second block"],
        ["first message", "second message"],
        ["first context", "second context"],
    )
