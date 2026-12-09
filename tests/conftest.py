"""Для каждого теста создаём отдельные БД, каталог аватаров и журнал."""

import logging
import sqlite3

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from database import get_db, init_db


@pytest.fixture(scope="session")
def password_hash():
    # Строка хеша неизменяема, её можно переиспользовать во всех тестовых БД.
    return generate_password_hash("TestPassword123")


@pytest.fixture
def app(tmp_path, password_hash):
    application = create_app({
        "TESTING": True,
        "DATABASE": tmp_path / "test.sqlite3",
        "UPLOAD_FOLDER": tmp_path / "avatars",
        "SECRET_KEY": "only-for-local-tests",
        "MAX_CONTENT_LENGTH": 32 * 1024,
        "LOG_FILE": tmp_path / "test.log",
    })
    with application.app_context():
        init_db()
        connection = get_db()
        connection.executemany(
            "INSERT INTO users (id, username, password_hash, role) VALUES (?, ?, ?, ?)",
            [(1, "alice", password_hash, "user"), (2, "bob", password_hash, "user"),
             (3, "admin", password_hash, "admin")],
        )
        connection.execute("INSERT INTO profiles (user_id, full_name) SELECT id, username FROM users")
        connection.executemany(
            "INSERT INTO posts (id, user_id, title, content) VALUES (?, ?, ?, ?)",
            [(1, 1, "Flask и тесты", "Первый текст о Flask."),
             (2, 2, "SQLite и таблицы", "Первый текст о SQLite."),
             (3, 1, "Параметры запроса", "Ещё одна публикация Алисы.")],
        )
        connection.execute("INSERT INTO tags (id, name) VALUES (1, 'Python')")
        connection.execute("INSERT INTO post_tags (post_id, tag_id) VALUES (1, 1)")
        connection.commit()

    yield application

    for handler in application.logger.handlers[:]:
        if isinstance(handler, logging.FileHandler):
            application.logger.removeHandler(handler)
            handler.close()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    # Это соединение видит результат только после commit в обработчике.
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    yield connection
    connection.close()


@pytest.fixture
def csrf_headers():
    def headers_for(test_client):
        response = test_client.get("/login")
        return {"X-CSRF-Token": response.headers["X-CSRF-Token"]}

    return headers_for


@pytest.fixture
def authenticated_client(client, csrf_headers):
    response = client.post(
        "/login", data={"username": "alice", "password": "TestPassword123"},
        headers=csrf_headers(client),
    )
    assert response.status_code == 302
    return client


@pytest.fixture
def admin_client(app):
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = 3
    return client
