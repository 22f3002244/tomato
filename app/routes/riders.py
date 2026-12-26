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
    d = body(lat=(int, float), lng=(int, float))
    if not (-85 <= d["lat"] <= 85 and -180 <= d["lng"] <= 180):
        raise Err("VALIDATION", "coordinates out of range")
    pipe = R.pipeline()                      # Redis only: no database write per ping
    pipe.geoadd("riders:geo", (d["lng"], d["lat"], rid))
    pipe.setex(f"alive:{rid}", 60, 1)
    pipe.smembers(f"rider_orders:{rid}")
    for oid in pipe.execute()[-1]:
        publish(S.get(Order, int(oid)))
    return "", 204

@bp.get("/api/riders/<int:rid>/offers")
@auth("rider")
def offers(rid):
    if rid != g.uid:
        raise Err("FORBIDDEN", "not you", 403)
    rows = S.query(Offer).filter(Offer.rider_id == rid, Offer.status == "pending", Offer.expires > time.time())
    return jsonify(offers=[{"offer_id": x.id, "order_id": x.order_id} for x in rows])

@bp.post("/api/riders/<int:rid>/offers/<int:fid>/accept")
@auth("rider")
def accept(rid, fid):
    offer = S.get(Offer, fid)
    if rid != g.uid or not offer or offer.rider_id != rid:
        raise Err("NOT_FOUND", "offer not found", 404)
    oid = offer.order_id
    # three conditional updates in ONE transaction: all succeed or none do
    ok = (S.query(Offer).filter(Offer.id == fid, Offer.status == "pending", Offer.expires > time.time())
            .update({"status": "accepted"}, synchronize_session=False)
          and S.query(Order).filter(Order.id == oid, Order.status == "READY", Order.rider_id.is_(None))
            .update({"rider_id": rid}, synchronize_session=False)
          and S.query(User).filter(User.id == rid, User.load < User.capacity)
            .update({User.load: User.load + 1}, synchronize_session=False))
    if not ok:
        S.rollback()
        raise Err("OFFER_UNAVAILABLE", "expired, taken, or you are full", 409)
    S.commit()
    R.sadd(f"rider_orders:{rid}", oid)
    o = S.get(Order, oid)
    publish(o)
    return jsonify(o.json())
