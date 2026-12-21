"""JSON API and dashboard entry point (application factory)."""
from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from .control import analyze
from .engines import DemoEngine, Engine
from .projections import project, seasonal
from .schemas import Conditions, Scenario


def create_app(engine: Engine | None = None):
    scorer = engine if engine is not None else DemoEngine()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

    def payload():
        if not request.is_json:
            raise ValueError("Send a JSON object with Content-Type: application/json.")
        data = request.get_json()
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object.")
        return data

    @app.errorhandler(ValueError)
    def invalid(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error=error.description), error.code
        return error

    @app.get("/")
    def dashboard():
        return render_template("index.html", engine=scorer.name, initial=analyze(Conditions(), scorer))

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", engine=scorer.name)

    @app.post("/api/analyze")
    def live():
        return jsonify(analyze(Conditions.parse(payload()), scorer))

    @app.post("/api/seasonal")
    def season():
        return jsonify(seasonal(Scenario.parse(payload()), scorer))

    @app.post("/api/project")
    def projection():
        return jsonify(project(Scenario.parse(payload())))

    return app
