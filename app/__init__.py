from flask import Flask

def create_app():
    from app.routes import blueprints
    from app.utils.errors import register_errors
    app = Flask(__name__)
    register_errors(app)
    for bp in blueprints:
        app.register_blueprint(bp)
    return app
