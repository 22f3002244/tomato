from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import S
from app.models import User
from app.utils.errors import Err
from app.utils.validation import body
from app.utils.security import token

bp = Blueprint("auth", __name__)

@bp.post("/api/auth/register")
def register():
    d = body(email=str, password=str, role=str)
    if d["role"] not in ("customer", "restaurant", "rider") or len(d["password"]) < 8:
        raise Err("VALIDATION", "bad role or password under 8 characters")
    u = User(email=d["email"], role=d["role"], password=generate_password_hash(d["password"]))
    if u.role == "restaurant":
        d = body(lat=(int, float), lng=(int, float))
        u.lat, u.lng = d["lat"], d["lng"]
    S.add(u)
    try:
        S.commit()
    except IntegrityError:
        raise Err("CONFLICT", "email already used", 409)
    return jsonify(id=u.id, token=token(u)), 201

@bp.post("/api/auth/login")
def login():
    d = body(email=str, password=str)
    u = S.query(User).filter_by(email=d["email"]).first()
    if not u or not check_password_hash(u.password, d["password"]):
        raise Err("UNAUTHORIZED", "wrong email or password", 401)
    return jsonify(id=u.id, token=token(u))
