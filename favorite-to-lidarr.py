#!/usr/bin/env python3
"""
favorite-to-lidarr.py — When you favorite an artist in Navidrome,
auto-adds them to Lidarr with smart album selection.

Logic:
  ≤ 5 albums → subscribe + download full discography
  > 5 albums → download top 3 albums from RateYourMusic

Runs as a cron job (e.g., every 6h) to check for new favorites.
"""

import os, re, json, time, hashlib
from pathlib import Path
from xml.etree import ElementTree

import requests

# ── Config ──────────────────────────────────────────────
NAVIDROME_URL = "http://192.168.31.38:4533"
NAVIDROME_USER = "admin_jan"
with open(Path.home() / ".config/navidrome_secret") as f:
    exec(f.read())
NAVIDROME_AUTH = {"u": NAVIDROME_USER, "p": NAVIDROME_PASS,
                  "v": "1.16.1", "c": "favtolidarr", "f": "json"}

LIDARR_URL = "http://192.168.31.38:8686"
LIDARR_API_BASE = f"{LIDARR_URL}/api/v1"

# Read Lidarr API key from config
LIDARR_CONFIG = "/DATA/AppData/lidarr/config/config.xml"
try:
    tree = ElementTree.parse(LIDARR_CONFIG)
    LIDARR_API_KEY = tree.find("./ApiKey").text
except:
    LIDARR_API_KEY = ""

# Track already-processed favorites
STATE_FILE = Path.home() / ".config/favorite-to-lidarr-state.json"

HEADERS = {"X-Api-Key": LIDARR_API_KEY, "Content-Type": "application/json"}
# ─────────────────────────────────────────────────────────


def get_starred_artists():
    """Return list of currently starred artist names in Navidrome."""
    r = requests.get(f"{NAVIDROME_URL}/rest/getStarred2.view",
                     params=NAVIDROME_AUTH, timeout=10)
    d = r.json()
    artists = d.get("subsonic-response", {}).get("starred2", {}).get("artist", [])
    return [a["name"] for a in artists if "name" in a]


def lidarr_search_artist(name):
    """Search Lidarr for an artist by name. Returns first match or None."""
    r = requests.get(f"{LIDARR_API_BASE}/artist/lookup",
                     params={"term": name}, headers=HEADERS, timeout=10)
    results = r.json()
    if results:
        return results[0]
    return None


def lidarr_add_artist(artist_data, albums_to_monitor=None):
    """Add artist to Lidarr. If albums_to_monitor is a list, only those are monitored."""
    foreign_id = artist_data.get("foreignArtistId")
    if not foreign_id:
        print(f"  ✗ No foreignArtistId for {artist_data.get('artistName','?')}")
        return False

    # Get all available albums from Lidarr's lookup
    r = requests.get(f"{LIDARR_API_BASE}/album/lookup",
                     params={"term": f"lidarr:{foreign_id}"},
                     headers=HEADERS, timeout=10)
    all_albums = r.json() if r.status_code == 200 else []

    if albums_to_monitor is None:
        # Monitor all albums
        monitor = "all"
        monitored_albums = [a["id"] for a in all_albums]
    else:
        monitor = "specific"
        album_titles_lower = [a.lower() for a in albums_to_monitor]
        monitored_albums = [
            a["id"] for a in all_albums
            if a.get("title", "").lower() in album_titles_lower
        ]

    # Build payload
    artist = {
        "foreignArtistId": foreign_id,
        "artistName": artist_data.get("artistName", ""),
        "monitored": True,
        "monitor": monitor,
        "qualityProfileId": 1,
        "metadataProfileId": 1,
        "rootFolderPath": "/music/00_CheckedDownloads",
        "addOptions": {"searchForMissingAlbums": True},
    }

    if albums_to_monitor and monitored_albums:
        # We need to add the artist first, then set album monitoring
        pass  # Will handle below

    r = requests.post(f"{LIDARR_API_BASE}/artist",
                      json=artist, headers=HEADERS, timeout=10)

    if r.status_code in (200, 201):
        added = r.json()
        lidarr_id = added.get("id")
        print(f"  ✓ Added to Lidarr (ID {lidarr_id})")

        # If specific albums, unmonitor the rest
        if albums_to_monitor and monitored_albums:
            for album in all_albums:
                aid = album.get("id")
                should_monitor = aid in monitored_albums
                requests.put(
                    f"{LIDARR_API_BASE}/album/{aid}",
                    json={"monitored": should_monitor},
                    headers=HEADERS, timeout=10
                )
            print(f"  ✓ Monitored {len(monitored_albums)}/{len(all_albums)} albums")
        return True
    else:
        print(f"  ✗ Lidarr error: {r.status_code} {r.text[:200]}")
        return False


def rym_get_album_count_and_top3(artist_name):
    """
    Scrape RateYourMusic for an artist's album count and top 3 rated albums.
    Returns (album_count, [top_3_album_titles]) or (0, []).
    """
    try:
        search_url = f"https://rateyourmusic.com/search?searchterm={requests.utils.quote(artist_name)}&searchtype=l"
        r = requests.get(search_url, timeout=15,
                         headers={"User-Agent": "Mozilla/5.0"})

        # Find the artist page link
        import re
        # Look for /artist/ links
        artist_links = re.findall(r'href="(/artist/[^"]+)"', r.text)

        if not artist_links:
            print(f"  ⚠ No RYM page found for '{artist_name}'")
            return 0, []

        artist_url = f"https://rateyourmusic.com{artist_links[0]}"
        r2 = requests.get(artist_url, timeout=15,
                          headers={"User-Agent": "Mozilla/5.0"})

        # Count albums (look for "Albums" section)
        # RYM uses structured HTML for discography
        albums_section = re.search(
            r'<h2[^>]*>Albums<.*?</h2>(.*?)<h2[^>]*>',
            r2.text, re.DOTALL
        )

        if not albums_section:
            # Try to count from the sidebar
            album_count_match = re.search(
                r'Albums[\s\S]*?(\d+)\s+releases', r2.text
            )
            count = int(album_count_match.group(1)) if album_count_match else 0
            return count, []

        # Extract album titles and ratings
        albums_html = albums_section.group(1)
        album_pattern = re.findall(
            r'class="album_title"[^>]*>.*?<a[^>]*>([^<]+)</a>',
            albums_html, re.DOTALL
        )

        # Get ratings
        rating_pattern = re.findall(
            r'class="rating"[^>]*>([^<]+)</span>',
            albums_html
        )

        albums = []
        for i, title in enumerate(album_pattern):
            clean = title.strip()
            rating = float(rating_pattern[i].strip()) if i < len(rating_pattern) and rating_pattern[i].strip() else 0
            albums.append((rating, clean))

        albums.sort(reverse=True)
        count = len(albums)
        top3 = [a[1] for a in albums[:3]]
        print(f"  ℹ RYM: {count} albums, top 3: {', '.join(top3)}")
        return count, top3

    except Exception as e:
        print(f"  ⚠ RYM scrape error: {e}")
        return 0, []


def main():
    if not LIDARR_API_KEY:
        print("ERROR: Could not find Lidarr API key")
        return

    # Load state
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            state = json.load(f)
    else:
        state = {"processed": []}

    starred = get_starred_artists()
    print(f"Starred artists in Navidrome: {len(starred)}")
    print(f"Previously processed: {len(state['processed'])}")

    new_favorites = [a for a in starred if a not in state["processed"]]
    print(f"New favorites: {len(new_favorites)}")

    if not new_favorites:
        return

    for artist_name in new_favorites:
        print(f"\n{'='*50}")
        print(f"Processing: {artist_name}")
        print(f"{'='*50}")

        # Search Lidarr
        lidarr_artist = lidarr_search_artist(artist_name)
        if lidarr_artist:
            print(f"  ℹ Already in Lidarr ({lidarr_artist.get('artistName','?')}) — skipping")
            state["processed"].append(artist_name)
            continue

        # Query RYM for album count and top 3
        album_count, top3 = rym_get_album_count_and_top3(artist_name)

        if album_count == 0:
            # Can't determine — just add with full discography
            print(f"  ℹ Adding full discography (RYM data unavailable)")
            lidarr_add_artist({"foreignArtistId": f"lastfm:{artist_name}",
                               "artistName": artist_name})
        elif album_count <= 5:
            print(f"  ℹ {album_count} albums (≤5) — adding full discography")
            lidarr_add_artist({"foreignArtistId": f"lastfm:{artist_name}",
                               "artistName": artist_name})
        else:
            print(f"  ℹ {album_count} albums (>5) — adding top 3 only: {', '.join(top3)}")
            lidarr_add_artist({"foreignArtistId": f"lastfm:{artist_name}",
                               "artistName": artist_name},
                              albums_to_monitor=top3)

        state["processed"].append(artist_name)

    # Save state
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)
    print(f"\nDone. {len(new_favorites)} artists processed.")


if __name__ == "__main__":
    main()
