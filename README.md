# Local Rockbox Playlist Generator

This project provides a fully offline playlist generator for Rockbox-based iPods. It scans a music library, indexes metadata into SQLite, requests structured intent from a local LLM connector, and deterministically maps intent to track IDs and file paths.

## Architecture Overview

- **Indexer (`rockbox_playlist/indexer.py`)**: Scans audio files and stores metadata in SQLite.
- **Intent Schema (`rockbox_playlist/intent_schema.py`)**: Strict JSON schema for LLM intent output.
- **Prompting (`rockbox_playlist/prompting.py`)**: Builds constrained JSON prompts; LLM never sees file paths.
- **Playlist Engine (`rockbox_playlist/playlist_engine.py`)**: Deterministic scoring and selection of track IDs.
- **Library Query (`rockbox_playlist/library_query.py`)**: Maps track IDs to absolute paths.
- **Playlist Writer (`rockbox_playlist/playlist_writer.py`)**: Writes UTF-8 `.m3u8` playlists.
- **LLM Connector (`rockbox_playlist/llm_connector.py`)**: Abstract interface + example `llama.cpp` HTTP connector.

## Design Principles Implemented

- Fully offline. No cloud APIs.
- LLM output is JSON intent only.
- LLM never sees or outputs file paths.
- Deterministic mapping from intent to track IDs.
- SQLite index for 10,000+ tracks.
- Rockbox-compatible `.m3u8` output.

## Example Flow

1. **Index your library**:
   ```python
   from rockbox_playlist import index_library

   index_library("/music", "library.sqlite3")
   ```

2. **Build an intent prompt**:
   ```python
   from rockbox_playlist.prompting import build_intent_prompt

   prompt = build_intent_prompt(
       "Need 45 minutes of upbeat alternative rock",
       context={"available_genres": ["rock", "alternative"]},
   )
   ```

3. **Generate playlist IDs**:
   ```python
   from rockbox_playlist.playlist_engine import PlaylistIntent, PlaylistOptions, generate_playlist

   intent = PlaylistIntent(
       mood="uplifting",
       energy="high",
       genres=["rock", "alternative"],
       bpm_min=120,
       bpm_max=160,
       target_duration_seconds=45 * 60,
       artist_dedup=True,
   )

   track_ids = generate_playlist("library.sqlite3", intent, PlaylistOptions(limit=100))
   ```

4. **Resolve paths and write playlist**:
   ```python
   from rockbox_playlist.library_query import fetch_track_paths
   from rockbox_playlist.playlist_writer import write_m3u8

   paths = fetch_track_paths("library.sqlite3", track_ids)
   write_m3u8("playlist.m3u8", paths)
   ```

## Dependencies

- Python 3.10+
- `mutagen` for tag parsing
