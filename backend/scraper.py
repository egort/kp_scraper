import requests
from bs4 import BeautifulSoup
import time
import random
from .database import SessionLocal, Ad, init_db
from datetime import datetime, UTC
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Captured from real browser session
COOKIES = {
    "machine_id": "8692c3a5aea0a97bff2e500226100a44",
    "cookie_consent_v2": "1",
    "screenWidth": "1920",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "en-US,en;q=0.9,sr;q=0.8",
    "sec-ch-ua": '"Chromium";v="120", "Google Chrome";v="120", "Not_A Brand";v="99"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "same-origin",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
}

SELLER_URL_BASE = "https://www.kupujemprodajem.com/aleksandar-byte/svi-oglasi/279490/"

def get_total_pages(soup):
    try:
        page_items = soup.select("a[class*='Pagination_item__']")
        if not page_items:
            return 1
        page_nums = []
        for item in page_items:
            txt = item.get_text(strip=True)
            if txt.isdigit():
                page_nums.append(int(txt))
        return max(page_nums) if page_nums else 1
    except Exception as e:
        return 1

def parse_ad_item(article):
    try:
        title_tag = article.select_one("div[class*='AdItem_name__']")
        link_tag = article.select_one("a[class*='AdItem_adHolder__']") or article.find("a", href=True)
        if not link_tag: return None

        title = title_tag.get_text(strip=True) if title_tag else "Unknown"
        url_path = link_tag['href']
        url = "https://www.kupujemprodajem.com" + url_path
        
        ad_id = url_path.split('/oglas/')[1].split('/')[0] if '/oglas/' in url_path else None
        if not ad_id: return None

        category = "Other"
        path_parts = url_path.strip('/').split('/')
        if len(path_parts) >= 2:
            cat_main = path_parts[0].replace('-', ' ').capitalize()
            cat_sub = path_parts[1].replace('-', ' ').capitalize()
            category = f"{cat_main} / {cat_sub}"

        price_tag = article.select_one("div[class*='AdItem_price__']")
        price_raw = price_tag.get_text(strip=True) if price_tag else "Dogovor"

        img_tag = article.select_one("img")
        image_url = img_tag['src'] if img_tag else None

        return {
            "id": ad_id,
            "title": title,
            "price_raw": price_raw,
            "category": category,
            "url": url,
            "image_url": image_url
        }
    except Exception:
        return None

def scrape_seller(seller_id="279490"):
    session_db = SessionLocal()
    init_db()
    
    http_session = requests.Session()
    http_session.headers.update(HEADERS)
    http_session.cookies.update(COOKIES)
    
    current_page = 1
    total_pages = 1 
    last_url = "https://www.kupujemprodajem.com/"
    first_page_first_id = None
    
    logger.info(f"Starting scrape for seller {seller_id}")

    try:
        while current_page <= total_pages:
            url = f"{SELLER_URL_BASE}{current_page}" + (f"?page={current_page}" if current_page > 1 else "")
            
            logger.info(f"Fetching page {current_page}/{total_pages}...")
            
            # CRITICAL: Update Referer for every request
            http_session.headers.update({"Referer": last_url})
            
            resp = http_session.get(url) 
            if resp.status_code != 200:
                logger.error(f"Failed status {resp.status_code}. Redirected? {resp.url}")
                break
            
            # Detect if we were redirected to page 1 silently
            if current_page > 1 and "/1" in resp.url and f"/{current_page}" not in resp.url:
                 logger.warning(f"Detected silent redirect to page 1 at current_page {current_page}. Stopping.")
                 break

            soup = BeautifulSoup(resp.text, 'html.parser')
            
            if current_page == 1:
                total_pages = get_total_pages(soup)
                logger.info(f"Total pages: {total_pages}")
            
            articles = soup.find_all("article")
            
            page_ads = []
            for article in articles:
                ad_data = parse_ad_item(article)
                if ad_data:
                    page_ads.append(ad_data)
            
            if not page_ads:
                logger.warning("No ads found on page. Might be blocked.")
                break

            # Content-based redirect detection
            current_first_id = page_ads[0]['id']
            if current_page == 1:
                first_page_first_id = current_first_id
            elif current_first_id == first_page_first_id:
                logger.warning(f"Content on page {current_page} is identical to page 1. Redirect detected.")
                break

            logger.info(f"Page {current_page}: found {len(page_ads)} ads. First ID: {current_first_id}")

            count_new = 0
            for ad_data in page_ads:
                existing = session_db.query(Ad).filter(Ad.id == ad_data['id']).first()
                if existing:
                    existing.title = ad_data['title']
                    existing.price_raw = ad_data['price_raw']
                    existing.image_url = ad_data['image_url']
                    existing.category = ad_data['category']
                    existing.updated_at = datetime.now(UTC)
                else:
                    new_ad = Ad(**ad_data)
                    new_ad.updated_at = datetime.now(UTC)
                    session_db.add(new_ad)
                    count_new += 1
            
            session_db.commit()
            logger.info(f"Page {current_page}: {count_new} new ads added.")
            
            last_url = url
            current_page += 1
            
            if current_page <= total_pages:
                delay = random.uniform(2.5, 5.5)
                time.sleep(delay)

    except Exception as e:
        logger.error(f"Scrape error: {e}")
    finally:
        session_db.close()
        logger.info("Done.")

if __name__ == "__main__":
    scrape_seller()
