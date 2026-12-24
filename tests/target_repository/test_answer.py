from target_repository.answer import Answer


def test_merge_keeps_the_texts_of_both_answers_in_order():
    first = Answer(["a"], ["b"], ["c"])
    second = Answer(["d"], ["e"], ["f"])

    assert first.merge(second) == Answer(["a", "d"], ["b", "e"], ["c", "f"])
