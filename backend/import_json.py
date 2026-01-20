
import json
from .database import SessionLocal, Ad, init_db
from datetime import datetime, UTC
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def import_ads(json_file='all_ads.json'):
    init_db()
    session = SessionLocal()
    
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            ads_data = json.load(f)
            
        logger.info(f"Loaded {len(ads_data)} ads from JSON.")
        
        count_new = 0
        count_updated = 0
        
        for ad in ads_data:
            existing = session.query(Ad).filter(Ad.id == str(ad['id'])).first()
            if existing:
                existing.title = ad.get('name', ad.get('title'))
                existing.price_raw = ad.get('price', ad.get('price_raw'))
                existing.image_url = ad.get('image_url') or ad.get('photo', {}).get('path')
                existing.category = ad.get('category')
                existing.updated_at = datetime.now(UTC)
                count_updated += 1
            else:
                # Map fields if necessary
                new_ad = Ad(
                    id=str(ad['id']),
                    title=ad.get('name', ad.get('title')),
                    price_raw=ad.get('price', ad.get('price_raw')),
                    category=ad.get('category'),
                    url=ad.get('url'),
                    image_url=ad.get('image_url') or ad.get('photo', {}).get('path'),
                    updated_at=datetime.now(UTC)
                )
                session.add(new_ad)
                count_new += 1
        
        session.commit()
        logger.info(f"Done! Added {count_new} new ads, updated {count_updated} existing.")
        
    except Exception as e:
        logger.error(f"Import error: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    import_ads()
