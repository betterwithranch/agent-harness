import re

# What `repository_name` doesn't match, for the errors that stop on it.
UNRECOGNISED = "where SSH host aliases and ssh.github.com aren't recognised"


def fold_case(name: str) -> str:
    # GitHub ignores case in owner and repository names.
    return name.lower()


def repository_name(url: str, host: str) -> str | None:
    """The `owner/repo` a remote URL names on `host`, or None if it names none there."""
    # Only the part after the host is kept, so a URL's credentials go no further.
    pattern = (
        rf"(?:(?:https?|ssh)://)?(?:[^/]*@)?{re.escape(host)}(?::\d*)?[:/]+"
        r"([\w.-]+/[\w.-]+?)(?:\.git)?/?"
    )
    match = re.fullmatch(pattern, url, re.IGNORECASE | re.ASCII)
    return fold_case(match[1]) if match else None
