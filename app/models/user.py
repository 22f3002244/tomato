from sqlalchemy import Column, Integer, String, Float
from app.extensions import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True)
    password = Column(String)
    role = Column(String, nullable=False)
    lat = Column(Float)
    lng = Column(Float)
    capacity = Column(Integer, default=2)
    load = Column(Integer, default=0)
