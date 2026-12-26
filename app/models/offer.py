from sqlalchemy import Column, Integer, String, Float, Index, text
from app.extensions import Base

class Offer(Base):
    __tablename__ = "offers"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, index=True)
    rider_id = Column(Integer, index=True)
    status = Column(String, default="pending")
    expires = Column(Float)
    # the database itself allows only ONE pending offer per order
    __table_args__ = (Index("one_pending", "order_id", unique=True,
        sqlite_where=text("status='pending'"), postgresql_where=text("status='pending'")),)
