# Hook loading

Which of a repository's hooks a Claude Code session runs depends on where the session starts.

- Project settings, hooks included, come from the directory the session starts in and aren't
  inherited from parent directories.
- Cloud project threads and sessions with several repositories don't run the hooks in a
  repository's `.claude/settings.json` on their own.
- Installed plugins' hooks run in all of these.
- In cloud sessions, the agent-harness plugin forwards some of each repository's command hooks.
  [Hook forwarding](hook-forwarding.md) says which.
