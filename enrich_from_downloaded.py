import sqlite3
from contextlib import contextmanager

DB_PATH = 'iptv.db'
IPTV_ORG_DB = 'iptv_channels.db'

@contextmanager
def get_db(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def normalize_name(name):
    """Remove special chars, multiple spaces, lowercase"""
    if not name:
        return ''
    name = name.lower().strip()
    name = ''.join(c if c.isalnum() or c.isspace() else ' ' for c in name)
    name = ' '.join(name.split())
    return name

def enrich_online_only():
    print("Loading iptv-org data...")
    
    with get_db(IPTV_ORG_DB) as org_conn:
        org_channels = org_conn.execute("SELECT * FROM channels").fetchall()
        print(f"Found {len(org_channels)} channels in iptv-org database")
    
    # Build lookup maps
    url_lookup = {}
    name_lookup = {}
    
    for ch in org_channels:
        if ch['stream_url']:
            url_lookup[ch['stream_url']] = ch
        
        # Primary name - multiple variations
        if ch['name']:
            raw_name = ch['name'].strip().lower()
            clean_name = normalize_name(ch['name'])
            
            name_lookup[raw_name] = ch
            name_lookup[clean_name] = ch
        
        # Alt names
        if ch['alt_names']:
            for alt in ch['alt_names'].split(','):
                raw_alt = alt.strip().lower()
                clean_alt = normalize_name(alt)
                
                if raw_alt:
                    name_lookup[raw_alt] = ch
                if clean_alt:
                    name_lookup[clean_alt] = ch
    
    print(f"Built lookup: {len(url_lookup)} URLs, {len(name_lookup)} name variations")
    
    print("\nUpdating ONLINE channels only...")
    updated = 0
    url_matched = 0
    name_matched = 0
    
    with get_db(DB_PATH) as conn:
        online_channels = conn.execute(
            "SELECT * FROM channels WHERE status = 'online'"
        ).fetchall()
        print(f"Processing {len(online_channels)} online channels...")
        
        for db_ch in online_channels:
            matched_ch = None
            match_type = None
            
            # Try URL match
            if db_ch['url'] in url_lookup:
                matched_ch = url_lookup[db_ch['url']]
                match_type = 'URL'
                url_matched += 1
            
            # Try name match - raw
            if not matched_ch and db_ch['name']:
                raw_name = db_ch['name'].strip().lower()
                if raw_name in name_lookup:
                    matched_ch = name_lookup[raw_name]
                    match_type = 'name_raw'
                    name_matched += 1
            
            # Try name match - normalized
            if not matched_ch and db_ch['name']:
                clean_name = normalize_name(db_ch['name'])
                if clean_name in name_lookup:
                    matched_ch = name_lookup[clean_name]
                    match_type = 'name_clean'
                    name_matched += 1
            
            if matched_ch:
                categories = matched_ch['categories'] if matched_ch['categories'] else ''
                category = categories.split(',')[0].strip() if categories else None
                country_code = matched_ch['country_code']
                network = matched_ch['network']
                
                conn.execute('''
                    UPDATE channels 
                    SET category = COALESCE(?, category),
                        country = COALESCE(?, country),
                        group_name = COALESCE(?, group_name)
                    WHERE id = ?
                ''', (category, country_code, network, db_ch['id']))
                
                updated += 1
                
                if updated % 100 == 0:
                    print(f"  Updated {updated} channels... (URL: {url_matched}, Name: {name_matched})")
        
        conn.commit()
    
    print(f"\n✓ Done!")
    print(f"  Total updated: {updated}")
    print(f"  Matched by URL: {url_matched}")
    print(f"  Matched by name: {name_matched}")
    print(f"  Not matched: {len(online_channels) - updated}")

if __name__ == '__main__':
    enrich_online_only()