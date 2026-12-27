# `--no-verify` block

Git hooks are checks that git runs before actions such as a commit or a push, and
`--no-verify` skips them. The plugin stops Claude from using it: a command such as
`git commit --no-verify` or `git push --no-verify` is blocked before it runs, and Claude is
told to run it without the flag. Shortened forms such as `--no-veri` are blocked too.
`--no-verify-signatures`, a different flag, is allowed.

## What gets through

The block reads the command's text, so it misses:

- `git commit -n`, the short form of the flag
- abbreviations shorter than `--no-veri` that `git am` accepts, such as `--no-ver`
- a command run through `bash -c '…'` or a script
- git called by its path, such as `/usr/bin/git`
- a git alias that adds the flag

## What is blocked by mistake

Mentioning the flag can be enough to block a git command, for example in a commit message or
in some commands that use `$(…)` or a variable.
