"""SQLite helper queries for playlist generation."""

from __future__ import annotations

import sqlite3
from typing import Iterable


def fetch_track_paths(db_path: str, track_ids: Iterable[int]) -> list[str]:
    """Fetch absolute file paths for track IDs, preserving order."""

    ids = list(track_ids)
    if not ids:
        return []

    placeholders = ",".join(["?"] * len(ids))
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            f"SELECT id, path FROM tracks WHERE id IN ({placeholders})",
            ids,
        ).fetchall()
    finally:
        conn.close()

    paths_by_id = {row["id"]: row["path"] for row in rows}
    return [paths_by_id[track_id] for track_id in ids if track_id in paths_by_id]
