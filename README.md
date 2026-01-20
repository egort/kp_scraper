# KupujemProdajem Scraper & Catalog

Tool for scraping and cataloging all ads from a specific seller on kupujemprodajem.com. Useful when a seller has many listings - creates a local catalog with filtering, search, and multilingual support.

![Catalog Interface](catalogue.png)

## Features

- 📦 Import data from JSON
- 🌐 Multilingual interface (SR/RU/EN)
- 🔍 Search by product names
- 🏷️ Filter by categories and subcategories
- 📄 Pagination (20/30/60/100 items per page)
- 🔄 Automatic translation via Google Translate
- 🎨 Modern dark theme interface

## Quick Start

### Prerequisites
- Python 3.8+
- pip
- Git (for cloning the repository)

### Obtaining Data (all_ads.json)

Before importing data, you need to scrape ads from a seller's page:

1. **Configure seller URL** in [backend/scraper.py](backend/scraper.py):
```python
SELLER_URL_BASE = "https://www.kupujemprodajem.com/aleksandar-byte/svi-oglasi/279490/"
```
Replace with the target seller's "All Ads" page URL (format: `https://www.kupujemprodajem.com/{username}/svi-oglasi/{seller_id}/1`)

2. **Run the scraper:**
```bash
python -m backend.scraper
```
*This scrapes all pages and saves data to database. To export to JSON, you can query the database or use existing all_ads.json if available.*

**Note:** For this project, `all_ads.json` is already included with ~1800 ads from the example seller. You can proceed directly to installation if you want to use this existing data.

### Installation and Setup

1. **Clone the repository:**
```bash
git clone https://github.com/egort/kp_scraper.git
cd kp_scraper
```

2. **Create and activate virtual environment:**
```bash
python -m venv .venv

# Windows Git Bash or PowerShell:
source .venv/Scripts/activate

# Windows CMD:
.venv\Scripts\activate

# Linux/Mac:
source .venv/bin/activate
```

3. **Install dependencies:**
```bash
pip install -r backend/requirements.txt
```

4. **Import data:**
```bash
python -m backend.import_json
```
*This creates SQLite database (backend/kp_ads.db) and imports all ads from all_ads.json (~1800 records)*

5. **(Optional) Add Russian and English translations:**
```bash
python -m backend.update_db
```
*⚠️ Internet connection required. Process takes 1-2 minutes (uses Google Translate API)*

6. **Start the server:**
```bash
python -m backend.main
```

7. **Open in browser:**
```
http://localhost:8000
```

Done! You can now filter ads by categories, search for products, and switch interface languages.

### Verification

To check that data was imported correctly:
```bash
python -m backend.check
```

## Usage

### Interface
- **Left sidebar filters:** select main category and subcategory
- **Search:** search by product names (respects selected language)
- **Language:** switch between Original (Serbian), Russian, English
- **Pagination:** 20/30/60/100 items per page
- **Sorting:** newest ads, by price (low/high)
- **Card click:** opens original ad on kupujemprodajem.com

## Project Structure

```
kp_scraper/
├── all_ads.json           # Source data
├── backend/
│   ├── __init__.py
│   ├── database.py        # SQLAlchemy models
│   ├── import_json.py     # Data import
│   ├── main.py            # FastAPI server
│   ├── scraper.py         # Scraping functions
│   ├── update_db.py       # Translation updates
│   ├── check.py           # Verification utility
│   ├── requirements.txt   # Python dependencies
│   └── static/
│       ├── index.html     # Frontend
│       ├── script.js
│       └── style.css
└── .gitignore
```

## Technologies

- **Backend:** FastAPI, SQLAlchemy, SQLite
- **Frontend:** Vanilla JS, CSS Grid
- **Translations:** deep-translator (Google Translate)
- **Scraping:** requests, BeautifulSoup4

## API Endpoints

- `GET /api/ads` - List of ads (with filters, pagination)
- `GET /api/main_categories` - Main categories
- `GET /api/sub_categories` - Subcategories
- `POST /api/scrape` - Trigger scraping (background task)

## Disclaimer

This tool is for personal use only. Please respect kupujemprodajem.com's Terms of Service and robots.txt. Use reasonable scraping intervals to avoid overloading their servers. The scraper includes delays between requests (2.5-5.5 seconds) to be respectful of server resources.

## License

MIT
