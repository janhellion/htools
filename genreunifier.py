import os
import json
import mutagen

CACHE_FILE = "genre_cache.json"

def scan_library(folder_path):
    print("Scanning library... saving to cache.")
    genre_map = {}
    for dirpath, _, filenames in os.walk(folder_path):
        for f in filenames:
            if f.lower().endswith(('.mp3', '.flac', '.m4a', '.ogg')):
                full_path = os.path.join(dirpath, f)
                try:
                    audio = mutagen.File(full_path, easy=True)
                    if audio and 'genre' in audio:
                        for g in audio['genre']:
                            if g not in genre_map:
                                genre_map[g] = []
                            genre_map[g].append(full_path)
                except Exception:
                    continue
    with open(CACHE_FILE, 'w') as f:
        json.dump(genre_map, f)
    return genre_map

def build_genre_tool():
    folder_path = input("Enter the absolute path to your music library: ").strip()
    if not os.path.isdir(folder_path):
        print("Directory not found.")
        return

    if os.path.exists(CACHE_FILE):
        use_cache = input("Found existing scan data. Use it? (y/n): ").strip().lower()
        if use_cache == 'y':
            with open(CACHE_FILE, 'r') as f:
                genre_map = json.load(f)
        else:
            genre_map = scan_library(folder_path)
    else:
        genre_map = scan_library(folder_path)

    PAGE_SIZE = 40

    while True:
        unique_genres = sorted(list(genre_map.keys()))
        if not unique_genres:
            print("No genres left to sort.")
            break

        view_list = unique_genres
        page = 0
        
        while True:
            start = page * PAGE_SIZE
            end = start + PAGE_SIZE
            current_view = view_list[start:end]
            total_pages = (len(view_list) - 1) // PAGE_SIZE + 1 if view_list else 1
            
            print(f"\n--- Genres (Page {page + 1}/{total_pages}) ---")
            for i, g in enumerate(current_view):
                print(f"[{i + 1}] {g} ({len(genre_map[g])} files)")
            
            print("\nCommands: [Numbers] select, [n]ext, [p]revious, [s]earch, [c]lear search, [clean] rare tags, [q]uit")
            choice = input("Enter choice: ").strip().lower()
            
            if choice == 'q':
                return
            elif choice == 'n':
                if end < len(view_list): page += 1
            elif choice == 'p':
                if page > 0: page -= 1
            elif choice == 's':
                term = input("Search term: ").strip().lower()
                view_list = [g for g in unique_genres if term in g.lower()]
                page = 0
            elif choice == 'c':
                view_list = unique_genres
                page = 0
            elif choice == 'clean':
                limit_input = input("Remove genres with fewer than how many files? (Press Enter for 5): ").strip()
                limit = int(limit_input) if limit_input.isdigit() else 5
                
                rare_genres = [g for g in unique_genres if len(genre_map[g]) < limit]
                if not rare_genres:
                    print(f"No genres found with fewer than {limit} files.")
                    continue
                    
                print(f"\nFound {len(rare_genres)} genres used {limit - 1} times or less.")
                confirm = input("Remove these completely? (y/n): ").strip().lower()
                
                if confirm == 'y':
                    files_to_update = set()
                    for g in rare_genres:
                        files_to_update.update(genre_map[g])
                        
                    updated = 0
                    for path in files_to_update:
                        try:
                            audio = mutagen.File(path, easy=True)
                            if audio is None:
                                continue
                            current = audio.get('genre', [])
                            new_tags = [g for g in current if g not in rare_genres]
                            audio['genre'] = list(set(new_tags))
                            audio.save()
                            updated += 1
                        except Exception as e:
                            print(f"Skipping corrupted file {path}: {e}")
                            continue
                            
                    print(f"\nUpdated {updated} files.")
                    
                    for g in rare_genres:
                        del genre_map[g]
                        
                    with open(CACHE_FILE, 'w') as f:
                        json.dump(genre_map, f)
                    
                    break
            else:
                indices = [int(x) - 1 for x in choice.split() if x.isdigit()]
                if indices:
                    selected_genres = [current_view[i] for i in indices if 0 <= i < len(current_view)]
                    if not selected_genres:
                        print("Invalid selection.")
                        continue
                        
                    print("\nSelected:")
                    for g in selected_genres:
                        print(f"- {g}")
                        
                    target = input("Type new genre name (type 'CLEAR' to remove, or Enter to cancel): ").strip()
                    if target:
                        files_to_update = set()
                        for g in selected_genres:
                            files_to_update.update(genre_map[g])
                            
                        updated = 0
                        for path in files_to_update:
                            try:
                                audio = mutagen.File(path, easy=True)
                                if audio is None:
                                    continue
                                current = audio.get('genre', [])
                                
                                if target.upper() == 'CLEAR':
                                    new_tags = [g for g in current if g not in selected_genres]
                                else:
                                    new_tags = [target if g in selected_genres else g for g in current]
                                
                                audio['genre'] = list(set(new_tags))
                                audio.save()
                                updated += 1
                            except Exception as e:
                                print(f"Skipping corrupted file {path}: {e}")
                                continue
                                
                        print(f"\nUpdated {updated} files.")
                        
                        if target.upper() == 'CLEAR':
                            for g in selected_genres:
                                del genre_map[g]
                        else:
                            if target not in genre_map:
                                genre_map[target] = []
                            for g in selected_genres:
                                if g != target:
                                    genre_map[target].extend(genre_map[g])
                                    del genre_map[g]
                            genre_map[target] = list(set(genre_map[target]))
                        
                        with open(CACHE_FILE, 'w') as f:
                            json.dump(genre_map, f)
                        
                        break

if __name__ == "__main__":
    build_genre_tool()
