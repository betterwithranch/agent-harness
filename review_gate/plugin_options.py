def split_list(exported: str) -> list[str]:
    """Claude Code exports a list option as one comma-separated string; our variables match."""
    return [value.strip() for value in exported.split(",") if value.strip()]
