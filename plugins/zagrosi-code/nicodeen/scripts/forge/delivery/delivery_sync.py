"""Read a GitHub PR at a pinned revision and import observations into the local ledger."""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from ..core import child_process, output
from . import delivery


def _get(repository, endpoint, collection=None):
    """Read all pages. Never treat a truncated response or failed request as an empty list."""
    gh = shutil.which("gh")
    if not gh:
        raise ValueError("GitHub refresh needs an authenticated gh installation.")
    path = f"repos/{repository}/{endpoint}"
    if collection is not None:
        path += ("&" if "?" in path else "?") + "per_page=100"
    result = child_process.execute(
        [gh, "api", "--hostname", "github.com", "--method", "GET", "--paginate", "--slurp", path],
        Path(gh).parent, env={"GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1"},
        timeout=60, output_limit=8 * 1024 * 1024,
    )
    if result["returncode"] or result.get("stdout_truncated"):
        raise ValueError(f"Could not read {path}. Check gh authentication, network, rate limits and access.")
    pages = json.loads(result["stdout"])
    if not isinstance(pages, list) or not pages:
        raise ValueError("Expected paginated GitHub data.")
    if collection is None:
        if len(pages) != 1 or not isinstance(pages[0], dict):
            raise ValueError("Expected one GitHub pull request.")
        return pages[0]
    rows, seen = [], set()
    for page in pages:
        items = page[collection] if collection else page
        if not isinstance(items, list):
            raise TypeError("Malformed GitHub result list.")
        for item in items:
            # Overlapping pages can still add up to total_count while omitting a failed job.
            identity = item.get("id") if isinstance(item, dict) else None
            if type(identity) is not int or identity <= 0 or identity in seen:
                raise ValueError("GitHub returned missing, invalid or duplicate IDs. Retry the refresh.")
            seen.add(identity)
            rows.append(item)
    if collection and any(type(page["total_count"]) is not int or page["total_count"] != len(rows) for page in pages):
        raise ValueError("GitHub returned an incomplete or changing collection. Retry the refresh.")
    return rows


def _branch(ref):
    return ref.removeprefix("refs/heads/") if ref.startswith("refs/heads/") else ref.split("/", 3)[3]


def _pull(repo, row, args):
    pr = _get(args.repo, f"pulls/{args.pr}")
    head, base = pr["head"], pr["base"]
    if (pr["number"] != int(args.pr) or type(pr["merged"]) is not bool
            or pr["state"] not in {"open", "closed"} or (pr["merged"] and pr["state"] != "closed")
            or base["repo"]["full_name"].lower() != args.repo.lower()
            or base["ref"] != _branch(row["base_ref"]) or head["ref"] != _branch(row["head_ref"])):
        raise ValueError("The GitHub PR and tracked repository or branch names differ. Check the tracked refs.")
    landing = repo.commit(pr["merge_commit_sha"]) if pr["merged"] else None
    head_sha = repo.commit(head["sha"])
    target = repo.ref(row["base_ref"])
    if landing:
        if not target or not repo.includes(target, landing):
            raise ValueError("Refresh the tracked target ref to include the GitHub landing commit.")
    elif head_sha != repo.ref(row["head_ref"]) or not target or target != base["sha"]:
        raise ValueError("Refresh the tracked head and base refs to match GitHub before syncing.")
    prior = delivery._identity(repo, row)
    if prior["merged_sha"] and (prior["merged_sha"] != landing or prior["head_sha"] != head_sha):
        raise ValueError("This ledger already records a different landing. Verify its identity.")
    return {"head": head_sha, "base": base["sha"], "landing": landing,
            "branch": base["ref"] if landing else head["ref"], "state": "merged" if landing else pr["state"],
            "fork": (head.get("repo") or {}).get("full_name", "").lower() != args.repo.lower()}


def _reviews(args, head):
    latest = {}
    for review in _get(args.repo, f"pulls/{args.pr}/reviews", ""):
        state = review["state"].lower()
        if state in {"approved", "changes_requested", "dismissed"} and review["commit_id"] == head:
            # Deleted accounts have no login. Keep their decisions separate by review ID.
            login = (review.get("user") or {}).get("login") or f"Review #{review['id']}"
            latest[login.lower()] = {"name": login, "outcome": state, "id": review["id"]}
    decisions = {value["outcome"] for value in latest.values()}
    priority = ("changes_requested", "dismissed", "approved")
    return next((value for value in priority if value in decisions), "pending"), list(latest.values())


def _outcome(check):
    if check["status"] != "completed":
        return "pending"
    return {"success": "passed", "neutral": "skipped", "skipped": "skipped"}.get(check["conclusion"], "failed")


def _aggregate(items):
    outcomes = {item["outcome"] for item in items}
    return next((v for v in ("failed", "pending", "skipped", "passed") if v in outcomes), "pending")


def _matches(run, pr, number):
    if run["head_branch"] != pr["branch"]:
        return False
    if run["event"] == "push":
        return bool(pr["landing"] or not pr["fork"])
    if pr["landing"] or run["event"] != "pull_request":
        return False
    return any(link["number"] == number and link["base"]["sha"] == pr["base"]
               and link["head"]["sha"] == pr["head"] for link in run["pull_requests"])


def _ci(args, pr):
    sha = pr["landing"] or pr["head"]
    workflows = _get(args.repo, f"actions/runs?head_sha={sha}", "workflow_runs")
    jobs = _get(args.repo, f"commits/{sha}/check-runs", "check_runs")
    statuses = _get(args.repo, f"commits/{sha}/statuses", "")
    if any(item["head_sha"] != sha for item in workflows + jobs):
        raise ValueError("GitHub returned CI evidence for another commit.")
    # A commit can be both a PR head and a fast-forward landing. Only a push
    # workflow for the actual target can establish that the target ran CI.
    runs = {run["check_suite_id"]: run for run in workflows if _matches(run, pr, int(args.pr))}
    checks, unscoped = [], []
    for job in jobs:
        item = {"name": job["name"], "outcome": _outcome(job), "id": job["id"]}
        if (job.get("check_suite") or {}).get("id") in runs:
            checks.append(item)
        elif (job.get("app") or {}).get("slug") != "github-actions":
            unscoped.append(item)
    # Commit statuses are newest first per context. They can block green but
    # cannot establish a branch-specific success by themselves.
    seen = set()
    for status in statuses:
        if status["context"] not in seen:
            outcome = {"success": "passed", "pending": "pending"}.get(status["state"], "failed")
            unscoped.append({"name": status["context"], "outcome": outcome, "id": status["id"]})
            seen.add(status["context"])
    summaries = [{"name": run["name"], "outcome": _outcome(run), "id": run["id"]} for run in runs.values()]
    evidence = checks + summaries
    if not checks:
        evidence.append({"outcome": "pending"})
    return _aggregate(evidence + unscoped), checks, summaries, unscoped


def _sync(args):
    if (not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", args.repo)
            or args.repo.split("/")[1] in {".", ".."} or not re.fullmatch(r"[1-9][0-9]{0,18}", args.pr)):
        raise ValueError("Supply a GitHub OWNER/REPOSITORY and a tracked positive PR number.")
    repo = delivery.Repository(args.target_dir)
    prior = delivery._read(repo.ledger)[args.pr]
    if prior.get("github_repository", args.repo.lower()) != args.repo.lower():
        raise ValueError("This PR is already bound to another GitHub repository.")
    pr = _pull(repo, prior, args)
    review, reviewers = _reviews(args, pr["head"])
    ci, checks, workflows, unscoped = _ci(args, pr)
    if _pull(delivery.Repository(args.target_dir), prior, args) != pr:
        raise ValueError("GitHub revisions changed during refresh. Retry.")

    url = f"https://github.com/{args.repo}/pull/{args.pr}"
    sha = pr["landing"] or pr["head"]
    env = args.environment.strip() if args.environment else None
    with delivery.edit_ledger(repo.ledger) as prs:
        row = prs[args.pr]
        if row != prior:
            raise ValueError("The delivery record changed during refresh. Retry.")
        repo = delivery.Repository(args.target_dir)
        if not pr["landing"] and (repo.ref(row["head_ref"]) != sha or repo.ref(row["base_ref"]) != pr["base"]):
            raise ValueError("Local refs changed during refresh. Retry.")
        row["github_repository"] = args.repo.lower()

        def observe(stage, outcome, commit, source, **fields):
            params = {
                "delivery_action": "observe", "pr": args.pr, "stage": stage, "outcome": outcome,
                "sha": commit, "source": source, "actor": "GitHub", "observed_at": None, "name": None,
                "environment": None, "ref": None, "head_sha": None, "base_sha": None, **fields,
            }
            delivery._change(repo, prs, argparse.Namespace(**params))
            return row["observations"][-1]

        merge = observe("merge", pr["state"], sha, url, head_sha=pr["head"])
        base = merge["basis"]["base_sha"] if pr["landing"] else pr["base"]
        observe("review", review, pr["head"], url + "/reviews", base_sha=base)["reviewers"] = reviewers
        evidence = {"ref": row["base_ref"] if pr["landing"] else row["head_ref"],
                    "base_sha": None if pr["landing"] else base}
        source = f"https://github.com/{args.repo}/commit/{sha}/checks"
        observe("ci", ci, sha, source, **evidence).update(checks=checks, workflows=workflows, unscoped=unscoped)
        for name in row.get("required_ci", []):
            matching = [item for item in checks if item["name"] == name]
            observe("ci", _aggregate(matching), sha, source, name=name, **evidence)["checks"] = matching
        return delivery._report(repo, prs, args.pr, env, False)


def run(args):
    try:
        result = _sync(args)
    except (KeyError, IndexError, TypeError, AttributeError, RecursionError):
        result = {"success": False, "error": "Unknown PR, incomplete ledger or malformed GitHub response."}
    except (OSError, ValueError) as exc:
        result = {"success": False, "error": str(exc)}
    if not result["success"]:
        return output.print_json(result, 1)
    from . import delivery_summary
    return output.print_json(result, text=lambda report: [delivery_summary.markdown(report)])
