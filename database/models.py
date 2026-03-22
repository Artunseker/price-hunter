from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean,
    DateTime, ForeignKey, Text
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Product(Base):
    __tablename__ = "products"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    name        = Column(String(255), nullable=False)
    url         = Column(Text, nullable=False, unique=True)
    site        = Column(String(50))
    threshold   = Column(Float, nullable=False)
    active      = Column(Boolean, default=True)
    created_at  = Column(DateTime, default=datetime.utcnow)

    price_history = relationship(
        "PriceHistory", back_populates="product", cascade="all, delete-orphan"
    )
    alerts = relationship(
        "AlertLog", back_populates="product", cascade="all, delete-orphan"
    )

    @property
    def latest_price(self):
        if self.price_history:
            return sorted(self.price_history, key=lambda x: x.recorded_at)[-1]
        return None

    def __repr__(self):
        return f"<Product name={self.name!r} threshold={self.threshold}>"


class PriceHistory(Base):
    __tablename__ = "price_history"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    product_id  = Column(Integer, ForeignKey("products.id"), nullable=False)
    price       = Column(Float, nullable=False)
    currency    = Column(String(10), default="TRY")
    in_stock    = Column(Boolean, default=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="price_history")

    def __repr__(self):
        return f"<PriceHistory price={self.price} at={self.recorded_at}>"


class AlertLog(Base):
    __tablename__ = "alert_logs"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    product_id  = Column(Integer, ForeignKey("products.id"), nullable=False)
    price       = Column(Float)
    threshold   = Column(Float)
    channel     = Column(String(50), default="whatsapp")
    message     = Column(Text)
    sent_at     = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="alerts")

    def __repr__(self):
        return f"<AlertLog product={self.product_id} price={self.price}>"
