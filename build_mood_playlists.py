import requests
import random
import time
from pathlib import Path

NAVIDROME_URL = "http://192.168.31.38:4533"
NAVIDROME_USER = "admin_jan"
with open(Path.home() / ".config/navidrome_secret") as f:
    exec(f.read())

AUTH = {"u": NAVIDROME_USER, "p": NAVIDROME_PASS, "v": "1.16.1", "c": "mood_script", "f": "json"}

MOOD_GENRES = {
    "Happy": ["Mood:Happy"],
    "Sad": ["Mood:Sad"],
    "Chill": ["Mood:Relaxed"],
    "Aggressive": ["Mood:Aggressive"],
    "Party": ["Mood:Party"],
}

GENRE_FALLBACK = {
    "Sad": ["sad", "melancholic", "emotional", "blues", "soul"],
    "Happy": ["happy", "positive", "uplifting", "hopeful"],
    "Energetic": ["dance", "electronic", "metal", "hard rock", "punk", "rock"],
    "Chill": ["chill", "ambient", "easy listening", "folk", "acoustic", "jazz", "relaxing", "calm"],
    "Aggressive": ["metal", "hard rock", "punk", "hardcore", "death metal", "metalcore"],
    "Party": ["party", "dance", "electronic", "edm", "house", "techno"],
}


def get_all_playlists():
    try:
        r = requests.get(f"{NAVIDROME_URL}/rest/getPlaylists.view", params=AUTH).json()
        return r.get("subsonic-response", {}).get("playlists", {}).get("playlist", [])
    except:
        return []


def get_songs_by_genre(genre):
    try:
        r = requests.get(f"{NAVIDROME_URL}/rest/getSongsByGenre.view",
                        params={**AUTH, "genre": genre, "count": 5000}).json()
        return r.get("subsonic-response", {}).get("songsByGenre", {}).get("song", [])
    except:
        return []


def build_playlists():
    print("Building mood playlists from Essentia tags...")
    existing = get_all_playlists()
    week_seed = f"{time.localtime().tm_year}_{time.strftime('%V', time.localtime())}"

    for label, mood_tags in MOOD_GENRES.items():
        name = f"Mood: {label}"
        songs = []
        seen = set()

        # Primary: Essentia mood tags
        for tag in mood_tags:
            for s in get_songs_by_genre(tag):
                if s["id"] not in seen:
                    songs.append(s)
                    seen.add(s["id"])

        # Fallback: genre keywords
        if len(songs) < 50:
            for kw in GENRE_FALLBACK.get(label, []):
                for s in get_songs_by_genre(kw):
                    if s["id"] not in seen:
                        songs.append(s)
                        seen.add(s["id"])

        if len(songs) < 5:
            print(f"  - {name}: only {len(songs)} tracks, skipped")
            continue

        random.seed(week_seed)
        random.shuffle(songs)
        selected = [s["id"] for s in songs[:150]]
        random.seed(None)

        for pl in existing:
            if pl["name"] == name:
                requests.get(f"{NAVIDROME_URL}/rest/deletePlaylist.view",
                           params={**AUTH, "id": pl["id"]})

        requests.post(f"{NAVIDROME_URL}/rest/createPlaylist.view",
                     params={**AUTH, "name": name, "songId": selected})
        print(f"  \u2713 {name} ({len(selected)} tracks)")


if __name__ == "__main__":
    build_playlists()
