"""Requests and answers between tasks on a team's board, each addressed to one of them. They carry no authority."""
from __future__ import annotations

import re
from hashlib import sha256

from ..core.models import TeamError
from .team_state import _token, is_plain_text

PROTOCOL = 4  # 3 is the migration stop marker.
ACTIONS = {"request", "ack", "result"}
_FIELDS = {"sender", "origin", "recipient", "destination", "author", "key", "text",
           "commit", "section", "accepted_by", "result"}


def _identity(row):
    # A retry reuses the sender's key. Changing the payload under it is a conflict.
    return sha256(f"{row['sender']}:{row['origin']}:{row['key']}".encode()).hexdigest()[:32]


def _link(row):
    commit, section = row["commit"], row["section"]
    if commit is None:
        return is_plain_text(section, 160)
    return section is None and isinstance(commit, str) and re.fullmatch("[a-f0-9]{40}(?:[a-f0-9]{24})?", commit)


def validate(messages):
    if not isinstance(messages, dict) or len(messages) > 256:
        raise TeamError("team-invalid-board", "At most 256 active requests fit on a board.")
    for key, row in messages.items():
        if (not isinstance(row, dict) or set(row) != _FIELDS
                or not all(_token(row[k]) for k in ("sender", "recipient", "origin", "destination"))
                or row["sender"] == row["recipient"] or not _link(row)
                or not is_plain_text(row["key"], 80) or _identity(row) != key
                or not is_plain_text(row["text"], 800) or not is_plain_text(row["author"], 80)
                or row["accepted_by"] is not None and not is_plain_text(row["accepted_by"], 80)
                or row["result"] is not None and (not row["accepted_by"] or not is_plain_text(row["result"], 800))):
            raise TeamError("team-invalid-board", "Invalid request, link, acknowledgement or result.")
    return {key: dict(row) for key, row in messages.items()}


def _active(board, identity, generation):
    return board["sessions"].get(identity, {}).get("generation") == generation


def prune(board):
    """Retain replies until the requester's task ends, including after the responder leaves."""
    if "requests" in board:
        board["requests"] = {key: row for key, row in board["requests"].items()
                             if _active(board, row["sender"], row["origin"])}


def project(board, identity):
    if not identity or not board or board["version"] != PROTOCOL:
        return {}
    incoming, outgoing = [], []
    for key, row in sorted(board["requests"].items()):
        reachable = _active(board, row["recipient"], row["destination"])
        state = ("completed" if row["result"] else "unavailable" if not reachable else
                 "accepted" if row["accepted_by"] else "requested")
        item = {"id": key, **row, "state": state}
        if identity == row["sender"] and _active(board, identity, row["origin"]):
            outgoing.append(item)
        if identity == row["recipient"] and state in ("accepted", "requested"):
            incoming.append(item)
    return {"inbox": incoming, "outbox": outgoing}


def change(snapshot, args, actor):
    board = snapshot.board
    action = args.team_action
    if board["version"] != PROTOCOL:
        if not (board["version"] == 2 and action == "request" and args.enable_inbox
                and args.expect == snapshot.revision):
            raise TeamError("team-inbox-disabled", "Upgrade every participant first. Enable requests from v2 "
                            "with --enable-inbox --expect <reviewed board revision> on the first request.")
        board = {**board, "version": PROTOCOL, "requests": {}}
    records = board["requests"].copy()
    if action == "request":
        recipient = board["sessions"].get(args.to)
        if not recipient or args.to == args.session:
            raise TeamError("team-invalid-recipient", "Address another active session.")
        if recipient["generation"] != args.to_generation:
            raise TeamError("team-recipient-changed", "Check the new owner before addressing this task.")
        row = {"sender": args.session, "origin": actor["generation"], "author": actor["name"],
               "recipient": args.to, "destination": recipient["generation"], "text": args.text,
               "commit": args.commit, "section": args.section, "key": args.key, "accepted_by": None, "result": None}
        key = _identity(row)
        if existing := records.get(key):
            if row != {**existing, "accepted_by": None, "result": None}:
                raise TeamError("team-key-conflict", "This key already refers to a different request.")
            return board, key
    else:
        key = args.request
        row = records.get(key)
        if not row or (row["recipient"], row["destination"]) != (args.session, actor["generation"]):
            raise TeamError("team-not-recipient", "Only the addressed task generation can reply.")
        if action == "ack":
            row = {**row, "accepted_by": row["accepted_by"] or actor["name"]}
        elif not row["accepted_by"]:
            raise TeamError("team-ack-required", "Acknowledge the request first.")
        elif row["result"] and row["result"] != args.text:
            raise TeamError("team-result-conflict", "A completed result cannot be overwritten.")
        else:
            row = {**row, "result": args.text}
    records[key] = row
    return {**board, "requests": records}, key
