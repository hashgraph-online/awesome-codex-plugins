"""Check the model names a `--model` or `--review-model` option gives, before a record keeps them."""

from __future__ import annotations

import argparse
import re

from . import output as _output

# No host's model ID holds these, but unfilled placeholders do: `<model>`, `{model}`, `${MODEL}`, `%MODEL%`.
_UNFILLED_MODEL = re.compile(r"[<>{}$%]")


def check_models(args: argparse.Namespace, *names: str, recorded: bool = True) -> int | None:
    """Refuse, before anything is written, a model a route cannot record or one left blank or unfilled; join the
    rest, trimmed, into one name per flag. A record names every model that ran."""
    given = [name for name in names if getattr(args, name, None) is not None]
    flags = " and ".join("--" + name.replace("_", "-") for name in given)
    if given and not recorded:
        return _output.print_json({"success": False, "error_code": "model-not-recorded", "error": (
            f"{flags}: only ordinary plans record models; state-first and detached records keep their own formats.")}, 1)
    values = {name: [value.strip() for value in getattr(args, name)] for name in given}
    if unfilled := [name for name in given if any(not value or _UNFILLED_MODEL.search(value) for value in values[name])]:
        flags = " and ".join("--" + name.replace("_", "-") for name in unfilled)
        return _output.print_json({"success": False, "error_code": "invalid-model", "error": (
            f"{flags} {'need' if len(unfilled) > 1 else 'needs'} the model that ran: the ID the host reports, "
            "else the model passed, else host default.")}, 1)
    for name in given:
        setattr(args, name, ", ".join(values[name]))
    return None
