"""Фабрика приложения и общая конфигурация Flask."""

import logging
import os
from functools import partial
from pathlib import Path
from secrets import token_urlsafe

import click
from flask import Flask, abort, jsonify, render_template, request
from flask.logging import default_handler
from werkzeug.exceptions import HTTPException, default_exceptions

from database import close_db, init_db
from database.seed import seed_db
from endpoints import register_endpoints
from endpoints.auth import csrf_token, get_user
from services.errors import NotFoundError, PermissionDeniedError, ValidationError


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=Path(app.instance_path) / "miniblog.sqlite3",
        UPLOAD_FOLDER=Path(app.root_path) / "uploads" / "avatars",
        SECRET_KEY=os.environ.get("MINIBLOG_SECRET_KEY") or token_urlsafe(32),
        TESTING=False,
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        LOG_FILE=Path(app.instance_path) / "miniblog.log",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config is not None:
        app.config.update(test_config)

    for key in ("DATABASE", "UPLOAD_FOLDER", "LOG_FILE"):
        app.config[key] = Path(app.config[key]).resolve()
    app.config["DATABASE"].parent.mkdir(parents=True, exist_ok=True)
    app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)
    app.config["LOG_FILE"].parent.mkdir(parents=True, exist_ok=True)

    # У каждого экземпляра свой файл журнала, в том числе у тестов.
    app.logger = logging.Logger("miniblog", level=logging.INFO)
    app.logger.addHandler(default_handler)
    handler = logging.FileHandler(app.config["LOG_FILE"], encoding="utf-8", delay=True)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    app.logger.addHandler(handler)

    app.teardown_appcontext(close_db)
    register_endpoints(app)

    @app.cli.command("init-db")
    def init_db_command():
        init_db()
        click.echo("Схема базы данных готова.")

    @app.cli.command("seed-db")
    def seed_db_command():
        init_db()
        seed_db()
        click.echo("Демонстрационные записи добавлены.")

    @app.context_processor
    def template_context():
        return {"current_user": get_user(), "csrf_token": csrf_token}

    @app.before_request
    def check_request_size():
        size = request.content_length
        limit = app.config["MAX_CONTENT_LENGTH"]
        if size is not None and limit is not None and size > limit:
            abort(413)

    @app.after_request
    def set_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        messages = {
            403: "У вас нет доступа к этой странице.",
            404: "Страница не найдена.",
            405: "Для этого маршрута выбран неподходящий HTTP-метод.",
            413: "Размер запроса превышает допустимый.",
            500: "Внутренняя ошибка приложения.",
        }
        message = error.description if error.code == 400 or error.code == 401 else messages.get(error.code, error.name)
        response = error.get_response()
        if request.path.startswith("/api/"):
            response.set_data(jsonify(error=message).get_data())
            response.mimetype = "application/json"
        else:
            response.set_data(render_template("error.html", code=error.code, message=message))
            response.mimetype = "text/html"
        return response

    def handle_service_error(error, status):
        return handle_http_error(default_exceptions[status](description=str(error)))

    app.register_error_handler(ValidationError, partial(handle_service_error, status=400))
    app.register_error_handler(PermissionDeniedError, partial(handle_service_error, status=403))
    app.register_error_handler(NotFoundError, partial(handle_service_error, status=404))

    return app
