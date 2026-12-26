from app.extensions import Base, engine
from app.models.user import User
from app.models.order import Order
from app.models.offer import Offer
from app.models.event import Event

Base.metadata.create_all(engine)
