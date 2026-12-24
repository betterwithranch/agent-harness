# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds general rules, one skill, `pr-review`, and four hook sets: the review gate, the outgoing
commit check, the `--no-verify` block and hook forwarding.

## General rules

At every session start the plugin copies [`rules/agent-harness.md`](rules/agent-harness.md) to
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

## Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

## Review gate

A git `pre-push` hook blocks a push until every required skill has been run in the session.
At session start the plugin adds the hook to the git configuration of the session's shell
commands, through `GIT_CONFIG_*` variables, so no git config file is changed. In a session
where that did not happen, such as when the plugin was installed after the session started,
every prompt is blocked until `/clear` or a new session.

Each time a required skill runs, Claude is told that every finding is either fixed, or
reported to you as skipped with the reason.

### Requirements

Every prompt is checked for git, Betterleaks and the registration of the push hooks. It is
blocked with one message naming everything missing, or if the check itself fails.

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- git 2.54 or later. With an older git, every prompt is blocked until git is upgraded and a
  new session starts.
- The `code-review` and `simplify` skills available in the session. `pr-review` ships with
  this plugin.
- [Betterleaks](https://github.com/betterleaks/betterleaks) on `PATH`, for the outgoing commit
  check.
  In a cloud environment's setup script, `pip install betterleaks-cli`. On a Mac,
  `brew install betterleaks`.

### Configuration

The required skills, `code-review`, `pr-review` and `simplify`, and the cap of 3 runs are constants in
`src/review_policy/`.

### Behavior and limits

- A skill counts as run when it is invoked. Nothing checks that its findings were fixed or
  reported.
- The run cap is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.
- A push to a local directory, or one made by a test suite, is checked like any other.
- A command that drops or overwrites the `GIT_CONFIG_*` variables pushes unchecked.
- The git version is read with the hook's `PATH`. A shell that finds an older git pushes
  unchecked.
- Disabling the plugin needs a new session.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also blocks pushes again until every required skill is run again.

## Outgoing commit check

A second git `pre-push` hook runs [Betterleaks](https://github.com/betterleaks/betterleaks)
over the commits being pushed and blocks the push if it finds:

- a secret matched by Betterleaks' default rules, in any repository
- your account email or full name, unless `gh` reports the repository as private

It is added to the git configuration the same way as the review gate.

The email is read from `CLAUDE_CODE_USER_EMAIL` and the name from your GitHub profile. A value
that can't be read isn't checked. When a repository's visibility can't be determined, such as
with no `gh`, another host or a local path, both are checked.

Without `betterleaks` installed ([Requirements](#requirements)) every prompt is blocked, and a
push with new commits is blocked too.

- The commits checked are those on no remote-tracking branch of the remote being pushed to. A
  push to a URL checks the whole history of what is pushed.
- A merge commit is checked against its first parent, so merging in another branch checks what
  that branch brings.
- Commit authors and committers, annotated tag messages, binary files and the new name of a
  file renamed with no other change aren't checked.
- Files that Betterleaks' default rules skip, such as lockfiles, `go.sum`, `node_modules` and
  images, aren't checked for secrets or personal details.
- A `betterleaks:allow` or `gitleaks:allow` comment doesn't skip a line.
- The limits on `GIT_CONFIG_*` and disabling the plugin above, and on the `--no-verify` block
  below, apply here too.

### False positives

Change the line so it no longer matches, and rewrite the commit that added it, with
`git commit --amend` for the last commit or `git rebase -i` for an earlier one. Removing the
line in a later commit doesn't help, because each commit being pushed is checked.

To keep a value that Betterleaks' default rules matched, list the unpushed findings and copy
the `finding.match.fingerprint` of that one into a file:

```shell
betterleaks git . --revision=origin/main..HEAD --include=merges,commit-messages \
  --no-allow-signatures --redact --jsonl -o -
```

Then name the file when pushing. The fingerprint allows that value in every file and commit of
the push, not only on that line.

```shell
BETTERLEAKS_IGNORE_FILE=<file> git push
```

A `.betterleaksignore` file in the repository isn't read without that variable. A match on your
email or name can't be kept this way with that command, so change it instead.

## `--no-verify` block

A `PreToolUse` hook blocks a git command in Bash that has `--no-verify`, such as a push or a
commit, so the git hooks can't be skipped that way. Its `if` condition is
`Bash(git * --no-veri*)`, and the script blocks what holds `--no-veri`, so shortened forms of
`--no-verify` are blocked too. `--no-verify-signatures` and its shortened forms pass.

- Missed: `git commit -n`, the shorter forms `git am` accepts such as `--no-ver`, `bash -c '…'`,
  a script, git called by its path, and a git alias that adds the flag.
- Wrongly blocked: a git command that only mentions the flag, such as in a commit message, and
  some commands with `$(…)` or a variable that mention it.

## Hook forwarding

A cloud project thread doesn't run the hooks in a repository's `.claude/settings.json`
([docs](https://code.claude.com/docs/en/claude-projects)). In a cloud session, this forwards
the `Stop` event to each repository's `Stop` command hooks. A hook that exits 2 or returns
`"decision": "block"` sends the agent back to work, and so does a crash while forwarding. A
hook's `systemMessage` is passed back.

The hooks and their settings come from the checked-out branch and run with no trust prompt.
They run at every stop, whether or not anything changed. Matchers and every other hook field
are ignored, and nothing else a hook prints is passed back.

## PR review

`/pr-review [pr-number]` reviews a pull request, or the current branch's, against its base
branch for framework misuse, reinvented functionality, speculative code, poorly structured
code and tests, and comments that narrate code.

It needs `git` and a signed-in GitHub CLI (`gh`). Remotes must name the repository's GitHub
host: SSH host aliases and `ssh.github.com` aren't recognised. `gh` picks the repository
from the `upstream`, `github` or `origin` remote, in that order, so a fork clone needs
`upstream` to find PRs on the parent. For GitHub Enterprise, set `GH_HOST`.

## Development

```shell
# The tests need git.
uv run --no-project --with pytest pytest
```

`evals/` holds the `pr-review` cases. They are billed model runs, and on Linux need
`bubblewrap` and `socat`:

```shell
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet
```
