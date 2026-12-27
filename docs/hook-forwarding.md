# Hook forwarding

A repository can define hooks in its `.claude/settings.json`, but a thread in a Claude Code
cloud project [doesn't run them](https://code.claude.com/docs/en/claude-projects). In cloud
sessions, the plugin runs them for you.

It runs the command hooks of the repository the session started in. If that folder isn't a
repository, it runs those of each repository directly inside it.

Three events are covered. Below, a hook "blocks" when it exits 2 or returns
`"decision": "block"`.

| Event | Which repositories' hooks run | What happens with their results |
| --- | --- | --- |
| `SessionStart` | all | Claude sees what a hook prints or adds as `additionalContext`. You see the error from a hook that blocks. |
| `PostToolUse`, after `Edit` or `Write` | the one holding the edited file | Claude sees the error from a hook that blocks, and any `additionalContext`. |
| `Stop` | all | A hook that blocks sends Claude back to work. Claude sees any `additionalContext`. |

For every event, you see a hook's `systemMessage`. Matchers work as they do in Claude Code.

## Trust

The hooks come from whatever branch is checked out, and they run without asking you to trust
them.

## What differs from Claude Code

- `Stop` hooks run every time Claude stops, even if nothing changed.
- Hook settings other than `command` and `matcher` are ignored.
- Other output from a hook is dropped, including the error from a hook that fails with an exit
  code other than 2.
- A repository added after the session started doesn't get its `SessionStart` hooks run.
- A file changed by a shell command doesn't trigger `PostToolUse` hooks.

If the plugin itself crashes while running your hooks, Claude Code treats it as a blocking
error.
