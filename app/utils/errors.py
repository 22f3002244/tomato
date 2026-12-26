from flask import jsonify
from werkzeug.exceptions import HTTPException
from app.extensions import S

class Err(Exception):
    def __init__(self, code, msg, status=400):
        self.code, self.msg, self.status = code, msg, status

def fail(code, msg, status):
    return jsonify(error={"code": code, "message": msg}), status

def register_errors(app):
    app.register_error_handler(Err, lambda e: fail(e.code, e.msg, e.status))
    app.register_error_handler(HTTPException, lambda e: fail(e.name.upper().replace(" ", "_"), e.description, e.code))
    app.teardown_appcontext(lambda e: S.remove())
