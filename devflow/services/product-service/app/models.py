from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, func
from .database import Base


class Product(Base):
    __tablename__ = "products"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String(200), nullable=False, index=True)
    description = Column(String(1000), nullable=True)
    price       = Column(Float, nullable=False)
    stock       = Column(Integer, default=0, nullable=False)
    category    = Column(String(100), nullable=True, index=True)
    sku         = Column(String(100), unique=True, nullable=False, index=True)
    is_active   = Column(Boolean, default=True, nullable=False)
    created_at  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at  = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<Product id={self.id} sku='{self.sku}' name='{self.name}'>"
