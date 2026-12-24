# Hook forwarding

A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`
([docs](https://code.claude.com/docs/en/claude-projects)). In a cloud session, this forwards
these events to each repository's command hooks:

| Event | Repositories | What is passed back |
| --- | --- | --- |
| `SessionStart` | all | what a hook prints or adds as `additionalContext`, to Claude; a failure with exit 2, to you |
| `PostToolUse` after `Edit` or `Write` | the one holding the edited file | exit 2, `"decision": "block"` and `additionalContext`, to Claude |
| `Stop` | all | exit 2 and `"decision": "block"`, which send the agent back to work, and `additionalContext` |

A hook's `systemMessage` is passed back for every event, and a crash while forwarding exits 2.
Matchers apply as they do in Claude Code.

The hooks and their settings come from the checked-out branch and run with no trust prompt.
`Stop` hooks run at every stop, whether or not anything changed. Every other hook field is
ignored, and nothing else a hook prints is passed back. A repository added after the session
started doesn't get its `SessionStart` hooks, and a file changed by a shell command isn't
followed by `PostToolUse` hooks.
