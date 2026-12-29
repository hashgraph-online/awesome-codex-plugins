"""Exercise shared requests through the real Git transport and two task generations."""
import test_team_collaboration
from test_team_collaboration import git, join_pair

repositories = test_team_collaboration.repositories
team = test_team_collaboration.team


def test_inbox_commands_are_available(team):
    board = team.forge.cli.build_parser()
    for action in ("inbox", "request", "ack", "result"):
        assert action in board._subparsers._group_actions[0].choices["team"].format_help()


def test_request_round_trip_preserves_ownership_and_retries(team, repositories):
    first, second = join_pair(team, repositories)
    source = team(first, "start", "--task", "API", "--path", "api")["session"]
    target = team(second, "start", "--task", "UI", "--path", "app")["session"]
    sender = ["--session", source["id"], "--generation", source["generation"]]
    receiver = ["--session", target["id"], "--generation", target["generation"]]
    message = ["--to", target["id"], "--to-generation", target["generation"],
               "--commit", git(first, "rev-parse", "HEAD"),
               "--text", "Check consumer", "--key", "consumer-1"]
    team(first, "request", *sender, *message, ok=False)
    revision = team(first, "status")["revision"]
    sent = team(first, "request", *sender, *message, "--enable-inbox", "--expect", revision)
    assert not sent["clearance"]
    assert team(first, "request", *sender, *message)["revision"] == sent["revision"]
    check = team(second, "check", *receiver)
    assert check["session"]["paths"] == ["app"]
    request, = check["inbox"]
    assert request["state"] == "requested"
    ref = ["--request", request["id"]]
    team(first, "ack", *sender, *ref, ok=False)
    team(second, "result", *receiver, *ref, "--text", "too soon", ok=False)
    ack = team(second, "ack", *receiver, *ref)
    assert team(second, "ack", *receiver, *ref)["revision"] == ack["revision"]
    assert team(first, "inbox", *sender)["outbox"][0]["state"] == "accepted"
    reply = [*receiver, *ref, "--text", "UI checks passed"]
    done = team(second, "result", *reply)
    assert team(second, "result", *reply)["revision"] == done["revision"]
    team(second, "result", *receiver, *ref, "--text", "overwrite", ok=False)
    record, = team(first, "check", *sender)["outbox"]
    assert record["state"] == "completed" and record["result"] == "UI checks passed"
    assert team(second, "check", *receiver)["inbox"] == []
    team(second, "finish", *receiver, "--note", "Done")
    assert team(first, "inbox", *sender)["outbox"] == [record]


def test_stale_recipient_and_finished_sender_cannot_leave_actionable_work(team, repositories):
    first, second = join_pair(team, repositories)
    sender = team(first, "start", "--task", "API", "--path", "api")["session"]
    recipient = team(second, "start", "--task", "Client", "--path", "web")["session"]
    request = ["--session", sender["id"], "--generation", sender["generation"], "--section", "section-02-api",
               "--key", "revision", "--text", "Check schema", "--to", recipient["id"],
               "--enable-inbox", "--expect", team(first, "status")["revision"], "--to-generation"]
    stale = team(first, "request", *request, "a" * 32, ok=False)
    assert stale["error_code"] == "team-recipient-changed"
    sent = team(first, "request", *request, recipient["generation"])
    assert sent["outbox"][0]["section"] == "section-02-api"
    team(first, "finish", "--session", sender["id"], "--note", "cancelled")
    assert not team(second, "check", "--session", recipient["id"])["inbox"]
    reply = team(second, "ack", "--session", recipient["id"], "--generation", recipient["generation"],
                 "--request", sent["request_id"], ok=False)
    assert reply["error_code"] == "team-not-recipient"


def test_consumer_handoff_example_runs_without_a_network(tmp_path):
    import subprocess
    import sys

    from forge_test_helpers import ROOT

    run = subprocess.run([sys.executable, str(ROOT / "examples/release-handoff/consumer.py")],
                         cwd=tmp_path, text=True, capture_output=True, timeout=180, check=False)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Both branches pass alone" in run.stdout and "One reply after a retry" in run.stdout
