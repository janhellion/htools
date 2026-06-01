#!/usr/bin/env python3
"""
lidarr-verify.py — Check all monitored albums in Lidarr and report
which ones are missing (not downloaded). Optionally trigger searches.

Usage:
  python3 lidarr-verify.py                    # report missing only
  python3 lidarr-verify.py --search           # also trigger searches for missing
  python3 lidarr-verify.py --search --dry-run  # preview what would be searched
"""

import os, json, sys
from pathlib import Path
from xml.etree import ElementTree

import requests

# ── Config ──────────────────────────────────────────────
LIDARR_URL = "http://192.168.31.38:8686"
LIDARR_API_BASE = f"{LIDARR_URL}/api/v1"

# Read Lidarr API key
config_path = "/DATA/AppData/lidarr/config/config.xml"
try:
    tree = ElementTree.parse(config_path)
    LIDARR_API_KEY = tree.find("./ApiKey").text
except Exception as e:
    print(f"ERROR: Could not read Lidarr API key: {e}")
    sys.exit(1)

HEADERS = {"X-Api-Key": LIDARR_API_KEY, "Content-Type": "application/json"}
# ─────────────────────────────────────────────────────────


def get_all_artists():
    r = requests.get(f"{LIDARR_API_BASE}/artist", headers=HEADERS, timeout=30)
    return r.json() if r.status_code == 200 else []


def get_albums_for_artist(artist_id):
    r = requests.get(f"{LIDARR_API_BASE}/album", headers=HEADERS,
                     params={"artistId": artist_id}, timeout=30)
    return r.json() if r.status_code == 200 else []


def search_missing(album_ids):
    """Trigger Lidarr search for specific albums by ID."""
    payload = {"name": "AlbumSearch", "albumIds": album_ids}
    r = requests.post(f"{LIDARR_API_BASE}/command",
                      json=payload, headers=HEADERS, timeout=10)
    return r.status_code in (200, 201)


def main():
    do_search = "--search" in sys.argv
    dry_run = "--dry-run" in sys.argv

    print("Fetching Lidarr artists...", flush=True)
    artists = get_all_artists()
    print(f"Found {len(artists)} artists\n", flush=True)

    missing_count = 0
    total_monitored = 0
    missing_albums = []  # (artist_name, album_title, album_id)

    for art in artists:
        name = art.get("artistName", "?")
        artist_id = art.get("id")

        albums = get_albums_for_artist(artist_id)
        monitored = [a for a in albums if a.get("monitored") and a.get("statistics", {}).get("trackCount", 0) > 0]

        for album in monitored:
            total_monitored += 1
            stats = album.get("statistics", {})
            track_count = stats.get("trackCount", 0)
            track_file_count = stats.get("trackFileCount", 0)

            if track_file_count < track_count:
                missing = track_count - track_file_count
                missing_count += 1
                album_title = album.get("title", "?")
                album_id = album.get("id")
                pct = int(track_file_count / track_count * 100) if track_count > 0 else 0
                print(f"  ⚠ {name} — {album_title}")
                print(f"     {track_file_count}/{track_count} tracks ({pct}%)  ID: {album_id}")
                missing_albums.append((name, album_title, album_id, missing))

    print(f"\n{'='*50}")
    print(f"Total artists: {len(artists)}")
    print(f"Monitored albums: {total_monitored}")
    print(f"Albums with missing tracks: {missing_count}")

    if not missing_albums:
        print("\n✅ All albums fully downloaded!")
        return

    if do_search and missing_albums:
        if dry_run:
            print(f"\nDry-run: would search for {len(missing_albums)} albums:")
            for name, title, aid, missing in missing_albums:
                print(f"  • {name} — {title} ({missing} missing tracks, ID: {aid})")
        else:
            print(f"\nTriggering search for {len(missing_albums)} missing albums...")
            album_ids = [a[2] for a in missing_albums]
            # Lidarr accepts up to ~100 album IDs per command
            for i in range(0, len(album_ids), 100):
                batch = album_ids[i:i+100]
                if search_missing(batch):
                    print(f"  ✓ Search sent for albums {i+1}-{i+len(batch)}")
                else:
                    print(f"  ✗ Failed to send search for batch {i+1}-{i+len(batch)}")
            print("\nSearches queued. Check Lidarr Activity for progress.")
    elif do_search:
        print("\nNothing to search for.")
    else:
        print(f"\nRun with --search to auto-queue downloads for missing tracks.")


if __name__ == "__main__":
    main()
