"""Bundled asset locations and portable action definition paths."""

import os
import pathlib
import unicodedata

PORTABLE_SOURCE_ROOTS = {
    "bundled": "<bundled-actions>",
    "repository": "<repository-actions>",
    "system": "<system-actions>",
    "user": "$CODEX_HOME/toolkit_perform_actions",
}


def bundled_actions_dir():
    """Resolve the action directory bundled beside the Perform runtime."""
    return str(pathlib.Path(__file__).resolve().parents[2] / "assets" / "toolkit_perform_actions")


def escape_path_controls(value):
    """Escape path characters that are ambiguous, invisible, or not UTF-8 encodable."""
    escaped = []
    named = {"\t": "\\t", "\n": "\\n", "\r": "\\r"}
    for character in value:
        codepoint = ord(character)
        category = unicodedata.category(character)
        if character == "\\":
            escaped.append("\\\\")
        elif character in named:
            escaped.append(named[character])
        elif category in ("Cc", "Cf", "Cs", "Zl", "Zp") or (category == "Zs" and character != " "):
            escaped.append("\\u{:04x}".format(codepoint) if codepoint <= 0xFFFF else "\\U{:08x}".format(codepoint))
        else:
            escaped.append(character)
    return "".join(escaped)


def repository_definition_path(source, repository_root):
    """Return a stable dot-relative path when a file is inside the repository."""
    if repository_root is None:
        return None
    path = os.path.abspath(str(pathlib.Path(source.directory) / source.filename))  # noqa: PTH100 - Compare lexical displayed paths without resolving symlinks.
    repository_root = os.path.abspath(repository_root)  # noqa: PTH100 - Compare lexical displayed paths without resolving symlinks.
    try:
        contained = os.path.commonpath((repository_root, path)) == repository_root
    except ValueError:
        contained = False
    if not contained:
        return None
    return "./{}".format(os.path.relpath(path, repository_root))


def ordinal_definition_path(source):
    """Build the portable definition path for a source identified by precedence."""
    return str(pathlib.PurePath("<source-{}>".format(source.source_order + 1)) / source.filename)


def non_repository_definition_path(source):
    """Build the portable path for a definition outside the repository."""
    root = PORTABLE_SOURCE_ROOTS.get(source.kind)
    return ordinal_definition_path(source) if root is None else str(pathlib.PurePath(root) / source.filename)


def portable_source_path(source, repository_root):
    """Return one stable semantic path for a defining JSON file."""
    return repository_definition_path(source, repository_root) or non_repository_definition_path(source)


__all__ = ("PORTABLE_SOURCE_ROOTS", "bundled_actions_dir", "escape_path_controls", "non_repository_definition_path", "ordinal_definition_path", "portable_source_path", "repository_definition_path")
