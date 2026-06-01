# HTools — Self-Hosted Music Library Toolset

A collection of scripts for managing a self-hosted music ecosystem: Navidrome, Lidarr, genre unification, playlist generation, and more.

## Tools

### `favorite-to-lidarr.py`
When you favorite an artist in Navidrome, this auto-adds them to Lidarr with smart album selection:
- **≤ 5 albums** → subscribe + download full discography
- **> 5 albums** → download top 3 albums from RateYourMusic

Runs as a cron job to check for new favorites.

### `lidarr-verify.py`
Audits your entire Lidarr collection. Reports which monitored albums are missing. Can trigger searches for missing albums.

```
python3 lidarr-verify.py                    # report missing only
python3 lidarr-verify.py --search           # trigger searches
python3 lidarr-verify.py --search --dry-run # preview only
```

### `lidarr_libsync.py`
Library synchronization utility for Lidarr.

### `build_mood_playlists.py`
Generates mood-based Navidrome playlists from genre tags. Creates playlists for:
- Happy, Sad, Chill, Aggressive, Party

### `genreunifier.py`
Scans your entire music library and builds a genre cache map, normalizing genre tags across different tagging styles.

### `spcreator.sh`
Shell script that generates smart playlists by matching mood keywords in filenames.

### `sync_ratings.py`
Syncs track ratings between connected music applications.

### `music-cleanup.sh`
Cleans up temporary files and duplicates from your music library.

## Requirements

- Python 3.8+
- `pip install requests mutagen` (for most scripts)
- Navidrome instance (for mood playlists, favorite sync)
- Lidarr instance (for verify, favorite sync, libsync)
- RateYourMusic scraping (for favorite-to-lidarr album selection)

## Configuration

Most scripts read config from environment variables or a `.config/navidrome_secret` file. Example:

```python
# ~/.config/navidrome_secret
NAVIDROME_URL = "http://localhost:4533"
NAVIDROME_USER = "admin"
NAVIDROME_PASS = "your_password"
```

## Related projects

- [musicmax](https://github.com/janhellion/musicmax) — Spotify CSV to local file matcher
- [s2s-pro](https://github.com/janhellion/s2s-pro) — Spotify-to-Soulseek batch downloader

## License

MIT
