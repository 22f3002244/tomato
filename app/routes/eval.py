import os
import uuid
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

    data = body(riders=int, restaurants=int, customers=int, near=dict)
    lat = data["near"]["lat"]
    lng = data["near"]["lng"]
    capacity = data.get("rider_capacity", 2)

    result = {}
    for role in ("rider", "restaurant", "customer"):
        count = data[role + "s"]
        users = []
        for _ in range(count):
            user = User(
                role=role,
                email=f"{uuid.uuid4()}@eval",
                capacity=capacity,
                lat=lat,
                lng=lng,
            )
            users.append(user)

        S.add_all(users)
        S.commit()

        actor_list = []
        for user in users:
            entry = {
                "id": user.id,
                "token": token(user),
            }
            if role == "rider":
                entry["capacity"] = user.capacity
            actor_list.append(entry)

        result[role + "s"] = actor_list

    return jsonify(result), 201
