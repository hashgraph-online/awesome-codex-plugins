"""What a copying command reads and what it changes: cp, mv, scp, rsync and PowerShell's copy and move."""

from __future__ import annotations

import re
from dataclasses import replace

from .guard_context import Context
from .guard_powershell import COPY_ITEM, COPY_ITEM_VALUES, PWSH_COPIERS, PWSH_PATHS, pwsh_arguments
from .shell_options import option_pairs
from .shell_state import Shell, Value
from .shell_targets import Target

_RSYNC_VALUES = frozenset((
    "--exclude --include --filter --rsh --files-from --exclude-from --include-from --backup-dir --temp-dir "
    "--partial-dir --log-file --log-file-format --password-file --chmod --chown --usermap --groupmap --suffix "
    "--max-size --min-size --max-delete --link-dest --compare-dest --copy-dest --port --timeout --contimeout "
    "--bwlimit --out-format --info --debug --iconv --sockopts --outbuf --modify-window --block-size "
    "--checksum-choice --compress-choice --compress-level --skip-compress --remote-option --rsync-path --address "
    "--protocol --checksum-seed --copy-as --early-input --stop-after --stop-at --write-batch --only-write-batch "
    "--read-batch --max-alloc --stderr --compress-threads --cc --zc --zl --zt --time-limit --log-format").split())
_RSYNC_FLAGS = frozenset((
    "--archive --recursive --verbose --quiet --checksum --update --links --copy-links --hard-links --perms "
    "--executability --acls --xattrs --owner --group --devices --specials --times --atimes --crtimes "
    "--omit-dir-times --omit-link-times --super --fake-super --sparse --preallocate --dry-run --whole-file "
    "--one-file-system --existing --ignore-existing --remove-source-files --force --prune-empty-dirs --numeric-ids "
    "--ignore-times --size-only --compress --cvs-exclude --from0 --protect-args --secluded-args --stats "
    "--human-readable --progress --partial --itemize-changes --list-only --ipv4 --ipv6 --relative --backup "
    "--inplace --append --append-verify --dirs --mkpath --safe-links --munge-links --keep-dirlinks "
    "--copy-dirlinks --copy-unsafe-links --delay-updates --fuzzy --8-bit-output --blocking-io --ignore-errors "
    "--ignore-missing-args --old-args --implied-dirs --trust-sender --open-noatime --copy-devices --write-devices "
    "--help --version").split())
COPIERS = {  # Short and long options that take a value.
    "cp": ("tS", frozenset({"--target-directory", "--suffix", "--sparse", "--no-preserve"})),
    "scp": ("cFiJlPoSDX", frozenset()), "rsync": ("efBTM@", _RSYNC_VALUES)}
COPIERS["mv"] = COPIERS["cp"]
_RSYNC_OUTPUTS = frozenset({"--log-file", "--backup-dir", "--partial-dir", "--temp-dir", "-T", "--write-batch",
                            "--only-write-batch"})


def rsync_deleted(context: Context, shell: Shell) -> list[Target]:
    """What `rsync --delete` may delete: everything inside its destination on this machine."""
    short, long = COPIERS["rsync"]
    pairs = list(option_pairs(shell.argv, short=short, long=long, start=1))
    if not any(option and option.startswith("--del") for option, _ in pairs):
        return []
    places = [position for position, (option, _) in enumerate(pairs) if option is None]
    if len(places) < 2:
        return []  # A lone operand only lists files.
    option, value = pairs[places[-1] - 1]
    if (option and option.startswith("--") and value is None and option not in _RSYNC_FLAGS
            and not option.startswith(("--no-", "--del"))):
        return [Target(None, f"the destination after {option}", contents=True)]  # It may be that option's value.
    destination = pairs[places[-1]][1]
    text = destination[0].text if destination and len(destination) == 1 else None
    if text is not None and (text.startswith("rsync://") or "::" in text or (
            re.match(r"[^/\\]+:", text) and not (context.nt and re.match(r"[A-Za-z]:", text)))):
        return []  # A remote destination: the rule guards this machine's files.
    return [replace(target, contents=True) for target in context.targets(destination, shell.cwd, follow=True)]


def copied_arguments(context: Context, shell: Shell) -> tuple[list[list[Value] | None], list[list[Value] | None]]:
    """The arguments a copying command may read as files, and those it may change."""
    name, gnu = shell.program, shell.program in ("cp", "mv")
    if name in PWSH_COPIERS or (gnu and shell.dialect == "pwsh" and context.nt):  # Aliases on Windows.
        named, positional = pwsh_arguments(context, shell, COPY_ITEM, COPY_ITEM_VALUES)
        if shell.dialect == "cmd":
            positional = [values for values in positional if not (
                values and len(values) == 1 and re.fullmatch(r"/-?[A-Za-z]", values[0].text))]  # Switches, as in /y.
        paths = [values for key in PWSH_PATHS for values in named.get(key, [])]
        first = 0 if paths else 1
        return paths + positional[:first], named.get("destination", []) + positional[first:]
    short, long = COPIERS[name]
    names = {*long, "--link"} if gnu else ()  # Only these take shortened options: --partial is not --partial-dir.
    pairs = list(option_pairs(shell.argv, short=short, long=long, names=names, start=1))
    given = {option for option, _ in pairs}
    operands = [values for option, values in pairs if option is None]
    sources, changed = operands[:-1], operands[-1:]
    if gnu and (folders := [values for option, values in pairs if option in ("-t", "--target-directory")]):
        sources, changed = operands, folders
    elif name == "rsync":
        if not sources and "--read-batch" not in given:
            changed = []  # It lists a lone source.
        changed += [values for option, values in pairs if option in _RSYNC_OUTPUTS]
    if "--remove-source-files" in given or (name == "cp" and given & {"-l", "--link"}):
        changed += sources  # Removed, or changed later through the hard links.
    return sources, changed
