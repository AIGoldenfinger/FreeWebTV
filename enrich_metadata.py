import requests
import sqlite3
from contextlib import contextmanager

DB_PATH = 'iptv.db'
API_BASE = 'https://iptv-org.github.io/api'

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def fetch_categories():
    try:
        r = requests.get(f'{API_BASE}/categories.json', timeout=10)
        return r.json()
    except:
        return []

def fetch_languages():
    try:
        r = requests.get(f'{API_BASE}/languages.json', timeout=10)
        return r.json()
    except:
        return []

def fetch_countries():
    try:
        r = requests.get(f'{API_BASE}/countries.json', timeout=10)
        return r.json()
    except:
        return []

def fetch_streams():
    try:
        r = requests.get(f'{API_BASE}/streams.json', timeout=30)
        return r.json()
    except:
        return []

def enrich_channels():
    print("Fetching API data...")
    streams = fetch_streams()
    
    if not streams:
        print("Failed to fetch streams from API")
        return
    
    print(f"Found {len(streams)} streams in API")
    
    # Check and add missing columns
    print("Checking database schema...")
    with get_db() as conn:
        cursor = conn.execute("PRAGMA table_info(channels)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'category' not in columns:
            print("Adding category column...")
            conn.execute("ALTER TABLE channels ADD COLUMN category TEXT")
        
        if 'language' not in columns:
            print("Adding language column...")
            conn.execute("ALTER TABLE channels ADD COLUMN language TEXT")
        
        if 'country' not in columns:
            print("Adding country column...")
            conn.execute("ALTER TABLE channels ADD COLUMN country TEXT")
        
        conn.commit()
    
    stream_map = {}
    for s in streams:
        url = s.get('url', '')
        if url:
            stream_map[url] = {
                'category': s.get('categories', [None])[0] if s.get('categories') else None,
                'language': s.get('languages', [None])[0] if s.get('languages') else None,
                'country': s.get('countries', [None])[0] if s.get('countries') else None
            }
    
    print("Updating database...")
    updated = 0
    
    with get_db() as conn:
        channels = conn.execute("SELECT url FROM channels").fetchall()
        
        for ch in channels:
            url = ch['url']
            if url in stream_map:
                meta = stream_map[url]
                conn.execute('''
                    UPDATE channels 
                    SET category = ?, language = ?, country = ?
                    WHERE url = ?
                ''', (meta['category'], meta['language'], meta['country'], url))
                updated += 1
        
        conn.commit()
    
    print(f"Updated {updated} channels with metadata")

if __name__ == '__main__':
    enrich_channels()