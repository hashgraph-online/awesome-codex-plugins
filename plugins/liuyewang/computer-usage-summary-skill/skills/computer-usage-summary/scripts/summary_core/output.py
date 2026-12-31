"""Safe --output handling: authorized roots only, real-path check, never overwrite.

By default only files inside the current working directory may be written; add
--output-root DIR (repeatable) to authorize another directory explicitly. The
target is resolved through any existing symlinks, the parent must be an existing
directory, and an existing file or symlink at the target is refused. The final
open uses exclusive creation so a file appearing between check and write is
still refused.
"""

import os
from pathlib import Path


def resolve_output(path, roots=None):
    if not path:
        return None
    raw = Path(path).expanduser()
    if raw.name in ("", ".", ".."):
        raise ValueError("--output 必须是文件路径，不能是目录")
    base = [Path(r).expanduser().resolve() for r in (roots or [Path.cwd()])]
    if not all(p.is_dir() for p in base):
        raise ValueError("--output-root 必须是已存在的目录")
    if raw.is_symlink():
        raise ValueError(f"输出路径是符号链接，拒绝写入：{path}")
    parent = raw.parent.resolve()
    if not parent.is_dir():
        raise ValueError(f"输出目录不存在：{raw.parent}")
    target = parent / raw.name
    if not any(root == target or root in target.parents for root in base):
        raise ValueError(
            f"输出路径不在授权目录内：{path}（默认仅当前目录；可加 --output-root 指定目录）"
        )
    if target.exists() or target.is_symlink():
        raise ValueError(f"输出文件已存在，拒绝覆盖：{target}（请换一个新文件名）")
    return target


def write_output(path, text, roots=None):
    target = resolve_output(path, roots)
    if target is None:
        return None
    try:
        with open(target, "x", encoding="utf-8", newline="", opener=lambda p, flags: os.open(p, flags, 0o600)) as handle:
            handle.write(text)
    except FileExistsError:
        raise ValueError(
            f"输出文件已存在，拒绝覆盖：{target}（请换一个新文件名）"
        ) from None
    return target
