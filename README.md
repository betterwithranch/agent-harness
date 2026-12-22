# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. It
holds two hook sets: the review gate and the private data check.

## Review gate

Denies `git push` in Bash until `/code-review` and `/pr-review` have each been run in the
session.

### Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

### Requirements

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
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
- When the gate's own hook fails, for example because `python3` is missing or the run
  counts file is corrupt, pushes are denied. So are other git commands that contain
  `push`, such as `git log --grep push`.
- Only `git push` through the Bash tool is gated. A push made another way, such as
  through `bash -c`, a full path to git, an alias or a script, is not caught.

### Resetting the count

Run counts are stored per session in
`${CLAUDE_PLUGIN_DATA}/review-gate/<session_id>.json`. Deleting that file resets them,
which also blocks pushes again until both reviews are run.

## Private data check

Denies `git push` in Bash when a local commit that no remote has holds private data, in a
file or a message, including a file that a later commit deleted.

### What it flags

| Flagged | How it is recognised |
|---|---|
| Your account email | `CLAUDE_CODE_USER_EMAIL` |
| Your account ID | `CLAUDE_CODE_ACCOUNT_UUID` |
| Your organization ID | `CLAUDE_CODE_ORGANIZATION_UUID` |
| Values you choose, such as a customer's name | The `private_values` setting |
| Session transcripts | JSON Lines records with a session ID. `history.jsonl` files under `evals/` are exempt |
| API and private keys | GitHub, Anthropic, OpenAI, AWS, Stripe live and Slack keys, and unencrypted PEM private keys |

The plugin holds none of your values. A denial names the kind and the file, never the
value. Claude Code sets the first three variables in cloud sessions.

Set `private_values` with `/plugin configure agent-harness@betterwithranch`, or set
`CLAUDE_PLUGIN_OPTION_PRIVATE_VALUES`, separated by commas, in a cloud environment.

It scans the session's repository and any the command names with `cd`, `pushd` or `-C`.
A command that both commits and pushes is denied, because the commit can't be scanned
before it exists.

### Limits

- A value whose variable is unset isn't checked, and neither are author addresses.
- Other ways of making a commit or message in the same command as the push, such as
  `merge`, `tag` or `pull`, aren't caught.
- Branch and tag names aren't checked.
- A repository named by a variable or `--git-dir` isn't scanned.
- A commit already on one remote isn't rescanned when pushed to another.
- A push made through `bash -c`, a full path to git, an alias or a script isn't caught,
  and neither is an upload that doesn't use `git push`.

## Development

```shell
uv run --no-project --with pytest pytest
```
