# pip install requests pandas  (if needed)

import requests
import json
import pandas as pd
import sqlite3

def download_iptvorg_channels():
    url = "https://iptv-org.github.io/api/channels.json"
    print(f"Downloading channels from: {url}")
    r = requests.get(url, timeout=30)
    r.raise_for_status()

    channels = r.json()
    print(f"Downloaded {len(channels):,} channels")

    # Flatten to table-friendly rows
    data = []
    for ch in channels:
        row = {
            "id": ch.get("id"),
            "name": ch.get("name"),
            "alt_names": ", ".join(ch.get("alt_names", [])),
            "network": ch.get("network"),
            "owners": ", ".join(ch.get("owners", [])),
            "country_code": ch.get("country"),           # ← now just string
            "categories": ", ".join(ch.get("categories", [])),
            "is_nsfw": ch.get("is_nsfw", False),
            "launched": ch.get("launched"),
            "closed": ch.get("closed"),
            "replaced_by": ch.get("replaced_by"),
            "website": ch.get("website"),
            "stream_url": None,  # filled later if matched
        }
        data.append(row)

    # Optional: match stream URLs from main M3U (using tvg-id == channel id)
    m3u_url = "https://iptv-org.github.io/iptv/index.m3u"
    print(f"Downloading M3U to match streams: {m3u_url}")
    m3u_text = requests.get(m3u_url, timeout=30).text

    stream_map = {}
    current_tvg_id = None
    for line in m3u_text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF:"):
            if 'tvg-id="' in line:
                parts = line.split('tvg-id="', 1)
                if len(parts) > 1:
                    current_tvg_id = parts[1].split('"', 1)[0]
        elif line.startswith("http") and current_tvg_id:
            stream_map[current_tvg_id] = line
            current_tvg_id = None

    matched = 0
    for row in data:
        ch_id = row["id"]
        if ch_id in stream_map:
            row["stream_url"] = stream_map[ch_id]
            matched += 1

    print(f"Matched stream URLs for {matched:,} channels")

    # To CSV
    df = pd.DataFrame(data)
    csv_path = "iptv_channels_2026.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    print(f"Saved CSV → {csv_path} ({len(df):,} rows)")

    # To SQLite
    db_path = "iptv_channels.db"
    conn = sqlite3.connect(db_path)
    df.to_sql("channels", conn, if_exists="replace", index=False)
    conn.close()
    print(f"Saved SQLite → {db_path} (table: channels)")

    # Optional: raw JSON backup
    with open("channels_raw.json", "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)
    print("Saved raw JSON → channels_raw.json")


if __name__ == "__main__":
    download_iptvorg_channels()