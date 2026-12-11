"""File helpers shared by the OCR and embedding caches."""

import os
import threading
from pathlib import Path


def write_atomic(path: Path, text: str) -> None:
    """Write a cache file whole or not at all. Another thread, or a later run, never
    sees half a file. It works by writing a temporary file in the same folder, then
    renaming it, because a rename happens in one step."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
