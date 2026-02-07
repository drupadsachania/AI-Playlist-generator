"""Deterministic playlist generation engine."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass(frozen=True)
class PlaylistIntent:
    mood: Optional[str]
    energy: Optional[str]
    genres: list[str]
    bpm_min: Optional[float]
    bpm_max: Optional[float]
    target_duration_seconds: Optional[float]
    artist_dedup: bool = True


@dataclass(frozen=True)
class PlaylistOptions:
    limit: int = 50
    artist_dedup: bool = True


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _normalize(s: Optional[str]) -> Optional[str]:
    return s.lower().strip() if s else None


def _score_track(row: sqlite3.Row, intent: PlaylistIntent) -> float:
    score = 0.0
    if intent.mood and row["mood"]:
        if _normalize(intent.mood) in _normalize(row["mood"]):
            score += 1.5
    if intent.energy and row["mood"]:
        if _normalize(intent.energy) in _normalize(row["mood"]):
            score += 1.0
    if intent.genres and row["genre"]:
        track_genre = _normalize(row["genre"])
        for genre in intent.genres:
            if _normalize(genre) in track_genre:
                score += 2.0
                break
    bpm = row["bpm"]
    if bpm is not None and intent.bpm_min is not None and intent.bpm_max is not None:
        if intent.bpm_min <= bpm <= intent.bpm_max:
            score += 1.0
    return score


def _candidate_rows(conn: sqlite3.Connection, intent: PlaylistIntent) -> Iterable[sqlite3.Row]:
    query = "SELECT * FROM tracks"
    clauses = []
    params: list[object] = []

    if intent.genres:
        clauses.append("(" + " OR ".join(["genre LIKE ?" for _ in intent.genres]) + ")")
        params.extend([f"%{genre}%" for genre in intent.genres])
    if intent.bpm_min is not None and intent.bpm_max is not None:
        clauses.append("bpm BETWEEN ? AND ?")
        params.extend([intent.bpm_min, intent.bpm_max])

    if clauses:
        query += " WHERE " + " AND ".join(clauses)

    query += " ORDER BY id ASC"
    return conn.execute(query, params).fetchall()


def generate_playlist(db_path: str, intent: PlaylistIntent, options: PlaylistOptions) -> list[int]:
    """Return a deterministic list of track IDs based on intent."""

    conn = _connect(db_path)
    try:
        rows = list(_candidate_rows(conn, intent))
        scored = [(row["id"], row, _score_track(row, intent)) for row in rows]
        scored.sort(key=lambda item: (-item[2], item[0]))

        playlist_ids: list[int] = []
        seen_artists: set[str] = set()
        duration_total = 0.0

        for track_id, row, _score in scored:
            if options.artist_dedup:
                artist = row["artist"]
                if artist and artist in seen_artists:
                    continue
                if artist:
                    seen_artists.add(artist)

            duration = row["duration_seconds"] or 0.0
            if intent.target_duration_seconds is not None:
                if duration_total + duration > intent.target_duration_seconds:
                    continue

            playlist_ids.append(track_id)
            duration_total += duration

            if len(playlist_ids) >= options.limit:
                break

        return playlist_ids
    finally:
        conn.close()
