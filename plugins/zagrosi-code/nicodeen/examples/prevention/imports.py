"""Example project policy for absolute imports. Only billing itself may import billing.private."""

import ast
import json
from pathlib import Path
import sys


def private_imports(node, owner="module"):
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        owner = f"{owner}.{node.name}"
    if isinstance(node, ast.Import):
        modules = [alias.name for alias in node.names]
    elif isinstance(node, ast.ImportFrom) and not node.level:
        modules = [f"{node.module}.{alias.name}" for alias in node.names]
    else:
        for child in ast.iter_child_nodes(node):
            yield from private_imports(child, owner)
        return
    if any(name == "billing.private" or name.startswith("billing.private.") for name in modules):
        yield node.lineno, f"{owner}: {ast.unparse(node)}"


def diagnostics(root: Path):
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root)
        if relative.parts[0] == "billing":
            continue
        for line, anchor in private_imports(ast.parse(path.read_bytes(), filename=str(path))):
            yield {"path": relative.as_posix(), "line": line, "rule": "private-import", "anchor": anchor,
                   "why": "Billing internals can change without notice.",
                   "use": "Import the public function from billing.api."}


if __name__ == "__main__":
    project = Path(sys.argv[1])
    if not project.is_dir():
        raise SystemExit("Pass a Python source directory.")
    print(json.dumps({"check": "billing-api.v1", "complete": True, "diagnostics": list(diagnostics(project))}))
