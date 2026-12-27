# Outgoing commit check

The outgoing commit check blocks a push from a session if the commits being pushed contain:

- a secret, such as an API key, in any repository
- your account email or full name, unless the repository is private

[Betterleaks](https://github.com/betterleaks/betterleaks) does the search, with its default
rules for secrets. It has to be [installed](../README.md#requirements): without it, every
prompt is blocked, and so is any push with new commits.

## If your push is blocked

Change the line so it no longer matches, and rewrite the commit that added it: use
`git commit --amend` for the last commit, or `git rebase -i` for an earlier one. Removing the
line in a later commit doesn't help, because every commit being pushed is checked.

### If the match isn't really a secret

1. List the findings in your unpushed commits:

   ```shell
   betterleaks git . --revision=origin/main..HEAD --include=merges,commit-messages \
     --no-allow-signatures --redact --jsonl -o -
   ```

2. Each line of the output is one finding. Copy the `finding.match.fingerprint` value of the
   one you want to keep into a file.
3. Name that file when you push:

   ```shell
   BETTERLEAKS_IGNORE_FILE=<file> git push
   ```

The fingerprint allows that value in every file and commit of the push, not only on that line.
A `.betterleaksignore` file in the repository is read only if you name it this way, and a
`betterleaks:allow` or `gitleaks:allow` comment does nothing.

These steps don't work for a match on your email or name, so change those instead.

## Which commits and files are checked

- The commits checked are the ones that aren't on any branch of the remote you're pushing to,
  as of your last fetch. A push to a URL instead of a named remote checks the whole history
  being pushed.
- For a merge commit, the check covers what the merged branch brings in.

These aren't checked:

- commit authors and committers
- annotated tag messages
- binary files
- the new name of a file that was renamed and not otherwise changed
- files that Betterleaks' default rules skip, such as lockfiles, `go.sum`, `node_modules` and
  images

## Where your email and name come from

The email is the one on your Claude Code account (`CLAUDE_CODE_USER_EMAIL`). The name is the
one on your GitHub profile, read with `gh`. If either can't be read, it isn't checked, so
without `gh` your name isn't checked.

The check asks `gh` whether the repository is private. `gh` can't answer if it isn't installed,
the repository isn't on GitHub or the remote is a local path. The repository is then treated as
public, and your email and name are checked if they can be read.

## Getting around it

As with the [review gate](review-gate.md), a command that removes or overwrites the
`GIT_CONFIG_*` environment variables, or that runs a git older than 2.54, pushes unchecked. The
[`--no-verify` block](no-verify-block.md) stops Claude from skipping the check with that flag,
but [not in every command form](no-verify-block.md#what-gets-through).

To turn the check off, disable the plugin and start a new session.
