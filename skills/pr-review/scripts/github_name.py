def fold_case(name: str) -> str:
    # GitHub ignores case in owner and repository names.
    return name.lower()
