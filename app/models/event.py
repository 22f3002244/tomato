from sqlalchemy import Column, String
from app.extensions import Base

class Event(Base):
    __tablename__ = "events"
    id = Column(String, primary_key=True)
