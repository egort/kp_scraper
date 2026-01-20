from .database import SessionLocal, Ad
session = SessionLocal()
count = session.query(Ad).count()
print('Total ads:', count)
if count > 0:
    ad = session.query(Ad).first()
    print('Title:', repr(ad.title))
    print('RU:', repr(ad.title_ru))
    print('EN:', repr(ad.title_en))
session.close()