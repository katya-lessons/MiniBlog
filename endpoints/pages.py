"""Главная страница, профиль и админ-панель."""

from flask import render_template

from services.accounts import GetProfileService, ListUsersService
from services.posts import ListPostsService

from .auth import admin_required, get_user, login_required


def index():
    return render_template("index.html")


@login_required
def profile():
    service = GetProfileService(get_user()["id"])
    return render_template("profile.html", profile=service.execute())


@admin_required
def admin_users():
    service = ListUsersService()
    return render_template("admin/users.html", users=service.execute())


@admin_required
def admin_posts():
    service = ListPostsService()
    return render_template("admin/posts.html", posts=service.execute())
