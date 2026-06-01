import sqlite3
import os

DB_PATH = "/DATA/AppData/navidrome/data/navidrome.db"
MUSIC_ROOT = "/mnt/HAVAMAL/Music"

def get_one_star_paths():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        return []
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    query = """
    SELECT m.path 
    FROM media_file m
    JOIN annotation a ON m.id = a.item_id
    WHERE a.rating = 1 AND a.item_type = 'media_file'
    """
    
    cursor.execute(query)
    paths = [row[0] for row in cursor.fetchall()]
    conn.close()
    return paths

print("Processing 1-star songs...")
paths = get_one_star_paths()

if not paths:
    print("No 1-star songs found.")
else:
    for path in paths:
        # Build absolute path
        full_path = path if path.startswith("/") else os.path.join(MUSIC_ROOT, path)
        
        # Delete the file physically from the disk
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
                print(f"Deleted file: {full_path}")
            except Exception as e:
                print(f"Error deleting {full_path}: {e}")
        else:
            print(f"File already gone from disk: {full_path}")

print("Sync complete.")
