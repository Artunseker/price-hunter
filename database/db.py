from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from typing import Generator

from config import DATABASE_URL
from database.models import Base, Product, PriceHistory, AlertLog


engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    Base.metadata.create_all(engine)


@contextmanager
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def add_product(name: str, url: str, threshold: float, site: str = "generic") -> Product:
    with get_db() as db:
        existing = db.query(Product).filter(Product.url == url).first()
        if existing:
            existing.threshold = threshold
            existing.active = True
            return existing
        product = Product(name=name, url=url, threshold=threshold, site=site)
        db.add(product)
        db.flush()
        db.refresh(product)
        return product


def get_active_products():
    with get_db() as db:
        products = db.query(Product).filter(Product.active == True).all()
        db.expunge_all()
        return products


def get_all_products():
    with get_db() as db:
        products = db.query(Product).all()
        db.expunge_all()
        return products


def remove_product(product_id: int) -> bool:
    with get_db() as db:
        product = db.query(Product).filter(Product.id == product_id).first()
        if product:
            db.delete(product)
            return True
        return False


def record_price(product_id: int, price: float, in_stock: bool = True) -> PriceHistory:
    with get_db() as db:
        entry = PriceHistory(product_id=product_id, price=price, in_stock=in_stock)
        db.add(entry)
        db.flush()
        db.refresh(entry)
        return entry


def get_price_history(product_id: int):
    with get_db() as db:
        history = (
            db.query(PriceHistory)
            .filter(PriceHistory.product_id == product_id)
            .order_by(PriceHistory.recorded_at)
            .all()
        )
        db.expunge_all()
        return history


def log_alert(product_id: int, price: float, threshold: float, message: str, channel: str = "whatsapp"):
    with get_db() as db:
        alert = AlertLog(
            product_id=product_id,
            price=price,
            threshold=threshold,
            channel=channel,
            message=message,
        )
        db.add(alert)
