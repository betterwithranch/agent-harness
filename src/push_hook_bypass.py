import re

QUOTED_TEXT_OR_COMMENT = re.compile(
    r"""\\.|'[^']*'|"(?:\\.|[^"\\])*"|(?<![^\s;&|()`])#[^\n]*""", re.DOTALL
)
# The `&` of a redirection such as `2>&1` doesn't end a command.
COMMAND_SEPARATOR = re.compile(r"[;|()`\n]|(?<![<>])&(?!>)")
OPTION_WITH_VALUE = r"(?:-C|-c|--git-dir|--work-tree)"
PUSH_WITHOUT_HOOKS = re.compile(
    r"(?<![^\s/])git"
    rf"(?:\s+(?:{OPTION_WITH_VALUE}\s+\S+|(?!{OPTION_WITH_VALUE}\s)-\S+))*"
    r"\s+push(?:\s+\S+)*?\s+--no-veri(?:fy?)?(?!\S)"
)


def skips_push_hooks(command: str) -> bool:
    unquoted = QUOTED_TEXT_OR_COMMENT.sub("_", command)
    return any(PUSH_WITHOUT_HOOKS.search(part) for part in COMMAND_SEPARATOR.split(unquoted))
