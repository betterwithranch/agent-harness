def _compose_rule(rule_id: str, rule_field: str, value: str) -> str:
    return f"[[rules]]\nid = \"{rule_id}\"\n{rule_field} = '''(?i)\\Q{value}\\E'''\n"


def compose_search_rules(searched_values: dict[str, str]) -> str:
    return "".join(
        _compose_rule(value_name, "regex", value)
        + _compose_rule(f"{value_name}-in-file-name", "path", value)
        for value_name, value in searched_values.items()
    )
