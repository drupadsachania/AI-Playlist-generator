"""Music library indexer for offline playlist generation."""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Optional

from mutagen import File as MutagenFile

SUPPORTED_EXTENSIONS = {".mp3", ".flac", ".ogg", ".wav", ".m4a"}


@dataclass(frozen=True)
class TrackMetadata:
    path: str
    title: Optional[str]
    artist: Optional[str]
    album: Optional[str]
    genre: Optional[str]
    bpm: Optional[float]
    mood: Optional[str]
    year: Optional[int]
    duration_seconds: Optional[float]
    file_size: int
    mtime: float


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.row_factory = sqlite3.Row
    return conn


def _create_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tracks (
            id INTEGER PRIMARY KEY,
            path TEXT NOT NULL UNIQUE,
            title TEXT,
            artist TEXT,
            album TEXT,
            genre TEXT,
            bpm REAL,
            mood TEXT,
            year INTEGER,
            duration_seconds REAL,
            file_size INTEGER NOT NULL,
            mtime REAL NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tracks_artist ON tracks(artist)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tracks_genre ON tracks(genre)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tracks_bpm ON tracks(bpm)")


def _iter_audio_files(root: Path) -> Iterator[Path]:
    for dirpath, _, filenames in os.walk(root):
        for filename in filenames:
            if Path(filename).suffix.lower() in SUPPORTED_EXTENSIONS:
                yield Path(dirpath) / filename


def _get_tag(tags: object, key: str) -> Optional[str]:
    if tags is None:
        return None
    value = tags.get(key)
    if isinstance(value, list):
        return value[0] if value else None
    if value is None:
        return None
    return str(value)


def _parse_year(tags: object) -> Optional[int]:
    raw = _get_tag(tags, "date") or _get_tag(tags, "year")
    if not raw:
        return None
    for token in str(raw).split("-"):
        if token.isdigit() and len(token) == 4:
            return int(token)
    if str(raw).isdigit():
        return int(str(raw))
    return None


def _parse_bpm(tags: object) -> Optional[float]:
    raw = _get_tag(tags, "bpm") or _get_tag(tags, "TBPM")
    if raw is None:
        return None
    try:
        return float(str(raw))
    except ValueError:
        return None


def _extract_metadata(path: Path) -> TrackMetadata:
    info = path.stat()
    audio = MutagenFile(path, easy=True)
    tags = audio.tags if audio else None
    duration = None
    if audio and audio.info:
        duration = float(getattr(audio.info, "length", 0)) or None
    return TrackMetadata(
        path=str(path.resolve()),
        title=_get_tag(tags, "title"),
        artist=_get_tag(tags, "artist"),
        album=_get_tag(tags, "album"),
        genre=_get_tag(tags, "genre"),
        bpm=_parse_bpm(tags),
        mood=_get_tag(tags, "mood") or _get_tag(tags, "comment"),
        year=_parse_year(tags),
        duration_seconds=duration,
        file_size=info.st_size,
        mtime=info.st_mtime,
    )


def _fetch_existing(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    rows = conn.execute("SELECT * FROM tracks").fetchall()
    return {row["path"]: row for row in rows}


def _needs_update(existing: sqlite3.Row, meta: TrackMetadata) -> bool:
    return (
        existing["file_size"] != meta.file_size
        or float(existing["mtime"]) != float(meta.mtime)
    )


def _upsert_tracks(conn: sqlite3.Connection, tracks: Iterable[TrackMetadata]) -> None:
    conn.executemany(
        """
        INSERT INTO tracks (
            path,
            title,
            artist,
            album,
            genre,
            bpm,
            mood,
            year,
            duration_seconds,
            file_size,
            mtime
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(path) DO UPDATE SET
            title=excluded.title,
            artist=excluded.artist,
            album=excluded.album,
            genre=excluded.genre,
            bpm=excluded.bpm,
            mood=excluded.mood,
            year=excluded.year,
            duration_seconds=excluded.duration_seconds,
            file_size=excluded.file_size,
            mtime=excluded.mtime
        """,
        [
            (
                track.path,
                track.title,
                track.artist,
                track.album,
                track.genre,
                track.bpm,
                track.mood,
                track.year,
                track.duration_seconds,
                track.file_size,
                track.mtime,
            )
            for track in tracks
        ],
    )


def index_library(library_root: str, db_path: str) -> int:
    """Scan the library_root and update the SQLite index.

    Returns the number of tracks inserted/updated.
    """

    root = Path(library_root).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Library path not found: {root}")

    conn = _connect(db_path)
    try:
        _create_tables(conn)
        existing = _fetch_existing(conn)
        to_update: list[TrackMetadata] = []

        for path in _iter_audio_files(root):
            metadata = _extract_metadata(path)
            row = existing.get(metadata.path)
            if row is None or _needs_update(row, metadata):
                to_update.append(metadata)

        if to_update:
            with conn:
                _upsert_tracks(conn, to_update)

        return len(to_update)
    finally:
        conn.close()
