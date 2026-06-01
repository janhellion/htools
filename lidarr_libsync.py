import sqlite3
import requests
import os
import re

# Configuration
DB_PATH = "/DATA/AppData/navidrome/data/navidrome.db"
LIDARR_URL = "http://192.168.31.38:8686" 
LIDARR_API_KEY = "f26ed1e920824f5fbc13361380b67ae8"   
TRACKING_FILE = "/home/janhellion/00_scripts/lidarr_tracked.txt"

def get_highly_rated_metadata():
    if not os.path.exists(DB_PATH):
        return []
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    query = """
    SELECT m.artist, m.album 
    FROM media_file m
    JOIN annotation a ON m.id = a.item_id
    WHERE a.rating >= 4 AND a.item_type = 'media_file'
    """
    
    cursor.execute(query)
    data = cursor.fetchall()
    conn.close()
    return data

def load_tracked():
    if os.path.exists(TRACKING_FILE):
        with open(TRACKING_FILE, "r") as f:
            return set(f.read().splitlines())
    return set()

def save_tracked(identifier):
    with open(TRACKING_FILE, "a") as f:
        f.write(f"{identifier}\n")

def send_to_lidarr(artist_name):
    headers = {"X-Api-Key": LIDARR_API_KEY}
    
    # Check if artist already exists in Lidarr
    try:
        existing = requests.get(f"{LIDARR_URL}/api/v1/artist", headers=headers).json()
        if any(a.get("artistName", "").lower() == artist_name.lower() for a in existing):
            return True 
    except Exception as e:
        print(f"Lidarr connection error: {e}")
        return False
        
    root_folders = requests.get(f"{LIDARR_URL}/api/v1/rootfolder", headers=headers).json()
    quality = requests.get(f"{LIDARR_URL}/api/v1/qualityprofile", headers=headers).json()
    metadata = requests.get(f"{LIDARR_URL}/api/v1/metadataprofile", headers=headers).json()
    
    if not root_folders or not quality or not metadata:
        print("Error: Could not retrieve default profiles from Lidarr.")
        return False
        
    lookup = requests.get(f"{LIDARR_URL}/api/v1/artist/lookup?term={artist_name}", headers=headers).json()
    if not lookup:
        return False
        
    payload = lookup[0]
    payload["rootFolderPath"] = root_folders[0]["path"]
    payload["qualityProfileId"] = quality[0]["id"]
    payload["metadataProfileId"] = metadata[0]["id"]
    payload["monitored"] = True
    payload["addOptions"] = {"monitor": "existing", "searchForMissingAlbums": True}
    
    resp = requests.post(f"{LIDARR_URL}/api/v1/artist", json=payload, headers=headers)
    return resp.status_code == 201

print("Checking for new 4-star and 5-star tracks...")
tracked = load_tracked()

for raw_artist, album in get_highly_rated_metadata():
    if not raw_artist or not album:
        continue
        
    # Clean up artist name (strip features)
    clean_artist = re.split(r'(?i)\s+(?:feat\.?|ft\.?|featuring)\s+', raw_artist)[0].strip()
    
    # Clean up trailing spaces or weird cutoffs from album name strings
    clean_album = album.strip()
    identifier = f"{clean_artist} - {clean_album}"
    
    if identifier not in tracked:
        print(f"Sending {clean_artist} to Lidarr...")
        if send_to_lidarr(clean_artist):
            save_tracked(identifier)
            tracked.add(identifier)  # Fix: updates internal checklist immediately
            print(f"Successfully processed: {identifier}")
        else:
            print(f"Failed or already exists: {clean_artist}")
