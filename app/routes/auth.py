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
    data = body(email=str, password=str, role=str)
    role = data["role"]
    password = data["password"]

    if role not in ("customer", "restaurant", "rider") or len(password) < 8:
        raise Err("VALIDATION", "bad role or password under 8 characters")

    user = User(
        email=data["email"],
        role=role,
        password=generate_password_hash(password),
    )

    if user.role == "restaurant":
        coords = body(lat=(int, float), lng=(int, float))
        user.lat = coords["lat"]
        user.lng = coords["lng"]

    S.add(user)
    try:
        S.commit()
    except IntegrityError:
        raise Err("CONFLICT", "email already used", 409)

    return jsonify(id=user.id, token=token(user)), 201


@bp.post("/api/auth/login")
def login():
    data = body(email=str, password=str)
    user = S.query(User).filter_by(email=data["email"]).first()

    if not user or not check_password_hash(user.password, data["password"]):
        raise Err("UNAUTHORIZED", "wrong email or password", 401)

    return jsonify(id=user.id, token=token(user))
