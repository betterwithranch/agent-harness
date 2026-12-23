# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds three hook sets: the review gate, the private data check and hook forwarding.

## Review gate

A git `pre-push` hook blocks a push until every required skill has been run in the session.
At session start the plugin adds the hook to the git configuration of the session's shell
commands, through `GIT_CONFIG_*` variables, so no git config file is changed.

### Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

### Requirements

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- git 2.54 or later. With an older git, every prompt is blocked until git is upgraded and a
  new session starts. Every prompt is also blocked if the version check itself fails.
- The `code-review`, `pr-review` and `simplify` skills available in the session.

### Configuration

The required skills, `code-review`, `pr-review` and `simplify`, and the cap of 3 runs are constants in
`src/review_policy/`.

### Behavior and limits

- A skill counts as run when it is invoked. The gate doesn't check whether its findings
  were fixed.
- The run cap is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.
- `git push --no-verify` isn't checked.
- A push to a local directory, or one made by a test suite, is checked like any other.
- A command that drops or overwrites the `GIT_CONFIG_*` variables pushes unchecked.
- Nothing is checked if the session-start hook fails.
- The git version is read with the hook's `PATH`. A shell that finds an older git pushes
  unchecked.
- Disabling the plugin needs a new session.
- A plugin installed in the middle of a session blocks no push until a new session or
  `/clear`.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also blocks pushes again until every required skill is run again.

## Private data check

A second git `pre-push` hook, registered with the review gate's, blocks a push whose outgoing
commits add an API or private key, or your account email. It reads the added lines, new file
names and commit and tag messages of the commits the remote doesn't have yet. A block names the
kind and the place, never the value.

The keys it knows are GitHub, Anthropic, OpenAI, AWS, Stripe live and Slack keys, and PEM
and PGP private keys. The email is read from `CLAUDE_CODE_USER_EMAIL`.

### Limits

- With `CLAUDE_CODE_USER_EMAIL` unset, the email isn't checked.
- Author and committer addresses, and branch and tag names, aren't checked. The email in a
  message is, including in a `Signed-off-by` line.
- A key or the email that a commit doesn't add, such as one already in a file it changes,
  isn't checked.
- A push to a URL, or to a remote not yet fetched from, checks the whole history.
- What an octopus merge changes beyond its parents isn't checked.
- A ref that points straight at a file or folder, instead of a commit or tag, isn't checked.
- The review gate's limits on when its hook runs apply to this one too.

## Hook forwarding

A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`
([docs](https://code.claude.com/docs/en/claude-projects)). In a cloud session, this forwards
the `Stop` event to each repository's `Stop` command hooks. A hook that exits 2 or returns
`"decision": "block"` sends the agent back to work, and so does a crash while forwarding. A
hook's `systemMessage` is passed back.

The hooks and their settings come from the checked-out branch and run with no trust prompt.
They run at every stop, whether or not anything changed. Matchers and every other hook field
are ignored, and nothing else a hook prints is passed back.

## Development

```shell
uv run --no-project --with pytest pytest
```
