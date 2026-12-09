"""Данные для локальной демонстрации."""

from werkzeug.security import generate_password_hash

from . import get_db
from .posts import PostRepository
from .profiles import ProfileRepository
from .users import UserRepository

DEMO_USERS = [
    ("admin", "DemoAdmin123", "admin", "Администратор", "Показываю, как работает MiniBlog."),
    ("alice", "DemoAlice123", "user", "Алиса", "Пишу о Python и Flask."),
    ("bob", "DemoBob123", "user", "Борис", "Изучаю SQLite и тестирование."),
]

DEMO_POSTS = [
    ("alice", "Первые шаги с Flask", "Маршрут связывает URL с функцией представления.", ("Flask", "Python")),
    ("bob", "SQLite на практике", "Включаем внешние ключи для каждого соединения с базой.", ("SQLite",)),
    ("alice", "Тестируем маршруты", "Клиент Flask выполняет запросы к приложению без отдельного сервера.", ("Flask", "pytest")),
    ("admin", "Добро пожаловать в MiniBlog", "Здесь можно публиковать заметки и находить записи по автору.", ("Python",)),
]


def seed_db():
    with get_db() as db:
        users = UserRepository(db)
        profiles = ProfileRepository(db)
        posts = PostRepository(db)

        for username, password, role, full_name, bio in DEMO_USERS:
            if users.find_by_username(username) is None:
                user_id = users.create(username, generate_password_hash(password), role)
                profiles.create(user_id, full_name, bio)

        for username, title, content, tags in DEMO_POSTS:
            user_id = users.find_by_username(username)["id"]
            if posts.find_by_author_and_title(user_id, title) is None:
                post_id = posts.create(user_id, title, content)
                for tag in tags:
                    posts.add_tag(post_id, tag)
