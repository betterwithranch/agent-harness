def _format_rule(rule_id: str, rule_field: str, value: str) -> str:
    return f"[[rules]]\nid = \"{rule_id}\"\n{rule_field} = '''(?i)\\Q{value}\\E'''\n"


def format_search_rules(values: dict[str, str]) -> str:
    title = 'title = "search rules"\n'
    return title + "".join(
        _format_rule(value_name, "regex", value)
        + _format_rule(f"{value_name}-in-file-name", "path", value)
        for value_name, value in values.items()
    )
