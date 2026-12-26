import time
from functools import wraps
import jwt
from flask import request, g
from app.config import JWT_SECRET as SECRET
from app.extensions import S
from app.models import Order
from app.utils.errors import Err

def token(u):
    return jwt.encode({"sub": str(u.id), "role": u.role, "exp": int(time.time()) + 86400}, SECRET, "HS256")

def auth(*roles):
    def wrap(fn):
        @wraps(fn)
        def inner(*a, **kw):
            raw = request.headers.get("Authorization", "").removeprefix("Bearer ") or request.args.get("token", "")
            try:
                c = jwt.decode(raw, SECRET, algorithms=["HS256"])
            except jwt.PyJWTError:
                raise Err("UNAUTHORIZED", "valid token required", 401)
            if roles and c["role"] not in roles:
                raise Err("FORBIDDEN", "wrong role", 403)
            g.uid, g.role = int(c["sub"]), c["role"]
            return fn(*a, **kw)
        return inner
    return wrap

def own_order(oid):
    o = S.get(Order, oid)
    if not o:
        raise Err("NOT_FOUND", "order not found", 404)
    if g.role != "admin" and g.uid != {"customer": o.customer_id, "restaurant": o.restaurant_id, "rider": o.rider_id}[g.role]:
        raise Err("FORBIDDEN", "not your order", 403)
    return o
