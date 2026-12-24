# `--no-verify` block

A `PreToolUse` hook blocks a git command in Bash that has `--no-verify`, such as a push or a
commit, so the git hooks can't be skipped that way. Its `if` condition is
`Bash(git * --no-veri*)`, and the script blocks what holds `--no-veri`, so shortened forms of
`--no-verify` are blocked too. `--no-verify-signatures` and its shortened forms pass.

- Missed: `git commit -n`, the shorter forms `git am` accepts such as `--no-ver`, `bash -c '…'`,
  a script, git called by its path, and a git alias that adds the flag.
- Wrongly blocked: a git command that only mentions the flag, such as in a commit message, and
  some commands with `$(…)` or a variable that mention it.
