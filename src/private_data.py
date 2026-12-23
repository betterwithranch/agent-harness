import re
from collections.abc import Iterable

KEY_PATTERN = re.compile(
    # A key can follow an escaped newline, as in a JSON string.
    rb"(?:(?<!\w)|(?<=\\[nrt]))(gh[pousr]_\w{36}|github_pat_\w{60}|sk-(ant|proj|svcacct|admin)-[\w-]{32}|sk-[A-Za-z0-9]{48}"
    rb"|(AKIA|ASIA)[0-9A-Z]{16}|[sr]k_live_\w{24}|(xox[abeprs]|xapp)-[\w-]{20})"
    # Armor headers, such as `Proc-Type:`, can sit between the first line and the key data.
    rb"|-----BEGIN [A-Z ]*PRIVATE KEY( BLOCK)?-----(\s|\\[rn])+"
    rb"([A-Za-z-]+:[^\r\n\\]*(\s|\\[rn])+)*[\w+/=]{40}"
)


def _find_kinds(text: bytes, account_email: str | None) -> list[str]:
    kinds = []
    if account_email and account_email.lower().encode() in text.lower():
        kinds.append("account email")
    if KEY_PATTERN.search(text):
        kinds.append("API or private key")
    return kinds


def find_private_data(
    outgoing_content: Iterable[tuple[str, bytes]], account_email: str | None
) -> tuple[str, ...]:
    findings = []
    for source, content in outgoing_content:
        kinds_in_source = _find_kinds(source.encode(), account_email)
        location = "a file with a private name" if kinds_in_source else source
        kinds = _find_kinds(content, account_email)
        findings += [f"{kind} in {location}" for kind in kinds]
    return tuple(dict.fromkeys(findings))


def compose_private_data_notice(findings: tuple[str, ...]) -> str:
    return "\n".join(
        [
            "Push blocked: it would publish private data.",
            *(f"- {finding}" for finding in findings),
            "Rewrite the commits to remove it: a later commit that deletes it still publishes it.",
            "Don't work around this check. If it is a false alarm, tell the user.",
        ]
    )
