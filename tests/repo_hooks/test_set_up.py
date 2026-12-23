from repo_hooks import CommandHook, HookOutcome, SetUp, SetUpRecord


def test_only_a_hook_that_has_not_succeeded_runs_again(tmp_path):
    record = SetUpRecord(tmp_path, "a-session", tmp_path / "app")
    hooks = [CommandHook("ok"), CommandHook("bad")]
    results = {"ok": HookOutcome(), "bad": HookOutcome("bad: no", succeeded=False)}
    ran = []

    def run(hook):
        ran.append(hook.command)
        return results[hook.command]

    SetUp(record).outcomes(hooks, run)
    again = SetUp(record).outcomes(hooks, run)

    assert ran == ["ok", "bad", "bad"]
    assert again == [HookOutcome.failure("bad: no")]
