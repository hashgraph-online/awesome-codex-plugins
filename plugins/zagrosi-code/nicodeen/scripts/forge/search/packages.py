"""What a file in Java, Kotlin, Groovy, C# or PHP can see of another, by the packages or namespaces that both name."""

from __future__ import annotations

from collections.abc import Collection
import re

JVM = (".java", ".kt", ".groovy")
SPACED = (*JVM, ".cs", ".php")
SPACE = re.compile(r"^(?:<\?php)?[ \t]*(?:package|namespace)[ \t]+([\w.\\`]+)[ \t]*(?:[;{]|//|/\*|\r?$)", re.MULTILINE)


def space(text: str) -> str | None:
    """The package that a file says it belongs to, "" for none, or None for a file with several."""
    found = {*SPACE.findall(text)}
    return None if len(found) > 1 else "".join(found)


def sees(text: str, path: str, package: str, names: Collection[str]) -> bool:
    """Whether a file with this text can use what one of another `package` defines under some `names`: where it is of the same, or of one inside it in
    C#, or says one of them by its full name, or brings in all."""
    here, wide = space(text), path.endswith((".cs", ".php"))
    if here is None or here == package or wide and not package or path.endswith(".cs") and here.startswith(f"{package}."):
        return True
    found = re.findall(rf"(?<![\w.])(?<!\w\\){re.escape(package)}(?:[.\\](\w+|[*{{])|\s*(;))", text) if package else []
    return any(name in ("*", "{") or name in names or whole and wide for name, whole in found)
