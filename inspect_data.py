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

print("=== Inspecting CSV files ===\n")

# Check channels.csv structure
print("channels.csv sample (first 3 rows):")
channels = read_csv('channels.csv')
if channels:
    print(f"Columns: {list(channels[0].keys())}")
    for i, ch in enumerate(channels[:3]):
        print(f"  Row {i+1}: {ch}")
    print()

# Check feeds.csv structure
print("feeds.csv sample (first 3 rows):")
feeds = read_csv('feeds.csv')
if feeds:
    print(f"Columns: {list(feeds[0].keys())}")
    for i, feed in enumerate(feeds[:3]):
        print(f"  Row {i+1}: {feed}")
    print()

# Check categories
print("categories.csv sample:")
categories = read_csv('categories.csv')
if categories:
    print(f"Columns: {list(categories[0].keys())}")
    for cat in categories[:5]:
        print(f"  {cat}")
    print()

# Check languages
print("languages.csv sample:")
languages = read_csv('languages.csv')
if languages:
    print(f"Columns: {list(languages[0].keys())}")
    for lang in languages[:5]:
        print(f"  {lang}")
    print()

# Check countries
print("countries.csv sample:")
countries = read_csv('countries.csv')
if countries:
    print(f"Columns: {list(countries[0].keys())}")
    for c in countries[:5]:
        print(f"  {c}")
    print()

# Now check what's in the database
print("=== Database status ===\n")
with get_db() as conn:
    total = conn.execute("SELECT COUNT(*) as c FROM channels").fetchone()['c']
    online = conn.execute("SELECT COUNT(*) as c FROM channels WHERE status = 'online'").fetchone()['c']
    with_category = conn.execute("SELECT COUNT(*) as c FROM channels WHERE category IS NOT NULL AND category != ''").fetchone()['c']
    with_language = conn.execute("SELECT COUNT(*) as c FROM channels WHERE language IS NOT NULL AND language != ''").fetchone()['c']
    with_country = conn.execute("SELECT COUNT(*) as c FROM channels WHERE country IS NOT NULL AND country != ''").fetchone()['c']
    
    print(f"Total channels: {total}")
    print(f"Online channels: {online}")
    print(f"Channels with category: {with_category}")
    print(f"Channels with language: {with_language}")
    print(f"Channels with country: {with_country}")
    print()
    
    # Sample online channels
    print("Sample online channels:")
    sample = conn.execute("SELECT name, url, category, language, country FROM channels WHERE status = 'online' LIMIT 5").fetchall()
    for ch in sample:
        print(f"  Name: {ch['name']}")
        print(f"  URL: {ch['url'][:60]}...")
        print(f"  Category: {ch['category']}")
        print(f"  Language: {ch['language']}")
        print(f"  Country: {ch['country']}")
        print()