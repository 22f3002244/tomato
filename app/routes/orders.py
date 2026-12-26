import json
import hashlib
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

FLOW = {
    ("PLACED", "ACCEPTED"): {"restaurant"},
    ("ACCEPTED", "READY"): {"restaurant"},
    ("READY", "PICKED_UP"): {"rider"},
    ("PICKED_UP", "DELIVERED"): {"rider"},
    ("PLACED", "CANCELLED"): {"customer", "restaurant", "admin"},
    ("ACCEPTED", "CANCELLED"): {"restaurant", "admin"},
    ("READY", "CANCELLED"): {"admin"},
}


@bp.post("/api/orders")
@auth("customer")
def create_order():
    idem_key = request.headers.get("Idempotency-Key")
    data = body(restaurant_id=int, items=list)
    shop = S.get(User, data["restaurant_id"])

    if not idem_key or not shop or shop.role != "restaurant" or not data["items"]:
        raise Err("VALIDATION", "Idempotency-Key, restaurant and items required")

    total = 0.0
    try:
        for item in data["items"]:
            if item["qty"] <= 0 or item["price"] <= 0:
                raise ValueError("Invalid item values")
            total += item["qty"] * item["price"]
        total = round(total, 2)
    except (KeyError, TypeError, ValueError):
        raise Err("VALIDATION", "each item needs positive qty and price")

    body_hash = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

    order = Order(
        customer_id=g.uid,
        restaurant_id=shop.id,
        total=total,
        idem_key=idem_key,
        body_hash=body_hash,
        lat=data.get("lat", shop.lat),
        lng=data.get("lng", shop.lng),
    )

    S.add(order)
    try:
        S.commit()
    except IntegrityError:
        S.rollback()
        existing_order = S.query(Order).filter_by(customer_id=g.uid, idem_key=idem_key).one()
        if existing_order.body_hash != body_hash:
            raise Err("IDEMPOTENCY_MISMATCH", "key reused with a different body", 422)
        return jsonify(existing_order.json()), 200

    return jsonify(order.json()), 201


@bp.get("/api/orders/<int:oid>")
@auth()
def get_order(oid):
    order = own_order(oid)
    return jsonify(order.json())


@bp.post("/api/orders/<int:oid>/status")
@auth()
def set_status(oid):
    data = body(status=str)
    new_status = data["status"]
    order = own_order(oid)
    old_status = order.status
    rider_id = order.rider_id

    if (old_status, new_status) not in FLOW:
        raise Err("ILLEGAL_TRANSITION", f"{old_status} to {new_status} is not allowed", 409)

    if g.role not in FLOW[(old_status, new_status)]:
        raise Err("FORBIDDEN", "your role cannot do this", 403)

    if new_status == "ACCEPTED" and not order.paid:
        raise Err("PAYMENT_REQUIRED", "order is not paid", 409)

    updated = S.query(Order).filter_by(id=oid, status=old_status).update({"status": new_status})
    if not updated:
        raise Err("CONFLICT", "order changed, retry", 409)

    if rider_id and new_status in ("DELIVERED", "CANCELLED"):
        S.query(User).filter(User.id == rider_id).update({User.load: User.load - 1})

    S.commit()

    if rider_id and new_status in ("DELIVERED", "CANCELLED"):
        R.srem(f"rider_orders:{rider_id}", oid)

    if new_status == "READY":
        dispatch.delay(oid)

    publish(order)
    return jsonify(order.json())


@bp.get("/api/orders/<int:oid>/track")
@auth("customer", "admin")
def track(oid):
    own_order(oid)
    pubsub = R.pubsub()
    pubsub.subscribe(f"order:{oid}")

    current_order = S.get(Order, oid)
    initial_data = json.dumps(snapshot(current_order))
    S.remove()

    def stream():
        try:
            yield f"data: {initial_data}\n\n"
            while True:
                msg = pubsub.get_message(ignore_subscribe_messages=True, timeout=15)
                if msg:
                    yield f"data: {msg['data']}\n\n"
                else:
                    yield ": keepalive\n\n"
        finally:
            pubsub.close()

    headers = {
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    }
    return Response(stream(), mimetype="text/event-stream", headers=headers)
