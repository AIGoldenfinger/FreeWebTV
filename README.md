## IPTV Player v2

### Setup
```bash
pip install -r requirements.txt
```

### Run
```bash
python app.py
```
Open http://localhost:5001

### New Features

1. **Pause Button** - Pause stream while browsing channels
2. **Fixed Fullscreen** - Only video area goes fullscreen (not sidebar)
3. **Category & Language Filters** - Dropdown filters in sidebar
4. **Enhanced Metadata** - Category, Language, Country fields

### Enrich Channel Metadata

Run this script to fetch categories, languages, and countries from iptv-org API:

```bash
python enrich_metadata.py
```

This will:
- Fetch streams.json from https://iptv-org.github.io/api
- Match channels by URL
- Update database with category, language, country
- Takes ~30 seconds depending on network

### Controls

- **☰** - Toggle sidebar
- **⏸/▶** - Pause/Play
- **⛶** - Fullscreen (video only)
- **ℹ** - Show channel info
- **Check Size** - Get actual stream resolution

### Database

SQLite file: `iptv.db`
- Stores all channels
- Tracks online/offline status
- Background checks 10 channels every 2 seconds
- Auto-removes dead channels from main list