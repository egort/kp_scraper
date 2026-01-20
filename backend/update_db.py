import json
from .database import SessionLocal, Ad, init_db, Base, engine
from datetime import datetime, UTC
from deep_translator import GoogleTranslator
import logging
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Columns should already exist

def parse_category(category):
    parts = [p.strip() for p in category.split(' / ')]
    if len(parts) >= 2:
        main = parts[0]
        sub = parts[1] if len(parts) > 2 else ""
        tags = parts[2:-1] if len(parts) > 3 else []  # exclude 'oglas'
    else:
        main = category
        sub = ""
        tags = []
    return main, sub, tags

def translate_batch(texts, dest_lang, batch_size=50):
    """Translate texts in batches"""
    results = []
    translator = GoogleTranslator(source='auto', target=dest_lang)
    
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        try:
            # Join with unique separator
            combined = "\n###SEPARATOR###\n".join(batch)
            translated = translator.translate(combined)
            # Split back
            translated_batch = translated.split("\n###SEPARATOR###\n")
            results.extend(translated_batch)
            logger.info(f"Translated batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")
            time.sleep(0.5)  # rate limit per batch
        except Exception as e:
            logger.warning(f"Batch translation failed: {e}, falling back to original")
            results.extend(batch)
    
    return results

def update_ads():
    session = SessionLocal()
    ads = session.query(Ad).all()
    logger.info(f"Updating {len(ads)} ads")

    # Update categories
    for i, ad in enumerate(ads):
        if ad.main_category is None:
            main, sub, tags = parse_category(ad.category)
            ad.main_category = main
            ad.sub_category = sub
            ad.tags = json.dumps(tags, ensure_ascii=False)

    # Collect texts for batch translation
    titles_to_translate = []
    main_cats_to_translate = []
    sub_cats_to_translate = []
    ads_needing_translation = []
    
    for ad in ads:
        if ad.title_ru is None or ad.title_en is None:
            titles_to_translate.append(ad.title)
            ads_needing_translation.append(ad)
        if ad.main_category and (ad.main_category_ru is None or ad.main_category_en is None):
            if ad.main_category not in main_cats_to_translate:
                main_cats_to_translate.append(ad.main_category)
        if ad.sub_category and (ad.sub_category_ru is None or ad.sub_category_en is None):
            if ad.sub_category not in sub_cats_to_translate:
                sub_cats_to_translate.append(ad.sub_category)
    
    # Translate titles
    if titles_to_translate:
        logger.info(f"Translating {len(titles_to_translate)} titles to RU...")
        titles_ru = translate_batch(titles_to_translate, 'ru')
        
        logger.info(f"Translating {len(titles_to_translate)} titles to EN...")
        titles_en = translate_batch(titles_to_translate, 'en')
        
        # Assign translations
        for i, ad in enumerate(ads_needing_translation):
            if ad.title_ru is None and i < len(titles_ru):
                ad.title_ru = titles_ru[i]
            if ad.title_en is None and i < len(titles_en):
                ad.title_en = titles_en[i]
            ad.updated_at = datetime.now(UTC)
    
    # Translate categories
    cat_map_ru = {}
    cat_map_en = {}
    
    if main_cats_to_translate:
        logger.info(f"Translating {len(main_cats_to_translate)} main categories...")
        main_cats_ru = translate_batch(main_cats_to_translate, 'ru')
        main_cats_en = translate_batch(main_cats_to_translate, 'en')
        for i, cat in enumerate(main_cats_to_translate):
            cat_map_ru[cat] = main_cats_ru[i] if i < len(main_cats_ru) else cat
            cat_map_en[cat] = main_cats_en[i] if i < len(main_cats_en) else cat
    
    if sub_cats_to_translate:
        logger.info(f"Translating {len(sub_cats_to_translate)} sub categories...")
        sub_cats_ru = translate_batch(sub_cats_to_translate, 'ru')
        sub_cats_en = translate_batch(sub_cats_to_translate, 'en')
        for i, cat in enumerate(sub_cats_to_translate):
            cat_map_ru[cat] = sub_cats_ru[i] if i < len(sub_cats_ru) else cat
            cat_map_en[cat] = sub_cats_en[i] if i < len(sub_cats_en) else cat
    
    # Apply category translations
    for ad in ads:
        if ad.main_category and ad.main_category in cat_map_ru:
            ad.main_category_ru = cat_map_ru[ad.main_category]
            ad.main_category_en = cat_map_en[ad.main_category]
        if ad.sub_category and ad.sub_category in cat_map_ru:
            ad.sub_category_ru = cat_map_ru[ad.sub_category]
            ad.sub_category_en = cat_map_en[ad.sub_category]

    session.commit()
    logger.info("Update complete")
    session.close()

if __name__ == "__main__":
    init_db()
    update_ads()