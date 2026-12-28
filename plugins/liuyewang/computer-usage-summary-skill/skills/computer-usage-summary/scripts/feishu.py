"""Optional, consent-gated upload of one minimized daily review to Feishu."""

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from summary_core.ledger import HEADERS, rows_for

SETTING = Path.home() / ".config" / "computer-usage-summary" / "feishu.json"


def setting():
    if not SETTING.is_file():
        raise ValueError("Feishu is off. Only the user can opt in with enable.")
    return json.loads(SETTING.read_text(encoding="utf-8"))


def enable(config):
    path = Path(config).expanduser().resolve(strict=True)
    raw = path.read_bytes()
    if not isinstance(json.loads(raw).get("months"), dict):
        raise TypeError("Expected a monthly destination file")
    print(
        "Allow this Skill to check configured Feishu workbooks and upload a previewed daily summary on explicit request. Workbook readers may see it. No automatic uploads."
    )
    if not sys.stdin.isatty() or input("Type YES to enable: ") != "YES":
        raise ValueError("Consent not given")
    SETTING.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    record = {
        "config": str(path),
        "digest": hashlib.sha256(raw).hexdigest(),
        "nonce": secrets.token_hex(16),
    }
    tmp = SETTING.with_suffix("." + secrets.token_hex(8))
    try:
        with open(
            tmp, "x", encoding="utf-8", opener=lambda p, f: os.open(p, f, 0o600)
        ) as out:
            json.dump(record, out)
        os.replace(tmp, SETTING)
    finally:
        tmp.unlink(missing_ok=True)


def destination(state, day):
    raw = Path(state["config"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != state["digest"]:
        raise ValueError(
            "Destination changed. Review the configuration and opt in again."
        )
    dest = json.loads(raw)["months"].get(day[:7])
    if not dest:
        raise ValueError("No destination configured for this month")
    profile = dest["lark_profile"]
    url = urlsplit(dest["workbook_url"])
    if (
        not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", profile)
        or url.scheme != "https"
        or not re.fullmatch(r"[a-zA-Z0-9-]+\.(feishu\.cn|larksuite\.com)", url.netloc)
        or not re.fullmatch(r"/sheets/[A-Za-z0-9]+/?", url.path)
    ):
        raise ValueError("Invalid profile or Feishu spreadsheet address")
    return (
        profile,
        "https://" + url.netloc + url.path.rstrip("/"),
        dest.get("sheet_name_format", "auto"),
    )


def lark(profile, url, operation, *args, payload=None):
    command = [
        "lark-cli",
        "--profile",
        profile,
        "--as",
        "user",
        "sheets",
        operation,
        "--url",
        url,
        *args,
    ]
    try:
        result = subprocess.run(
            command,
            input=json.dumps(payload, ensure_ascii=False) if payload else "",
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=45,
            check=False,
        )
        reply = json.loads(result.stdout)
        if (
            result.returncode
            or reply.get("ok") is not True
            or reply.get("partial_success")
            or reply["data"].get("partial_success")
        ):
            raise ValueError
        return reply["data"]
    except (OSError, ValueError, KeyError, AttributeError, subprocess.TimeoutExpired):
        raise ValueError(
            f"{operation} failed or uncertain. Check the workbook before retrying."
        ) from None


def process(report, confirm=None):
    state = setting()
    rows = rows_for(report)
    day = report["date"]
    profile, url, style = destination(state, day)
    metadata = lark(profile, url, "+workbook-info")
    names = {item["sheet_name"] for item in metadata["sheets"]}
    date = dt.date.fromisoformat(day)
    cn = f"{date.month}月{date.day}"
    same_day = re.compile(rf"0?{date.month}月0?{date.day}日?")
    if day in names or any(same_day.fullmatch(n.strip()) for n in names):
        raise ValueError("Date sheet already exists. No overwrite or retry.")
    if style not in ("cn", "iso", "auto"):
        raise ValueError("Invalid sheet_name_format")
    if style == "auto":
        style = (
            "cn"
            if any(re.fullmatch(r"\d{1,2}月\d{1,2}日?", n) for n in names)
            else "iso"
        )
    name = cn if style == "cn" else day
    if not (same_day.fullmatch(name) or name == day):
        raise ValueError("Only date tabs are allowed")
    sheet = {
        "name": name,
        "columns": HEADERS,
        "header": False,
        "start_cell": "A1",
        "allow_overwrite": False,
        "data": rows,
    }
    token = hashlib.sha256(
        json.dumps([state, profile, url, sheet], sort_keys=True).encode()
    ).hexdigest()[:20]
    if confirm is None:
        return {
            "preview": rows,
            "profile": profile,
            "workbook": urlsplit(url).hostname + "/…" + url[-4:],
            "sheet": name,
            "confirm": token,
        }
    if confirm != token or setting() != state:
        raise ValueError("Preview or consent changed. Request a fresh preview.")
    lark(profile, url, "+table-put", "--sheets", "-", payload={"sheets": [sheet]})
    data = lark(profile, url, "+table-get", "--sheet-name", name, "--no-header")
    sheets = data["sheets"]
    if len(sheets) != 1 or sheets[0].get("sheet_name", sheets[0].get("name")) != name:
        raise ValueError("Unverified sheet. Inspect before retrying.")
    actual = [
        [str(cell) if cell is not None else "" for cell in row]
        for row in sheets[0]["data"]
    ]
    while actual and not any(actual[-1]):
        actual.pop()
    if [row + [""] * max(0, len(HEADERS) - len(row)) for row in actual] != rows:
        raise ValueError("Readback mismatch. Inspect before retrying.")
    return {"verified": True, "sheet": name, "rows": len(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("status", "disable", "preview", "draft"):
        sub.add_parser(name)
    sub.add_parser("enable").add_argument(
        "--config", default=SETTING.with_name("months.json")
    )
    sub.add_parser("upload").add_argument("--confirm", required=True)
    args = parser.parse_args()
    if args.action == "draft":
        print(json.dumps(rows_for(json.load(sys.stdin)), ensure_ascii=False))
        return
    if args.action == "enable":
        enable(args.config)
    elif args.action == "disable":
        SETTING.unlink(missing_ok=True)
    elif args.action in ("preview", "upload"):
        setting()
        result = process(json.load(sys.stdin), getattr(args, "confirm", None))
        print(json.dumps(result, ensure_ascii=False))
        return
    print("enabled" if SETTING.is_file() else "disabled")


if __name__ == "__main__":
    try:
        main()
    except (
        KeyError,
        TypeError,
        AttributeError,
        OSError,
        EOFError,
        OverflowError,
        json.JSONDecodeError,
    ):
        sys.exit("Invalid inputs or incomplete receipt. Verify before retrying.")
    except ValueError as exc:
        sys.exit(str(exc))
