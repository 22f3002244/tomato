import time
from functools import wraps
import jwt
from flask import request, g
from app.config import JWT_SECRET
from app.extensions import S
from app.models import Order
from app.utils.errors import Err


def token(user):
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": int(time.time()) + 86400,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def auth(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                raw_token = auth_header[len("Bearer "):]
            else:
                raw_token = request.args.get("token", "")

            try:
                claims = jwt.decode(raw_token, JWT_SECRET, algorithms=["HS256"])
            except jwt.PyJWTError:
                raise Err("UNAUTHORIZED", "valid token required", 401)

            if roles and claims["role"] not in roles:
                raise Err("FORBIDDEN", "wrong role", 403)

            g.uid = int(claims["sub"])
            g.role = claims["role"]
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def own_order(order_id):
    order = S.get(Order, order_id)
    if not order:
        raise Err("NOT_FOUND", "order not found", 404)

    if g.role != "admin":
        owner_map = {
            "customer": order.customer_id,
            "restaurant": order.restaurant_id,
            "rider": order.rider_id,
        }
        if g.uid != owner_map.get(g.role):
            raise Err("FORBIDDEN", "not your order", 403)

    return order
