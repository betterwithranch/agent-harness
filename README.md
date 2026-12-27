# agent-harness

A Claude Code plugin of hooks and skills that steer coding agents across projects.

## Install

```shell
claude plugin marketplace add betterwithranch/agent-harness
claude plugin install agent-harness@betterwithranch
```

## What's in it

To list the plugin's skills and the events its hooks run on:

```shell
claude plugin details agent-harness
```

[`docs/`](docs/) describes what they do and what they miss.

## Requirements

- Claude Code 2.1.295 or later.
- `python3` 3.10 or later on `PATH`.
- git 2.54 or later.
- The `code-review`, `pr-review` and `simplify` skills available in your session.
- [Betterleaks](https://github.com/betterleaks/betterleaks) on `PATH`. On a Mac, run
  `brew install betterleaks`. In a cloud environment, add `pip install betterleaks-cli` to
  its setup script.

Each time you send a prompt, the plugin checks your git version, that Betterleaks is installed
and that its push checks are set up in the session. If something is
missing, or the check can't run, it blocks the prompt and says why. If you install the plugin
during a session, run `/clear` or start a new session to set up the push checks.

## Development

```shell
uv run --no-project --with pytest pytest
```
