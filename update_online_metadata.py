import sqlite3
import csv
from contextlib import contextmanager

DB_PATH = 'iptv.db'
DATA_DIR = 'data'

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def read_csv(filename):
    data = []
    try:
        with open(f'{DATA_DIR}/{filename}', 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
    except Exception as e:
        print(f"Error reading {filename}: {e}")
    return data

def update_online_channels(batch_size=10):
    print("Loading lookup data...")
    
    # Load all lookup tables
    channels_csv = read_csv('channels.csv')
    feeds_csv = read_csv('feeds.csv')
    categories = {c['id']: c['name'] for c in read_csv('categories.csv')}
    languages = {l['code']: l['name'] for l in read_csv('languages.csv')}
    countries = {c['code']: c['name'] for c in read_csv('countries.csv')}
    
    # Build lookup maps
    print("Building lookup maps...")
    
    # Map 1: channel name to channel data
    name_lookup = {}
    for ch in channels_csv:
        name = ch.get('name', '').strip().lower()
        if name:
            name_lookup[name] = ch
    
    # Map 2: URL to channel ID (from feeds)
    url_to_channel_id = {}
    for feed in feeds_csv:
        url = feed.get('url', '')
        channel_id = feed.get('channel', '')
        if url and channel_id:
            url_to_channel_id[url] = channel_id
    
    # Map 3: channel ID to channel data
    id_lookup = {ch['id']: ch for ch in channels_csv}
    
    print(f"Loaded {len(channels_csv)} channels, {len(feeds_csv)} feeds")
    print(f"Loaded {len(categories)} categories, {len(languages)} languages, {len(countries)} countries")
    print()
    
    # Get online channels needing update
    with get_db() as conn:
        if batch_size:
            online = conn.execute(
                "SELECT * FROM channels WHERE status = 'online' AND (category IS NULL OR language IS NULL OR country IS NULL) LIMIT ?",
                (batch_size,)
            ).fetchall()
        else:
            online = conn.execute(
                "SELECT * FROM channels WHERE status = 'online' AND (category IS NULL OR language IS NULL OR country IS NULL)"
            ).fetchall()
        
        print(f"Found {len(online)} online channels needing metadata update")
        
        if not online:
            print("All online channels already have metadata!")
            return
        
        updated = 0
        for db_ch in online:
            ch_data = None
            
            # Try URL match first
            if db_ch['url'] in url_to_channel_id:
                channel_id = url_to_channel_id[db_ch['url']]
                ch_data = id_lookup.get(channel_id)
                if ch_data:
                    print(f"✓ URL match: {db_ch['name']}")
            
            # Try name match
            if not ch_data:
                name = db_ch['name'].strip().lower()
                ch_data = name_lookup.get(name)
                if ch_data:
                    print(f"✓ Name match: {db_ch['name']}")
            
            if ch_data:
                category_id = ch_data.get('category', '')
                category = categories.get(category_id, None)
                
                # Handle multiple languages - take first one
                language_codes = ch_data.get('languages', '').split(',')
                language_code = language_codes[0].strip() if language_codes else ''
                language = languages.get(language_code, None)
                
                country_code = ch_data.get('country', '')
                country = countries.get(country_code, None)
                
                conn.execute('''
                    UPDATE channels 
                    SET category = COALESCE(?, category),
                        language = COALESCE(?, language),
                        country = COALESCE(?, country)
                    WHERE id = ?
                ''', (category, language, country, db_ch['id']))
                
                updated += 1
            else:
                print(f"✗ No match: {db_ch['name']}")
        
        conn.commit()
        print()
        print(f"Updated {updated} out of {len(online)} channels")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        batch = int(sys.argv[1])
        print(f"Updating {batch} channels...")
        update_online_channels(batch)
    else:
        print("Updating ALL online channels needing metadata...")
        update_online_channels(None)