import sqlite3
from contextlib import contextmanager

DB_PATH = 'iptv.db'

# Common country to primary language mapping
COUNTRY_TO_LANGUAGE = {
    'US': 'English', 'GB': 'English', 'CA': 'English', 'AU': 'English', 'NZ': 'English', 'IE': 'English',
    'FR': 'French', 'BE': 'French', 'CH': 'French', 'LU': 'French', 'MC': 'French',
    'ES': 'Spanish', 'MX': 'Spanish', 'AR': 'Spanish', 'CO': 'Spanish', 'CL': 'Spanish', 'PE': 'Spanish', 'VE': 'Spanish',
    'DE': 'German', 'AT': 'German', 'LI': 'German',
    'IT': 'Italian', 'SM': 'Italian', 'VA': 'Italian',
    'PT': 'Portuguese', 'BR': 'Portuguese', 'AO': 'Portuguese', 'MZ': 'Portuguese',
    'RU': 'Russian', 'BY': 'Russian', 'KZ': 'Russian', 'UA': 'Russian',
    'CN': 'Chinese', 'TW': 'Chinese', 'HK': 'Chinese', 'SG': 'Chinese',
    'JP': 'Japanese',
    'KR': 'Korean',
    'SA': 'Arabic', 'AE': 'Arabic', 'EG': 'Arabic', 'JO': 'Arabic', 'LB': 'Arabic', 'IQ': 'Arabic', 'SY': 'Arabic',
    'TR': 'Turkish', 'CY': 'Turkish',
    'NL': 'Dutch', 'SR': 'Dutch',
    'SE': 'Swedish', 'FI': 'Swedish',
    'NO': 'Norwegian',
    'DK': 'Danish',
    'PL': 'Polish',
    'CZ': 'Czech',
    'GR': 'Greek',
    'RO': 'Romanian', 'MD': 'Romanian',
    'HU': 'Hungarian',
    'TH': 'Thai',
    'VN': 'Vietnamese',
    'ID': 'Indonesian',
    'MY': 'Malay',
    'PH': 'Filipino',
    'IN': 'Hindi',
    'PK': 'Urdu',
    'BD': 'Bengali',
    'IR': 'Persian',
    'IL': 'Hebrew',
    'AF': 'Pashto',
    'AL': 'Albanian',
    'AM': 'Armenian',
    'AZ': 'Azerbaijani',
    'BA': 'Bosnian',
    'BG': 'Bulgarian',
    'HR': 'Croatian',
    'EE': 'Estonian',
    'GE': 'Georgian',
    'IS': 'Icelandic',
    'LV': 'Latvian',
    'LT': 'Lithuanian',
    'MK': 'Macedonian',
    'RS': 'Serbian',
    'SK': 'Slovak',
    'SI': 'Slovenian',
}

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def add_languages_from_countries():
    print("Adding languages based on country codes...")
    
    updated = 0
    
    with get_db() as conn:
        channels = conn.execute(
            "SELECT id, country, language FROM channels WHERE country IS NOT NULL AND (language IS NULL OR language = '')"
        ).fetchall()
        
        print(f"Found {len(channels)} channels with country but no language")
        
        for ch in channels:
            country_code = ch['country']
            if country_code in COUNTRY_TO_LANGUAGE:
                language = COUNTRY_TO_LANGUAGE[country_code]
                
                conn.execute(
                    "UPDATE channels SET language = ? WHERE id = ?",
                    (language, ch['id'])
                )
                updated += 1
                
                if updated % 100 == 0:
                    print(f"  Updated {updated} channels...")
        
        conn.commit()
    
    print(f"\n✓ Added languages to {updated} channels based on country codes")

if __name__ == '__main__':
    add_languages_from_countries()