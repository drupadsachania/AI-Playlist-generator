"""Playlist writer utilities for Rockbox."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable


def write_m3u8(destination: str, track_paths: Iterable[str]) -> None:
    """Write a UTF-8 encoded M3U8 playlist with exact paths."""

    dest_path = Path(destination)
    lines = [path.rstrip("\n") for path in track_paths]
    content = "\n".join(lines) + "\n" if lines else ""
    dest_path.write_text(content, encoding="utf-8")
