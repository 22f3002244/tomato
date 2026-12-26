import os, uuid
from flask import Blueprint, jsonify
from app.extensions import S
from app.models import User
from app.utils.errors import Err
from app.utils.validation import body
from app.utils.security import token

bp = Blueprint("eval", __name__)

@bp.post("/api/eval/actors")
def actors():
    if os.getenv("ENABLE_EVAL") != "1":
        raise Err("NOT_FOUND", "disabled", 404)
    d = body(riders=int, restaurants=int, customers=int, near=dict)
    out = {}
    for role in ("rider", "restaurant", "customer"):
        users = [User(role=role, email=f"{uuid.uuid4()}@eval", capacity=d.get("rider_capacity", 2),
                      lat=d["near"]["lat"], lng=d["near"]["lng"]) for _ in range(d[role + "s"])]
        S.add_all(users)
        S.commit()
        out[role + "s"] = [{"id": u.id, "token": token(u)} | ({"capacity": u.capacity} if role == "rider" else {}) for u in users]
    return jsonify(out), 201
