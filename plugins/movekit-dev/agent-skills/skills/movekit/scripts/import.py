"""Download MoveKit videos and posters to assets/ and write catalog.json, status.json
and README.md (how an app serves and plays the files).
movekit-import version 2026.11.29.2
Save it as movekit/import.py and run it from the project root (Python 3.9 or newer, standard library only):
  python3 movekit/import.py
Its folders are relative to the folder it is run from, wherever the script is. With --install
it only puts a copy of itself at movekit/import.py: when there is none there, or an older one.
With no key it imports the sample exercises. With a key it imports what the
account owns, plus any sample exercise the account does not own.
The key is MOVEKIT_API_KEY from the environment, or a MOVEKIT_API_KEY= line
in .env.local, then .env, in the current folder. Optional environment variables:
MOVEKIT_API_BASE_URL (https://api.movekit.com/v1),
MOVEKIT_IMPORT_DIR (./movekit), MOVEKIT_IMPORT_LIMIT (0 for all files),
MOVEKIT_ASSETS_DIR (<import dir>/assets: where the videos and posters go, for example
a web app's public/movekit, while catalog.json stays in the import folder).
The shipped app must read these local files and never call the API at runtime.
"""
import errno
import hashlib
import http.client
import json
import os
import posixpath
import random
import re
import shutil
import signal
import stat
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener



# White space as JavaScript's trim() and dotenv cut it, the same in both importers: Python's own strip() also cuts
# \x1c to \x1f and \x85, so a key ending in one of those would be sent here and refused by Node.
KEY_SPACE = "\t\n\x0b\x0c\r \xa0                　﻿"
SPACE = "[\t\n\x0b\x0c\r \xa0  -     　﻿]"
# Any character but a line ending, as "." is in JavaScript.
IN_LINE = "[^\n\r  ]"


def read_key():
    """The key: the environment wins, then the last MOVEKIT_API_KEY= line in .env.local, then .env, read as dotenv reads
    them (white space and a byte order mark around it, quotes, an inline " # comment" after an unquoted value; a later
    line wins; a line with nothing after "=" means no key, and the next file is not read). A key that still holds white
    space or a control character is refused in main(), never printed."""
    def clean(value):
        value = value.strip(KEY_SPACE)
        match = re.fullmatch(r"""(["'])(.*)\1""", value, re.S)
        return (match.group(2) if match else value).strip(KEY_SPACE)

    from_environment = clean(os.environ.get("MOVEKIT_API_KEY", ""))
    if from_environment:
        return from_environment, "MOVEKIT_API_KEY in the environment"
    for name in (".env.local", ".env"):
        try:
            # Lines end at a newline (and a carriage return before it); a carriage return inside a line stays in the
            # value, so a key broken by one is refused, never cut and sent.
            with open(name, encoding="utf-8-sig", errors="replace", newline="") as handle:
                lines = [line[:-1] if line.endswith("\r") else line for line in handle.read().split("\n")]
        except OSError:
            continue
        # A file that has the line, even with nothing after "=", decides: an empty value is no key, as dotenv reads it.
        value = None
        for line in lines:
            match = re.match(r"%s*(?:export%s+)?MOVEKIT_API_KEY%s*=([^\n]*)$" % (SPACE, SPACE, SPACE), line)
            if not match:
                continue
            raw = match.group(1).strip(KEY_SPACE)
            quoted_value = re.match(r"""(["'])(%s*?)\1""" % IN_LINE, raw)
            value = quoted_value.group(2).strip(KEY_SPACE) if quoted_value else re.sub(r"(?:^|%s+)#%s*$" % (SPACE, IN_LINE), "", raw).strip(KEY_SPACE)
        if value is not None:
            return (value, "MOVEKIT_API_KEY in %s" % name) if value else ("", "", name)
    return "", ""


# The key, where it came from, and the file whose empty MOVEKIT_API_KEY= line decided there is none ("" if none did).
API_KEY, KEY_FROM, KEY_EMPTY_IN = (read_key() + ("",))[:3]


def redact(value):
    """The one function every printed line and every written file passes through: the key, and anything shaped like
    a MoveKit key, never leaves the process."""
    text = str(value)
    if API_KEY:
        text = text.replace(API_KEY, "[key hidden]")
    return re.sub(r"mk_(?:live|test)_[A-Za-z0-9_-]+", "[key hidden]", text)


class Output:
    """stdout and stderr through redact(); a closed pipe (| head) stops the output, never the run."""

    def __init__(self, stream):
        self.stream = stream
        self.closed_pipe = False

    def write(self, text):
        if not self.closed_pipe:
            try:
                self.stream.write(redact(text))
            except (OSError, ValueError):
                self.close_pipe()
        return len(text)

    def flush(self):
        if not self.closed_pipe:
            try:
                self.stream.flush()
            except (OSError, ValueError):
                self.close_pipe()

    def close_pipe(self):
        # What is still buffered goes nowhere, so Python's own flush at exit cannot fail on the closed pipe either.
        self.closed_pipe = True
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), self.stream.fileno())
        except (OSError, ValueError, AttributeError):
            pass


sys.stdout = Output(sys.stdout)
sys.stderr = Output(sys.stderr)


def say(text, out=False):
    """Every line the importer prints, through redact(): the key never reaches the terminal or a log, whatever an
    error message quotes. To stderr, or to stdout for the one JSON line; the guard refuses any other way to print."""
    (sys.stdout if out else sys.stderr).write(redact(text) + "\n")


API_BASE = os.environ.get("MOVEKIT_API_BASE_URL", "https://api.movekit.com/v1").rstrip("/")
# The route that ran it: the prompt and the skill set MOVEKIT_VIA on their first run; a copy inside a skill folder is the skill's.
VIA = os.environ["MOVEKIT_VIA"] if os.environ.get("MOVEKIT_VIA") in ("prompt", "skill") else "skill" if "/skills/movekit/" in os.path.abspath(__file__).replace(os.sep, "/") else "docs"
# Sent on every request. The delivery network refuses Python's default client name.
USER_AGENT = "movekit-import/1 (via=%s)" % VIA
# The import folder, relative to the folder the importer is run from (the project root), wherever the script itself is.
# An absolute folder is taken by its real path, so the paths written stay inside the project when they are.
IMPORT_DIR = (os.path.realpath(os.environ["MOVEKIT_IMPORT_DIR"]) if os.path.isabs(os.environ["MOVEKIT_IMPORT_DIR"]) else os.environ["MOVEKIT_IMPORT_DIR"]) if os.environ.get("MOVEKIT_IMPORT_DIR") else "./movekit"
MARKER = "movekit-import"
# A file name this importer gives a file it downloads: only such files are ever copied from or reported as unused.
IMPORTER_FILE = re.compile(r"ex[0-9]+-(?:video|poster)-[A-Za-z0-9_-]+\.(?:mp4|jpg|webp|png)")
# The temporary file of a download or a copy a stopped run left: reported with the unused files, never touched.
IMPORTER_PART = re.compile(r"ex[0-9]+-(?:video|poster)-[A-Za-z0-9_-]+\.(?:mp4|jpg|webp|png)(?:\.[0-9a-f]{8})?(?:\.copy)?\.part")


def read_json(file_path):
    try:
        with open(file_path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def own_file(file_path, own):
    """catalog.json or status.json: absent, the importer's own (its data), or a file of that name that is not."""
    try:
        info = os.lstat(file_path)
    except (OSError, ValueError):
        return {"file": file_path, "own": False, "foreign": False, "data": None}
    data = read_json(file_path) if stat.S_ISREG(info.st_mode) else None
    if own(data):
        return {"file": file_path, "own": True, "foreign": False, "data": data}
    return {"file": file_path, "own": False, "foreign": True, "data": None}


def own_catalog(data):
    """The importer's own catalog.json: it carries "generatedBy": "movekit-import", or it is one an earlier importer
    wrote, which had nothing but "exercises": an array of at least one row, each with a string id and both files, every
    file's path ending in a name this importer gives. An empty array proves nothing, so it is not the importer's."""
    if not isinstance(data, dict):
        return False
    if data.get("generatedBy") == MARKER:
        return isinstance(data.get("exercises"), list)

    def file_ok(file):
        return isinstance(file, dict) and isinstance(file.get("path"), str) and IMPORTER_FILE.fullmatch(posixpath.basename(file["path"].replace("\\", "/"))) is not None

    return list(data.keys()) == ["exercises"] and isinstance(data["exercises"], list) and len(data["exercises"]) > 0 and all(
        isinstance(row, dict) and isinstance(row.get("id"), str) and isinstance(row.get("files"), dict) and all(file_ok(row["files"].get(kind)) for kind in ("video", "poster"))
        for row in data["exercises"])


def own_status(data):
    """The importer's own status.json: it carries "generatedBy": "movekit-import", or it is one an earlier importer
    wrote: mode sample or account, readme "README.md", a rerun command and a missing list."""
    if not isinstance(data, dict):
        return False
    return data.get("generatedBy") == MARKER or (data.get("mode") in ("sample", "account") and data.get("readme") == "README.md" and isinstance(data.get("rerun"), str) and isinstance(data.get("missing"), list))


def recorded_folder(value):
    """A folder the last run recorded, relative to the import folder; never an absolute one."""
    return value if isinstance(value, str) and value and not os.path.isabs(value) and "\0" not in value else None


def inside_project(target):
    """Inside the current folder or the import folder, as written or by real path (a project reached through a link):
    the only places a recorded path may point."""

    def within(root, child):
        try:
            relative = os.path.relpath(child, root)
        except ValueError:
            return False
        return relative == "." or (not relative.startswith("..") and not os.path.isabs(relative))

    real = os.path.realpath(target)
    return any(within(root, target) or within(os.path.realpath(root), real) for root in (os.path.abspath(os.curdir), os.path.abspath(IMPORT_DIR)))


def given_folder(value):
    """A folder from the environment: an absolute one by its real path (through any link in it), a relative one as
    given; "" when unset."""
    return (os.path.realpath(value) if os.path.isabs(value) else value) if value else ""


def last_clips_folder():
    """The folder the last run put the clips in, relative to the import folder: the folder a stopped run was filling
    (its mark), else the one folder every file path in the last catalog.json shares, else status.json's assetsDir; None
    when none says (a first run)."""
    mark = LAST_STATUS.get("lastRunFailed") if isinstance(LAST_STATUS, dict) else None
    stopped = recorded_folder(mark.get("assetsDir")) if isinstance(mark, dict) else None
    if stopped:
        return stopped
    folders = set()
    exercises = LAST_CATALOG.get("exercises") if isinstance(LAST_CATALOG, dict) else None
    for record in exercises if isinstance(exercises, list) else []:
        files = record.get("files") if isinstance(record, dict) else None
        for file in files.values() if isinstance(files, dict) else []:
            if isinstance(file, dict) and isinstance(file.get("path"), str) and file["path"]:
                folders.add(posixpath.dirname(file["path"].replace("\\", "/")) or ".")
    if len(folders) == 1:
        return recorded_folder(next(iter(folders)))
    return recorded_folder(LAST_STATUS.get("assetsDir") if isinstance(LAST_STATUS, dict) else None)


# The importer never deletes, moves or overwrites a file except the ones it writes in this run: its own temporary
# files (*.<run id>.part) and, through them, catalog.json, status.json, its own README.md and the clip files it is
# placing. A file it no longer uses stays where it is and is reported (blind review, 20 Nov 2026, evening).
# catalog.json and status.json are read, written or marked only when they are absent or the importer's own
# (own_catalog, own_status); a file of either name that is not stops the run before anything is written.
class FrozenDict(dict):
    """Round sixteen (L1): a dict that can only be read: the last catalogue and status, and everything read from them."""

    def refuse(self, *args, **kwargs):
        raise TypeError("the last catalogue and status are read only")

    __setitem__ = __delitem__ = __ior__ = clear = pop = popitem = setdefault = update = refuse


class FrozenList(list):
    """Round sixteen (L1): a list that can only be read."""

    def refuse(self, *args, **kwargs):
        raise TypeError("the last catalogue and status are read only")

    __setitem__ = __delitem__ = __iadd__ = __imul__ = append = extend = insert = pop = remove = clear = sort = reverse = refuse


def frozen(value):
    """Round sixteen (L1): a read-only copy, to the leaves, of a value read from JSON."""
    if isinstance(value, dict):
        return FrozenDict((key, frozen(item)) for key, item in value.items())
    if isinstance(value, list):
        return FrozenList(frozen(item) for item in value)
    return value


# Round sixteen (L1): read only to the leaves, so nothing read from them, under any name, can be changed.
LAST_CATALOG_FILE = frozen(own_file(os.path.join(IMPORT_DIR, "catalog.json"), own_catalog))
LAST_STATUS_FILE = frozen(own_file(os.path.join(IMPORT_DIR, "status.json"), own_status))
LAST_CATALOG = LAST_CATALOG_FILE["data"] if LAST_CATALOG_FILE["own"] else None
LAST_STATUS = LAST_STATUS_FILE["data"] if LAST_STATUS_FILE["own"] else None
LAST_FOLDER = last_clips_folder()
# A recorded folder outside the folder the importer runs from and the import folder is never switched away from in
# silence: a run without MOVEKIT_ASSETS_DIR stops and says which value to set (main()).
LAST_FOLDER_OUTSIDE = LAST_FOLDER is not None and not inside_project(os.path.abspath(os.path.join(IMPORT_DIR, LAST_FOLDER)))
# The last run's clips folder, absolute (<import dir>/assets when nothing says otherwise).
PREVIOUS_ASSETS = os.path.abspath(os.path.join(IMPORT_DIR, LAST_FOLDER or "assets"))
# The videos and posters only. A web app can serve this folder while catalog.json, status.json and README.md stay unserved.
# MOVEKIT_ASSETS_DIR wins when it is set, as given, even outside the project (a monorepo's shared package). Without it,
# a run keeps the folder the last run used; the default is <import dir>/assets.
RECORDED_ASSETS = None if os.environ.get("MOVEKIT_ASSETS_DIR") or LAST_FOLDER_OUTSIDE else LAST_FOLDER
ASSETS_KEPT = bool(RECORDED_ASSETS and RECORDED_ASSETS != "assets")
ASSETS_DIR = given_folder(os.environ.get("MOVEKIT_ASSETS_DIR")) or (os.path.abspath(os.path.join(IMPORT_DIR, RECORDED_ASSETS)) if ASSETS_KEPT else os.path.join(IMPORT_DIR, "assets"))
# The clips folder outside the folder the importer runs from (set by MOVEKIT_ASSETS_DIR): named in one summary line.
ASSETS_OUTSIDE = not inside_project(os.path.abspath(ASSETS_DIR))
IMPORT_LIMIT = int(os.environ.get("MOVEKIT_IMPORT_LIMIT", "0").strip()) if re.fullmatch(r"[0-9]+", os.environ.get("MOVEKIT_IMPORT_LIMIT", "0").strip()) else None
# A name no earlier run and no other file uses, for this run's temporary files: an existing file is never opened,
# appended to or removed because it happens to carry a temporary name.
RUN_ID = os.urandom(4).hex()
REQUEST_TIMEOUT = 30
# Only tests set MOVEKIT_TEST_TIME_SCALE, a number from 0.001 to 1: it shortens the download timings below by that
# factor. Anything else (unset, 0, more than 1, not a number) counts as 1, so it can never make a run slower.
TIME_SCALE = float(os.environ["MOVEKIT_TEST_TIME_SCALE"]) if re.fullmatch(r"0(?:\.[0-9]+)?|1(?:\.0+)?|\.[0-9]+", os.environ.get("MOVEKIT_TEST_TIME_SCALE", "")) and float(os.environ["MOVEKIT_TEST_TIME_SCALE"]) >= 0.001 else 1
# A download that sends nothing for this long is a failed try (a slow one that keeps sending goes on).
DOWNLOAD_IDLE = 30 * TIME_SCALE
RATE_LIMIT_RETRIES = 3
BATCH_SIZE = 50
# A grant this close to its expiresAt is replaced before the download starts.
GRANT_REFRESH_MARGIN = 30
# A download the delivery host could not serve just now (502, 503, 504, a connection reset or ended early, nothing sent
# for 30 s) is tried again from the bytes already here, after 1, 2, 4, 8 and 16 s (or what Retry-After says, at most a
# minute): 6 tries at most, and none later than 90 s after the file's first failure. A link the host says is spent or
# expired is replaced by a fresh one, and the same count goes on. A file still failing is held back like any other: the
# rest of the run goes on.
# The run's budget for passing faults is 3 minutes in all: each failed try counts its own time up to the idle timeout
# (30 s; a long transfer that breaks late is not charged its whole length, yet every failure costs something), and the
# waits between tries count in full. Once it is spent, a file still gets one try, and one that fails is held back at
# once; after 3 such failures (FAILURES_AFTER_BUDGET, counted from the moment the budget ran out and never reset by a
# file that arrives), every file left is held back without a try. So the time a run spends on failures is at most about
# 5 minutes, however many files and whatever share of them fail: 3 minutes of budget, the try running when it ran out
# (30 s at most), and 3 more failed tries of 30 s at most. A host that fails 2 of every 3 files costs that plus the time
# the files that do arrive take to download.
# And whatever a try sends before it fails: the failed tries' own time in full and the waits, counted from the first
# failure, are capped at 5 minutes (FAILURE_TIME_CAP). A wait that would go past it is not taken, and once it is reached
# every file left is held back without a try and no more links are asked for.
# Each try also has a deadline (round fifteen): 60 s (TRY_MIN), or the time the bytes still to come take at 50 KB/s
# (TRY_MIN_RATE), whichever is longer, checked as each piece arrives. A connection slower than 50 KB/s (400 kbit/s)
# cannot bring clips in useful time, and a slow try keeps its bytes for the next one, so a slow host still finishes over
# several tries while one that drips bytes for ever is ended. The most a run spends on failures is so 5 minutes plus the
# try running when the cap is reached: its deadline and one more piece or silent wait (30 s at most).
DOWNLOAD_RETRIES = 5
DOWNLOAD_RETRY_WINDOW = 90 * TIME_SCALE
RUN_RETRY_BUDGET = 180 * TIME_SCALE
RETRY_AFTER_CAP = 60 * TIME_SCALE
FAILURES_AFTER_BUDGET = 3
FAILURE_TIME_CAP = 300 * TIME_SCALE
TRY_MIN = 60 * TIME_SCALE
TRY_MIN_RATE = 50000
PASSING_STATUSES = {502, 503, 504}
# Time spent on passing faults this run (failed tries and waits), and the files that failed after it ran out.
RETRY_SPENT = [0.0]
FAILED_AFTER_BUDGET = [0]
FAILURE_TIME = [0.0]
# Round sixteen (M1), round seventeen: link renewals. A renewal asks again for every file left in its batch, so it is made
# only when it can help: the first in a batch at any time, then one more whenever bytes arrived since the last (a host
# that answers 410 to everything gets one; a slow line that works gets as many as it needs), and at most
# RENEWALS_PER_FILE for any one file in a run. Links that look expired as they arrive mean this computer's clock is ahead
# of MoveKit's: the files are held, the run says so once and asks for no more.
RENEWALS_PER_FILE = 3
# Bytes the delivery host has sent this run, all files together: what tells a renewal that the line is working.
BYTES_RECEIVED = [0]
# Round sixteen (M2): a try cut at its deadline that still brought at least 10 KB/s is a slow line, not a failing one.
STEADY_RATE = 10000
# How far this computer's clock is ahead of MoveKit's, in seconds, from the Date of the API's last answer (None: unknown).
CLOCK_AHEAD = [None]
CHUNK = 1024 * 1024
EXTENSIONS = {"video/mp4": "mp4", "image/jpeg": "jpg", "image/webp": "webp", "image/png": "png"}
ASSET_ID = re.compile(r"ex[0-9]+-(?:video|poster)")
SAFE_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:+-]{0,127}")
PACKS_URL = "https://movekit.com/packs"
KEYS_URL = "https://movekit.com/account/purchases?from=api#api-keys"
PROGRESS_EVERY = 10
# No control characters, C0 or C1: the Hosted line is printed to a terminal and written to files.
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
# Tries of the download links request when the API answers with a server error (parallel CI runs can contend).
LINK_ATTEMPTS = 4
# Refusals that hold one file back until 00:00 UTC; refusals that hold back every later file of the same kind (sample or account).
DAILY_REFUSALS = {"link_limit_exceeded", "sample_busy", "daily_request_limit"}
WHOLE_DAY_REFUSALS = {"sample_busy", "daily_request_limit"}
# The README's first line: a README that does not start with it is the project's own and is never overwritten.
README_MARKER = "<!-- movekit-import: written by the MoveKit importer, which rewrites this file on every run. Remove this line to keep your own edits. -->"
README_OURS = ("<!-- movekit-import:", "# MoveKit clips\n\nThe MoveKit importer wrote this folder")


def relative_path(target, start=None):
    """target relative to start (the current folder by default), with forward slashes; None when it cannot be
    (on Windows, another drive: os.path.relpath raises ValueError there)."""
    try:
        relative = os.path.relpath(os.path.abspath(target), os.path.abspath(start) if start else os.curdir)
    except ValueError:
        return None
    return None if os.path.isabs(relative) else relative.replace(os.sep, "/")


def quoted(value):
    return value if re.fullmatch(r"[A-Za-z0-9_./:@%+=-]+", value) else "'%s'" % value.replace("'", "'\\''")


def format_bytes(count):
    """Decimal units, as file sizes are usually shown (1 MB is 1,000,000 bytes), rounded half up in whole numbers."""
    if count >= 1000000000:
        hundredths = (count + 5000000) // 10000000
        return "%d.%02d GB" % (hundredths // 100, hundredths % 100)
    if count >= 1000000:
        tenths = (count + 50000) // 100000
        return "%d.%d MB" % (tenths // 10, tenths % 10)
    return "%d kB" % -(-count // 1000)


# The folders and the command as a person types them, relative to the current folder: no absolute path is ever written.
DIR_LABEL = relative_path(IMPORT_DIR) or "the import folder"
ASSETS_LABEL = relative_path(ASSETS_DIR) or "the assets folder"
# The assets folder as seen from catalog.json: every file's path in the catalog starts with it ("" when it is the same folder).
ASSETS_FROM_CATALOG = relative_path(ASSETS_DIR, IMPORT_DIR)
if ASSETS_FROM_CATALOG == ".":
    ASSETS_FROM_CATALOG = ""
# The folders a later run needs, as the summary and the README name them.
KEEP_ONE = ASSETS_FROM_CATALOG in ("assets", "")
KEEP_LABEL = "%s/ (with its assets/)" % DIR_LABEL if ASSETS_FROM_CATALOG == "assets" else "%s/" % DIR_LABEL if KEEP_ONE else "%s/ and %s/" % (DIR_LABEL, ASSETS_LABEL)
COMMAND = "python3 %s" % quoted(relative_path(__file__) or os.path.basename(__file__))
RERUN = " ".join(
    (["MOVEKIT_IMPORT_DIR=%s" % quoted(relative_path(IMPORT_DIR) or "<MOVEKIT_IMPORT_DIR>")] if os.environ.get("MOVEKIT_IMPORT_DIR") else [])
    + (["MOVEKIT_ASSETS_DIR=%s" % quoted(relative_path(ASSETS_DIR) or "<MOVEKIT_ASSETS_DIR>")] if os.environ.get("MOVEKIT_ASSETS_DIR") or ASSETS_KEPT else [])
    + [COMMAND]
)


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Refusing a redirect from %s" % urlsplit(req.full_url).netloc)


class ApiError(Exception):
    """A refusal from the API or the delivery host: "<status> <code>: <message> <nextAction>"."""

    def __init__(self, status, failure, retry_after=None):
        self.status = status
        self.code = failure.get("code") or "unknown"
        self.message = failure.get("message", "")
        self.next_action = failure.get("nextAction", "")
        self.asset_id = failure.get("assetId") if isinstance(failure.get("assetId"), str) else ""
        self.retry_after = retry_after
        super().__init__(("%s %s: %s %s" % (status, self.code, self.message, self.next_action)).strip())


class IntegrityError(ValueError):
    """Bytes or digest that do not match the grant: never kept, never resumed."""


class RangeMismatch(IntegrityError):
    """A resumed download answered from another byte than asked: the part file starts over from 0, once, then it is held."""


class NotTried(Exception):
    """A file held back without a try: the delivery host failed the last files and the run's time for retries is used up."""


def no_more_tries():
    """Why every file left is held back without a try, or None: the budget spent and 3 files failed after it, or the cap."""
    if FAILED_AFTER_BUDGET[0] >= FAILURES_AFTER_BUDGET:
        return "this run's time for retries is used up and %d files failed after it" % FAILURES_AFTER_BUDGET
    if FAILURE_TIME[0] >= FAILURE_TIME_CAP:
        return "this run has spent 5 minutes on downloads that failed"
    return None


class NetworkFailure(Exception):
    """The connection to the delivery host failed (reset, ended early, or sent nothing for a while): a passing fault,
    tried again. A redirect is not passing: the file is held back at once."""

    def __init__(self, message, passing=True, deadline=False):
        super().__init__(message)
        self.passing = passing
        self.deadline = deadline


def network_reason(error):
    """What a failed connection says, in a few words: the kind of error, and its message when it has one."""
    if isinstance(error, TimeoutError) or "timed out" in str(error):
        return "nothing for %d s" % DOWNLOAD_IDLE
    text = str(error)
    return "%s: %s" % (type(error).__name__, text) if text else type(error).__name__


opener = build_opener(NoRedirects())


def assert_safe_origin(url, label):
    """Only https, or plain http on the local machine for testing."""
    parts = urlsplit(url)
    loopback = parts.hostname in ("127.0.0.1", "localhost")
    if parts.scheme != "https" and not (parts.scheme == "http" and loopback):
        raise ValueError("%s must use https (or http on the local machine)" % label)
    if parts.username or parts.password:
        raise ValueError("%s must not carry credentials" % label)


def error_body(error):
    """The `error` object of an HTTPError's JSON body, or {} when there is none."""
    try:
        failure = json.loads(error.read().decode("utf-8", "replace")).get("error", {})
        return failure if isinstance(failure, dict) else {}
    except (ValueError, AttributeError, OSError):
        return {}


def api(path, body=None, keyless=False):
    """Send the key only to the API; retry rate limits after Retry-After.

    With no key (or keyless=True) the API answers as the sample account.
    """
    url = API_BASE + path
    assert_safe_origin(url, "MOVEKIT_API_BASE_URL")
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if API_KEY and not keyless:
        headers["Authorization"] = "Bearer " + API_KEY
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    attempt = 0
    while True:
        request = Request(url, data=data, headers=headers, method="POST" if body is not None else "GET")
        try:
            with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
                clock_from(response.headers)
                raw = response.read()
        except HTTPError as error:
            clock_from(error.headers)
            failure = error_body(error)
            retry_after_header = error.headers.get("Retry-After", "")
            # Seconds, written as 1 to 6 digits; anything else (a date, "²", thousands of digits) is the usual wait.
            retry_after = int(retry_after_header) if re.fullmatch(r"[0-9]{1,6}", retry_after_header) else None
            retryable = (error.code == 429 and failure.get("code") == "rate_limit_exceeded") or error.code == 503
            if retryable and attempt < RATE_LIMIT_RETRIES:
                attempt += 1
                # At most a minute, in both importers, whatever Retry-After says.
                wait = min(retry_after if retry_after is not None else 1, 60) + random.random()
                say("The API asked us to wait; retrying in %d s." % (wait + 0.999))
                time.sleep(wait)
                continue
            raise ApiError(error.code, failure, retry_after) from None
        # An answer that is not a JSON object reads as an empty one, in both importers: the caller then finds nothing
        # it can use and stops.
        try:
            answer = json.loads(raw.decode("utf-8-sig", "replace")) if raw else {}
        except ValueError:
            answer = {}
        return answer if isinstance(answer, dict) else {}


def clock_from(headers):
    """Round sixteen (M1): how far this computer's clock is ahead of MoveKit's, from an answer's Date header."""
    try:
        said = datetime.strptime(headers.get("Date", ""), "%a, %d %b %Y %H:%M:%S GMT").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError, AttributeError):
        return
    CLOCK_AHEAD[0] = (datetime.now(timezone.utc) - said).total_seconds()


def clock_says(grants):
    """Round sixteen (M1): links that look expired as they arrive mean this computer's clock is ahead of MoveKit's:
    past their expiry already, or inside the last 30 s of it while the API's Date says the clock is a minute or more
    ahead (a link MoveKit made short deliberately is renewed as before). What to say then, or None."""
    minutes = round(CLOCK_AHEAD[0] / 60) if CLOCK_AHEAD[0] is not None else 0

    def left(grant):
        expires_at = expiry_of(grant.get("expiresAt"))
        return None if expires_at is None else (expires_at - datetime.now(timezone.utc)).total_seconds()

    if not any(left(grant) is not None and (left(grant) <= 0 or (minutes >= 1 and left(grant) < GRANT_REFRESH_MARGIN)) for grant in grants):
        return None
    if minutes >= 1:
        return "This computer's clock looks %d minute%s ahead of MoveKit's, so the download links look expired as they arrive; fix the clock and run again." % (minutes, "" if minutes == 1 else "s")
    return "The download links MoveKit just sent already look expired, so this computer's clock may be ahead of MoveKit's; check the clock and run again."


def asset_path(asset_id, version, media_type):
    """Relative path of an asset inside the import directory: assets/<assetId>-<version>.<ext>.

    Refuses an asset id, version or media type that could name anything else.
    """
    if not isinstance(asset_id, str) or not ASSET_ID.fullmatch(asset_id):
        raise ValueError("unsafe asset id %r" % (asset_id,))
    if not isinstance(version, str) or not SAFE_VERSION.fullmatch(version):
        raise ValueError("unsafe version %r for %s" % (version, asset_id))
    if media_type not in EXTENSIONS:
        raise ValueError("unexpected media type %s for %s" % (media_type, asset_id))
    safe_version = re.sub(r"[^A-Za-z0-9_-]+", "-", version)
    name = "%s-%s.%s" % (asset_id, safe_version, EXTENSIONS[media_type])
    return "%s/%s" % (ASSETS_FROM_CATALOG, name) if ASSETS_FROM_CATALOG else name


def local_file(relative):
    """The absolute file for a relative asset path, asserted to sit directly inside the assets folder."""
    root = os.path.abspath(ASSETS_DIR)
    target = os.path.abspath(os.path.join(IMPORT_DIR, relative))
    if os.path.dirname(target) != root:
        raise ValueError("refusing to write outside %s: %s" % (root, relative))
    return target


def size_of(file_path):
    try:
        return os.path.getsize(file_path)
    except (OSError, ValueError):
        return 0


def digest_of(file_path):
    digest = hashlib.sha256()
    with open(file_path, "rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def remove(file_path):
    try:
        os.remove(file_path)
    except FileNotFoundError:
        pass


# Whether this run left a file in the clips folder (a partial one counts), and whether it placed a clip there.
CLIPS = [False, False]


def write_own_file(file_path, text, kind="part"):
    """Writes a file of this run (catalog.json, status.json, README.md) by a temporary file of this run next to it and
    a rename: a reader sees the old file or the new one, never half of one, and a link planted at the name is replaced,
    never written through. Everything written passes through redact()."""
    temp = "%s.%s.%s" % (file_path, RUN_ID, kind)
    with open(temp, "x", encoding="utf-8", newline="\n") as handle:
        handle.write(redact(text))
    try:
        os.replace(temp, file_path)
    except OSError:
        remove(temp)
        raise


def copy_into(source, target):
    """A file verified a moment ago in another folder, copied to this run's target by a temporary file of this run and
    a rename: the source is only read, and a link planted at the target is replaced, never written through."""
    temp = "%s.%s.copy.part" % (target, RUN_ID)
    CLIPS[0] = True
    with open(source, "rb") as reader, open(temp, "xb") as writer:
        shutil.copyfileobj(reader, writer, CHUNK)
    os.replace(temp, target)
    CLIPS[1] = True


def not_a_file(target):
    """A path that exists and is not a regular file (a link, a folder, a device): the importer never writes there."""
    try:
        return not stat.S_ISREG(os.lstat(target).st_mode)
    except (OSError, ValueError):
        return False


def without_paths(text):
    """A message without absolute paths: relative to the current folder where it can be, else the file's name."""
    out = str(text)
    for root in (os.path.abspath(os.curdir), os.path.abspath(IMPORT_DIR)):
        out = out.replace(root + os.sep, "").replace(root, ".")
    # Any other absolute path keeps its file name only; a URL (after "//" or ":") is left as it is.
    return re.sub(r"(?<![\w:/.\\])(?:[A-Za-z]:)?[\\/][^\s'\"`,;:]*[\\/]([^\s'\"`,;:\\/]+)", r"\1", out)


def transfer(grant, part):
    """One request to the grant URL, written into the part file.

    Resumes from the bytes already on disk with a Range request; a 200 is the
    whole file, so the part file starts over. Never accepts more bytes than the
    grant declares. Network failures propagate with the received bytes kept.
    """
    offset = size_of(part)
    if offset > grant["bytes"]:
        remove(part)
        offset = 0
    if offset == grant["bytes"]:
        return
    assert_safe_origin(grant["url"], "delivery URL")
    deadline = time.monotonic() + max(TRY_MIN, (grant["bytes"] - offset) / TRY_MIN_RATE * TIME_SCALE)
    headers = {"Accept": grant["mediaType"], "User-Agent": USER_AGENT}
    if offset:
        headers["Range"] = "bytes=%d-" % offset
    try:
        # The timeout is per wait on the socket: nothing for DOWNLOAD_IDLE seconds ends this try.
        response = opener.open(Request(grant["url"], headers=headers), timeout=DOWNLOAD_IDLE)
    except HTTPError as error:
        if error.code == 416:
            # The bytes on disk do not fit this file: start it over.
            remove(part)
            return
        retry_after_header = error.headers.get("Retry-After", "") if error.headers else ""
        raise ApiError(error.code, error_body(error) or {"code": "delivery_expired" if error.code == 410 else "unknown"}, int(retry_after_header) if re.fullmatch(r"[0-9]{1,6}", retry_after_header) else None) from None
    except ValueError as error:
        # NoRedirects: the delivery host answered with a redirect, which no try will change.
        raise NetworkFailure(str(error), passing=False) from None
    except (http.client.HTTPException, OSError) as error:
        raise NetworkFailure(network_reason(error)) from None
    with response:
        written = 0
        if response.status == 206:
            match = re.fullmatch(r"bytes (\d+)-\d+/\d+", response.headers.get("Content-Range", ""))
            if not match or int(match.group(1)) != offset:
                raise RangeMismatch("the delivery host answered a different range for %s" % grant["assetId"])
            written = offset
        elif response.status != 200:
            raise ApiError(response.status, {"code": "unknown"})
        # This run's own part file, never through a link: O_NOFOLLOW where the system has it.
        CLIPS[0] = True
        flags = os.O_WRONLY | os.O_CREAT | (os.O_APPEND if written else os.O_TRUNC) | (os.O_NOFOLLOW if hasattr(os, "O_NOFOLLOW") else 0) | (os.O_BINARY if hasattr(os, "O_BINARY") else 0)
        # Unbuffered: every piece is on disk as soon as it arrives, so a stopped run leaves its bytes for the next one.
        with os.fdopen(os.open(part, flags, 0o644), "ab" if written else "wb", buffering=0) as handle:
            while True:
                try:
                    # What has arrived, up to CHUNK: bytes before a reset are kept for the next try, as in Node.
                    chunk = response.read1(CHUNK)
                except (http.client.HTTPException, OSError) as error:
                    raise NetworkFailure(network_reason(error)) from None
                if not chunk:
                    break
                written += len(chunk)
                BYTES_RECEIVED[0] += len(chunk)
                if written > grant["bytes"]:
                    raise IntegrityError("delivery sent more than the declared %d bytes for %s" % (grant["bytes"], grant["assetId"]))
                # A raw write may take less than it is given: the rest goes in the next one.
                view = memoryview(chunk)
                while view:
                    view = view[handle.write(view):]
                if time.monotonic() > deadline:
                    raise NetworkFailure("slower than %d KB/s" % (TRY_MIN_RATE // 1000), deadline=True)


EXPIRY = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:\.([0-9]{3}|[0-9]{6}))?)?(Z|([+-])([0-9]{2}):([0-9]{2}))")


def expiry_of(value):
    """A link's expiry the importer can read: a date and a time to the minute, second, millisecond or microsecond with
    an offset (Z or +hh:mm), every part in range, as the API sends it. Anything else (a date alone, a time without an
    offset, the 30th of February) is ignored, the same in both importers. A datetime, or None."""
    match = EXPIRY.fullmatch(value) if isinstance(value, str) else None
    if not match:
        return None
    year, month, day, hour, minute = (int(match.group(index)) for index in range(1, 6))
    second, offset_hours, offset_minutes = (int(match.group(index) or 0) for index in (6, 10, 11))
    if year < 1970 or offset_hours > 23 or offset_minutes > 59:
        return None
    try:
        zone = timezone((-1 if match.group(9) == "-" else 1) * timedelta(hours=offset_hours, minutes=offset_minutes))
        return datetime(year, month, day, hour, minute, second, int((match.group(7) or "0")[:3]) * 1000, tzinfo=zone)
    except ValueError:
        return None


def expires_soon(grant):
    expires_at = expiry_of(grant.get("expiresAt"))
    return expires_at is not None and (expires_at - datetime.now(timezone.utc)).total_seconds() < GRANT_REFRESH_MARGIN


def next_wait(tries, failure):
    """The wait before the next try of a file after a passing fault, or None when its tries, its 90 s or the run's
    budget are used up. tries is the file's own count, kept across fresh links."""
    tries["failures"] += 1
    if tries["first"] is None:
        tries["first"] = time.monotonic()
    retry_after = failure.retry_after if isinstance(failure, ApiError) and failure.retry_after is not None else None
    wait = min(retry_after * TIME_SCALE, RETRY_AFTER_CAP) if retry_after is not None else (2 ** (tries["failures"] - 1) + random.random()) * TIME_SCALE
    if tries["failures"] > DOWNLOAD_RETRIES or time.monotonic() - tries["first"] + wait > DOWNLOAD_RETRY_WINDOW or RETRY_SPENT[0] + wait > RUN_RETRY_BUDGET or FAILURE_TIME[0] + wait > FAILURE_TIME_CAP:
        return None
    RETRY_SPENT[0] += wait
    FAILURE_TIME[0] += wait
    return wait


def count_held(failure):
    """A file held back for a passing fault once the run's budget is spent counts towards FAILURES_AFTER_BUDGET; a file
    that arrives does not take the count back."""
    if RETRY_SPENT[0] >= RUN_RETRY_BUDGET and isinstance(failure, (NetworkFailure, ApiError)):
        FAILED_AFTER_BUDGET[0] += 1


def seed_part(file_path, part, size_limit):
    """A partial download an earlier run left for this very file (its name, a run id, .part): its bytes are copied into
    this run's part file, so the download resumes where it stopped. The earlier file stays where it is (listed as
    unused); the SHA-256 check at the end decides, as always. Tried once per file per run (download keeps the count),
    and never a reason to stop: anything in the way (a file this user cannot read, a link, a folder, one longer than the
    file, this run's part already there) means no seed, and the download starts from byte 0."""
    try:
        pattern = re.compile(re.escape(os.path.basename(file_path)) + r"\.[0-9a-f]{8}\.part")
        folder = os.path.dirname(file_path)
        earlier, size = None, 0
        for name in os.listdir(folder):
            candidate = os.path.join(folder, name)
            if candidate == part or not pattern.fullmatch(name):
                continue
            info = os.lstat(candidate)
            if stat.S_ISREG(info.st_mode) and size < info.st_size <= size_limit:
                earlier, size = candidate, info.st_size
        if earlier is None:
            return
        CLIPS[0] = True
        with open(earlier, "rb") as reader, open(part, "xb") as writer:
            try:
                shutil.copyfileobj(reader, writer, CHUNK)
            except BaseException:
                # This run's own part file, made a moment ago by the "xb" open: a copy cut short is removed, as Node's
                # copyFile removes its target, so the download starts from byte 0.
                writer.close()
                remove(part)
                raise
        say("Resuming %s from byte %d, where an earlier run stopped." % (os.path.basename(file_path), size))
    except (OSError, ValueError):
        pass  # No seed: the download starts from byte 0, as it would with no earlier partial.


def download(grant, file_path, tries=None):
    """Downloads one granted file into place: <file>.<run id>.part, resumed, verified, renamed. The part file is this
    run's own, so no earlier file is ever appended to or removed. A passing fault is tried again (next_wait); when its
    tries are used up, the failure is raised and the caller holds the file back.

    Returns "delivery_expired" or "delivery_limit_exceeded" when this grant
    cannot serve the file any more (within 30 seconds of expiry, expired, or
    used up) so the caller asks for a fresh one; the part file is kept for it.
    """
    tries = tries if tries is not None else {"failures": 0, "first": None, "restarted": False}
    # A link about to expire goes back first: the batch decides whether to renew it (never once the tries are over).
    if expires_soon(grant):
        return ("delivery_expired", "")
    if no_more_tries():
        raise NotTried(no_more_tries())
    part = "%s.%s.part" % (file_path, RUN_ID)
    # Once per file per run, so never again after a fresh link (it would copy an earlier, perhaps bad, partial back in).
    if not tries.get("seeded"):
        tries["seeded"] = True
        if size_of(part) == 0:
            seed_part(file_path, part, grant["bytes"])
    while True:
        if expires_soon(grant):
            return ("delivery_expired", "")
        resumed_from = size_of(part)
        started = time.monotonic()
        # Round fifteen (M2): every failed try's whole time counts against the cap, whatever it failed with (a passing
        # fault, bytes that do not verify, a restart, a refusal, an expired link), once.
        charged = [False]

        def charge(share=False):
            if not charged[0]:
                FAILURE_TIME[0] += min(time.monotonic() - started, DOWNLOAD_IDLE) if share else time.monotonic() - started
            charged[0] = True

        failure = None
        try:
            transfer(grant, part)
        except ApiError as error:
            charge()
            # This link cannot serve the file any more: the caller asks for a fresh one, and the part file is kept for it.
            if error.status == 410 or error.code == "delivery_expired":
                return ("delivery_expired", error.next_action or "")
            if error.code == "delivery_limit_exceeded":
                return ("delivery_limit_exceeded", error.next_action or "")
            if error.status not in PASSING_STATUSES:
                raise
            failure = error
        except RangeMismatch:
            charge()
            remove(part)
            if tries.get("rangeRestarted"):
                raise
            # Once: start the file over from byte 0.
            tries["rangeRestarted"] = True
            say("Download of %s resumed from another byte than asked; downloading it again from the start." % grant["assetId"])
            continue
        except IntegrityError:
            charge()
            remove(part)
            raise
        except NetworkFailure as error:
            # Round sixteen (M2), round nineteen: a try cut at its deadline after steady progress (STEADY_RATE, in the
            # scaled time) is a slow line, not a fault: it costs nothing (no failure time, no retry time, no failure
            # count, nothing against the file's 90 s) and the next try resumes from its bytes. A cut try ran at least
            # TRY_MIN, so steady means at least 600 KB more in the partial file: a file of N bytes has at most
            # N / 600,000 such cuts.
            current_size = size_of(part)
            steady = error.deadline and (current_size - resumed_from) * TIME_SCALE >= STEADY_RATE * (time.monotonic() - started)
            if steady:
                say("Still downloading %s (%s of %s)." % (grant["assetId"], format_bytes(current_size), format_bytes(grant["bytes"])))
                continue
            charge()
            if not error.passing:
                raise
            failure = error
        if failure is None:
            size = size_of(part)
            if size < grant["bytes"]:
                failure = NetworkFailure("the connection ended early")
            elif size == grant["bytes"] and digest_of(part) == grant["sha256"]:
                os.replace(part, file_path)
                CLIPS[1] = True
                return "done"
            else:
                charge()
                remove(part)
                if resumed_from > 0 and not tries["restarted"]:
                    tries["restarted"] = True
                    say("Resumed download of %s did not verify; downloading it again from the start." % grant["assetId"])
                    continue
                raise IntegrityError("SHA-256 mismatch for %s" % grant["assetId"])
        # The failed try's own time counts against the run's budget up to the idle timeout, the waits in full.
        RETRY_SPENT[0] += min(time.monotonic() - started, DOWNLOAD_IDLE)
        charge()
        wait = next_wait(tries, failure)
        if wait is None:
            count_held(failure)
            raise failure
        if isinstance(failure, ApiError):
            say("Download of %s answered %s %s; trying again in %d s." % (grant["assetId"], failure.status, failure.code, -(-wait // 1)))
        else:
            say("Download of %s interrupted (%s); resuming from byte %d in %d s." % (grant["assetId"], failure, size_of(part), -(-wait // 1)))
        time.sleep(wait)


def download_held(error):
    """Why a file is held back when its download failed for good: the delivery host's own code and next step, a
    connection that kept failing, or bytes that did not match. None for anything else (the folder cannot be written, a
    fault of the importer), which stops the run."""
    if isinstance(error, ApiError):
        return error.status, error.code, error.next_action
    if isinstance(error, NetworkFailure) and error.deadline:
        return "", "slow_line", "The line was slower than %d KB/s, so this file did not finish: run the importer again and it continues from the bytes already here." % (TRY_MIN_RATE // 1000)
    if isinstance(error, NetworkFailure):
        return "", "download_failed", "The download kept failing (%s): run the importer again later to get it." % error
    if isinstance(error, IntegrityError):
        return "", "integrity_failed", "%s: run the importer again later to get it." % error
    if isinstance(error, NotTried):
        return "", "download_failed", "Not tried: %s. Run the importer again later to get it." % error
    return None


def already_imported(file_path, asset):
    try:
        return os.path.getsize(file_path) == asset["bytes"] and digest_of(file_path) == asset["sha256"]
    except (OSError, ValueError, KeyError, TypeError):
        return False


def list_owned_exercises(keyless):
    """The licensed exercises of the account (or of the sample account when keyless), the sample facts, and
    MoveKit Hosted in one line while it is on sale and this account does not have it. A page that cannot be read (not
    JSON, no list of exercises, no cursor) stops the listing: nothing is imported from half an answer."""
    owned = []
    sample = None
    hosted = None
    account = None
    cursor = None
    while True:
        query = {"access": "licensed", "limit": "100"}
        if cursor:
            query["cursor"] = cursor
        page = api("/exercises?" + urlencode(query), keyless=keyless)
        following = page["page"].get("nextCursor") if isinstance(page.get("page"), dict) else False
        if not isinstance(page.get("data"), list) or not (following is None or (isinstance(following, str) and following)):
            raise ListingUnreadable(keyless)
        owned.extend(exercise for exercise in page["data"] if isinstance(exercise, dict) and exercise.get("access") == "licensed")
        if isinstance(page.get("meta"), dict) and isinstance(page["meta"].get("sample"), dict):
            sample = page["meta"]["sample"]
        if isinstance(page.get("meta"), dict):
            account = account_id(page["meta"].get("account")) or account
            hosted = hosted_offer(page["meta"].get("hosted")) or hosted
        cursor = following
        if not cursor:
            return owned, sample, hosted, account


def request_grants(asset_ids, keyless):
    """Request grants in order. A network error or a server error (500, 502, 504) is tried again after a pause;
    503 and rate limits wait inside api()."""
    last_error = None
    for attempt in range(1, LINK_ATTEMPTS + 1):
        try:
            response = api("/deliveries", {"assetIds": asset_ids}, keyless=keyless)
        except ApiError as error:
            if not (error.status >= 500 and error.status != 503):
                raise
            last_error = error
        except (OSError, ValueError, http.client.HTTPException) as error:
            last_error = error
        else:
            grants = response.get("data") if isinstance(response, dict) else None
            # An answer that cannot be read stops the run at once, in both importers: asking again would get the same.
            if not isinstance(grants, list) or not all(isinstance(grant, dict) for grant in grants):
                raise ValueError("the download links answer could not be read")
            if [grant.get("assetId") for grant in grants] != list(asset_ids):
                raise ValueError("the grants do not match the requested asset ids")
            return grants
        if attempt < LINK_ATTEMPTS:
            wait = attempt + random.random()
            say("The download links request failed (%s); trying again in %d s." % (last_error, wait + 0.999))
            time.sleep(wait)
    raise last_error


def grants_for(asset_ids, keyless, held):
    """Download links for these files. A file whose links for today are used up (429 link_limit_exceeded, named in
    error.assetId) is held back and the others are asked for again; the grants come back in the order of those still wanted."""
    wanted = list(asset_ids)
    while wanted:
        try:
            return request_grants(wanted, keyless)
        except ApiError as error:
            if error.code != "link_limit_exceeded" or error.asset_id not in wanted:
                raise
            held.add(error.asset_id, error.status, error.code, error.next_action, keyless)
            wanted = [asset_id for asset_id in wanted if asset_id != error.asset_id]
    return []


class HeldFiles:
    """Files the server holds back for now, or that failed. Each is said once, in one line, then left out: the rest of
    the import carries on, catalog.json, status.json and README.md are written for what arrived, and the run ends
    non-zero, unless every missing file is a sample file of a run with a key (the sample is extra there)."""

    def __init__(self):
        self.files = {}

    def add(self, asset_id, status, code, next_action, keyless, quiet=False):
        if asset_id in self.files:
            return
        daily = code in DAILY_REFUSALS or (keyless and code == "delivery_limit_exceeded")
        follow = "Run the importer again after 00:00 UTC to get it." if daily else (next_action or "Run the importer again later to get it.")
        self.files[asset_id] = {"assetId": asset_id, "code": code, "next": follow, "sample": keyless}
        if not quiet:
            say("Skipped %s: %s. %s" % (asset_id, " ".join(str(piece) for piece in (status, code) if piece != ""), follow))


def assets_of(exercise):
    """An exercise's asset descriptors, as dicts; anything else the server sends there is ignored."""
    assets = exercise.get("assets") if isinstance(exercise, dict) else None
    return [asset for asset in assets if isinstance(asset, dict)] if isinstance(assets, list) else []


def files_of(record):
    """The file entries of a catalogue row, as dicts."""
    files = record.get("files") if isinstance(record, dict) else None
    return [file for file in files.values() if isinstance(file, dict)] if isinstance(files, dict) else []


def own_entry(file):
    """A file entry of the last catalogue the importer can treat as its own: a path inside the current folder or the
    import folder, with the importer's own file name, a whole number of bytes and a SHA-256. Returns the absolute path,
    or None."""
    if not isinstance(file, dict) or not isinstance(file.get("path"), str) or not isinstance(file.get("bytes"), int) or isinstance(file.get("bytes"), bool) or not isinstance(file.get("sha256"), str):
        return None
    source = os.path.abspath(os.path.join(IMPORT_DIR, file["path"]))
    return source if IMPORTER_FILE.fullmatch(os.path.basename(source)) and inside_known(source) else None


def inside_known(target):
    """Inside the folder the importer runs from, the import folder, or the clips folder in use (which
    MOVEKIT_ASSETS_DIR may put outside both): the only places a recorded path is ever read from."""
    try:
        relative = os.path.relpath(target, os.path.abspath(ASSETS_DIR))
    except ValueError:
        relative = os.pardir
    return inside_project(target) or relative == "." or (not relative.startswith("..") and not os.path.isabs(relative))


def known_folders(records):
    """The clips folders the importer knows, absolute: this run's, the last run's, the one a stopped run was filling,
    the default one, those the last catalogue's paths name and those the last status.json listed, as far as they lie
    inside the project, the import folder or the clips folder in use. Unused files are found in them on every run, from
    what is on disk, until the user removes them."""
    folders = [os.path.abspath(ASSETS_DIR), PREVIOUS_ASSETS, os.path.abspath(os.path.join(IMPORT_DIR, "assets"))]
    for record in records.values():
        for file in files_of(record):
            if recorded_folder(file.get("path")):
                folders.append(os.path.dirname(os.path.abspath(os.path.join(IMPORT_DIR, file["path"]))))
    status = LAST_STATUS if isinstance(LAST_STATUS, dict) else {}
    mark = status.get("lastRunFailed") if isinstance(status.get("lastRunFailed"), dict) else {}
    for folder in [status.get("assetsDir"), mark.get("assetsDir")] + (status["folders"] if isinstance(status.get("folders"), list) else []):
        if recorded_folder(folder):
            folders.append(os.path.abspath(os.path.join(IMPORT_DIR, folder)))
    return [folder for folder in dict.fromkeys(folders) if inside_known(folder)]


class PreviousCatalog:
    """The last run's catalogue, if any, by exercise id; how many of its rows came from an account (not the sample);
    and, by file name, where a verified copy of a file may already be: the paths the catalogue gives, the last run's
    clips folder and the default one. Nothing outside the current folder or the import folder is ever read."""

    def __init__(self):
        self.records = {}
        exercises = LAST_CATALOG.get("exercises") if isinstance(LAST_CATALOG, dict) else None
        for record in exercises if isinstance(exercises, list) else []:
            if isinstance(record, dict) and isinstance(record.get("id"), str):
                self.records[record["id"]] = record
        # Round sixteen (L1): read only, as the records in it are.
        self.records = FrozenDict(self.records)
        self.account_rows = len([record for record in self.records.values() if record.get("sample") is not True])
        self.folders = known_folders(self.records)

    def sources_for(self, name):
        # The folders the last catalogue's paths name are among the known folders, so a file's name is enough to find it.
        return [os.path.join(folder, name) for folder in self.folders]


def copy_from_previous(asset, target, previous):
    """A verified copy of this file where the last run left it (another clips folder): copied to this run's target,
    never downloaded again. The source is only read. Returns the source, or None."""
    for source in previous.sources_for(os.path.basename(target)):
        # The target was checked a moment ago and does not verify, so a source that does is another file, however spelled.
        if source == target or not already_imported(source, asset):
            continue
        copy_into(source, target)
        return source
    return None


def unused_files(folders, kept, expected):
    """Files the new catalogue does not use, found on disk on every run in the clips folders the importer knows: the
    ones with the importer's own file names, and the temporary files of a stopped run. In this run's folder the files
    the server lists now are in use (or will be, once their pair arrives). The same file under another spelling (a
    link, a capital letter) is still in use. Never touched: reported until the user removes them."""
    kept_ids = set()
    for file in kept:
        try:
            info = os.stat(file)
        except (OSError, ValueError):
            continue
        if info.st_ino:
            kept_ids.add((info.st_dev, info.st_ino))
    unused = {}
    for folder in folders:
        try:
            names = os.listdir(folder)
        except (OSError, ValueError):
            continue
        current = folder == os.path.abspath(ASSETS_DIR)
        for name in sorted(names):
            if not IMPORTER_FILE.fullmatch(name) and not IMPORTER_PART.fullmatch(name):
                continue
            file_path = os.path.join(folder, name)
            if file_path in kept or (current and name in expected):
                continue
            try:
                info = os.lstat(file_path)
            except (OSError, ValueError):
                continue
            key = (info.st_dev, info.st_ino)
            if not stat.S_ISREG(info.st_mode) or (info.st_ino and (key in kept_ids or key in unused)):
                continue
            unused[key if info.st_ino else file_path] = file_path
    return sorted(unused.values())


def unused_lines(unused):
    """One line per folder for the files no longer used, and what to do with them: the importer never deletes a file."""
    by_folder = {}
    for file in unused:
        by_folder.setdefault(os.path.dirname(file), []).append(os.path.basename(file))
    lines = []
    for folder, names in by_folder.items():
        try:
            others = [name for name in os.listdir(folder) if name not in names]
        except OSError:
            others = []
        label = "%s/" % (relative_path(folder) or "a folder outside this one")
        what = "%d file%s in %s %s no longer used by %s/catalog.json" % (len(names), "" if len(names) == 1 else "s", label, "is" if len(names) == 1 else "are", DIR_LABEL)
        one = len(names) == 1
        if folder != os.path.abspath(ASSETS_DIR) and not others:
            lines.append("%s; delete that folder yourself when your app no longer reads it." % what)
        else:
            lines.append("%s (status.json lists %s under \"unused\"); delete %s yourself when your app no longer reads %s." % (what, "it" if one else "them", "it" if one else "them", "it" if one else "them"))
    return lines


class ImportRefused(Exception):
    """A run refused before anything was written: its lines are printed and nothing changes, status.json included."""

    def __init__(self, lines):
        super().__init__(" ".join(lines))
        self.lines = lines


def refuse_over_account(previous, why, forward, override=""):
    """A run must never swap an account's catalogue for the sample's or another account's. The lines: why, the way
    forward (where keys are made, the server's own next step when it sent one), and, when the person may choose to
    replace it, how: the person decides, never an agent, and the override is for one run, never in CI or a build script."""
    count = previous.account_rows
    raise ImportRefused([
        "MoveKit import stopped: %s, and the last import here (%s/catalog.json) has %d exercise%s from a MoveKit account, which this run would replace. Nothing was changed." % (why, DIR_LABEL, count, "" if count == 1 else "s"),
        forward,
    ] + ([override] if override else []))


def override_line(what, step=""):
    """The one way past those stops, in words an agent cannot read as leave to use it: the person chooses, for one run."""
    return "Replacing it with %s is the person's choice, never an agent's: an agent stops here and asks them. If they choose it, %srun once with MOVEKIT_REPLACE_IMPORT=1, for that run only, and never put it in CI or a build script." % (what, step)


def other_import_folder():
    """Where to import instead when catalog.json or status.json here is not the importer's: a folder next to this one,
    never inside it (the project's own files are there), whose two files are absent or the importer's own. For the
    folder the importer runs from (or one outside it), a folder in it."""
    here = os.path.abspath(IMPORT_DIR)
    if here != os.path.abspath(os.curdir) and inside_project(os.path.dirname(here)):
        candidates = [os.path.join(os.path.dirname(here), "movekit"), "%s-%s" % (here, "import" if os.path.basename(here) == "movekit" else "movekit")]
    else:
        candidates = [os.path.abspath("movekit"), os.path.abspath("movekit-import")]

    def free(folder):
        return folder != here and not own_file(os.path.join(folder, "catalog.json"), own_catalog)["foreign"] and not own_file(os.path.join(folder, "status.json"), own_status)["foreign"]

    return relative_path(next((folder for folder in candidates if free(folder)), candidates[-1])) or "movekit-import"


# What to do when the API's list of exercises cannot be read.
LISTING_FORWARD = "Run the importer again in a few minutes. If it stops the same way, download the importer again (a newer one may read the answer), and if that does not help, tell MoveKit at https://movekit.com/contact."


class ListingUnreadable(ValueError):
    def __init__(self, keyless):
        super().__init__("the API's answer to the list of %s exercises could not be read" % ("sample" if keyless else "this key's"))


def empty_key_line():
    """The empty MOVEKIT_API_KEY= line that decided there is no key, named."""
    return 'the last MOVEKIT_API_KEY line in %s has nothing after "=", which means no key%s' % (KEY_EMPTY_IN, " (and .env is not read)" if KEY_EMPTY_IN == ".env.local" else "")


def keys_url():
    """Where keys are made: the address the last run recorded (the API's own), else the purchases page."""
    recorded = LAST_STATUS.get("keysUrl") if isinstance(LAST_STATUS, dict) else None
    return recorded if isinstance(recorded, str) and re.fullmatch(r"https://\S+", recorded) else KEYS_URL


def account_id(value):
    """The opaque id a keyed listing gives its account (meta.account), or None."""
    return value if isinstance(value, str) and re.fullmatch(r"acct_[0-9a-f]{16}", value) else None


# The account the last import came from: status.json's, else catalog.json's (a project may keep only the catalogue).
LAST_ACCOUNT = account_id(LAST_STATUS.get("account") if isinstance(LAST_STATUS, dict) else None) or account_id(LAST_CATALOG.get("account") if isinstance(LAST_CATALOG, dict) else None)


# The step of a run a stop interrupts: before catalog.json, after it, or after status.json too.
WRITTEN_SO_FAR = ["nothing"]


def refuse_foreign_folder(what):
    """A catalog.json or status.json that is not the importer's own is never read, written or marked, and the folder
    that holds one is not the importer's to install into either."""
    for found in (LAST_CATALOG_FILE, LAST_STATUS_FILE):
        if found["foreign"]:
            raise ImportRefused(["MoveKit %s stopped: %s is not a file this importer wrote, so nothing was changed. Choose another import folder for MoveKit with MOVEKIT_IMPORT_DIR, for example MOVEKIT_IMPORT_DIR=%s." % (what, relative_path(found["file"]) or os.path.basename(found["file"]), quoted(other_import_folder()))])


def version_of(text):
    """The version line of an importer's source ("movekit-import version 2026.11.21"), as numbers; None when it has none."""
    match = re.search(r"^\W*movekit-import version ([0-9]+(?:\.[0-9]+)*)\s*$", "\n".join(text.split("\n")[:12]), re.M)
    return [int(piece) for piece in match.group(1).split(".")] if match else None


def compare_versions(left, right):
    size = max(len(left), len(right))
    left, right = left + [0] * (size - len(left)), right + [0] * (size - len(right))
    return (left > right) - (left < right)


# The first two lines of every MoveKit importer released so far: a copy that starts with one of them is the importer's,
# whether or not it has a version line (copies made before 21 Nov 2026 have none, and count as older).
RELEASED_HEADS = (
    "\"\"\"Download MoveKit videos and posters to assets/ and write catalog.json, status.json\nand README.md (how an app serves and plays the files).",
    "\"\"\"Download MoveKit videos and posters to assets/ and write catalog.json and status.json.\nRun: python3 import.py (Python 3.9 or newer, standard library only).",
    "\"\"\"Download owned videos and posters to assets/ and write catalog.json.\nRun: python3 import.py (Python 3.9 or newer, standard library only).",
    "\"\"\"MoveKit Connect: download the owned library (videos and posters) into your app.\n",
    "\"\"\"MoveKit Connect: import the owned library, then request one Hosted grant.\n",
)
# A digest of every released import.py (its text with LF line endings, the first 16 hexadecimal characters of its
# SHA-256): an older copy with one of these is as released and is simply replaced; any other (an edited copy) is kept
# beside the new one first. Raising the version line means adding the old file's digest here.
RELEASED_DIGESTS = {
    "00fb634f66cf3424",
    "1ce2dff6dd3d299e",
    "36917fa83f5996e2",
    "481786d3363faa10",
    "661dd4d5c88a622b",
    "673efbbaf3c0cfa7",
    "6a7aa02bfcf190ab",
    "6ded49b71fd56ee6",
    "708a8d54e5682588",
    "87ff4b4d145ac70c",
    "98414d52f20b7709",
    "a5a141ed255ee300",
    "a5ceab139a7c37be",
    "a9be1c3ae23b2597",
    "aa6d618ac20db42e",
    "b505f3e75a279b5f",
    "b5facd3e878256a8",
    "b840d87a316385a3",
    "d6f5abee2a2a986f",
    "dc630fe07edfeb2e",
    "dc96a573fc4b47aa",
    "e15998d3f59ad89b",
    "e6e64e273ce56938",
    "e87ad133bfee2f05",
    "f7f5903e4ba7f1e2",
    "107f15e5e4393434",
    "d603dec38b01c7e2",
    "eb18aba00093966b",
    "4bd476852c5682fa",
    "e2a54d89d8248b1d",
    "19ad93aed6239809",
    "e90ed878b2f380da",
    "48eb0820f67aa994",
    "ab319f1337a14008",
}


def install():
    """--install: a copy of this importer at <import dir>/import.py, for a project to run (the skill's and the prompt's
    first step). Written only when there is none, or the one there is this importer (one of its released first lines)
    of an older version or of none; never through a link (at the file, the import folder or a folder above it), never
    over a file of the project's own, and never into a folder whose catalog.json or status.json is not the importer's.
    An older copy that differs from every released one is kept beside the new one as import.py.before-<version>.
    Through a temporary file of this run and a rename, as every file it writes."""
    refuse_foreign_folder("install")
    source = os.path.abspath(__file__)
    target = os.path.join(IMPORT_DIR, os.path.basename(source))
    label = relative_path(target) or os.path.basename(target)
    def plain(text):
        """An importer's text as it is compared: LF line endings, no byte order mark, no first line the try-out bench adds."""
        return re.sub(r"\A(?://|#) MoveKit try-out bench copy:[^\n]*\n", "", text.lstrip("\ufeff").replace("\r\n", "\n"))

    with open(source, encoding="utf-8", newline="") as handle:
        own = plain(handle.read())
    version = version_of(own)
    if not version:
        raise ValueError("this importer has no version line, so it cannot install itself")

    def head(text):
        return "\n".join(text.split("\n")[:2])

    def lstat_or_none(file_path):
        try:
            return os.lstat(file_path)
        except (OSError, ValueError):
            return None

    run = " ".join((["MOVEKIT_IMPORT_DIR=%s" % quoted(relative_path(IMPORT_DIR) or "<MOVEKIT_IMPORT_DIR>")] if os.environ.get("MOVEKIT_IMPORT_DIR") else []) + (["MOVEKIT_ASSETS_DIR=%s" % quoted(relative_path(ASSETS_DIR) or "<MOVEKIT_ASSETS_DIR>")] if os.environ.get("MOVEKIT_ASSETS_DIR") else []) + ["python3 %s" % quoted(label)])
    # No link (or file) at the import folder, nor at any folder between it and the folder the importer runs from.
    here = os.path.abspath(IMPORT_DIR)
    steps = relative_path(here)
    folders = [os.path.join(os.path.abspath(os.curdir), *steps.split("/")[:index + 1]) for index in range(len(steps.split("/")))] if steps and steps != "." and not steps.startswith("..") else [here]
    for folder in folders:
        found_folder = lstat_or_none(folder)
        if found_folder is not None and not stat.S_ISDIR(found_folder.st_mode):
            raise ImportRefused(["MoveKit install stopped: %s/ is not a folder (a link or a file), so nothing was written." % (relative_path(folder) or os.path.basename(folder))])
    info = lstat_or_none(target)
    if info is not None and not stat.S_ISREG(info.st_mode):
        raise ImportRefused(["MoveKit install stopped: %s is not a regular file (a link or a folder), so it was left as it is and nothing was written." % label])
    backup = None
    if info is not None:
        with open(target, encoding="utf-8", errors="replace", newline="") as handle:
            current = plain(handle.read())
        found = version_of(current)
        if head(current) not in RELEASED_HEADS and head(current) != head(own):
            raise ImportRefused(["MoveKit install stopped: %s is not the MoveKit importer, so it was left as it is and nothing was written. Choose another import folder for MoveKit with MOVEKIT_IMPORT_DIR, for example MOVEKIT_IMPORT_DIR=%s." % (label, quoted(other_import_folder()))])
        # A copy of this version or a newer one is kept as it is: an older importer (a skill's cached copy) never
        # replaces a later release.
        if found and compare_versions(found, version) >= 0:
            say("%s is the MoveKit importer, version %s, as new as this one or newer: it was kept. Run it from the project root: %s" % (label, ".".join(str(piece) for piece in found), run))
            return
        if hashlib.sha256(current.encode("utf-8", "surrogateescape")).hexdigest()[:16] not in RELEASED_DIGESTS:
            backup = "%s.before-%s" % (target, ".".join(str(piece) for piece in version))
            if lstat_or_none(backup) is not None:
                raise ImportRefused(["MoveKit install stopped: %s has changes of its own, and %s, where they would be kept, is already there, so nothing was written. Move one of them away, then install again." % (label, relative_path(backup) or os.path.basename(backup))])
    os.makedirs(IMPORT_DIR, exist_ok=True)
    if backup:
        with open(target, "rb") as reader, open(backup, "xb") as writer:
            shutil.copyfileobj(reader, writer, CHUNK)
        say("%s had changes of its own: they are kept in %s." % (label, relative_path(backup) or os.path.basename(backup)))
    copy_into(source, target)
    say("%s %s, the MoveKit importer, version %s. Run it from the project root: %s" % ("Updated" if info is not None else "Installed", label, ".".join(str(piece) for piece in version), run))
    # Installed from a folder mktemp -d made (tmp.<letters and digits> in TMPDIR, else /tmp) that holds nothing but this
    # file: that copy is not needed any more.
    origin = os.path.dirname(source)
    try:
        made_for_it = bool(re.fullmatch(r"tmp\.[A-Za-z0-9]{6,}", os.path.basename(origin))) and os.path.realpath(os.path.dirname(origin)) == os.path.realpath(os.environ.get("TMPDIR") or "/tmp") and os.listdir(origin) == [os.path.basename(source)]
    except OSError:
        made_for_it = False  # A folder it cannot read is not named.
    if made_for_it:
        say("The copy it was installed from, in %s, is not needed any more: it is safe to delete." % origin)


def main():
    refuse_foreign_folder("import")
    if IMPORT_LIMIT is None:
        raise ValueError("MOVEKIT_IMPORT_LIMIT must be a whole number: how many files to import, or 0 for all of them.")
    previous = PreviousCatalog()
    replace = os.environ.get("MOVEKIT_REPLACE_IMPORT") == "1"
    key_where = "The key is read from MOVEKIT_API_KEY in the environment, then .env.local, then .env, in the folder you run the importer from"
    # A key that is there but wrong stops the run: it never falls back to the sample, and it is never printed.
    key_problem = "holds a space, a line break or another control character" if re.search(r"[\x00-\x20\x7f-\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]", API_KEY) else "is not a MoveKit key (it does not start with mk_live_)" if API_KEY and not API_KEY.startswith("mk_live_") else None
    if key_problem:
        if previous.account_rows:
            refuse_over_account(previous, "%s %s" % (KEY_FROM, key_problem), "Copy the key again from %s." % keys_url())
        raise ValueError("%s %s, so it was not sent. Copy the key again from %s." % (KEY_FROM, key_problem, keys_url()))
    if not API_KEY and previous.account_rows and not replace:
        refuse_over_account(previous, empty_key_line() if KEY_EMPTY_IN else "no MoveKit key was found", "%s; keys are made at %s." % (key_where, keys_url()), override_line("the sample"))
    # A clips folder the last run put outside this folder is never switched away from in silence.
    if LAST_FOLDER_OUTSIDE and not os.environ.get("MOVEKIT_ASSETS_DIR"):
        where = relative_path(os.path.join(IMPORT_DIR, LAST_FOLDER))
        raise ImportRefused(["MoveKit import stopped: the last run put the clips in %s, outside the folder you run the importer from, and this run would put them in %s/ instead. To keep them where they are, run it with MOVEKIT_ASSETS_DIR=%s; nothing was changed." % ("%s/" % where if where else "a folder on another drive", relative_path(os.path.join(IMPORT_DIR, "assets")) or "assets", quoted(where) if where else "<that folder>")])
    assert_safe_origin(API_BASE, "MOVEKIT_API_BASE_URL")
    # Before anything is asked of the server: the catalogue must be able to point at the assets folder.
    if ASSETS_FROM_CATALOG is None:
        raise ValueError("MOVEKIT_ASSETS_DIR must be on the same drive as the import folder, so catalog.json can point at its files.")
    mode = "account" if API_KEY else "sample"
    # Account rows first, then sample rows the account lacks, each tagged with where its files come from.
    account_owned, account_hosted, account_of_key = [], None, None
    if mode == "account":
        try:
            account_owned, _, account_hosted, account_of_key = list_owned_exercises(False)
        except ListingUnreadable as error:
            raise ImportRefused(["MoveKit import stopped: %s, so nothing was changed." % error, LISTING_FORWARD]) from None
        except ApiError as error:
            # A key the API refuses never replaces an account's import, the override included: without the key, the
            # person can choose the sample.
            if previous.account_rows and error.status in (401, 403):
                said = "The server says: %s " % " ".join(str(error.next_action).split()) if error.next_action else ""
                refuse_over_account(previous, "the API refused the key (%s %s)" % (error.status, error.code), "%sKeys are made at %s." % (said, keys_url()), override_line("the sample", "remove the key and "))
            raise
        # The key works, but its listing would empty or swap an account's import: the same stop, unless the person chose it.
        last_account = LAST_ACCOUNT
        why = "the API listed no exercises for this key" if not account_owned else "this key belongs to another MoveKit account than the last import here" if last_account and account_of_key and last_account != account_of_key else None
        if why and previous.account_rows and not replace:
            refuse_over_account(previous, why, "If this key is not the one meant for this app, the right key is at %s." % keys_url(), override_line("this key's exercises"))
    sample_owned, sample_facts, sample_hosted = [], None, None
    # Whether this run saw the sample's listing: if not, the last run's sample exercises are kept as they were.
    listing_complete = True
    try:
        sample_owned, sample_facts, sample_hosted, _ = list_owned_exercises(True)
    except Exception as error:
        if mode == "sample" and isinstance(error, ListingUnreadable):
            raise ImportRefused(["MoveKit import stopped: %s, so nothing was changed." % error, LISTING_FORWARD]) from None
        if mode == "sample":
            raise
        listing_complete = False
        say("Could not list the sample exercises (%s); importing your account only." % error)
    owned_ids = {exercise.get("id") for exercise in account_owned}
    owned = [(exercise, False) for exercise in account_owned]
    owned += [(exercise, True) for exercise in sample_owned if exercise.get("id") not in owned_ids]
    os.makedirs(IMPORT_DIR, exist_ok=True)
    os.makedirs(ASSETS_DIR, exist_ok=True)
    assets = [dict(asset, keyless=keyless, exerciseId=exercise.get("id")) for exercise, keyless in owned for asset in assets_of(exercise)]
    # Exercises with a sample file this importer cannot take: that file is listed as unsupported, not as unlisted.
    unsupported = set()
    selected = assets[:IMPORT_LIMIT] if IMPORT_LIMIT > 0 else assets
    pending = []
    skipped = 0
    # Files copied from where the last run left them, by source: never downloaded again, and reported if unused.
    copied_from = {}
    held = HeldFiles()
    for asset in selected:
        try:
            file_path = local_file(asset_path(asset.get("id"), asset.get("version"), asset.get("mediaType")))
        except ValueError:
            # A sample file this importer cannot take (a new media type, id or version shape) is listed, never fatal.
            # A file of the account's own is a reason to stop, as before: its id or version may be unsafe.
            if not asset["keyless"]:
                raise
            label = asset["id"] if isinstance(asset.get("id"), str) else json.dumps(asset.get("id"))
            unsupported.add(asset["exerciseId"])
            held.add(label, "", "unsupported_file", "A newer importer may take it: download import.py again, then run it.", True, True)
            say("Skipped %s: a sample file this importer cannot save safely (its id, version or media type is new to it). A newer importer may take it: download import.py again, then run it." % re.sub(r"[^A-Za-z0-9_.-]", "?", label)[:120])
            continue
        # A link, a folder or a device at the file's name is never written through or replaced: the file is held back.
        if not_a_file(file_path):
            held.add(asset["id"], "", "file_in_the_way", "%s is not a regular file, so it was left as it is: move it away, then run the importer again." % (relative_path(file_path) or os.path.basename(file_path)), asset["keyless"])
            continue
        if already_imported(file_path, asset):
            skipped += 1
            continue
        source = copy_from_previous(asset, file_path, previous)
        if source:
            copied_from[source] = asset
            skipped += 1
            continue
        pending.append(asset)
    if copied_from:
        sources = list(dict.fromkeys(relative_path(os.path.dirname(source)) or "another folder" for source in copied_from))
        say("Copied %d file%s from %s to %s: nothing was downloaded again for %s." % (len(copied_from), "" if len(copied_from) == 1 else "s", ", ".join(sources), ASSETS_LABEL, "it" if len(copied_from) == 1 else "them"))

    imported = 0
    imported_bytes = 0
    pending_bytes = sum(asset["bytes"] for asset in pending if isinstance(asset.get("bytes"), int))
    if pending:
        say("Downloading %d files (%s) to %s%s." % (len(pending), format_bytes(pending_bytes), ASSETS_LABEL, "; %d already there" % skipped if skipped else ""))
    listed = {asset["id"]: asset for asset in pending}
    # Account files are granted with the key, sample files without it, so each batch has one source.
    batches = []
    for keyless in (False, True):
        group = [asset for asset in pending if asset["keyless"] == keyless]
        batches += [(group[start:start + BATCH_SIZE], keyless) for start in range(0, len(group), BATCH_SIZE)]
    # A refusal that holds back every later file of its kind today (the sample's or the account's): no more requests for them.
    closed = {}
    # Each file's tries after passing faults, kept across fresh links.
    tries = {}

    def close_kind(keyless, files, status, code, next_action):
        closed[keyless] = (status, code, next_action)
        waiting = [asset_id for asset_id in files if asset_id not in held.files]
        if waiting:
            say("%s is held back for today (%s %s): skipping %d file%s. Run the importer again after 00:00 UTC to get %s." % ("The sample" if keyless else "Your account", status, code, len(waiting), "" if len(waiting) == 1 else "s", "it" if len(waiting) == 1 else "them"))
        for asset_id in waiting:
            held.add(asset_id, status, code, next_action, keyless, quiet=True)

    renewals_of = {}
    clock = None
    for batch, keyless in batches:
        ids = [asset["id"] for asset in batch]
        done = set()
        if clock:
            for asset_id in ids:
                held.add(asset_id, "", "clock_ahead", clock, keyless, quiet=True)
            continue
        if keyless in closed:
            close_kind(keyless, ids, *closed[keyless])
            continue
        # Round fifteen (L4): once the run's tries are over, no more links are asked for (each one spends one of the day's).
        if no_more_tries():
            status_code, code, follow = download_held(NotTried(no_more_tries()))
            for asset_id in ids:
                held.add(asset_id, status_code, code, follow, keyless)
            continue
        try:
            # Download each batch before requesting the next.
            grants = grants_for(ids, keyless, held)
            renewals, since_renewal, fresh = 0, BYTES_RECEIVED[0], True
            index = 0
            while index < len(grants):
                # Links that look expired as they arrive: this computer's clock, not the links. Held, said once, no more asked.
                if fresh:
                    clock = clock_says(grants[index:])
                fresh = False
                if clock:
                    say(clock)
                    for rest in grants[index:]:
                        held.add(rest["assetId"], "", "clock_ahead", clock, keyless, quiet=True)
                    break
                grant = grants[index]
                asset = listed.get(grant.get("assetId"))
                # A link for another version than the listing's (a correction published during this run): held back, so
                # the catalogue keeps the last verified version and the next run gets the new one.
                if asset is None or grant.get("version") != asset.get("version") or grant.get("sha256") != asset.get("sha256") or grant.get("bytes") != asset.get("bytes"):
                    held.add(grant.get("assetId"), "", "version_changed", "MoveKit published a new version of this file during the run: run the importer again to get it.", keyless)
                    index += 1
                    continue
                file_path = local_file(asset_path(asset["id"], asset["version"], asset["mediaType"]))
                try:
                    # The file's count of tries goes on across fresh links, so a fresh link never resets its 90 s.
                    outcome = download(grant, file_path, tries.setdefault(grant["assetId"], {"failures": 0, "first": None, "restarted": False}))
                except (ApiError, NetworkFailure, IntegrityError, NotTried) as error:
                    # A file that failed for good is held back like any other, and the run goes on with the rest.
                    status_code, code, follow = download_held(error)
                    held.add(grant["assetId"], status_code, code, follow, keyless)
                    if isinstance(error, ApiError) and error.code in WHOLE_DAY_REFUSALS:
                        close_kind(keyless, [rest["assetId"] for rest in grants[index + 1:]], error.status, error.code, error.next_action)
                        break
                    index += 1
                    continue
                if outcome == "done":
                    done.add(grant["assetId"])
                    imported += 1
                    imported_bytes += grant["bytes"]
                    # One line every few files, not one per file: enough to show progress, short enough to read.
                    if imported % PROGRESS_EVERY == 0 or imported == len(pending):
                        say("Downloaded %d of %d files (%s of %s)." % (imported, len(pending), format_bytes(imported_bytes), format_bytes(pending_bytes)))
                    index += 1
                    continue
                renewal_code, renewal_next = outcome if isinstance(outcome, tuple) else (outcome, "")
                if renewals_of.get(grant["assetId"], 0) >= RENEWALS_PER_FILE or (renewals > 0 and BYTES_RECEIVED[0] == since_renewal):
                    # Fresh links did not help (the sample's per-address daily limit, the link's own, a host that refuses
                    # them): this file is held, and the rest go on with the links they have, asking for no more.
                    held.add(grant["assetId"], 410 if renewal_code == "delivery_expired" else 429, renewal_code, renewal_next, keyless)
                    index += 1
                    continue
                if no_more_tries():
                    status_code, code, follow = download_held(NotTried(no_more_tries()))
                    for rest in grants[index:]:
                        held.add(rest["assetId"], status_code, code, follow, keyless)
                    break
                renewals_of[grant["assetId"]] = renewals_of.get(grant["assetId"], 0) + 1
                if renewal_code == "delivery_limit_exceeded":
                    # Only this file's link hit its request cap; keep batch-wide renewal tracking untouched so
                    # remaining grants in the batch can still renew once if they later expire.
                    say("Grant for %s expired or used up; requesting a fresh grant for it." % grant["assetId"])
                    replacement = grants_for([grant["assetId"]], keyless, held)
                    grants = grants[:index] + replacement + grants[index + 1:]
                else:
                    renewals += 1
                    since_renewal = BYTES_RECEIVED[0]
                    fresh = True
                    # The rest of the batch was issued together and expires together: renew it in one request.
                    say("Grant for %s expired or used up; requesting fresh grants for the remaining %d files." % (grant["assetId"], len(grants) - index))
                    grants = grants[:index] + grants_for([rest["assetId"] for rest in grants[index:]], keyless, held)
        except Exception as error:
            if isinstance(error, ApiError) and error.code in WHOLE_DAY_REFUSALS:
                close_kind(keyless, [asset_id for asset_id in ids if asset_id not in done], error.status, error.code, error.next_action)
                continue
            # With a key, the sample is extra: a failure there never fails the account import. Its files are still listed.
            if not keyless or mode == "sample":
                raise
            say("Could not download a sample file (%s); carrying on without it." % error)
            status_code, code = (error.status, error.code) if isinstance(error, ApiError) else ("", "download_failed")
            for asset_id in [asset_id for asset_id in ids if asset_id not in done]:
                held.add(asset_id, status_code, code, "", keyless, quiet=True)

    def previous_file(exercise_id, kind):
        """The last verified version of an exercise's file, from wherever the last run put it, copied into this run's
        clips folder when that changed; None when there is none on disk that still verifies."""
        record = previous.records.get(exercise_id)
        before = (record.get("files") if isinstance(record, dict) and isinstance(record.get("files"), dict) else {}).get(kind)
        source = own_entry(before)
        if not source or not already_imported(source, before):
            return None
        name = os.path.basename(source)
        kept = "%s/%s" % (ASSETS_FROM_CATALOG, name) if ASSETS_FROM_CATALOG else name
        target = local_file(kept)
        if not_a_file(target):
            return None
        if source != target and not already_imported(target, before):
            copy_into(source, target)
            copied_from[source] = before
        return name, {"path": kept, "bytes": before["bytes"], "sha256": before["sha256"], "mediaType": before.get("mediaType")}

    def local(exercise, keyless, kind):
        asset = next((candidate for candidate in assets_of(exercise) if isinstance(candidate.get("id"), str) and candidate["id"].endswith("-" + kind)), None)
        current = None
        if asset is not None:
            relative = None
            try:
                relative = asset_path(asset["id"], asset.get("version"), asset.get("mediaType"))
            except ValueError:
                if not keyless:
                    raise
            current = os.path.basename(relative) if relative else None
            if relative and already_imported(local_file(relative), asset):
                return {"file": {"path": relative, "bytes": asset["bytes"], "sha256": asset["sha256"], "mediaType": asset["mediaType"]}, "previous": False, "assetId": asset["id"]}
        # Not imported this run (held back, changed during the run, not taken) or not listed right now: an exercise the
        # server still lists keeps its last verified file. It is never dropped while a verified file of it is on disk.
        last = previous_file(exercise.get("id"), kind)
        if asset is not None:
            asset_id = asset["id"]
        else:
            match = re.match(r"(ex[0-9]+-(?:video|poster))-", last[0]) if last else None
            asset_id = match.group(1) if match else "ex%s-%s" % (exercise.get("id"), kind)
        # A file the server does not list right now is named under missing, whether or not an earlier one stands in.
        if asset is None and exercise.get("id") not in unsupported and asset_id not in held.files:
            held.add(asset_id, "", "not_listed", "MoveKit lists no file for it right now: run the importer again later.", keyless, True)
        if not last:
            return None
        if asset_id in held.files:
            held.files[asset_id]["previousInUse"] = True
        # The last run's file is of another version only when its name differs from the one the server lists now.
        return {"file": last[1], "previous": last[0] != current, "assetId": asset_id}

    fields = ["id", "slug", "name", "aliases", "primaryMuscles", "secondaryMuscles", "equipment", "implementsNeeded", "movementPattern", "difficulty", "durationSeconds", "description", "instructions", "commonMistakes", "version", "updatedAt"]
    records = []
    for exercise, keyless in owned:
        files = {"video": local(exercise, keyless, "video"), "poster": local(exercise, keyless, "poster")}
        # A held-back file holds its pair back too: the row keeps a video and a poster of one version, and its version
        # says which. (When the last version of the other file is not on disk any more, the row keeps what it has.)
        if files["video"] and files["poster"] and files["video"]["previous"] != files["poster"]["previous"]:
            kind = "poster" if files["video"]["previous"] else "video"
            last = previous_file(exercise.get("id"), kind)
            # Only when the last version of that file differs from the one the row has now.
            if last and last[0] != os.path.basename(files[kind]["file"]["path"]):
                held.add(files[kind]["assetId"], "", "kept_with_its_pair", "Its %s was not imported this run, so the row keeps both files of the last version: run the importer again later." % ("poster" if kind == "video" else "video"), keyless, True)
                held.files[files[kind]["assetId"]]["previousInUse"] = True
                files[kind] = {"file": last[1], "previous": True, "assetId": files[kind]["assetId"]}
        last_record = previous.records.get(exercise.get("id"))
        last_version = last_record.get("version") if isinstance(last_record, dict) else None
        any_previous = bool((files["video"] and files["video"]["previous"]) or (files["poster"] and files["poster"]["previous"]))
        record = {**{field: exercise.get(field) for field in fields}, "files": {kind: files[kind]["file"] if files[kind] else None for kind in ("video", "poster")}}
        if any_previous and isinstance(last_version, str):
            record["version"] = last_version
        if keyless:
            record["sample"] = True
        records.append(record)
    # The sample's listing failed with a key: the last run's sample exercises stay as they were, files and all, since
    # this run cannot tell whether the sample still has them.
    if not listing_complete:
        listed_ids = {exercise.get("id") for exercise, _ in owned}
        for record in previous.records.values():
            if record.get("sample") is not True or record["id"] in listed_ids:
                continue
            video, poster = previous_file(record["id"], "video"), previous_file(record["id"], "poster")
            if video and poster:
                records.append(dict(record, files={"video": video[1], "poster": poster[1]}, sample=True))
    # Only exercises with both files reach the catalog, so an app never gets a blank player.
    exercises = [record for record in records if record["files"]["video"] and record["files"]["poster"]]
    kept = {os.path.abspath(os.path.join(IMPORT_DIR, record["files"][kind]["path"])) for record in exercises for kind in ("video", "poster")}
    # The file names the server lists now: in this run's folder they are in use, or will be on the next run.
    expected = set()
    for asset in assets:
        try:
            expected.add(os.path.basename(asset_path(asset.get("id"), asset.get("version"), asset.get("mediaType"))))
        except ValueError:
            pass
    unused = unused_files(known_folders(previous.records), kept, expected)
    from_sample = len([record for record in exercises if record.get("sample")])
    facts = sample_facts or {}
    catalogue_total = facts.get("catalogueTotal") if isinstance(facts.get("catalogueTotal"), int) and not isinstance(facts.get("catalogueTotal"), bool) else None
    packs_url = facts.get("packsUrl") if isinstance(facts.get("packsUrl"), str) and facts.get("packsUrl") else PACKS_URL
    total_bytes = sum(record["files"]["video"]["bytes"] + record["files"]["poster"]["bytes"] for record in exercises)
    hosted = account_hosted if mode == "account" else sample_hosted
    slug_of = {asset.get("id"): exercise.get("slug") for exercise, _ in owned for asset in assets_of(exercise) if isinstance(asset.get("id"), str)}
    for exercise, _ in owned:
        for kind in ("video", "poster"):
            record = previous.records.get(exercise.get("id"))
            before = (record.get("files") if isinstance(record, dict) and isinstance(record.get("files"), dict) else {}).get(kind)
            match = re.match(r"(ex[0-9]+-(?:video|poster))-", os.path.basename(before["path"])) if isinstance(before, dict) and isinstance(before.get("path"), str) else None
            if match and match.group(1) not in slug_of:
                slug_of[match.group(1)] = exercise.get("slug")
            slug_of.setdefault("ex%s-%s" % (exercise.get("id"), kind), exercise.get("slug"))
    missing = []
    for file in held.files.values():
        entry = {"assetId": file["assetId"], "slug": slug_of.get(file["assetId"]), "code": file["code"], "next": file["next"] + (" The previous version stays in use until then." if file.get("previousInUse") else "")}
        if file["sample"]:
            entry["sample"] = True
        if file.get("previousInUse"):
            entry["previousInUse"] = True
        missing.append(entry)
    # With a key, missing sample files are listed but never fail the run: only a file the account owns does.
    failing = [file for file in missing if mode == "sample" or not file.get("sample")]
    unavailable = [exercise.get("slug") for exercise, keyless in owned if (not keyless or mode == "sample") and not assets_of(exercise)]
    # The run fails when a file the account owns (or, with no key, any file) is missing, or an exercise has no files yet.
    fails = bool(failing or unavailable)
    def from_import(target):
        return relative_path(target, IMPORT_DIR) or "."

    # The folders a later run looks in for unused files: this run's, and every one that still holds some.
    folders = list(dict.fromkeys([from_import(os.path.abspath(ASSETS_DIR))] + [from_import(os.path.dirname(file)) for file in unused]))
    # A listing without meta.account (an older server) keeps the account the last import recorded, unless the person
    # chose to replace that import.
    account_of_run = "sample" if mode == "sample" else account_of_key or (None if replace else LAST_ACCOUNT)
    status = {"generatedBy": MARKER, "mode": mode}
    if account_of_run:
        status["account"] = account_of_run
    status.update({"exercises": len(exercises), "fromAccount": len(exercises) - from_sample, "fromSample": from_sample, "catalogueTotal": catalogue_total, "packsUrl": packs_url, "keysUrl": KEYS_URL, "files": len(exercises) * 2, "bytes": total_bytes, "assetsDir": ASSETS_FROM_CATALOG or ".", "folders": folders, "readme": "README.md", "rerun": RERUN, "missing": missing, "unused": [from_import(file) for file in unused]})
    if hosted:
        status["hosted"] = hosted
    # catalog.json, then status.json at once, each by a temporary file and a rename: they never disagree for longer.
    # The account goes into catalog.json too, so a project that keeps only the catalogue still says whose it is.
    catalog = {"generatedBy": MARKER}
    if account_of_run:
        catalog["account"] = account_of_run
    catalog["exercises"] = exercises
    write_own_file(os.path.join(IMPORT_DIR, "catalog.json"), json.dumps(catalog, indent=2) + "\n")
    WRITTEN_SO_FAR[0] = "catalog"
    write_own_file(os.path.join(IMPORT_DIR, "status.json"), json.dumps(status, indent=2) + "\n")
    WRITTEN_SO_FAR[0] = "status"
    readme_written = write_readme(status)
    say(json.dumps({"mode": mode, "imported": imported, "skipped": skipped, "files": len(selected), "exercises": len(exercises)}), out=True)
    if unavailable:
        say("%d exercises have no files available yet: %s. Run the importer again later." % (len(unavailable), ", ".join(str(slug) for slug in unavailable[:5])))
    # The summary: what is where, then what to do next. status.json holds the same facts as fields.
    where = "in %s/ (catalog.json, status.json, README.md and assets/)" % DIR_LABEL if ASSETS_FROM_CATALOG == "assets" else "catalog.json, status.json and README.md in %s/, the files in %s/" % (DIR_LABEL, ASSETS_LABEL)
    summary = ["MoveKit import %s: %d exercises, %d files, %s, %s. Paths in catalog.json are relative to %s/." % ("finished with missing files" if fails else "done", len(exercises), status["files"], format_bytes(total_bytes), where, DIR_LABEL)]
    if missing:
        summary.append("Not imported this run: %d file%s, also listed under \"missing\" in status.json.%s" % (len(missing), "" if len(missing) == 1 else "s", "" if failing else " All of them are sample files, which a run with a key treats as extra%s." % ("" if fails else ", so the run still succeeds")))
        for file in missing[:20]:
            summary.append("- %s%s%s: %s. %s" % (file["assetId"], " (%s)" % file["slug"] if file["slug"] else "", ", a sample file" if file.get("sample") and mode == "account" else "", file["code"], file["next"]))
        if len(missing) > 20:
            summary.append("- and %d more." % (len(missing) - 20))
        # Round sixteen (M2): a slow line, said plainly, with what the next run does.
        slow = len([file for file in missing if file["code"] == "slow_line"])
        if slow:
            summary.append("%d file%s held because the line was slower than %d KB/s: run the importer again and it continues from the bytes already here." % (slow, " was" if slow == 1 else "s were", TRY_MIN_RATE // 1000))
    if mode == "sample":
        if KEY_EMPTY_IN:
            summary.append("%s: this run imported the sample." % ("T" + empty_key_line()[1:]))
        sample_size = facts.get("exercises") if isinstance(facts.get("exercises"), int) and not isinstance(facts.get("exercises"), bool) else len(sample_owned)
        more = "MoveKit has more exercises" if catalogue_total is None else "MoveKit has %d more" % max(catalogue_total - sample_size, 0)
        summary.append("Imported %d sample exercises with no key. %s. A key from any purchase imports the exercises you own with this same command. Packs: %s" % (from_sample, more, packs_url))
        summary.append("With a purchase, create a key at %s, save it as MOVEKIT_API_KEY in .env.local (keep that file out of git) and run the same command again." % KEYS_URL)
    else:
        # An account whose own files were all held back is not a wrong key: say how many exercises it owns.
        owned_held = [exercise for exercise in account_owned if any(asset.get("id") in held.files for asset in assets_of(exercise))]
        if status["fromAccount"] == 0 and owned_held:
            summary.append("Your account owns %d exercise%s, and %s files were held back this run (listed above), so none came from your account and %d came from the sample. The key works." % (len(account_owned), "" if len(account_owned) == 1 else "s", "its" if len(owned_held) == 1 else "their", from_sample))
        else:
            summary.append("Imported %d exercises from your account and %d from the sample." % (status["fromAccount"], from_sample))
    if ASSETS_OUTSIDE:
        summary.append("The clips are in %s/, outside the folder you ran the importer from, as MOVEKIT_ASSETS_DIR says." % ASSETS_LABEL)
    if ASSETS_KEPT:
        summary.append("The clips stay in %s/, where the last run put them (the paths in catalog.json). To use another folder, set MOVEKIT_ASSETS_DIR to it." % ASSETS_LABEL)
    summary += unused_lines(unused)
    summary.append("Run it again with: %s (only new or changed files download)." % RERUN)
    # Every file came from the server this time: say that keeping the folders is what makes the next run cheap.
    if imported > 0 and imported == len(selected) and skipped == 0:
        summary.append("Every file was downloaded this run. A later run downloads only what changed if %s %s kept between runs, so commit %s to a private repository or keep %s in a build cache: a build that starts with %s empty downloads every file again and uses up each file's downloads for the month." % (KEEP_LABEL, "is" if KEEP_ONE else "are", "it" if KEEP_ONE else "them", "it" if KEEP_ONE else "them", "it" if KEEP_ONE else "them"))
    if readme_written:
        summary.append("How a web or mobile app serves these files, whether to commit them, and how they play: %s/README.md" % DIR_LABEL)
    else:
        summary.append("%s/README.md is not the importer's, so it was left as it is. How apps serve these files: https://movekit.com/docs/guides/import" % DIR_LABEL)
    if hosted:
        summary.append(hosted["summary"])
    say("\n".join(summary))
    if fails:
        sys.exit(1)


def hosted_offer(offer):
    """The listing's meta.hosted, kept only when it is one plain line with two safe links; anything else is ignored."""
    def line(value):
        return isinstance(value, str) and 0 < len(value) <= 600 and not CONTROL.search(value)

    def link(value):
        if not line(value):
            return False
        try:
            assert_safe_origin(value, "a Hosted link")
            return True
        except ValueError:
            return False

    if isinstance(offer, dict) and line(offer.get("summary")) and link(offer.get("url")) and link(offer.get("promptUrl")):
        return {"summary": offer["summary"], "url": offer["url"], "promptUrl": offer["promptUrl"]}
    return None


def write_readme(status):
    """Writes README.md only when there is none or the one there starts as the importer's own: a project's README is never touched."""
    file_path = os.path.join(IMPORT_DIR, "README.md")
    # A link or a folder at the name is the project's own, like any README that does not start as the importer's.
    if not_a_file(file_path):
        return False
    try:
        # A README in another encoding is read as text all the same: it is only compared with the importer's opening.
        with open(file_path, encoding="utf-8", errors="replace") as handle:
            current = handle.read()
    except FileNotFoundError:
        current = None
    # Recognised with Windows line endings too: open() reads them as plain newlines (universal newlines).
    if current is not None and not current.startswith(README_OURS):
        return False
    write_own_file(file_path, readme(status))
    return True


def readme(status):
    """The folder's README: what is here, how to run it again, how an app serves the files and how they play."""
    if status["mode"] == "sample":
        holds = "%d exercises from the MoveKit sample" % status["exercises"]
    else:
        holds = "%d exercises: %d from your MoveKit account and %d from the MoveKit sample" % (status["exercises"], status["fromAccount"], status["fromSample"])
    assets = "" if status["assetsDir"] == "." else status["assetsDir"] + "/"
    # Which folders a later run needs: this one, and the clips folder when MOVEKIT_ASSETS_DIR put it elsewhere.
    if status["assetsDir"] in ("assets", "."):
        keep = "It downloads only new or changed files, as long as this folder still holds the last run's files. Keep it between builds: commit it, or use a build cache that keeps it. Commit this folder only to a private repository: a public one publishes every file in it."
    else:
        keep = "It downloads only new or changed files, as long as this folder and `%s/` (MOVEKIT_ASSETS_DIR) still hold the last run's files. Keep both between builds: commit them, or use a build cache that keeps both. Commit this folder and `%s/` only to a private repository: a public one publishes every file in them." % (status["assetsDir"], status["assetsDir"])
    lines = [
        README_MARKER,
        "# MoveKit clips",
        "",
        "It holds %s: %d files, %s." % (holds, status["files"], format_bytes(status["bytes"])),
        "",
        "## What is here",
        "",
        "- `catalog.json`: every exercise with its metadata and its two files, `files.video` and `files.poster`. Each file's `path` is relative to this folder, for example `%sex106-video-<version>.mp4`." % assets,
        "- `status.json`: what the last run imported, what it could not get (`missing`), the files it no longer uses (`unused`), and where to get more.",
        "- Both files carry `\"generatedBy\": \"movekit-import\"`: the importer never reads or writes a `catalog.json` or `status.json` without it, so a folder that has such files of its own needs another import folder (MOVEKIT_IMPORT_DIR).",
        "- `%s`: the videos and posters%s. A file's name changes when MoveKit corrects its clip, so look files up through `catalog.json`, never by a fixed name." % (assets or "./", "" if status["assetsDir"] == "assets" else " (MOVEKIT_ASSETS_DIR)"),
        "",
        "## Run it again",
        "",
        "```sh",
        status["rerun"],
        "```",
        "",
        "Run it from the project root. A later run keeps the clips folder as long as this folder's `catalog.json` or `status.json` is there. %s A build that starts with empty folders, as on Vercel and most serverless hosts, downloads every file again, and each version of a file can be downloaded only a limited number of times a month (the count starts again at 00:00 UTC on the 1st), so such builds use up each file's downloads for the month. If the files are too heavy to commit and your host keeps no build cache, serve the clips from storage of your own%s." % (keep, " or from MoveKit Hosted (the last section)" if status.get("hosted") else ""),
        "",
        "The importer never deletes a file. When MoveKit replaces a clip, or the clips move to another folder, the files no longer used stay where they are: the run's summary names them and `status.json` lists them under `unused`, so you can delete them yourself when your app no longer reads them.",
        "",
        "The key is read from `MOVEKIT_API_KEY` in the environment, then from `.env.local`, then from `.env`; with no key you get the sample. Once this folder holds exercises from your account, a run without the key stops and changes nothing.",
        "",
        "## Serve the files from your app",
        "",
        "The app ships or serves the clips itself, and never calls MoveKit while it runs. `catalog.json`, `status.json` and this README list every file you licensed: keep them out of anything you publish (a static folder, client code, an app download), and read the catalog at build time or on your server. Section 3 of the MoveKit licence lets you display and stream the clips to the users of your products, and MoveKit reads that as covering a web app that serves the clips it plays from its own site or storage, as long as the app offers no way to download them. The licence does not let you offer the clips as files: no download or export button, no download link, and no published list, directory listing or public repository of the files. The licence: https://movekit.com/license.",
        "",
        "- A web app with a static folder (`public/` in Vite, Next.js and Create React App, `static/` in SvelteKit): put only the clips in it, with `MOVEKIT_ASSETS_DIR=public/movekit %s`. This folder keeps `catalog.json`, where each file's `path` then starts with `../public/movekit/`. The file's URL is `/movekit/` followed by its file name, the part of `path` after the last `/`, and a browser downloads only the clips it plays." % COMMAND,
        "- A web app that bundles the clips from this folder: reference only the clips the app shows in its code. A glob over every file (in Vite, `import.meta.glob`) copies them all into the build and puts every file's URL in the app's code.",
        "- React Native or Expo: keep this folder. Metro bundles a file only through a literal `require(\"./movekit/assets/...\")`, so after each import generate a small module from `catalog.json` with one `require` for each clip the app shows, and play it with `expo-video`.",
        "- iOS: add the clips the app shows to the app target as resources. Android: put them in `src/main/assets/` or `res/raw/`. Flutter: list them under `assets:` in `pubspec.yaml`.",
        "- An app with its own server: serve the clips the app shows from that server, and read `catalog.json` from disk.",
        "",
        "Every file a build or an app includes adds to its size: these %d files are %s. For a long list, include only the clips the app shows, or serve the clips from URLs%s." % (status["files"], format_bytes(status["bytes"]), " (the last section)" if status.get("hosted") else " on storage of your own"),
        "",
        "## How the clips play",
        "",
        "- Videos are H.264 (High profile) in MP4, 8-bit 4:2:0 (yuv420p), with no sound track. They are landscape and close to 16:9, and the exact size varies a little from clip to clip, so size the player at 16:9 and use `object-fit: contain` to show the whole frame.",
        "- Posters are WebP images of each clip's first frame, at the video's size.",
        "- Show the poster first, then play muted, looping and inline (`muted loop playsinline` on the web). With reduced motion on, or if a video fails, keep the poster.",
        "- H.264 MP4 plays in every current browser and on iOS and Android. Some test browsers are built without H.264, older Playwright Chromium builds among them: there the video fails with `MEDIA_ERR_SRC_NOT_SUPPORTED` (`DEMUXER_ERROR_NO_SUPPORTED_STREAMS`) and the app keeps its poster. That is the test browser, not the file. For a browser test that plays the clips, use an installed Chrome (`channel: \"chrome\"` in Playwright) or Safari.",
    ]
    if status["missing"]:
        lines += ["", "## Not imported yet", ""] + ["- `%s`%s: %s. %s" % (file["assetId"], " (%s)" % file["slug"] if file["slug"] else "", file["code"], file["next"]) for file in status["missing"]]
    if status.get("hosted"):
        lines += ["", "## Clips from URLs instead of files", "", status["hosted"]["summary"], "", "You can also serve the files you own from storage of your own."]
    return "\n".join(lines) + "\n"


def mark_failed(reason):
    """The last run's status.json would read as this run's success: mark it, so whoever reports from it sees the failure.
    Written by a temporary file and a rename, as every file of a run."""
    file_path = os.path.join(IMPORT_DIR, "status.json")
    # Only the importer's own status.json is ever marked. With none (a first run), one is written only when this run
    # left a file in a clips folder, so the next run finds it.
    found = own_file(file_path, own_status)
    if found["foreign"] or (not found["own"] and not CLIPS[0]):
        return
    status = found["data"] if found["own"] else {"generatedBy": MARKER}
    note = "This run stopped before writing catalog.json, and no run has finished here yet." if LAST_CATALOG is None and WRITTEN_SO_FAR[0] == "nothing" else {
        "nothing": "This run stopped before writing; catalog.json and the rest of this file are from the last run that finished.",
        "catalog": "This run stopped after writing catalog.json; the rest of this file is from the last run that finished.",
        "status": "This run stopped after writing catalog.json and this file.",
    }[WRITTEN_SO_FAR[0]]
    now = datetime.now(timezone.utc)
    folder = ASSETS_FROM_CATALOG or "."
    # assetsDir: the folder this run placed clips in, so the next plain run carries on there instead of moving back. A
    # run that placed none keeps the folder an earlier stopped run named, and redirects nothing.
    earlier = status.get("lastRunFailed") if isinstance(status.get("lastRunFailed"), dict) else {}
    assets_dir = folder if CLIPS[1] else recorded_folder(earlier.get("assetsDir"))
    status["lastRunFailed"] = {"at": now.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (now.microsecond // 1000), "reason": " ".join(redact(without_paths(reason)).split())[:300], "note": note}
    if assets_dir:
        status["lastRunFailed"]["assetsDir"] = assets_dir
    # folders: where later runs look for unused files. A folder this run left a file in (a partial one too) is one of them.
    if CLIPS[0]:
        status["folders"] = list(dict.fromkeys([value for value in (status["folders"] if isinstance(status.get("folders"), list) else []) if recorded_folder(value)] + [folder]))
    try:
        # A name of its own: the write of status.json that just failed may have left its temporary file.
        write_own_file(file_path, json.dumps(status, indent=2) + "\n", "mark.part")
    except (OSError, ValueError):
        pass  # The mark is a courtesy: a run that cannot write it has already said why it stopped.


class Stopped(BaseException):
    """SIGTERM, raised where the run is, so it stops the way Ctrl-C does."""


def stop_on_signal(signum, frame):
    raise Stopped()


def describe(error):
    """The one line a stopped run prints: the message, with the error's kind when the message alone says too little."""
    if isinstance(error, (ApiError, ValueError, OSError, http.client.HTTPException)):
        return str(error)
    return "%s: %s" % (type(error).__name__, error)


if __name__ == "__main__":
    try:
        signal.signal(signal.SIGTERM, stop_on_signal)
    except (ValueError, OSError, AttributeError):
        pass
    if "--install" in sys.argv[1:]:
        try:
            install()
        except ImportRefused as error:
            say("\n".join(error.lines))
            sys.exit(1)
        except Exception as error:  # Nothing was written: one line.
            say("MoveKit install stopped: %s" % without_paths(describe(error)))
            sys.exit(1)
        sys.exit(0)
    try:
        main()
    except ImportRefused as error:
        # Refused before anything was read from the server or written: two lines, and nothing changed, status.json included.
        say("\n".join(error.lines))
        sys.exit(1)
    except KeyboardInterrupt:
        say("MoveKit import stopped: Ctrl-C.")
        mark_failed("stopped by Ctrl-C")
        sys.exit(130)
    except Stopped:
        say("MoveKit import stopped: SIGTERM.")
        mark_failed("stopped by SIGTERM")
        sys.exit(143)
    except Exception as error:  # Every other failure, whatever the server sent: one line, and status.json marked.
        reason = without_paths(describe(error))
        say("MoveKit import stopped: %s" % reason)
        mark_failed(reason)
        sys.exit(1)
