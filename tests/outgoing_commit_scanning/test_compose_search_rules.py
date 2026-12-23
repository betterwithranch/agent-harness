from outgoing_commit_scanning import compose_search_rules


def test_composes_a_content_rule_and_a_file_name_rule_for_each_value():
    rules = compose_search_rules({"a-name": "a value", "another-name": "another.value"})

    assert rules.split("\n") == [
        "[[rules]]",
        'id = "a-name"',
        r"regex = '''(?i)\Qa value\E'''",
        "[[rules]]",
        'id = "a-name-in-file-name"',
        r"path = '''(?i)\Qa value\E'''",
        "[[rules]]",
        'id = "another-name"',
        r"regex = '''(?i)\Qanother.value\E'''",
        "[[rules]]",
        'id = "another-name-in-file-name"',
        r"path = '''(?i)\Qanother.value\E'''",
        "",
    ]
