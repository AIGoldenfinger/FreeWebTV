from flask import Flask, render_template, jsonify, request, make_response
import requests
import re
from threading import Thread
import time
import sqlite3
import json
import gzip
from contextlib import contextmanager

app = Flask(__name__)

DB_PATH = 'iptv.db'
LIGHT_MODE = True  # Global flag for light mode
cached_channels_gzip = None

def clear_cache():
    global cached_channels_gzip
    cached_channels_gzip = None

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                url TEXT UNIQUE,
                logo TEXT,
                group_name TEXT,
                resolution TEXT DEFAULT 'unknown',
                status TEXT DEFAULT 'unchecked',
                last_checked TIMESTAMP,
                check_count INTEGER DEFAULT 0,
                fail_count INTEGER DEFAULT 0,
                category TEXT,
                language TEXT,
                country TEXT
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS favorites (
                url TEXT PRIMARY KEY
            )
        ''')
        conn.commit()

def parse_m3u(content):
    parsed = []
    lines = content.split('\n')
    i = 0
    while i < len(lines):
        if lines[i].startswith('#EXTINF:'):
            info = lines[i]
            if i + 1 < len(lines) and not lines[i + 1].startswith('#'):
                url = lines[i + 1].strip()
                
                name_match = re.search(r',(.*?)$', info)
                name = name_match.group(1).strip() if name_match else 'Unknown'
                
                logo_match = re.search(r'tvg-logo="([^"]*)"', info)
                logo = logo_match.group(1) if logo_match else ''
                
                group_match = re.search(r'group-title="([^"]*)"', info)
                group = group_match.group(1) if group_match else 'Other'
                
                parsed.append({
                    'name': name,
                    'url': url,
                    'logo': logo,
                    'group_name': group
                })
                i += 2
            else:
                i += 1
        else:
            i += 1
    return parsed

def check_stream(url, timeout=5):
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True)
        if r.status_code == 200:
            return True, None
        r = requests.get(url, timeout=timeout, stream=True)
        return r.status_code == 200, None
    except:
        return False, None

def background_checker():
    global LIGHT_MODE
    time.sleep(5)
    
    while True:
        if LIGHT_MODE:
            time.sleep(5)
            continue
            
        with get_db() as conn:
            unchecked = conn.execute(
                "SELECT * FROM channels WHERE status = 'unchecked' LIMIT 10"
            ).fetchall()
            
            if not unchecked:
                unchecked = conn.execute(
                    "SELECT * FROM channels WHERE status IN ('online', 'offline') ORDER BY last_checked ASC LIMIT 10"
                ).fetchall()
        
        if not unchecked:
            time.sleep(60)
            continue
        
        for ch in unchecked:
            alive, _ = check_stream(ch['url'])
            status = 'online' if alive else 'offline'
            
            with get_db() as conn:
                conn.execute('''
                    UPDATE channels 
                    SET status = ?, 
                        last_checked = datetime('now'),
                        check_count = check_count + 1,
                        fail_count = fail_count + ?
                    WHERE url = ?
                ''', (status, 0 if alive else 1, ch['url']))
                conn.commit()
            
            # Since background process updates status, clear cache if not light mode
            if not LIGHT_MODE:
                clear_cache()
        
        time.sleep(2)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/load_m3u', methods=['POST'])
def load_m3u():
    url = request.json.get('url')
    try:
        r = requests.get(url, timeout=10)
        channels = parse_m3u(r.text)
        
        with get_db() as conn:
            for ch in channels:
                conn.execute('''
                    INSERT OR IGNORE INTO channels (name, url, logo, group_name)
                    VALUES (?, ?, ?, ?)
                ''', (ch['name'], ch['url'], ch['logo'], ch['group_name']))
            conn.commit()
        
        clear_cache()
        return jsonify({'success': True, 'count': len(channels)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/channels')
def get_channels():
    global cached_channels_gzip
    
    if LIGHT_MODE and cached_channels_gzip:
        response = make_response(cached_channels_gzip)
        response.headers['Content-Encoding'] = 'gzip'
        response.headers['Content-Type'] = 'application/json'
        return response

    with get_db() as conn:
        channels = conn.execute(
            "SELECT id, name, url, logo, group_name, category, language, country, resolution, status FROM channels WHERE status != 'offline' ORDER BY name"
        ).fetchall()
        
        channel_list = [dict(ch) for ch in channels]
        data_json = json.dumps(channel_list).encode('utf-8')
        gzip_data = gzip.compress(data_json)
        
        if LIGHT_MODE:
            cached_channels_gzip = gzip_data
            
        response = make_response(gzip_data)
        response.headers['Content-Encoding'] = 'gzip'
        response.headers['Content-Type'] = 'application/json'
        return response

@app.route('/stats')
def get_stats():
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) as c FROM channels").fetchone()['c']
        online = conn.execute("SELECT COUNT(*) as c FROM channels WHERE status = 'online'").fetchone()['c']
        offline = conn.execute("SELECT COUNT(*) as c FROM channels WHERE status = 'offline'").fetchone()['c']
        unchecked = conn.execute("SELECT COUNT(*) as c FROM channels WHERE status = 'unchecked'").fetchone()['c']
        
        return jsonify({
            'total': total,
            'online': online,
            'offline': offline,
            'unchecked': unchecked
        })

@app.route('/update_resolution', methods=['POST'])
def update_resolution():
    url = request.json.get('url')
    resolution = request.json.get('resolution')
    
    with get_db() as conn:
        conn.execute(
            "UPDATE channels SET resolution = ? WHERE url = ?",
            (resolution, url)
        )
        conn.commit()
    
    clear_cache()
    return jsonify({'success': True})

@app.route('/toggle_favorite', methods=['POST'])
def toggle_favorite():
    url = request.json.get('url')
    
    with get_db() as conn:
        exists = conn.execute("SELECT 1 FROM favorites WHERE url = ?", (url,)).fetchone()
        if exists:
            conn.execute("DELETE FROM favorites WHERE url = ?", (url,))
        else:
            conn.execute("INSERT INTO favorites (url) VALUES (?)", (url,))
        conn.commit()
        
        favorites = conn.execute("SELECT url FROM favorites").fetchall()
        return jsonify([f['url'] for f in favorites])

@app.route('/favorites')
def get_favorites():
    with get_db() as conn:
        favorites = conn.execute("SELECT url FROM favorites").fetchall()
        return jsonify([f['url'] for f in favorites])

@app.route('/dead_channels')
def get_dead_channels():
    with get_db() as conn:
        dead = conn.execute(
            "SELECT * FROM channels WHERE status = 'offline' ORDER BY fail_count DESC"
        ).fetchall()
        return jsonify([dict(ch) for ch in dead])

@app.route('/mark_dead', methods=['POST'])
def mark_dead():
    url = request.json.get('url')
    if url:
        with get_db() as conn:
            conn.execute('''
                UPDATE channels 
                SET status = 'offline',
                    fail_count = fail_count + 1
                WHERE url = ?
            ''', (url,))
            conn.commit()
            
        clear_cache()
        return jsonify({'success': True})
    return jsonify({'success': False})

@app.route('/update_metadata', methods=['POST'])
def update_metadata():
    data = request.json
    url = data.get('url')
    category = data.get('category')
    language = data.get('language')
    country = data.get('country')
    
    with get_db() as conn:
        conn.execute('''
            UPDATE channels 
            SET category = ?, language = ?, country = ?
            WHERE url = ?
        ''', (category, language, country, url))
        conn.commit()
    
    clear_cache()
    return jsonify({'success': True})

@app.route('/run_metadata_update', methods=['POST'])
def run_metadata_update():
    import subprocess
    batch_size = request.json.get('batch_size', 10)
    
    try:
        result = subprocess.run(
            ['python', 'update_online_metadata.py', str(batch_size)],
            capture_output=True,
            text=True,
            timeout=60
        )
        clear_cache()
        return jsonify({
            'success': True,
            'output': result.stdout,
            'error': result.stderr
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/channels_needing_resolution')
def channels_needing_resolution():
    limit = request.args.get('limit', default=10, type=int)
    
    with get_db() as conn:
        channels = conn.execute(
            "SELECT id, name, url FROM channels WHERE status = 'online' AND (resolution IS NULL OR resolution = 'unknown') LIMIT ?",
            (limit,)
        ).fetchall()
        return jsonify([dict(ch) for ch in channels])

@app.route('/toggle_light_mode', methods=['POST'])
def toggle_light_mode():
    global LIGHT_MODE
    LIGHT_MODE = not LIGHT_MODE
    if not LIGHT_MODE:
        clear_cache()
    return jsonify({'light_mode': LIGHT_MODE})

@app.route('/mode')
def get_mode():
    return jsonify({'light_mode': LIGHT_MODE})

if __name__ == '__main__':
    print("Initializing database...")
    init_db()
    print("Starting background checker...")
    Thread(target=background_checker, daemon=True).start()
    print("Starting IPTV Player on http://localhost:5001")
    app.run(debug=True, port=5001, host='0.0.0.0')