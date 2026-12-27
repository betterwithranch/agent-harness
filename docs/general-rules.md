# General rules

The plugin gives Claude a few standing instructions that apply in every project. They're in
[`rules/agent-harness.md`](../rules/agent-harness.md). They are instructions only, so nothing
enforces them.

At every session start, the plugin copies that file to `~/.claude/rules/agent-harness.md`, or
into `$CLAUDE_CONFIG_DIR/rules/` if you've set that variable. Claude Code reads it as one of
your [user-level rules](https://code.claude.com/docs/en/memory#user-level-rules), so it
applies everywhere even if you installed the plugin for only one project.

The copy belongs to the plugin, and your edits to it are overwritten. Your `CLAUDE.md` isn't
touched.

## Removing the rules

Disabling or uninstalling the plugin leaves the file in place. After you do either, delete it:

```shell
rm "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/rules/agent-harness.md"
```
