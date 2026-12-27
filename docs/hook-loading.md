# Hook loading

Use this to decide whether the hooks in a `<directory>/.claude/settings.json` run in a
repository's sessions. Claude Code reads that file when a session starts in `<directory>`. It
isn't inherited by sessions that start below it.

| Where the session starts | Do those hooks run? |
| --- | --- |
| In `<directory>`, in a local terminal | Yes |
| In any other directory, above or below it | No |
| In a cloud project thread, or with several repositories | No. In a cloud session, the agent-harness plugin forwards some of them: [Hook forwarding](hook-forwarding.md) says which |

Hooks from installed plugins run wherever the session starts.
