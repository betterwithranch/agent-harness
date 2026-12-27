# PR review

The `pr-review` skill has Claude review the changes on your branch, or in a GitHub pull request,
before someone else does. It looks for five kinds of problem:

- a framework used the wrong way
- new code that does what the project or one of its dependencies already does
- comments that repeat the code or make up for unclear names, and code that could be simpler
- code that nothing uses yet
- code or tests that are badly organized, such as one function doing several jobs or tests that
  repeat each other

Each finding names the problem and the change to make, usually at a file and line. Problems that
involve several files come first.

## Run a review

Ask Claude to review your branch or pull request, or type the command:

```text
/agent-harness:pr-review
/agent-harness:pr-review 123
```

You need `git` and the GitHub CLI (`gh`), signed in.

## What gets reviewed

| You run it | Claude reviews | The report warns you about |
| --- | --- | --- |
| without a number | the commits on your current branch, pushed or not | uncommitted changes, and commits on the pull request that you don't have |
| with a pull request number | that pull request as it is on GitHub | uncommitted changes, and, if you're on its branch, commits you haven't pushed |

Without a number, your branch is compared with the base branch of its open pull request. If none
is found, it's compared with the repository's default branch, and the report says so.

The review doesn't change your files or branches. It does download the latest commits from
GitHub, and the full history if your clone is shallow.

## If your pull request isn't found

Run the command again with the pull request's number. This can happen when:

- the branch has a different name on GitHub than on your machine
- you pushed to a fork without `git push -u`
- the branch has more than one open pull request

Also check these:

- **Forks:** name the original repository's remote `upstream`. Without it, only pull requests
  opened on your fork are found.
- **SSH:** remote URLs must use GitHub's own host name. SSH host aliases and `ssh.github.com`
  don't work.
- **GitHub Enterprise:** set `GH_HOST` to your server's host name.

## Test changes to the skill

This section is for people changing the plugin. The skill's test cases are the `review-*` and
`trigger-*` folders in [`evals/`](../evals). Running them makes billed model calls, and on Linux
needs `bubblewrap` and `socat`. From the repository root:

```shell
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet --case 'review-*'
claude plugin eval . --scaffold --allow-tools Bash --judge-model sonnet --case 'trigger-*'
```

These cases don't test how the skill finds a pull request and downloads its changes, because
their sample repositories aren't on GitHub. The `pytest` tests cover that code with `git` and
`gh` replaced by mocks.
