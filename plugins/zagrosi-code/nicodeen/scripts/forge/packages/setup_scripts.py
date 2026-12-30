"""What a setup.py says about its own package and those that it asks for, read from its code without running any of it."""

from __future__ import annotations

import ast
import re
import warnings
from collections import defaultdict

from . import package_rows as _rows

# Without such a call or such an import, a setup.py is a module like any other.
SETUP = re.compile(r"(?m)^(?!\s*(?:#|(?:async\s+)?def\b)).*\bsetup\s*\(|^\s*(?:from|import)\s+(?:setuptools|distutils|numpy\.distutils|skbuild)\b")
LISTS = re.compile(r"\b(?:install_requires|extras_require|setup_requires|tests_require)\b")  # What it names its packages with.
NAMED = re.compile(r"""\bname\s*=\s*["']([^"']+)["']""")
# What setup() is told about the package itself and its files, which installs nothing.
ABOUT = {"name", "version", "description", "long_description", "long_description_content_type", "author", "author_email", "maintainer", "maintainer_email", "url", "download_url", "project_urls",
         "license", "license_files", "classifiers", "keywords", "platforms", "python_requires", "packages", "py_modules", "package_dir", "package_data", "data_files", "include_package_data",
         "exclude_package_data", "zip_safe", "entry_points", "scripts"}


def _tree(text: str) -> ast.Module | None:
    """The code as this Python reads it; None where it cannot."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # Old code has backslashes that Python warns about.
            return ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


def _calls(tree: ast.Module) -> list[ast.Call]:
    """Every call of a function named `setup`."""
    return [node for node in ast.walk(tree) if isinstance(node, ast.Call) and (node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")) == "setup"]


def _named(node: ast.AST) -> list[str]:
    """The names that a statement gives to a value written out in full, such as `VERSION = "1.2.3"`; none for any other statement."""
    targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) and node.value else []
    try:
        ast.literal_eval(node.value if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value else ast.Name("none"))
    except (ValueError, TypeError, SyntaxError, RecursionError, MemoryError):
        return []
    return [target.id for target in targets if isinstance(target, ast.Name)] if all(isinstance(target, ast.Name) for target in targets) else []


def names(text: str) -> tuple[list[str], bool]:
    """What a setup.py may call its package, and whether that is known without running it. Every `name="..."` in it counts."""
    if not SETUP.search(text):
        return [], True
    found, tree = NAMED.findall(text), _tree(text)
    if tree is None:
        return found, bool(found)
    texts: dict[str, list[str]] = defaultdict(list)
    for node in ast.walk(tree):
        for name in _named(node):
            texts[name] += [ast.literal_eval(node.value)] if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(node.value, ast.Constant) else []
    whole = True
    for call in _calls(tree):
        told = {keyword.arg: keyword.value for keyword in call.keywords}
        value = told.get("name")
        said = [value.value] if isinstance(value, ast.Constant) else texts.get(value.id, []) if isinstance(value, ast.Name) else []
        found += said
        whole = whole and bool(said or value is None and (found or None not in told))  # `setup(**settings)` may name it too.
    return [name for name in found if isinstance(name, str)], whole


def sign(text: str) -> str:
    """A sign of all that can say which packages an install takes: another version, another description or a comment leaves it as it is."""
    tree = _tree(text)
    try:
        for call in _calls(tree) if tree else ():
            call.keywords = [keyword for keyword in call.keywords if keyword.arg not in ABOUT]
        used = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)} if tree else set()
        rest = [node for node in tree.body if not (given := _named(node)) or used & set(given)] if tree else []
        return _rows.mark("\n".join(map(ast.dump, rest)) if tree else text)
    except RecursionError:
        return _rows.mark(text)
