#!/bin/bash

# Configuration
MUSIC_DIR="/mnt/HAVAMAL/Music/00_CheckedDownloads"

# Define the playlist names and their matching search terms
declare -a PLAYLISTS=(
    "Sad:sad"
    "Happy:happy,positive,uplifting"
    "Energetic:energetic,party,fast,powerful,exciting"
    "Dream:dream"
    "Deep:deep"
    "Dark:dark"
    "Chill:chill,relaxing,calm,ambient"
    "Melancholic:melancholic"
    "Moody:moody,emotional"
)

echo "Generating smart playlists in $MUSIC_DIR..."

for entry in "${PLAYLISTS[@]}"; do
    NAME="${entry%%:*}"
    TAGS="${entry#*:}"
    
    FILENAME="$MUSIC_DIR/Mood_$NAME.m3u"
    
    # Process comma-separated tags into a clean SQLite statement targeting the comment column
    IFS=',' read -r -a tag_array <<< "$TAGS"
    WHERE_CLAUSE=""
    
    for i in "${!tag_array[@]}"; do
        TAG="${tag_array[$i]}"
        if [ $i -eq 0 ]; then
            WHERE_CLAUSE="comment LIKE '%$TAG%'"
        else
            WHERE_CLAUSE="$WHERE_CLAUSE OR comment LIKE '%$TAG%'"
        fi
    done
    
    # Write the compliant Smart Playlist syntax to disk
    cat << EOF > "$FILENAME"
# { "name": "Mood: $NAME", "limit": 150, "sortBy": "strftime('%j', 'now') / 3" }
# WHERE $WHERE_CLAUSE
EOF

    echo "Created: Mood_$NAME.m3u"
done

echo "Done. Triggering Navidrome maintenance scan to populate lists..."
