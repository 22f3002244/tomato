import time
from sqlalchemy import Column, Integer, String, Float, Boolean, UniqueConstraint
from app.extensions import Base

class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (UniqueConstraint("customer_id", "idem_key"),)
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, nullable=False)
    restaurant_id = Column(Integer, nullable=False)
    rider_id = Column(Integer)
    status = Column(String, default="PLACED")
    paid = Column(Boolean, default=False)
    total = Column(Float, nullable=False)
    lat = Column(Float)
    lng = Column(Float)
    idem_key = Column(String, nullable=False)
    body_hash = Column(String)
    created = Column(Float, default=time.time)

    def json(self):
        keys = "id status total paid customer_id restaurant_id rider_id lat lng".split()
        return {k: getattr(self, k) for k in keys}
