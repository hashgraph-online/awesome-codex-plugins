"""Report maintenance checkpoints from workspace records and an optional local APT stamp."""

import argparse
import calendar
import datetime
import json
import os
import pathlib
import re
import socket
import stat
import sys

CONFIG = pathlib.Path("config/software-updates.json")
INVENTORY = pathlib.Path("tasks/software/software-updates.json")
STAMP = pathlib.Path(".local/state/agents-software-updates/aptup-completed")
CATEGORIES = ("Pending now", "After reboot, sleep/resume or fresh login", "Deferred", "Future", "Recurring")
FOLLOW_UPS = dict(zip(("pending", "transition", "deferred", "future", "unknown"), CATEGORIES))
ITEM_FIELDS = {"host", "name", "method", "source", "cadence", "last_review", "last_upgrade", "record", "follow_up"}


def unique_object(pairs):
    """Reject duplicate keys in records whose values must be authoritative."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def read_object(path, fields):
    """Read an object with exactly the supported fields."""
    with path.open(encoding="utf-8") as handle:
        return check_fields(json.load(handle, object_pairs_hook=unique_object), fields)


def check_fields(value, fields):
    """Require the documented keys without silently interpreting extras."""
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("unexpected record fields")
    return value


def parse_date(value):
    """Parse an exact ISO calendar date."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("expected YYYY-MM-DD")
    return datetime.datetime.strptime(value, "%Y-%m-%d").date()


def positive_interval(interval):
    """Validate a positive interval in exactly one supported unit."""
    if not isinstance(interval, dict) or len(interval) != 1:
        raise ValueError("expected one interval unit")
    unit, amount = next(iter(interval.items()))
    if unit not in ("days", "months") or type(amount) is not int or amount <= 0:
        raise ValueError("expected positive integer days or months")
    return unit, amount


def next_date(day, interval):
    """Add an interval, clamping calendar months to their last day."""
    unit, amount = interval
    if unit == "days":
        return day + datetime.timedelta(days=amount)
    year, month = divmod(day.year * 12 + day.month - 1 + amount, 12)
    return datetime.date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def observed_stamp(path, today):
    """Return a local, ordinary-user completion date and a bounded status."""
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_size != 0:
            return None, "invalid"
        day = datetime.date.fromtimestamp(info.st_mtime)
        if day > today:
            return None, "future"
    except FileNotFoundError:
        return None, "missing"
    except (OSError, OverflowError, ValueError):
        return None, "unavailable"
    return day, "valid"


def text(value):
    """Require a single nonempty line of descriptive text."""
    if not isinstance(value, str) or not value.strip() or len(value.splitlines()) != 1:
        raise ValueError("expected nonempty single-line text")
    return value


def item_status(item, cadences, today, stamp):
    """Evaluate one item while preserving explicit outstanding work."""
    check_fields(item, ITEM_FIELDS)
    for field in ("host", "name", "method", "source"):
        text(item[field])
    review, upgrade = (parse_date(item[field]) if item[field] is not None else None for field in ("last_review", "last_upgrade"))
    if any(day is not None and day > today for day in (review, upgrade)):
        raise ValueError("inconsistent review or upgrade date")
    if item["record"] is not None:
        text(item["record"])
    elif review is not None or upgrade is not None:
        raise ValueError("verified dates require an evidence record")

    anchor = review
    if stamp is not None and (anchor is None or stamp > anchor):
        anchor = stamp
    cadence = item["cadence"]
    due = None
    if cadence is None:
        category, reason = "Recurring", "Review on request or a documented trigger"
    elif cadence in cadences:
        if anchor is None:
            category, reason = "Pending now", "First review has no verified baseline"
        else:
            due = next_date(anchor, cadences[cadence])
            category = "Pending now" if due <= today else "Recurring"
            reason = "Review due " + due.isoformat()
    else:
        raise ValueError("unrecognized cadence")

    if item["follow_up"] is not None:
        follow_up = check_fields(item["follow_up"], {"state", "detail", "revisit_on"})
        state = follow_up["state"]
        reason = text(follow_up["detail"])
        if state not in FOLLOW_UPS or (state != "deferred" and follow_up["revisit_on"] is not None):
            raise ValueError("invalid follow-up")
        category = FOLLOW_UPS[state]
        if state == "deferred":
            due = parse_date(follow_up["revisit_on"])
            category = "Pending now" if due <= today else "Deferred"
            reason += " (revisit " + due.isoformat() + ")"
    return dict(item, category=category, reason=reason, due_on=due.isoformat() if due is not None else None, effective_review=anchor.isoformat() if anchor is not None else None)


def task_list(items):
    """Condense all maintenance items into at most one task-list entry."""
    if not items:
        return {"category": "Recurring", "summary": "Installation inventory awaits setup"}
    groups = {category: [] for category in CATEGORIES}
    for item in items:
        groups[item["category"]].append(item)
    category = next(category for category in CATEGORIES if groups[category])
    selected = groups[category]
    if category in ("Deferred", "Recurring"):
        selected = sorted(selected, key=lambda item: (item["due_on"] is None, item["due_on"] or "", item["host"], item["name"]))
    summary = ", ".join(item["host"] + " " + item["name"] for item in selected[:3])
    if len(selected) > 3:
        summary += " and {} more".format(len(selected) - 3)
    if category in ("Deferred", "Recurring") and selected[0]["due_on"] is not None:
        summary += " (next " + selected[0]["due_on"] + ")"
    others = ["{} {}".format(len(groups[label]), label.lower()) for label in CATEGORIES if groups[label] and label != category and label != "Recurring"]
    uncertain = sum(1 for item in items if item["follow_up"] is not None and item["follow_up"]["state"] == "unknown")
    if uncertain:
        others.append("{} with unverified status".format(uncertain))
    if others:
        summary += "; also " + ", ".join(others)
    return {"category": category, "summary": summary}


def report(root, today):
    """Read versioned records and resolve each checkpoint without writes or network."""
    config = read_object(root / CONFIG, {"version", "cadences", "aptup_item"})
    inventory = read_object(root / INVENTORY, {"version", "items"})
    if any(type(data["version"]) is not int or data["version"] != 1 for data in (config, inventory)):
        raise ValueError("unsupported schema version")
    if not isinstance(config["cadences"], dict) or not isinstance(inventory["items"], dict):
        raise ValueError("expected cadence and inventory objects")
    cadences = {name: positive_interval(value) for name, value in config["cadences"].items()}
    targets = inventory["items"]
    aptup_id = config["aptup_item"]
    stamp, stamp_status = None, "disabled"
    if aptup_id is not None:
        if not isinstance(aptup_id, str) or aptup_id not in targets:
            raise ValueError("APT stamp target is missing")
        target = check_fields(targets[aptup_id], ITEM_FIELDS)
        if target["cadence"] is None:
            raise ValueError("APT stamp target requires a cadence")
        if text(target["host"]).lower() == socket.gethostname().split(".", 1)[0].lower():
            stamp, stamp_status = observed_stamp(pathlib.Path.home() / STAMP, today)
        else:
            stamp_status = "other host"
    items = [dict(item_status(target, cadences, today, stamp if key == aptup_id else None), id=key) for key, target in targets.items()]
    return {"as_of": today.isoformat(), "aptup_stamp": {"status": stamp_status, "date": stamp.isoformat() if stamp is not None else None}, "task_list": task_list(items), "items": items}


def main():
    """Print a human report or one JSON object for task-list integration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[3])
    parser.add_argument("--as-of", help="evaluate the schedule on YYYY-MM-DD")
    parser.add_argument("--json", action="store_true", help="emit structured status")
    args = parser.parse_args()
    try:
        result = report(args.repo, parse_date(args.as_of) if args.as_of else datetime.date.today())
    except (OSError, TypeError, ValueError, OverflowError) as error:
        if isinstance(error, FileNotFoundError) and error.filename == str(args.repo / INVENTORY):
            print("Software updates: expected inventory at {}".format(INVENTORY), file=sys.stderr)
        else:
            print("Software updates: inventory or policy unavailable ({})".format(type(error).__name__), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=True))
    else:
        entry = result["task_list"]
        print("{}: {}".format(entry["category"], entry["summary"]))
        stamp = result["aptup_stamp"]
        if stamp["status"] != "disabled":
            print("APT completion marker: {}".format(stamp["date"] or stamp["status"]))
        for item in result["items"]:
            print("- {} / {} [{}]: {}".format(item["host"], item["name"], item["category"], item["reason"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
