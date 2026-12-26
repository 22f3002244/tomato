import time
import hmac
import hashlib
from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError
from app.config import WEBHOOK_SECRET
from app.extensions import S
from app.models import Order, Event
from app.utils.errors import Err
from app.utils.validation import body

bp = Blueprint("payments", __name__)


@bp.post("/api/payments/webhook")
def webhook():
    raw_body = request.get_data()
    valid = False

    try:
        header = request.headers["X-Signature"]
        sig_parts = {}
        for part in header.split(","):
            key, val = part.split("=", 1)
            sig_parts[key] = val

        timestamp = sig_parts["t"]
        expected_sig = hmac.new(
            WEBHOOK_SECRET.encode(),
            timestamp.encode() + b"." + raw_body,
            hashlib.sha256,
        ).hexdigest()

        is_match = hmac.compare_digest(expected_sig.encode(), sig_parts["v1"].encode())
        is_fresh = abs(time.time() - int(timestamp)) <= 300
        valid = is_match and is_fresh
    except (KeyError, ValueError):
        valid = False

    if not valid:
        raise Err("BAD_SIGNATURE", "invalid or stale signature", 401)

    data = body(id=str, type=str, data=dict)
    event_id = data["id"]

    if S.get(Event, event_id):
        raise Err("REPLAY", "event already processed", 409)

    if data["type"] == "payment.succeeded":
        order_id = data["data"].get("order_id")
        amount = data["data"].get("amount")
        order = S.get(Order, order_id)
        if not order or amount != order.total:
            raise Err("VALIDATION", "unknown order or wrong amount")
        order.paid = True

    S.add(Event(id=event_id))
    try:
        S.commit()
    except IntegrityError:
        raise Err("REPLAY", "event already processed", 409)

    return jsonify(received=True)
