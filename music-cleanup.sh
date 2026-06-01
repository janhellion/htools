#!/bin/bash

MUSIC_DIR="/mnt/HAVAMAL/Music/00_CheckedDownloads"

# 1. Remove duplicates (Czkawka CLI)
# -N: No interactive, -d: delete, -k: hash, --delete-method: hard-delete
# We assume you've marked a directory as reference or rely on default sorting
czkawka_cli dup -d "$MUSIC_DIR" -o duplicates_log.txt --delete-method hard-delete

# 2. Analyze ReplayGain (rsgain)
# Easy mode scans your library and applies tags without touching audio
rsgain easy "$MUSIC_DIR"

# 3. Unify Metadata and Albums (beets)
# -m: move/rename files to your configured structure
# This triggers the auto-tagger to fix fragmented albums
beet import -m -q "$MUSIC_DIR"
