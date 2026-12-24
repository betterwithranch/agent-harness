# General rules

At every session start the plugin copies [`rules/agent-harness.md`](../rules/agent-harness.md) to
`~/.claude/rules/agent-harness.md`, or to `$CLAUDE_CONFIG_DIR/rules/` when that variable is
set. Claude Code loads it as one of your
[user-level rules](https://code.claude.com/docs/en/memory#user-level-rules) in every project, even
when the plugin is installed for only one.
The rules are instructions only, so nothing enforces them.

The plugin owns that file and overwrites any edit to it. Your `CLAUDE.md` isn't touched.

The file stays after the plugin is disabled or uninstalled. To remove it:

```shell
rm "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/rules/agent-harness.md"
```
