from flask import jsonify
from werkzeug.exceptions import HTTPException
from app.extensions import S


class Err(Exception):
    def __init__(self, code, msg, status=400):
        self.code = code
        self.msg = msg
        self.status = status


def fail(code, msg, status):
    return jsonify(error={"code": code, "message": msg}), status


def register_errors(app):
    @app.errorhandler(Err)
    def handle_err(err):
        return fail(err.code, err.msg, err.status)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err):
        code = err.name.upper().replace(" ", "_")
        return fail(code, err.description, err.code)

    @app.teardown_appcontext
    def cleanup_session(exception=None):
        S.remove()
