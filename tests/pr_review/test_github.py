import github as queries


def test_branch_names_are_escaped_in_the_query(github):
    endpoint = "repos/{owner}/{repo}/pulls?head=me:fix%261&state=open"
    github.responses[endpoint] = []
    github.publish()

    assert queries.open_pull_request("me", "fix&1") is None


def test_a_pr_without_a_body_has_an_empty_description():
    data = {"number": 1, "base": {"ref": "main"}, "title": "T", "body": None}

    assert queries.PullRequest.from_api(data).description == ""
