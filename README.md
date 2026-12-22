# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds two checks that git runs before a push from a Claude session: a private data scan, then
the review gate.

## Push checks

At the start of a session the plugin adds a `pre-push` hook to the git configuration of the
session's shell commands, through `GIT_CONFIG_*` variables. No repository or git config file
is changed, a repository's own hooks still run, and a push from your own terminal isn't
checked. Git runs the hook however the push is written.

A push to a local directory or a `file://` URL publishes nothing and isn't checked.

### Private data scan

Stops a push when something it would publish holds private data: a new file, including one
that a later commit deletes, a file name, a commit or tag message, or a branch or tag name.

| Flagged | How it is recognised |
|---|---|
| API keys, tokens and private keys | [Betterleaks](https://github.com/betterleaks/betterleaks) rules. Allow markers such as `gitleaks:allow` are ignored |
| Your account email | `CLAUDE_CODE_USER_EMAIL` |
| Values you choose, such as a customer's name | `AGENT_HARNESS_PRIVATE_VALUES`, separated by commas |

A refusal names the kind and the file, never the value.

### Review gate

Stops a push until `/code-review` and `/pr-review` have each been run in the session.

### Bypass check

A `PreToolUse` hook denies a `git push` in Bash that has `--no-verify`, which would skip both
checks. Text in quotes, such as `-m "…"`, doesn't count. A comment or here-document that spells
out such a push may be denied.

### Setup

In a session where the checks weren't set up, git would push unchecked, so a `PreToolUse` hook
denies every command that mentions `push` or `send-pack`, or runs `gh` with `create` or `new`,
and says how to fix it. That includes harmless ones such as `grep push`. If the hook itself fails
to run, every Bash command is denied.

With git older than 2.54, the session is set up to refuse every push instead. That setting,
`core.hooksPath`, also stops repositories' own git hooks from running until git is upgraded.
Without Betterleaks, the push is refused when the hook runs.

In either case you are told what is missing and how to fix it, when the session starts and when a
push is refused: the plugin sends a `systemMessage` and asks Claude to pass it on. Whether the
`systemMessage` itself shows in claude.ai cloud sessions hasn't been confirmed.

### Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

### Requirements

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- git 2.54 or later.
- `betterleaks` 2.0 or later on `PATH`.
- The `code-review` and `pr-review` skills available in the session.

On a Mac, `brew install betterleaks`. For a claude.ai cloud environment (Ubuntu 24.04), paste the commands from
[`scripts/install-prerequisites.sh`](scripts/install-prerequisites.sh) into its setup script.

### Configuration

Set these with `/plugin configure agent-harness@betterwithranch`:

- `required_skills`: the skills that must run before a push. Defaults to `code-review` and
  `pr-review`.
- `max_runs`: the number of runs after which Claude is told to stop running a skill.
  Defaults to 3.

### Your private values

List values a push must not contain in `AGENT_HARNESS_PRIVATE_VALUES`, separated by commas. It is
an environment variable rather than a plugin setting so that the plugin never writes it to disk.

- claude.ai cloud environment: add it to the environment's variables, then start a new session.
- Mac or Linux: add `export AGENT_HARNESS_PRIVATE_VALUES="Acme Widgets,other value"` to
  `~/.zshrc` or `~/.bashrc`, then start Claude Code from a new shell.

The account email is read from `CLAUDE_CODE_USER_EMAIL`. Claude Code cloud sessions set it. Whether
a local install does hasn't been confirmed; if yours doesn't, list your email above.

### Behavior and limits

- A skill counts as run when it is invoked. The gate doesn't check whether its findings
  were fixed.
- `max_runs` is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.

The push checks are not a security boundary:

- The bypass check names only an unquoted `--no-verify`. It misses one inside `bash -c '…'`, one
  captured inside double quotes such as `"$(git push …)"`, or one after a pipe in backticks or a
  `>|`. A command can also skip the checks in other ways, such as `git send-pack`, running as
  another user with `sudo`, clearing the environment, or `-c hook.agent-harness.enabled=false`.
- A push that doesn't go through this git configuration isn't checked: one made through an
  API, by a tool that isn't run from Bash, or by another git library.
- The scan reads whole new files and messages, so your email in a `LICENSE` you edit, or in a
  `Signed-off-by` line, stops the push.
- If an older git comes before 2.54 on a command's `PATH` after the session starts, that push
  isn't checked.
- A private value can't contain a comma.
- A failed `git ls-remote` or `git fetch` is reported by its exit status only, because git's own
  message can hold the remote's credentials.
- A repository's own `pre-push` hook still runs when these checks refuse a push. With Git LFS,
  that hook uploads the large files anyway.
- The content of Git LFS files isn't scanned, only the pointer git holds.
- A push that only deletes a branch or tag needs no review.
- Before scanning, the hook fetches any branch or tag of the destination that the clone lacks.
- The scan covers what the destination's branches and tags don't already hold. A value whose
  variable is unset isn't checked, and neither are author names or addresses.
- UTF-16 and UTF-32 are read, and zip, tar, gzip, bzip2 and xz archives are opened, including
  Office files. Other encodings and formats, and Betterleaks rules that depend on a file's name,
  find nothing.
- A secret longer than 5,000 bytes, other than a private key, can be missed.
- A UUID is never treated as a key, so a provider's key in that form, such as Heroku's or Snyk's,
  isn't caught.
- Session transcripts aren't recognised as such. One is refused only for a key or a private value
  in it.
- Git older than 2.9 has no `core.hooksPath`, so pushes aren't refused there.
- Settings changed during a session reach the push check at the next command that mentions a
  push.
- A first push of a large repository holds every new object in memory. A check that runs out of
  memory, on such a push or on a huge compressed file, refuses the push.
- The plugin writes none of your private values to disk, and no copy of what is pushed.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also stops pushes again until both reviews are run.

## Development

The tests need git 2.54 or later, and `betterleaks` and `ssh-keygen` on `PATH`.

```shell
uv run --no-project --with pytest pytest
```
