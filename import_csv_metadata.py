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
    with open(f'{DATA_DIR}/{filename}', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append(row)
    return data

def update_from_channels_csv():
    print("Reading channels.csv...")
    channels_data = read_csv('channels.csv')
    print(f"Found {len(channels_data)} channels in CSV")
    
    # Build lookup by channel id
    channel_lookup = {}
    for ch in channels_data:
        channel_lookup[ch['id']] = ch
    
    print("Reading categories.csv...")
    categories = {c['id']: c['name'] for c in read_csv('categories.csv')}
    
    print("Reading languages.csv...")
    languages = {l['code']: l['name'] for l in read_csv('languages.csv')}
    
    print("Reading countries.csv...")
    countries = {c['code']: c['name'] for c in read_csv('countries.csv')}
    
    print("Updating database...")
    updated = 0
    
    with get_db() as conn:
        db_channels = conn.execute("SELECT id, url, name FROM channels").fetchall()
        
        for db_ch in db_channels:
            # Try to match by name (since URLs might differ)
            db_name = db_ch['name'].strip().lower()
            
            matched = None
            for ch_id, ch_data in channel_lookup.items():
                csv_name = ch_data.get('name', '').strip().lower()
                if csv_name == db_name:
                    matched = ch_data
                    break
            
            if matched:
                category_id = matched.get('category', '')
                category = categories.get(category_id, None)
                
                language_code = matched.get('languages', '').split(',')[0].strip() if matched.get('languages') else ''
                language = languages.get(language_code, None)
                
                country_code = matched.get('country', '')
                country = countries.get(country_code, None)
                
                conn.execute('''
                    UPDATE channels 
                    SET category = ?, language = ?, country = ?
                    WHERE id = ?
                ''', (category, language, country, db_ch['id']))
                updated += 1
        
        conn.commit()
    
    print(f"Updated {updated} channels with CSV metadata")

def update_from_feeds_csv():
    """Alternative: update using feeds.csv which has URLs"""
    print("Reading feeds.csv...")
    feeds = read_csv('feeds.csv')
    print(f"Found {len(feeds)} feeds in CSV")
    
    print("Reading channels.csv...")
    channels_data = read_csv('channels.csv')
    channel_lookup = {c['id']: c for c in channels_data}
    
    print("Reading categories.csv...")
    categories = {c['id']: c['name'] for c in read_csv('categories.csv')}
    
    print("Reading languages.csv...")
    languages = {l['code']: l['name'] for l in read_csv('languages.csv')}
    
    print("Reading countries.csv...")
    countries = {c['code']: c['name'] for c in read_csv('countries.csv')}
    
    # Build URL to channel mapping
    url_to_channel = {}
    for feed in feeds:
        url = feed.get('url', '')
        channel_id = feed.get('channel', '')
        if url and channel_id:
            url_to_channel[url] = channel_lookup.get(channel_id, {})
    
    print("Updating database...")
    updated = 0
    
    with get_db() as conn:
        db_channels = conn.execute("SELECT id, url FROM channels").fetchall()
        
        for db_ch in db_channels:
            url = db_ch['url']
            
            if url in url_to_channel:
                ch_data = url_to_channel[url]
                
                category_id = ch_data.get('category', '')
                category = categories.get(category_id, None)
                
                language_code = ch_data.get('languages', '').split(',')[0].strip() if ch_data.get('languages') else ''
                language = languages.get(language_code, None)
                
                country_code = ch_data.get('country', '')
                country = countries.get(country_code, None)
                
                conn.execute('''
                    UPDATE channels 
                    SET category = ?, language = ?, country = ?
                    WHERE id = ?
                ''', (category, language, country, db_ch['id']))
                updated += 1
        
        conn.commit()
    
    print(f"Updated {updated} channels with CSV metadata")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--feeds':
        update_from_feeds_csv()
    else:
        print("Trying both methods...")
        print("\n=== Method 1: Using channels.csv (name matching) ===")
        update_from_channels_csv()
        print("\n=== Method 2: Using feeds.csv (URL matching) ===")
        update_from_feeds_csv()