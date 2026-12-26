from flask import request
from app.utils.errors import Err

def body(**types):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise Err("VALIDATION", "JSON object required")
    for key, t in types.items():
        if not isinstance(data.get(key), t) or isinstance(data.get(key), bool):
            raise Err("VALIDATION", f"invalid or missing: {key}")
    return data
