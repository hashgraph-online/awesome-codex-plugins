"""One in-memory delivery, with serial retries and duplicate suppression."""
import json
import sys


def deliver(sent: bool, action: str) -> tuple[bool, str]:
    if sent:
        return True, "duplicate"
    if action == "fail":
        return False, "retry"
    return True, "delivered"


def observe(history):
    sent = False
    for action in history:
        sent, outcome = deliver(sent, action)
        yield outcome


if __name__ == "__main__":
    request = json.load(sys.stdin)
    print(json.dumps([list(observe(history)) for history in request["histories"]]))
