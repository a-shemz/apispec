"""Flask application factory."""

from pathlib import Path

from flask import Flask, send_from_directory

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024
    app.config["LAST_SEARCH_RESULTS"] = None
    app.config["LAST_SEARCH_QUERY"] = None

    from app.routes.export import export_bp
    from app.routes.search import search_bp

    app.register_blueprint(search_bp)
    app.register_blueprint(export_bp)

    @app.route("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/css/<path:filename>")
    def css(filename):
        return send_from_directory(FRONTEND_DIR / "css", filename)

    @app.route("/js/<path:filename>")
    def js(filename):
        return send_from_directory(FRONTEND_DIR / "js", filename)

    return app
