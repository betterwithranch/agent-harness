def find_personal_details(text: str, personal_details: dict[str, str]) -> tuple[str, ...]:
    searched_text = text.casefold()
    return tuple(
        kind
        for kind, value in personal_details.items()
        if value and value.casefold() in searched_text
    )


def compose_personal_details_notice(kinds: tuple[str, ...]) -> str:
    return (
        f"Push blocked: it would publish your {' and '.join(kinds)} to a public repository. "
        "Rewrite the commits to remove it. Don't work around this check. "
        "If it is a false alarm, tell the user."
    )
