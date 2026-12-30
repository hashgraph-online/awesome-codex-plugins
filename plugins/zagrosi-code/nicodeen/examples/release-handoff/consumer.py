"""Check two green branches together, then send the result between local task sessions."""
import json
import sys
import tempfile
from pathlib import Path

from run import git, nicodeen


def commit(repo, path, body):
    (repo / path).write_text(body, encoding="utf-8")
    git(repo, "add", path)
    git(repo, "-c", "user.email=review@example.invalid", "-c", "user.name=Reviewer",
        "commit", "-qm", "update " + path)
    return git(repo, "rev-parse", "HEAD")


def projects(directory):
    remote = directory / "origin.git"
    api, ui = directory / "api", directory / "ui"
    git(directory, "init", "--bare", "-b", "main", str(remote))
    git(directory, "clone", str(remote), str(api))
    commit(api, "api.py", "row = {'label': 'Ada', 'name': 'Ada'}\n")
    commit(api, "page.py", "from api import row\nassert row['name'] == 'Ada'\n")
    nicodeen(api, "team", "init", "--name", "API")
    git(api, "add", ".nicodeen/team.json")
    commit(api, "README.md", "Example\n")
    git(api, "push", "origin", "main")
    git(directory, "clone", str(remote), str(ui))
    nicodeen(ui, "team", "join", "--name", "UI")
    git(api, "switch", "-c", "provider")
    git(ui, "switch", "-c", "consumer")
    return api, ui


def actor(project, task, path):
    row = nicodeen(project, "team", "start", "--task", task, "--path", path)["session"]
    return row, ["--session", row["id"], "--generation", row["generation"]]


def rehearse(api, *prs, expected=0):
    selection = [arg for pr in prs for arg in ("--pr", pr)]
    return nicodeen(api, "delivery", "rehearse", "--base-ref", "refs/heads/main", *selection,
                    "--", sys.executable, "page.py", expected=expected)


def demo(directory):
    api, ui = projects(directory)
    _, sender = actor(api, "Change contract", "api.py")
    peer, recipient = actor(ui, "Check page", "page.py")
    before = nicodeen(api, "impact", "--file", "api.py", "--symbol", "row")
    if not any(c["path"] == "page.py" and c["peers"] and c["peers"][0]["id"] == peer["id"]
               for c in before["callers"]):
        raise RuntimeError("Missed the reservation on the page.")
    print("The UI task owns page.py, which imports row.")

    sha = commit(api, "api.py", "row = {'name': 'Ada'}\n")
    commit(ui, "page.py", "from api import row\nassert row['label'] == 'Ada'\n")
    git(ui, "push", "origin", "consumer")
    git(api, "fetch", "origin", "consumer")
    for pr, ref in [("1", "refs/heads/provider"), ("2", "refs/remotes/origin/consumer")]:
        nicodeen(api, "delivery", "track", "--pr", pr, "--base-ref", "refs/heads/main", "--head-ref", ref)
        rehearse(api, pr)
    failed = rehearse(api, "1", "2", expected=1)
    if "KeyError" not in failed["check"]["stderr"]:
        raise RuntimeError("Expected a missing label in the combined page.")
    print("Both branches pass alone. Together they fail on row['label'].")

    sent = nicodeen(api, "team", "request", *sender, "--to", peer["id"], "--to-generation", peer["generation"],
                    "--commit", sha, "--text", "Check consumer before we remove label", "--key", "consumer-check",
                    "--enable-inbox", "--expect", nicodeen(api, "team", "status")["revision"])
    request, = nicodeen(ui, "team", "check", *recipient)["inbox"]
    if request["commit"] != sha or request["id"] != sent["request_id"]:
        raise RuntimeError("The receiver got the wrong request.")
    link = ["--request", request["id"]]
    nicodeen(ui, "team", "ack", *recipient, *link)
    accepted, = nicodeen(api, "team", "check", *sender)["outbox"]
    if accepted["accepted_by"] != "UI":
        raise RuntimeError("Missing acknowledgement.")

    fixed = commit(ui, "page.py", "from api import row\nassert row.get('name') == 'Ada'\n")
    git(ui, "push", "origin", "consumer")
    git(api, "fetch", "origin", "consumer")
    stale = nicodeen(api, "delivery", "rehearsal-status", "--base-ref", "refs/heads/main",
                     "--pr", "1", "--pr", "2", expected=1)
    if stale["status"] != "stale":
        raise RuntimeError("New consumer commit did not invalidate the rehearsal.")
    good = rehearse(api, "1", "2")
    print("The UI fix invalidates the old rehearsal. The new combination passes.")

    reply = ["team", "result", *recipient, *link, "--text", f"Consumer corrected on {fixed}"]
    if nicodeen(ui, *reply)["revision"] != nicodeen(ui, *reply)["revision"]:
        raise RuntimeError("A retry published twice.")
    result, = nicodeen(api, "team", "check", *sender)["outbox"]
    if result["state"] != "completed" or fixed not in result["result"]:
        raise RuntimeError("Missing final result.")
    print("One reply after a retry. Verified combination follows.")
    print(json.dumps(good["basis"], indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="nicodeen-consumer-") as temporary:
        demo(Path(temporary))
