import sqlite3
import tempfile
import unittest
from pathlib import Path

from rockbox_playlist.library_query import fetch_track_paths
from rockbox_playlist.playlist_engine import (
    PlaylistIntent,
    PlaylistOptions,
    generate_playlist,
)
from rockbox_playlist.playlist_writer import write_m3u8


class PlaylistFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "library.sqlite3")
        self._seed_db()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _seed_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                CREATE TABLE tracks (
                    id INTEGER PRIMARY KEY,
                    path TEXT NOT NULL,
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
            conn.executemany(
                """
                INSERT INTO tracks (
                    id, path, title, artist, album, genre, bpm, mood, year,
                    duration_seconds, file_size, mtime
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        1,
                        "/music/track1.mp3",
                        "Track 1",
                        "Artist A",
                        "Album 1",
                        "rock",
                        130.0,
                        "uplifting",
                        2001,
                        180.0,
                        1234,
                        1.0,
                    ),
                    (
                        2,
                        "/music/track2.mp3",
                        "Track 2",
                        "Artist A",
                        "Album 1",
                        "rock",
                        128.0,
                        "uplifting",
                        2001,
                        200.0,
                        1234,
                        1.0,
                    ),
                    (
                        3,
                        "/music/track3.mp3",
                        "Track 3",
                        "Artist B",
                        "Album 2",
                        "alternative",
                        150.0,
                        "energetic",
                        2005,
                        210.0,
                        1234,
                        1.0,
                    ),
                ],
            )
            conn.commit()
        finally:
            conn.close()

    def test_generate_playlist_dedup_and_limit(self) -> None:
        intent = PlaylistIntent(
            mood="uplifting",
            energy="high",
            genres=["rock"],
            bpm_min=120,
            bpm_max=140,
            target_duration_seconds=None,
            artist_dedup=True,
        )
        options = PlaylistOptions(limit=10, artist_dedup=True)
        playlist_ids = generate_playlist(self.db_path, intent, options)

        self.assertEqual(playlist_ids, [1])

    def test_fetch_paths_and_write_playlist(self) -> None:
        track_ids = [3, 1]
        paths = fetch_track_paths(self.db_path, track_ids)
        self.assertEqual(paths, ["/music/track3.mp3", "/music/track1.mp3"])

        playlist_path = Path(self.temp_dir.name) / "playlist.m3u8"
        write_m3u8(str(playlist_path), paths)

        content = playlist_path.read_text(encoding="utf-8")
        self.assertEqual(content, "/music/track3.mp3\n/music/track1.mp3\n")


if __name__ == "__main__":
    unittest.main()
