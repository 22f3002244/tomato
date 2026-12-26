import json, hashlib
from flask import Blueprint, request, jsonify, g, Response
from sqlalchemy.exc import IntegrityError
from app.extensions import S, R
from app.models import User, Order
from app.services.tracking import snapshot, publish
from app.tasks.dispatch import dispatch
from app.utils.errors import Err
from app.utils.validation import body
from app.utils.security import auth, own_order

bp = Blueprint("orders", __name__)

FLOW = {("PLACED", "ACCEPTED"): {"restaurant"}, ("ACCEPTED", "READY"): {"restaurant"},
        ("READY", "PICKED_UP"): {"rider"}, ("PICKED_UP", "DELIVERED"): {"rider"},
        ("PLACED", "CANCELLED"): {"customer", "restaurant", "admin"},
        ("ACCEPTED", "CANCELLED"): {"restaurant", "admin"}, ("READY", "CANCELLED"): {"admin"}}

@bp.post("/api/orders")
@auth("customer")
def create_order():
    key = request.headers.get("Idempotency-Key")
    d = body(restaurant_id=int, items=list)
    shop = S.get(User, d["restaurant_id"])
    if not key or not shop or shop.role != "restaurant" or not d["items"]:
        raise Err("VALIDATION", "Idempotency-Key, restaurant and items required")
    try:
        if any(i["qty"] <= 0 or i["price"] <= 0 for i in d["items"]):
            raise ValueError
        total = round(sum(i["qty"] * i["price"] for i in d["items"]), 2)
    except (KeyError, TypeError, ValueError):
        raise Err("VALIDATION", "each item needs positive qty and price")
    digest = hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()
    o = Order(customer_id=g.uid, restaurant_id=shop.id, total=total, idem_key=key, body_hash=digest,
              lat=d.get("lat", shop.lat), lng=d.get("lng", shop.lng))
    S.add(o)
    try:
        S.commit()
    except IntegrityError:
        S.rollback()
        o = S.query(Order).filter_by(customer_id=g.uid, idem_key=key).one()
        if o.body_hash != digest:
            raise Err("IDEMPOTENCY_MISMATCH", "key reused with a different body", 422)
        return jsonify(o.json()), 200
    return jsonify(o.json()), 201

@bp.get("/api/orders/<int:oid>")
@auth()
def get_order(oid):
    return jsonify(own_order(oid).json())

@bp.post("/api/orders/<int:oid>/status")
@auth()
def set_status(oid):
    new, o = body(status=str)["status"], own_order(oid)
    old, rider = o.status, o.rider_id
    if (old, new) not in FLOW:
        raise Err("ILLEGAL_TRANSITION", f"{old} to {new} is not allowed", 409)
    if g.role not in FLOW[(old, new)]:
        raise Err("FORBIDDEN", "your role cannot do this", 403)
    if new == "ACCEPTED" and not o.paid:
        raise Err("PAYMENT_REQUIRED", "order is not paid", 409)
    if not S.query(Order).filter_by(id=oid, status=old).update({"status": new}):
        raise Err("CONFLICT", "order changed, retry", 409)
    if rider and new in ("DELIVERED", "CANCELLED"):
        S.query(User).filter(User.id == rider).update({User.load: User.load - 1})
    S.commit()
    if rider and new in ("DELIVERED", "CANCELLED"):
        R.srem(f"rider_orders:{rider}", oid)
    if new == "READY":
        dispatch.delay(oid)
    publish(o)
    return jsonify(o.json())

@bp.get("/api/orders/<int:oid>/track")
@auth("customer", "admin")
def track(oid):
    own_order(oid)
    sub = R.pubsub()
    sub.subscribe(f"order:{oid}")            # subscribe first so no event is missed
    first = json.dumps(snapshot(S.get(Order, oid)))
    S.remove()
    def stream():
        try:
            yield f"data: {first}\n\n"
            while True:
                m = sub.get_message(ignore_subscribe_messages=True, timeout=15)
                yield f"data: {m['data']}\n\n" if m else ": keepalive\n\n"
        finally:
            sub.close()
    return Response(stream(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
