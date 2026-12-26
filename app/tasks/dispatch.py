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

        S.query(Offer).filter(
            Offer.order_id == order_id,
            Offer.status == "pending",
            Offer.expires <= now,
        ).update({"status": "expired"})
        S.commit()

        existing_pending = S.query(Offer).filter_by(
            order_id=order_id,
            status="pending",
        ).first()
        if existing_pending:
            return

        shop = S.get(User, order.restaurant_id)

        recent_offers = S.query(Offer).filter(
            Offer.order_id == order_id,
            Offer.expires > now - 90,
        )
        tried_riders = set()
        for offer in recent_offers:
            tried_riders.add(offer.rider_id)

        nearby_ids = R.geosearch(
            "riders:geo",
            longitude=shop.lng,
            latitude=shop.lat,
            radius=RADIUS_KM,
            unit="km",
            sort="ASC",
        )

        for raw_id in nearby_ids:
            rider_id = int(raw_id)

            if not R.exists(f"alive:{rider_id}"):
                R.zrem("riders:geo", rider_id)
                continue

            rider = S.get(User, rider_id)
            pending_count = S.query(Offer).filter(
                Offer.rider_id == rider_id,
                Offer.status == "pending",
                Offer.expires > now,
            ).count()

            if rider_id in tried_riders or rider.load + pending_count >= rider.capacity:
                continue

            new_offer = Offer(
                order_id=order_id,
                rider_id=rider_id,
                expires=now + 30,
            )
            S.add(new_offer)
            try:
                S.commit()
            except IntegrityError:
                S.rollback()
                return

            dispatch.apply_async((order_id,), countdown=31)
            return

        dispatch.apply_async((order_id,), countdown=5)
    finally:
        S.remove()
