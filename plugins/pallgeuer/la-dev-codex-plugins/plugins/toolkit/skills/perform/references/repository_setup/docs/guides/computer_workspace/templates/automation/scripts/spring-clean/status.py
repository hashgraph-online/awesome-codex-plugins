"""Report calendar and documentation-volume spring-clean recommendations without writes."""

import argparse
import calendar
import collections
import datetime
import difflib
import json
import os
import pathlib
import re
import stat
import subprocess
import sys


def parse_date(value):
    """Parse an exact ISO calendar date."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("expected a YYYY-MM-DD date")
    return datetime.datetime.strptime(value, "%Y-%m-%d").date()


def add_months(day, months):
    """Advance calendar months, clamping dates such as August 31 to February's end."""
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return datetime.date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def regular_path(root, name):
    """Reject symlinks in every relative path component without following them."""
    parts = pathlib.PurePosixPath(name)
    if parts.is_absolute() or ".." in parts.parts or not parts.parts:
        return False
    path = root
    for part in parts.parts:
        path = path / part
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            return False
        if stat.S_ISLNK(mode):
            return False
    return stat.S_ISREG(mode)


def unique_object(pairs):
    """Reject ambiguous duplicate JSON keys."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate configuration key")
        result[key] = value
    return result


def record_path(value):
    """Validate a historical lookup path without requiring the record to remain present."""
    if not isinstance(value, str) or not value.endswith(".md") or not eligible(value):
        raise ValueError("record lookup must name repository Markdown")
    parts = pathlib.PurePosixPath(value)
    if parts.is_absolute() or ".." in parts.parts or str(parts) != value or ".git" in parts.parts:
        raise ValueError("record lookup must be a normalized relative path")
    return value


def metadata(root, config_path=None):
    """Read policy and separate verified setup tracking from completed cleanup."""
    path = pathlib.Path(config_path) if config_path else root / "config/agents.json"
    if not path.is_absolute():
        path = root / path
    if not regular_path(root, path.relative_to(root).as_posix()):
        raise ValueError("configuration must be a regular repository file")
    config = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(config, dict) or type(config.get("version")) is not int or config["version"] != 1:
        raise ValueError("unsupported configuration version")
    review = config["document_review"]
    policy = config["spring_clean"]
    for value in (review["lines"], review["size_kib"], policy["interval_months"], policy["word_change_threshold"]):
        if type(value) is not int or value <= 0:
            raise ValueError("policy values must be positive integers")
    name = policy["task_file"]
    if not isinstance(name, str) or not regular_path(root, name):
        raise ValueError("recurrence task must be a regular repository file")
    blocks = re.findall(r"^```json\s*\n(.*?)^```\s*$", (root / name).read_text(encoding="utf-8"), re.M | re.S)
    if len(blocks) != 1:
        raise ValueError("recurrence task must contain exactly one JSON block")
    data = json.loads(blocks[0], object_pairs_hook=unique_object)
    completed_fields = {"last_completed", "completion_record"}
    tracking_fields = {"tracking_started", "tracking_record"}
    if not isinstance(data, dict) or set(data) not in (completed_fields, completed_fields | tracking_fields):
        raise ValueError("invalid recurrence state fields")
    initialized = None
    if tracking_fields <= set(data):
        initialized = parse_date(data["tracking_started"])
        record_path(data["tracking_record"])
    if data["last_completed"] is None and data["completion_record"] is None:
        if initialized is None:
            raise ValueError("tracking initialization is required before the first cleanup")
        kind, anchor_date, anchor_record = "setup", data["tracking_started"], data["tracking_record"]
    else:
        completed = parse_date(data["last_completed"])
        record_path(data["completion_record"])
        if initialized is not None and completed < initialized:
            raise ValueError("cleanup predates tracking initialization")
        kind, anchor_date, anchor_record = "cleanup", data["last_completed"], data["completion_record"]
    return dict(data, interval_months=policy["interval_months"], word_change_threshold=policy["word_change_threshold"], baseline_kind=kind, anchor_date=anchor_date, anchor_record=anchor_record)


def git(root, *arguments):
    """Invoke read-only Git plumbing without optional index locks or external diff tools."""
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_LITERAL_PATHSPECS="1")
    result = subprocess.run(["git", "-C", str(root), *arguments], env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode:
        raise ValueError("Git query failed ({})".format(arguments[0]))
    return result.stdout


def eligible(name):
    """Limit reads to maintained documentation/action text, excluding local payloads."""
    path = pathlib.PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or ".git" in path.parts:
        return False
    if path.parts and path.parts[0] == "local" and name != "local/README.md":
        return False
    return name.endswith(".md") or (name.startswith(".codex/toolkit_perform_actions/") and name.endswith(".json"))


def strip_targets(text):
    """Remove ordinary link targets/reference IDs while preserving visible labels."""
    out = []
    i = 0
    while i < len(text):
        if text[i : i + 2] == "](":
            j, depth, angle = i + 2, 1, False
            while j < len(text) and depth:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "<":
                    angle = True
                elif text[j] == ">":
                    angle = False
                elif not angle and text[j] == "(":
                    depth += 1
                elif not angle and text[j] == ")":
                    depth -= 1
                j += 1
            if depth == 0:
                out.append("] ")
                i = j
                continue
        if text[i : i + 2] == "][":
            end = text.find("]", i + 2)
            if end >= 0:
                out.append("] ")
                i = end + 1
                continue
        out.append(text[i])
        i += 1
    return re.sub(r"<https?://[^>\n]+>|https?://[^\s<>]+", " ", "".join(out))


def words(text):
    """Normalize prose links/whitespace, leaving fenced and inline code as content."""
    output = []
    fence = None
    for line in text.splitlines():
        mark = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if mark and mark.group(1)[0] == fence[0] and len(mark.group(1)) >= len(fence) and not mark.group(2).strip():
                fence = None
            else:
                output.append(line)
            continue
        if mark:
            fence = mark.group(1)
            continue
        if re.match(r"^ {0,3}\[[^\]\n]+\]:\s*\S", line):
            continue
        start = 0
        for code in re.finditer(r"(`+)(.*?)\1", line):
            output.extend((strip_targets(line[start : code.start()]), code.group(2)))
            start = code.end()
        output.append(strip_targets(line[start:]))
    return tuple(re.findall(r"\w+", "\n".join(output).casefold(), re.UNICODE))


def content(name, raw):
    """Extract only text fields from action definitions; do not disclose source content."""
    if b"\0" in raw:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if name.endswith(".json"):
        data = json.loads(text)
        fields = []
        for variants in data.get("actions", {}).values():
            for variant in variants.values():
                fields.extend(variant[key] for key in ("prompt", "gloss", "notes") if isinstance(variant.get(key), str))
        text = "\n".join(fields)
    return words(text)


def snapshots(root, baseline):
    """Read a baseline tree and current tracked/untracked documents without following links."""
    before, after = {}, {}
    for row in git(root, "ls-tree", "-rz", "--full-tree", baseline).split(b"\0"):
        if not row:
            continue
        header, raw_name = row.split(b"\t", 1)
        mode, kind, oid = header.split()
        name = os.fsdecode(raw_name)
        if kind == b"blob" and mode in (b"100644", b"100755") and eligible(name):
            tokens = content(name, git(root, "cat-file", "blob", oid.decode("ascii")))
            if tokens is not None:
                before[name] = tokens
    names = {os.fsdecode(x) for x in git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0") if x}
    for name in names:
        if eligible(name) and regular_path(root, name):
            tokens = content(name, (root / name).read_bytes())
            if tokens is not None:
                after[name] = tokens
    return before, after


def rename_pairs(root, baseline):
    """Use Git's edited-rename mapping where the current tracked state exposes one."""
    rows = git(root, "diff", "--no-ext-diff", "--no-textconv", "--name-status", "-z", "--find-renames", baseline, "--").split(b"\0")
    pairs = []
    i = 0
    while i < len(rows) and rows[i]:
        status = rows[i].decode("ascii")
        i += 1
        if status.startswith(("R", "C")):
            old, new = os.fsdecode(rows[i]), os.fsdecode(rows[i + 1])
            i += 2
            if status.startswith("R"):
                pairs.append((old, new))
        else:
            i += 1
    return pairs


SPLIT_MATCH_WORDS = 32


def windows(runs):
    """Yield fixed-size fingerprints without retaining the word slices."""
    for run, tokens in enumerate(runs):
        for start in range(len(tokens) - SPLIT_MATCH_WORDS + 1):
            yield hash(tokens[start : start + SPLIT_MATCH_WORDS]), (run, start)


def matching_windows(old_runs, new_runs):
    """Index the smaller side and yield windows unique and equal on both sides."""
    smaller, larger = old_runs, new_runs
    reverse = sum(map(len, new_runs)) < sum(map(len, old_runs))
    if reverse:
        smaller, larger = larger, smaller
    index = {}
    for key, position in windows(smaller):
        index[key] = None if key in index else position

    # Drop repeated fingerprints before yielding. Stream the larger side again
    # to avoid keeping a second map of positions for a large matching passage.
    seen = set()
    for key, _ in windows(larger):
        if key in seen:
            index.pop(key, None)
        elif index.get(key) is not None:
            seen.add(key)
    del seen

    for key, position in windows(larger):
        other = index.pop(key, None)
        if other is None:
            continue
        run, start = position
        other_run, other_start = other
        if larger[run][start : start + SPLIT_MATCH_WORDS] == smaller[other_run][other_start : other_start + SPLIT_MATCH_WORDS]:
            yield (position, other) if reverse else (other, position)


def split_words(removed_runs, added_runs, retained):
    """Credit exact transfers word by word, excluding overlap and retained words."""
    by_alignment = collections.defaultdict(list)
    for (old_run, old_start), (new_run, new_start) in matching_windows(removed_runs, added_runs):
        by_alignment[old_run, new_run, new_start - old_start].append(old_start)

    spans = []
    for (old_run, new_run, offset), positions in by_alignment.items():
        starts = iter(sorted(positions))
        start = next(starts)
        end = start + SPLIT_MATCH_WORDS
        for position in starts:
            if position > end:
                spans.append(((old_run, start), (new_run, start + offset), end - start))
                start = position
            end = position + SPLIT_MATCH_WORDS
        spans.append(((old_run, start), (new_run, start + offset), end - start))

    if not spans:
        return 0
    old_uses = [bytearray(len(tokens)) for tokens in removed_runs]
    new_uses = [bytearray(len(tokens)) for tokens in added_runs]
    for run, positions in retained.items():
        for position in positions:
            old_uses[run][position] = 2
    for (old_run, old_start), (new_run, new_start), length in spans:
        for uses, start in ((old_uses[old_run], old_start), (new_uses[new_run], new_start)):
            for position in range(start, start + length):
                uses[position] = min(2, uses[position] + 1)
    return sum(old_uses[old_run][old_start + offset] == new_uses[new_run][new_start + offset] == 1 for (old_run, old_start), (new_run, new_start), length in spans for offset in range(length))


def append_removed_runs(tokens, ranges, runs, retained):
    """Bridge a single retained word between removals, while excluding it from credit."""
    start = end = 0
    gaps = []
    for left, right in ranges:
        if end and left == end + 1:
            gaps.append(end - start)
        else:
            if end - start >= SPLIT_MATCH_WORDS:
                if gaps:
                    retained[len(runs)] = gaps
                runs.append(tokens[start:end])
            start = left
            gaps = []
        end = right
    if end - start >= SPLIT_MATCH_WORDS:
        if gaps:
            retained[len(runs)] = gaps
        runs.append(tokens[start:end])


def exact_relocation_pairs(old, new):
    """Match unique whole-file relocations through paths whose content was replaced."""
    old_paths = collections.defaultdict(list)
    new_paths = collections.defaultdict(list)
    for name, tokens in old.items():
        old_paths[tokens].append(name)
    for name, tokens in new.items():
        new_paths[tokens].append(name)
    moves = {old_paths[tokens][0]: new_paths[tokens][0] for tokens in old_paths.keys() & new_paths.keys() if len(old_paths[tokens]) == len(new_paths[tokens]) == 1}

    # Unique sources and destinations form chains and cycles. Only a chain
    # starting with a vacated or wholly rewritten path establishes a move.
    pairs = []
    for root in sorted(moves.keys() - moves.values()):
        moved = root not in new or set(old[root]).isdisjoint(new[root])
        source = root
        while source in moves:
            destination = moves.pop(source)
            if moved:
                pairs.append((source, destination))
            source = destination
    # Every remaining path belongs to an exact cycle.
    pairs.extend(sorted(moves.items()))
    return pairs


def volume(before, after, renames=()):
    """Count net word insertions/deletions, cancelling unchanged content across paths."""
    old, new = dict(before), dict(after)
    same_paths = set(old) & set(new)
    for name in sorted(same_paths):
        if old[name] == new[name]:
            del old[name]
            del new[name]
    by_tokens = collections.defaultdict(list)
    for name in sorted(set(old) - same_paths):
        by_tokens[old[name]].append(name)
    for name in sorted(set(new) - same_paths):
        tokens = new[name]
        if by_tokens[tokens]:
            del old[by_tokens[tokens].pop()]
            del new[name]
    for a, b in exact_relocation_pairs(old, new):
        del old[a]
        del new[b]
    pairs = [(name, name) for name in sorted(set(old) & set(new))]
    used_old = {a for a, _ in pairs}
    used_new = {b for _, b in pairs}
    pairs.extend((a, b) for a, b in renames if a in old and b in new and a not in used_old and b not in used_new)
    added = removed = 0
    removed_runs = []
    added_runs = []
    retained = {}
    for a, b in pairs:
        old_tokens, new_tokens = old.pop(a), new.pop(b)
        deleted_ranges = []
        for operation, i, j, k, end in difflib.SequenceMatcher(None, old_tokens, new_tokens, autojunk=False).get_opcodes():
            if operation in ("replace", "delete"):
                removed += j - i
                deleted_ranges.append((i, j))
            if operation in ("replace", "insert"):
                added += end - k
                if b.endswith(".md") and b not in before and end - k >= SPLIT_MATCH_WORDS:
                    added_runs.append(new_tokens[k:end])
        if a.endswith(".md"):
            append_removed_runs(old_tokens, deleted_ranges, removed_runs, retained)
    added += sum(len(tokens) for tokens in new.values())
    removed += sum(len(tokens) for tokens in old.values())
    removed_runs.extend(tokens for name, tokens in old.items() if name.endswith(".md") and len(tokens) >= SPLIT_MATCH_WORDS)
    added_runs.extend(tokens for name, tokens in new.items() if name.endswith(".md") and name not in before and len(tokens) >= SPLIT_MATCH_WORDS)
    if added_runs and removed_runs:
        transferred = split_words(removed_runs, added_runs, retained)
        added -= transferred
        removed -= transferred
    total = sum(len(tokens) for tokens in before.values())
    return {
        "added_words": added,
        "removed_words": removed,
        "changed_words": added + removed,
        "baseline_words": total,
        "percent_of_baseline": round(100.0 * (added + removed) / total, 2) if total else None,
    }


def has_head(root):
    """Distinguish an unborn repository from a readable committed tree."""
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_LITERAL_PATHSPECS="1")
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet", "HEAD"], env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode not in (0, 1):
        raise ValueError("Git HEAD query failed")
    return result.returncode == 0


def check(root, today, config_path=None):
    """Evaluate calendar/word triggers without inventing cleanup or Git history."""
    root = pathlib.Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel")).strip())
    data = metadata(root, config_path)
    anchor = parse_date(data["anchor_date"])
    if anchor > today:
        raise ValueError("tracking anchor is later than the evaluation date")
    due = add_months(anchor, data["interval_months"])
    record = data["anchor_record"]
    committed = has_head(root)
    births = git(root, "log", "--reverse", "--format=%H", "--diff-filter=A", "HEAD", "--", record).decode("ascii").splitlines() if committed else []
    commit = births[0] if births else ""
    shallow = git(root, "rev-parse", "--is-shallow-repository").strip() == b"true"
    if commit and shallow and commit.encode("ascii") in git(root, "rev-list", "--max-parents=0", "HEAD").splitlines():
        commit = ""
    result = {
        "as_of": today.isoformat(),
        "last_completed": data["last_completed"],
        "calendar_due": due.isoformat(),
        "baseline_kind": data["baseline_kind"],
        "word_change_threshold": data["word_change_threshold"],
        "baseline_commit": commit or None,
        "baseline_status": "resolved" if commit else "unavailable",
        "volume": None,
        "reasons": [],
        "limitations": [
            "Ignored evidence and external symlink contents are not measured; ended retention checkpoints can justify an earlier suggestion.",
            "Short or ambiguous split passages, unmapped edited moves and unusual Markdown syntax may count conservatively.",
        ],
    }
    if not commit:
        exists_in_head = git(root, "ls-tree", "HEAD", "--", record) if committed else b""
        if not exists_in_head and regular_path(root, record) and not shallow:
            result["baseline_status"] = "pending"
        result["limitations"].append("Creation commit is not available; no substitute baseline or zero volume is assumed.")
    else:
        before, after = snapshots(root, commit)
        result["volume"] = volume(before, after, rename_pairs(root, commit))
        if result["volume"]["changed_words"] >= data["word_change_threshold"]:
            result["reasons"].append("word_volume")
    if today >= due:
        result["reasons"].append("calendar")
    result["status"] = "due" if result["reasons"] else "not_due" if commit else "unknown"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=pathlib.Path)
    parser.add_argument("--config", type=pathlib.Path, help="repository-relative or absolute policy file inside the selected repository")
    parser.add_argument("--as-of", type=parse_date, default=datetime.date.today())
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        root = args.repo or pathlib.Path(__file__).resolve().parent
        result = check(root, args.as_of, args.config)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        # Never echo malformed file contents or Git stderr into task summaries.
        result = {"status": "unknown", "error": "Could not evaluate recurrence ({})".format(type(error).__name__)}
        if args.json:
            print(json.dumps(result))
        else:
            print(result["error"])
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=True))
    else:
        print("Spring cleaning: {}. Calendar checkpoint: {}.".format(result["status"], result["calendar_due"]))
        print("Baseline ({}): {}{}".format(result["baseline_kind"], result["baseline_status"], " (" + result["baseline_commit"] + ")" if result["baseline_commit"] else ""))
        if result["volume"]:
            metric = result["volume"]
            print("Words: +{added_words} -{removed_words} = {changed_words}; {percent_of_baseline}% of baseline.".format(**metric))
        print("Reasons: {}.".format(", ".join(result["reasons"]) or "none established"))
        for limitation in result["limitations"]:
            print(limitation)
        if result["status"] == "due":
            print("Suggest $toolkit:perform spring-clean in Plan mode when Toolkit is available, or request a Plan-mode spring-clean review directly; do not execute cleanup automatically.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
