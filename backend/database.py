from sqlalchemy import create_engine, String, Integer, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker, Mapped, mapped_column
from datetime import datetime
import pathlib

# Use absolute path for database
DB_PATH = pathlib.Path(__file__).parent / "kp_ads.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

Base = declarative_base()

class Ad(Base):
    __tablename__ = "ads"

    id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, index=True)
    title_ru: Mapped[str | None] = mapped_column(String)
    title_en: Mapped[str | None] = mapped_column(String)
    price_raw: Mapped[str | None] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String, index=True)
    main_category: Mapped[str | None] = mapped_column(String, index=True)
    main_category_ru: Mapped[str | None] = mapped_column(String)
    main_category_en: Mapped[str | None] = mapped_column(String)
    sub_category: Mapped[str | None] = mapped_column(String, index=True)
    sub_category_ru: Mapped[str | None] = mapped_column(String)
    sub_category_en: Mapped[str | None] = mapped_column(String)
    tags: Mapped[str | None] = mapped_column(Text)  # JSON list
    url: Mapped[str | None] = mapped_column(String)
    image_url: Mapped[str | None] = mapped_column(String)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
