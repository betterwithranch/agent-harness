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
| Your account email, account ID and organization ID | `CLAUDE_CODE_USER_EMAIL`, `CLAUDE_CODE_ACCOUNT_UUID`, `CLAUDE_CODE_ORGANIZATION_UUID` |
| Values you choose, such as a customer's name | The `private_values` setting |
| Session transcripts | JSON Lines records with a UUID session ID. `history.jsonl` files under `evals/` are exempt |

A refusal names the kind and the file, never the value.

### Review gate

Stops a push until `/code-review` and `/pr-review` have each been run in the session.

### Bypass check

A `PreToolUse` hook denies a `git push` command in Bash that uses `--no-verify`, changes
`GIT_CONFIG` variables, `hook.` settings or `core.hooksPath`, clears the environment, runs as
another user (`sudo`), runs git by its path or calls `send-pack`. It denies every `git push` in a session where the checks weren't set up, because git would push
unchecked. If the hook itself fails to run, every Bash command is denied.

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

For a claude.ai cloud environment (Ubuntu 24.04), paste the commands from
[`scripts/install-prerequisites.sh`](scripts/install-prerequisites.sh) into its setup script.

### Configuration

Set these with `/plugin configure agent-harness@betterwithranch`:

- `required_skills`: the skills that must run before a push. Defaults to `code-review` and
  `pr-review`.
- `max_runs`: the number of runs after which Claude is told to stop running a skill.
  Defaults to 3.
- `private_values`: further values that a push must not contain. In a cloud environment you
  can instead set `CLAUDE_PLUGIN_OPTION_PRIVATE_VALUES`, separated by commas.

### Behavior and limits

- A skill counts as run when it is invoked. The gate doesn't check whether its findings
  were fixed.
- `max_runs` is advisory. From that run on, Claude is told not to run the skill again,
  but further runs aren't blocked.

The push checks are not a security boundary:

- A command that means to skip a git hook can find a way the bypass check doesn't name, such
  as a script that clears the environment.
- A push that doesn't go through this git configuration isn't checked: one made through an
  API, by a tool that isn't run from Bash, or by another git library.
- The scan reads whole new files and messages, so your email in a `LICENSE` you edit, or in a
  `Signed-off-by` line, stops the push.
- The bypass check reads the command text, so it also denies a harmless command that pairs a
  push with, say, `git commit --no-verify`. Run the push on its own.
- A private value can't contain a comma.
- A failed `git ls-remote` or `git fetch` is reported by its exit status only, because git's own
  message can hold the remote's credentials.
- A repository's own `pre-push` hook still runs when these checks refuse a push. With Git LFS,
  that hook uploads the large files anyway.
- The content of Git LFS files isn't scanned, only the pointer git holds.
- A push that only deletes a branch or tag needs no review.
- Before scanning, the hook fetches any branch or tag of the destination that the clone lacks.
- The scan covers what the destination's branches and tags don't already hold. A value whose variable is unset
  isn't checked, and neither are author addresses.
- UTF-16 and UTF-32 are read, and archives are opened. Other encodings, and Betterleaks rules
  that depend on a file's name, find nothing.
- A transcript is recognised by a UUID session ID.
- Settings changed during a session apply from the next session.
- A first push of a large repository holds every new object in memory.
- The plugin keeps your settings, private values included, in
  `${CLAUDE_PLUGIN_DATA}/push-checks/<session_id>.json`, readable only by you and not deleted.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also stops pushes again until both reviews are run.

## Development

The tests need git 2.54 or later, and `betterleaks` and `ssh-keygen` on `PATH`.

```shell
uv run --no-project --with pytest pytest
```
