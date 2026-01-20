from fastapi import FastAPI, Depends, BackgroundTasks, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
import os

from .database import SessionLocal, Ad, init_db
from .scraper import scrape_seller

print("Starting FastAPI app...")
app = FastAPI()

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

print("Initializing DB...")
# Initialize DB on startup
init_db()
print("DB initialized.")

@app.get("/api/ads")
def get_ads(
    q: Optional[str] = None,
    category: Optional[str] = None,
    main_category: Optional[str] = None,
    sub_category: Optional[str] = None,
    lang: str = "original",  # original, ru, en
    sort_by: str = "date_desc",
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    query = db.query(Ad)

    if q:
        if lang == "ru":
            query = query.filter(Ad.title_ru.ilike(f"%{q}%"))
        elif lang == "en":
            query = query.filter(Ad.title_en.ilike(f"%{q}%"))
        else:
            query = query.filter(Ad.title.ilike(f"%{q}%"))

    if category and category != "All":
        query = query.filter(Ad.category == category)
    
    if main_category and main_category != "All":
        query = query.filter(Ad.main_category == main_category)
    
    if sub_category and sub_category != "All":
        query = query.filter(Ad.sub_category == sub_category)

    if sort_by == "price_asc":
        query = query.order_by(Ad.price_raw.asc())
    elif sort_by == "price_desc":
        query = query.order_by(Ad.price_raw.desc())
    else: # date_desc
        query = query.order_by(Ad.updated_at.desc())

    total = query.count()
    offset = (page - 1) * limit
    ads = query.offset(offset).limit(limit).all()

    # Add translated title
    for ad in ads:
        if lang == "ru":
            ad.display_title = ad.title_ru or ad.title
            ad.display_main_category = ad.main_category_ru or ad.main_category
            ad.display_sub_category = ad.sub_category_ru or ad.sub_category
        elif lang == "en":
            ad.display_title = ad.title_en or ad.title
            ad.display_main_category = ad.main_category_en or ad.main_category
            ad.display_sub_category = ad.sub_category_en or ad.sub_category
        else:
            ad.display_title = ad.title
            ad.display_main_category = ad.main_category
            ad.display_sub_category = ad.sub_category

    return {
        "data": ads,
        "total": total,
        "page": page,
        "pages": (total + limit - 1) // limit
    }

@app.get("/api/categories")
def get_categories(db: Session = Depends(get_db)):
    # Group by category and count
    results = db.query(Ad.category, func.count(Ad.id)).group_by(Ad.category).all()
    # Format: [{"name": "Audio", "count": 10}, ...]
    return [{"name": r[0], "count": r[1]} for r in results]

@app.get("/api/main_categories")
def get_main_categories(lang: str = "original", db: Session = Depends(get_db)):
    results = db.query(Ad.main_category, Ad.main_category_ru, Ad.main_category_en, func.count(Ad.id)).filter(Ad.main_category != "").group_by(Ad.main_category, Ad.main_category_ru, Ad.main_category_en).all()
    categories = []
    for r in results:
        if lang == "ru" and r[1]:
            name = r[1]
        elif lang == "en" and r[2]:
            name = r[2]
        else:
            name = r[0]
        categories.append({"name": name, "original": r[0], "count": r[3]})
    return categories

@app.get("/api/sub_categories")
def get_sub_categories(main_category: Optional[str] = None, lang: str = "original", db: Session = Depends(get_db)):
    query = db.query(Ad.sub_category, Ad.sub_category_ru, Ad.sub_category_en, func.count(Ad.id)).filter(Ad.sub_category != "")
    if main_category:
        query = query.filter(Ad.main_category == main_category)
    results = query.group_by(Ad.sub_category, Ad.sub_category_ru, Ad.sub_category_en).all()
    categories = []
    for r in results:
        if lang == "ru" and r[1]:
            name = r[1]
        elif lang == "en" and r[2]:
            name = r[2]
        else:
            name = r[0]
        categories.append({"name": name, "original": r[0], "count": r[3]})
    return categories

@app.post("/api/scrape")
def trigger_scrape(background_tasks: BackgroundTasks):
    background_tasks.add_task(scrape_seller)
    return {"message": "Scraping started in background"}

# Serve static files
import pathlib
static_dir = pathlib.Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

@app.get("/")
async def read_index():
    return FileResponse(str(static_dir / 'index.html'))

if __name__ == "__main__":
    import uvicorn
    print("Starting uvicorn server on port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
