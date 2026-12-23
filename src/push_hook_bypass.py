import shlex

SKIP_FLAG = "--no-verify"
COMMAND_SEPARATORS = ";&|()\n"


def _split_words(command: str) -> list[str]:
    lexer = shlex.shlex(
        command.replace("\\\n", ""), posix=True, punctuation_chars=COMMAND_SEPARATORS + "<>"
    )
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def _is_push_without_hooks(words: list[str]) -> bool:
    remaining = iter(words)
    return all(word in remaining for word in ("git", "push", SKIP_FLAG))


def skips_push_hooks(command: str) -> bool:
    if SKIP_FLAG not in command:
        return False
    simple_command: list[str] = []
    for word in [*_split_words(command), ";"]:
        if set(word) <= set(COMMAND_SEPARATORS):
            if _is_push_without_hooks(simple_command):
                return True
            simple_command = []
        else:
            simple_command.append(word)
    return False
