"""Start the right copy of nicodeen from an installed hook: the command text hooks hold, and which copy it runs."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .. import CLI_PATH
from ..core import command_args as _command_args
from ..core import policy as _policy
from ..core import wording as _wording

_VERSION = "[0-9]+([.][0-9]+){2}"
# Picks the copy an entry runs. One installed from a host's plugin cache holds `*` where the version's folder stood,
# since an update replaces that folder: the newest version holding the helper runs, and one Claude Code marked as
# replaced only without another. Any other path runs as it is.
_PICK = ("root,_,tail=path.rpartition('*');"
         "copies=[(not os.path.exists(root+name+'/.orphaned_at'),[*map(int,name.split('.'))],root+name+tail) "
         "for name in (os.listdir(root) if os.path.isdir(root) else ()) "
         f"if re.fullmatch({_VERSION!r},name) and os.path.isfile(root+name+tail)];"
         "path=max(copies)[2] if copies else path")
# The program in every installed command, which names the only folder it looks in. Entries outlive the version that
# wrote them: later versions must take their arguments and end in `sys.exit`, and a change to this text asks every
# project for a reinstall and, as Codex approves a hook by the hash of its command, a new approval there. A helper that
# is missing, cannot start or, half copied, ends without an exit leaves one line on stderr: the guard then exits 2,
# which both hosts read as a block, and the other hooks 1, since 2 would block a prompt or a stop. It reads stdin to its
# end first, as older Codex versions let a call through when a hook does not. Without `"`, `%`, `!`, `$`, backquotes and
# backslashes, double quotes carry it through every shell and cmd.
LAUNCHER = ("import os,re,runpy,sys;sys.argv=sys.argv[1:];"
            f"sys.excepthook=lambda kind,error,trace:(print('{_policy.PRODUCT}',sys.argv[3],'hook failed:',"
            f"kind.__name__+':',str(error)+'. To fix: the user reinstalls {_policy.PRODUCT} with Python 3.11 or later, "
            "runs hooks install again if it moved, or deletes its hooks from .claude/settings.json or "
            ".codex/hooks.json.',file=sys.stderr,flush=True),sys.stdin and sys.stdin.buffer.read(),"
            "os._exit(1+(sys.argv[3]=='guard')));"
            f"path=sys.argv[0];{_PICK};runpy.run_path(path,run_name=__name__);"
            "raise EOFError(path+' ended without an answer')")


def copies_folder(helper: Path) -> Path | None:
    """The folder of a host's plugin cache that holds a helper's copy of nicodeen beside its other versions, as
    `cache/<marketplace>/<plugin>/X.Y.Z` under any root; None for a copy kept anywhere else, such as a checkout."""
    cached = (helper.parts[-6:-5] == ("cache",) and helper.parts[-2:] == CLI_PATH.parts[-2:]
              and re.fullmatch(_VERSION, helper.parts[-3]))
    return helper.parents[2] if cached else None


def entry_helper() -> str:
    """The helper path installed entries name: every version in a plugin cache, or this copy."""
    copies = copies_folder(CLI_PATH)
    return str(CLI_PATH if copies is None else copies.joinpath("*", *CLI_PATH.parts[-2:]))


def running_helper(entry: str) -> str:
    """The helper an entry naming `entry` runs now, as its launcher picks it."""
    scope = {"os": os, "re": re, "path": entry}
    exec(_PICK, scope)
    return scope["path"]


def user_command(*args: str) -> str:
    """A hooks command for the user, through the copy the installed entries run."""
    return _wording.shell_command([_command_args.INTERPRETER, running_helper(entry_helper()), "hooks", *args])
