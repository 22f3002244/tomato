from flask import Blueprint, jsonify, render_template, current_app

bp = Blueprint("web", __name__)

@bp.get("/openapi.json")
def openapi():
    paths = {}
    for r in current_app.url_map.iter_rules():
        if r.rule.startswith("/api/"):
            path = r.rule.replace("<int:", "{").replace(">", "}")
            for m in r.methods - {"HEAD", "OPTIONS"}:
                paths.setdefault(path, {})[m.lower()] = {
                    "summary": r.endpoint, "responses": {"200": {"description": "OK"}},
                    "parameters": [{"name": a, "in": "path", "required": True, "schema": {"type": "integer"}} for a in r.arguments]}
    return jsonify(openapi="3.0.0", info={"title": "Tomato", "version": "0.1"}, paths=paths)

@bp.get("/")
def home():
    return render_template("index.html", flow=["PLACED", "ACCEPTED", "READY", "PICKED_UP", "DELIVERED"])

@bp.get("/docs")
def docs():
    return render_template("docs.html")
