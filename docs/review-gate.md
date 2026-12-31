# Review gate

A git `pre-push` hook blocks a push until the session's runs of the required skills cover the
tip of each branch or tag being pushed. A tip needs no run of its own when a tracking branch of
the remote being pushed to already has it, or another pushed tip contains it. A push by URL has
no tracking branches.
At session start the plugin adds the hook to the git configuration of the session's shell
commands, through `GIT_CONFIG_*` variables, so no git config file is changed. In a session
where that did not happen, such as when the plugin was installed after the session started,
every prompt is blocked until `/clear` or a new session.

`code-review` must have seen the files being pushed. `pr-review` and `simplify` run once for
the work since the last push.

Each time a required skill runs, Claude is told what to fix:

- `code-review`: the findings it marks important, and any unmarked bug.
- `pr-review`: every rule break.
- `simplify`: what it applies itself.

Every finding left unfixed is reported to you as skipped, with the reason. Rounds of
`code-review` end when one changes no file.

## Configuration

The [required skills](../README.md#requirements), and which of them run once, are constants in
`src/review_policy/`.

## Behavior and limits

- A `code-review` run counts for the files in the session's working directory when the skill is
  tracked, committed or not. Committing exactly those files, or rewording a commit, needs no
  new run. Changing a file does, including by a fix or a merge.
- A `pr-review` or `simplify` run counts for the unpushed work on top of the pushed commit it
  starts from. Later commits, fixes, merges and amends of unpushed commits keep it. A push, a
  rebase onto newer commits, or rewriting a pushed commit needs another run. Two branches
  started from the same pushed commit share it. A run with no unpushed or uncommitted work
  counts for nothing.
- A run early in the work counts for everything added before the push. Fixes made after a
  `pr-review` run are not checked against `pr-review`'s rules again.
- A push by URL updates no tracking branch, so a `pr-review` or `simplify` run keeps counting
  after it.
- Untracked files that git doesn't ignore are part of what a run saw. To leave one out of the
  commit, `git stash -u` it, remove it, or list it in `.git/info/exclude`, and run
  `code-review` again.
- A run counts for nothing where git can't snapshot the files, such as outside a checkout or
  in a directory that holds several repositories. `cd` into the checkout being pushed first.
- Commit changes inside a submodule before the run. The snapshot holds only its commit.
- The snapshot writes changed and untracked files into the repository's object database,
  where git prunes them later. They aren't pushed.
- A run given a branch, PR or path to review still counts for the checkout's work, as above.
- A skill that is tracked after it finishes, such as `code-review`, also counts for the edits
  it made.
- A skill counts as run when it is invoked. Nothing checks that its findings were fixed or
  reported.
- A push to a local directory, or one made by a test suite, is checked like any other.
- A command that drops or overwrites the `GIT_CONFIG_*` variables pushes unchecked.
- The git version is read with the hook's `PATH`. A shell that finds an older git pushes
  unchecked.
- Disabling the plugin needs a new session.
