from commit_scanner.search_rules import format_search_rules


def test_extends_the_default_rules():
    assert format_search_rules({}) == "[extend]\nuseDefault = true\n"


def test_formats_a_content_rule_and_a_file_name_rule_for_each_value():
    rules = format_search_rules({"a-name": "a value", "another-name": "another.value"})

    assert rules.removeprefix(format_search_rules({})).split("\n") == [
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
