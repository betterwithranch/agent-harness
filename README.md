# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects. Its hooks
can block prompts, pushes and git commands, and it writes a rules file to your user
configuration.

## Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

## What's in it

```shell
claude plugin details agent-harness
```

That lists the skills and hook events. Behavior and limits are in [`docs/`](docs/).

## Requirements

Every prompt is checked for git, Betterleaks and the registration of the push hooks. It is
blocked with one message naming everything missing, or if the check itself fails.

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- git 2.54 or later. With an older git, every prompt is blocked until git is upgraded and a
  new session starts.
- The `code-review`, `pr-review` and `simplify` skills available in the session.
- [Betterleaks](https://github.com/betterleaks/betterleaks) on `PATH`, for the outgoing commit
  check.
  In a cloud environment's setup script, `pip install betterleaks-cli`. On a Mac,
  `brew install betterleaks`.

## Development

```shell
uv run --no-project --with pytest pytest
```
