import time
from flask import Blueprint, jsonify, g
from app.extensions import S, R
from app.models import User, Order, Offer
from app.services.tracking import publish
from app.utils.errors import Err
from app.utils.validation import body
from app.utils.security import auth

bp = Blueprint("riders", __name__)


@bp.post("/api/riders/<int:rid>/location")
@auth("rider")
def location(rid):
    if rid != g.uid:
        raise Err("FORBIDDEN", "not you", 403)

    data = body(lat=(int, float), lng=(int, float))
    lat = data["lat"]
    lng = data["lng"]

    if not (-85 <= lat <= 85 and -180 <= lng <= 180):
        raise Err("VALIDATION", "coordinates out of range")

    pipe = R.pipeline()
    pipe.geoadd("riders:geo", (lng, lat, rid))
    pipe.setex(f"alive:{rid}", 60, 1)
    pipe.smembers(f"rider_orders:{rid}")
    results = pipe.execute()

    active_orders = results[-1]
    for oid in active_orders:
        order = S.get(Order, int(oid))
        if order:
            publish(order)

    return "", 204


@bp.get("/api/riders/<int:rid>/offers")
@auth("rider")
def offers(rid):
    if rid != g.uid:
        raise Err("FORBIDDEN", "not you", 403)

    now = time.time()
    rows = S.query(Offer).filter(
        Offer.rider_id == rid,
        Offer.status == "pending",
        Offer.expires > now,
    )

    offer_list = []
    for row in rows:
        offer_list.append({
            "offer_id": row.id,
            "order_id": row.order_id,
        })

    return jsonify(offers=offer_list)


@bp.post("/api/riders/<int:rid>/offers/<int:fid>/accept")
@auth("rider")
def accept(rid, fid):
    offer = S.get(Offer, fid)
    if rid != g.uid or not offer or offer.rider_id != rid:
        raise Err("NOT_FOUND", "offer not found", 404)

    order_id = offer.order_id
    now = time.time()

    offer_updated = S.query(Offer).filter(
        Offer.id == fid,
        Offer.status == "pending",
        Offer.expires > now,
    ).update({"status": "accepted"}, synchronize_session=False)

    order_updated = False
    if offer_updated:
        order_updated = S.query(Order).filter(
            Order.id == order_id,
            Order.status == "READY",
            Order.rider_id.is_(None),
        ).update({"rider_id": rid}, synchronize_session=False)

    rider_updated = False
    if order_updated:
        rider_updated = S.query(User).filter(
            User.id == rid,
            User.load < User.capacity,
        ).update({User.load: User.load + 1}, synchronize_session=False)

    if not (offer_updated and order_updated and rider_updated):
        S.rollback()
        raise Err("OFFER_UNAVAILABLE", "expired, taken, or you are full", 409)

    S.commit()
    R.sadd(f"rider_orders:{rid}", order_id)

    order = S.get(Order, order_id)
    publish(order)
    return jsonify(order.json())
