import time
from celery import Celery
from sqlalchemy.exc import IntegrityError
from app.config import REDIS_URL, RADIUS_KM
from app.extensions import S, R
from app.models import User, Order, Offer

celery = Celery("tomato", broker=REDIS_URL)

@celery.task
def dispatch(order_id):
    try:
        order = S.get(Order, order_id)
        if not order or order.status != "READY" or order.rider_id:
            return
        now = time.time()
        S.query(Offer).filter(Offer.order_id == order_id, Offer.status == "pending",
                              Offer.expires <= now).update({"status": "expired"})
        S.commit()
        if S.query(Offer).filter_by(order_id=order_id, status="pending").first():
            return
        shop = S.get(User, order.restaurant_id)
        tried = {o.rider_id for o in S.query(Offer).filter(Offer.order_id == order_id, Offer.expires > now - 90)}
        nearby = R.geosearch("riders:geo", longitude=shop.lng, latitude=shop.lat,
                             radius=RADIUS_KM, unit="km", sort="ASC")
        for rid in map(int, nearby):
            if not R.exists(f"alive:{rid}"):
                R.zrem("riders:geo", rid)          # silent for 60s = offline
                continue
            rider = S.get(User, rid)
            pending = S.query(Offer).filter(Offer.rider_id == rid, Offer.status == "pending",
                                            Offer.expires > now).count()
            if rid in tried or rider.load + pending >= rider.capacity:
                continue
            S.add(Offer(order_id=order_id, rider_id=rid, expires=now + 30))
            try:
                S.commit()
            except IntegrityError:                 # another worker got there first
                S.rollback()
                return
            dispatch.apply_async((order_id,), countdown=31)
            return
        dispatch.apply_async((order_id,), countdown=5)
    finally:
        S.remove()
