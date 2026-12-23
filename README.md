# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds one hook set today: the review gate.

## Review gate

A git `pre-push` hook blocks a push until `/code-review` and `/pr-review` have each been run
in the session. It needs git 2.54 or later.

At session start the plugin adds the hook to the git configuration of the session's shell
commands, through `GIT_CONFIG_*` variables, so no repository or git config file is changed.

With an older git, or one that is missing or unreadable, the session shows
`Upgrade required: agent-harness needs git 2.54 or later`, and every prompt is blocked with that
message. Upgrade git, then start a new session.

### Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

### Requirements

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- git 2.54 or later.
- The `code-review` and `pr-review` skills available in the session.

### Configuration

Set these with `/plugin configure agent-harness@betterwithranch`:

- `required_skills`: the skills that must run before a push. Defaults to `code-review` and
  `pr-review`.
- `max_runs`: the number of runs after which Claude is told to stop running a skill.
  Defaults to 3.

### Behavior and limits

- A skill counts as run when it is invoked. The gate doesn't check whether its findings
  were fixed.
- `max_runs` is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.
- `git push --no-verify` isn't checked.
- A push to a local directory or a `file://` URL isn't checked.
- The git version is read from the session-start hook's `PATH`. A shell that finds a different
  git isn't checked.
- With `claude -p`, a blocked prompt still exits with code 0.
- Upgrading git in the middle of a session unblocks prompts, but the hook is only added when a
  session starts, so pushes aren't blocked until a new one.
- A plugin installed in the middle of a session blocks no push until `/clear` or a new session,
  because `/reload-plugins` doesn't run the session-start hook.
- Nothing is checked after the session-start hook fails.
- When the `pre-push` hook fails, for example because the run counts file is corrupt, the
  push is blocked.
- PowerShell commands get none of the variables that session hooks save, including other
  plugins', so pushes from PowerShell are neither checked nor blocked. Claude Code passes the
  variables on only when every line saved is a plain assignment, and this plugin's lines
  aren't.
- A change to the options needs a new session: the `pre-push` hook uses the ones saved when the
  session started.
- A push is blocked when `CLAUDE_CODE_SESSION_ID` is unset or no options were saved for it, for
  example from a Claude session without the plugin that was started by one with it.
- Every push is blocked when the path of the plugin, its data folder or Python has an
  apostrophe.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also blocks pushes again until both reviews are run.

## Development

The tests need git 2.54 or later.

```shell
uv run --no-project --with pytest pytest
```
