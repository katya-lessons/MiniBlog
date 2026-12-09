"""Регистрация HTTP-маршрутов MiniBlog."""

from .auth import auth as auth_blueprint
from .avatars import avatars as avatars_blueprint
from .pages import admin_posts, admin_users, index, profile
from .posts import posts as posts_blueprint


def register_endpoints(app):
    app.register_blueprint(auth_blueprint)
    app.register_blueprint(posts_blueprint)
    app.register_blueprint(avatars_blueprint)

    app.add_url_rule("/", view_func=index)
    app.add_url_rule("/profile", view_func=profile)
    app.add_url_rule("/admin/users", view_func=admin_users)
    app.add_url_rule("/admin/posts", view_func=admin_posts)
