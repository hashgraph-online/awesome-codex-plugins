"""Read-only GitHub protocol tests against the real local delivery ledger."""
import json
import shutil

import pytest
import test_delivery
from forge_test_helpers import load_zagrosi_module
from test_delivery import commit, git, observe

stack = test_delivery.stack

REMOTE = "org/example"


def workflow(sha, branch="parent", suite=5, conclusion="success"):
    return {"id": 100 + suite, "check_suite_id": suite, "head_sha": sha, "head_branch": branch,
            "event": "push", "name": "CI", "status": "completed" if conclusion else "in_progress",
            "conclusion": conclusion}


def job(sha, name="Windows", conclusion="success", suite=5, job_id=205):
    return {"id": job_id, "name": name, "head_sha": sha, "check_suite": {"id": suite},
            "status": "completed" if conclusion else "queued", "conclusion": conclusion,
            "app": {"slug": "github-actions"}}


@pytest.fixture
def github(stack, monkeypatch, capsys, tmp_path):
    repo, _, base, head, *_ = stack
    pr = {"number": 1, "merged": False, "state": "open", "merge_commit_sha": "0" * 40,
          "head": {"ref": "parent", "sha": head, "repo": {"full_name": REMOTE}},
          "base": {"ref": "main", "sha": base, "repo": {"full_name": REMOTE}}}
    data = {"pulls/1": [pr], "pulls/1/reviews": [[]],
            f"actions/runs?head_sha={head}": [{"total_count": 1, "workflow_runs": [workflow(head)]}],
            f"commits/{head}/check-runs": [{"total_count": 1, "check_runs": [job(head)]}],
            f"commits/{head}/statuses": [[]]}
    forge = load_zagrosi_module()
    gh = str(tmp_path / "gh")
    which = shutil.which
    monkeypatch.setattr(shutil, "which", lambda name: gh if name == "gh" else which(name))

    def execute(argv, cwd, **kw):
        assert argv[0] == gh and argv[1] == "api"
        assert argv[argv.index("--method") + 1] == "GET"
        assert argv[argv.index("--hostname") + 1] == "github.com"
        assert "--paginate" in argv and "--slurp" in argv
        endpoint = next(value for value in argv if value.startswith("repos/org/example/"))
        key = endpoint.removeprefix("repos/org/example/").split("?per_page=")[0].split("&per_page=")[0]
        value = data[key]
        if value is None:
            return {"returncode": 1, "stderr": "private diagnostic", "stdout": ""}
        return {"returncode": 0, "stdout": json.dumps(value() if callable(value) else value)}

    monkeypatch.setattr(forge.child_process, "execute", execute)

    def sync(*extra, ok=True, remote=REMOTE):
        code = forge.entrypoint.main(["delivery", "sync", "--target-dir", str(repo),
                                      "--pr", "1", "--repo", remote, *extra])
        result = json.loads(capsys.readouterr().out)
        assert (code == 0) is ok, result
        return result["prs"]["1"] if ok else result

    return sync, data, pr


def test_paginated_dismissal_and_pending_windows_replace_earlier_green(stack, github):
    repo, call, base, head, *_ = stack
    sync, data, _pr = github
    approval = {"id": 1, "state": "APPROVED", "user": {"login": "reviewer"}, "commit_id": head}
    data["pulls/1/reviews"] = [[approval]]
    assert sync()["stages"]["review"]["outcome"] == "approved"
    assert call("status")["prs"]["1"]["stages"]["ci"]["outcome"] == "passed"
    data["pulls/1/reviews"] = [[dict(approval, commit_id=base)], [dict(approval, id=2, state="DISMISSED")]]
    data[f"commits/{head}/check-runs"] = [
        {"total_count": 2, "check_runs": [job(head, "Linux", job_id=206)]},
        {"total_count": 2, "check_runs": [job(head, conclusion=None)]},
    ]
    row = sync()
    assert row["merged_sha"] is None
    assert row["stages"]["review"]["outcome"] == "dismissed"
    assert row["stages"]["merge"]["outcome"] == "open"
    ci = row["stages"]["ci"]
    assert ci["outcome"] == "pending"
    assert {c["name"]: c["outcome"] for c in ci["checks"]} == {"Linux": "passed", "Windows": "pending"}
    assert call("status")["prs"]["1"]["stages"]["ci"] == ci
    assert git(repo, "rev-parse", "parent") == head


def test_deleted_reviewer_cannot_hide_a_request_for_changes(stack, github):
    _, _, _, head, *_ = stack
    sync, data, _ = github
    data["pulls/1/reviews"] = [[
        {"id": 1, "state": "CHANGES_REQUESTED", "user": None, "commit_id": head},
        {"id": 2, "state": "APPROVED", "user": {"login": "alex"}, "commit_id": head},
    ]]
    review = sync()["stages"]["review"]
    assert review["outcome"] == "changes_requested"
    assert {item["id"] for item in review["reviewers"]} == {1, 2}


def test_overlapping_pages_and_invalid_ids_do_not_replace_prior_evidence(stack, github):
    repo, _, _, head, *_ = stack
    sync, data, _ = github
    key = f"commits/{head}/check-runs"
    data[key] = [{"total_count": 1, "check_runs": [job(head, conclusion="failure")]}]
    assert sync()["stages"]["ci"]["outcome"] == "failed"
    ledger = repo / ".git/forge-delivery.json"
    original = ledger.read_bytes()
    for repeated in (205, None, True, "205", 0, -1):
        second = job(head, "Linux", job_id=repeated)
        if repeated is None:
            del second["id"]
        data[key] = [{"total_count": 2, "check_runs": [job(head)]},
                     {"total_count": 2, "check_runs": [second]}]
        assert sync(ok=False)["error"]
        assert ledger.read_bytes() == original


def test_only_exact_landing_and_target_branch_ci_count_after_squash(stack, github):
    repo, call, _base, head, *_ = stack
    sync, data, pr = github
    sync()
    git(repo, "checkout", "main")
    git(repo, "merge", "--squash", "parent")
    git(repo, "commit", "-m", "squashed")
    landing = git(repo, "rev-parse", "HEAD")
    commit(repo, "later")
    git(repo, "branch", "-D", "parent")
    pr.update(merged=True, state="closed", merge_commit_sha=landing)
    actions = [{"total_count": 1, "workflow_runs": [workflow(landing)]}]
    data[f"actions/runs?head_sha={landing}"] = actions
    data[f"commits/{landing}/check-runs"] = [{"total_count": 1, "check_runs": [job(landing)]}]
    data[f"commits/{landing}/statuses"] = [[]]
    row = sync()
    assert row["merged_sha"] == landing and row["head_sha"] == head
    assert row["stages"]["ci"]["outcome"] == "pending"
    observe(call, "1", "deploy", "skipped", landing, "--environment", "production")
    actions[0]["workflow_runs"] = [workflow(landing, "main")]
    stages = sync("--environment", "production")["stages"]
    assert stages["ci"]["outcome"] == "passed" and stages["ci"]["sha"] == landing
    assert stages["deploy"]["outcome"] == "skipped"
    assert stages["acceptance"]["outcome"] == stages["live"]["outcome"] == "unknown"
    assert call("status")["prs"]["1"]["stages"]["merge"]["outcome"] == "merged"


def test_named_checks_absent_jobs_and_older_reviews_never_inherit_a_pass(stack, github):
    _repo, call, base, head, *_ = stack
    sync, data, _pr = github
    call("require", "--stage", "ci", "--pr", "1", "--name", "Windows")
    assert sync()["stages"]["ci"]["outcome"] == "passed"
    data[f"commits/{head}/check-runs"] = [{"total_count": 1, "check_runs": [job(head, "Linux")]}]
    data["pulls/1/reviews"] = [[{"id": 2, "state": "APPROVED", "user": {"login": "r"}, "commit_id": base}]]
    stages = sync()["stages"]
    assert stages["review"]["outcome"] == "pending"
    assert stages["ci"]["requirements"]["Windows"]["outcome"] == "pending"
    call("require", "--stage", "ci", "--pr", "1", "--clear")
    data[f"commits/{head}/statuses"] = [[{"id": 10, "context": "external", "state": "failure"},
                                         {"id": 4, "context": "external", "state": "success"}]]
    assert sync()["stages"]["ci"]["outcome"] == "failed"


def test_nonmatching_or_partial_api_results_leave_ledger_untouched(stack, github):
    repo, _call, _base, head, child, _ = stack
    sync, data, pr = github
    before = (repo / ".git/forge-delivery.json").read_bytes()
    assert sync(remote="../example", ok=False)["error"]
    assert sync(remote="org/example?token", ok=False)["error"]
    pr["head"]["sha"] = child
    assert sync(ok=False)["error"]
    pr["head"]["sha"] = head
    data[f"commits/{head}/check-runs"] = None
    assert "private diagnostic" not in sync(ok=False)["error"]
    data[f"commits/{head}/check-runs"] = [{"total_count": 2, "check_runs": [job(head)]}]
    assert sync(ok=False)["error"]
    data[f"commits/{head}/check-runs"] = [{"total_count": 1, "check_runs": [job(child)]}]
    assert sync(ok=False)["error"]
    data[f"commits/{head}/check-runs"] = [{"total_count": 1, "check_runs": [job(head)]}]
    replies = iter([[pr], [{**pr, "head": {**pr["head"], "sha": child}}]])
    data["pulls/1"] = lambda: next(replies)
    assert sync(ok=False)["error"]
    assert (repo / ".git/forge-delivery.json").read_bytes() == before


def test_pr_check_for_another_base_is_not_current_and_failed_runs_block(stack, github):
    repo, call, base, head, child, _ = stack
    sync, data, _pr = github
    run = data[f"actions/runs?head_sha={head}"][0]["workflow_runs"][0]
    run.update(event="pull_request", pull_requests=[{"number": 1, "head": {"sha": head}, "base": {"sha": child}}])
    assert sync()["stages"]["ci"]["outcome"] == "pending"
    run["pull_requests"][0]["base"]["sha"] = base
    run["conclusion"] = "failure"
    assert sync()["stages"]["ci"]["outcome"] == "failed"
    run["conclusion"] = "success"
    assert sync()["stages"]["ci"]["outcome"] == "passed"
    assert sync(remote="org/other", ok=False)["error"]
    git(repo, "branch", "-f", "parent", child)
    assert call("status")["prs"]["1"]["stages"]["ci"]["outcome"] == "stale"
