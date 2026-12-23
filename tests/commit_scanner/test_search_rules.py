from commit_scanner.search_rules import format_search_rules


def test_formats_a_content_rule_and_a_file_name_rule_for_each_value():
    rules = format_search_rules({"a-name": "a value", "another-name": "another.value"})

    assert rules.split("\n") == [
        'title = "search rules"',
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


def test_formats_only_the_title_without_values():
    assert format_search_rules({}) == 'title = "search rules"\n'
