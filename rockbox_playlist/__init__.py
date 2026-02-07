"""Local playlist generation for Rockbox-based devices."""

from __future__ import annotations

from typing import Iterable

from .playlist_engine import PlaylistIntent, PlaylistOptions, generate_playlist
from .playlist_writer import write_m3u8

__all__ = [
    "PlaylistIntent",
    "PlaylistOptions",
    "generate_playlist",
    "index_library",
    "write_m3u8",
]


def index_library(library_root: str, db_path: str) -> int:
    """Import and run the library indexer lazily."""

    from .indexer import index_library as _index_library

    return _index_library(library_root, db_path)
