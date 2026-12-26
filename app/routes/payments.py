import time, hmac, hashlib
from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError
from app.config import WEBHOOK_SECRET as WEBHOOK
from app.extensions import S
from app.models import Order, Event
from app.utils.errors import Err
from app.utils.validation import body

bp = Blueprint("payments", __name__)

@bp.post("/api/payments/webhook")
def webhook():
    raw = request.get_data()
    try:
        sig = dict(p.split("=", 1) for p in request.headers["X-Signature"].split(","))
        good = hmac.new(WEBHOOK.encode(), sig["t"].encode() + b"." + raw, hashlib.sha256).hexdigest()
        valid = hmac.compare_digest(good.encode(), sig["v1"].encode()) and abs(time.time() - int(sig["t"])) <= 300
    except (KeyError, ValueError):
        valid = False
    if not valid:
        raise Err("BAD_SIGNATURE", "invalid or stale signature", 401)
    d = body(id=str, type=str, data=dict)
    if S.get(Event, d["id"]):
        raise Err("REPLAY", "event already processed", 409)
    if d["type"] == "payment.succeeded":
        o = S.get(Order, d["data"].get("order_id"))
        if not o or d["data"].get("amount") != o.total:
            raise Err("VALIDATION", "unknown order or wrong amount")
        o.paid = True
    S.add(Event(id=d["id"]))
    try:
        S.commit()
    except IntegrityError:
        raise Err("REPLAY", "event already processed", 409)
    return jsonify(received=True)
