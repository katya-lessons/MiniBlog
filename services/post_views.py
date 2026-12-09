"""Сценарии HTTP-запросов к публикациям."""

from flask import abort, flash, jsonify, redirect, render_template, request, url_for

from .errors import ValidationError
from .posts import (
    CreatePostService, DeletePostService, GetManagedPostService, GetPostDetailsService,
    GetPostService, ListPostsService, UpdatePostService,
)


class PostListViewService:
    def execute(self):
        author = request.args.get("author", "")
        search = request.args.get("q", "")
        posts = ListPostsService(author, search).execute()
        return render_template("posts.html", posts=posts, author=author, search=search)


class PostDetailViewService:
    def __init__(self, post_id, user):
        self._post_id = post_id
        self._user = user

    def execute(self):
        post, tags, can_manage = GetPostDetailsService(self._post_id, self._user).execute()
        return render_template("post_detail.html", post=post, tags=tags, can_manage=can_manage)


class CreatePostViewService:
    def __init__(self, user, check_csrf):
        self._user = user
        self._check_csrf = check_csrf

    def execute(self):
        heading = "Новая публикация"
        if request.method == "GET":
            return render_template("post_form.html", heading=heading)

        self._check_csrf()
        title = request.form.get("title", "")
        content = request.form.get("content", "")
        try:
            post = CreatePostService(self._user["id"], title, content).execute()
        except ValidationError as error:
            flash(str(error), "error")
            return render_template("post_form.html", heading=heading, title=title, content=content), 400

        flash("Публикация создана.", "success")
        return redirect(url_for("posts.detail", post_id=post["id"]))


class EditPostViewService:
    def __init__(self, post_id, user, check_csrf):
        self._post_id = post_id
        self._user = user
        self._check_csrf = check_csrf

    def execute(self):
        post = GetManagedPostService(self._post_id, self._user).execute()
        heading = "Редактирование"
        if request.method == "GET":
            return render_template("post_form.html", heading=heading, title=post["title"], content=post["content"])

        self._check_csrf()
        title = request.form.get("title", "")
        content = request.form.get("content", "")
        try:
            UpdatePostService(post, self._user, title, content).execute()
        except ValidationError as error:
            flash(str(error), "error")
            return render_template("post_form.html", heading=heading, title=title, content=content), 400

        flash("Изменения сохранены.", "success")
        return redirect(url_for("posts.detail", post_id=self._post_id))


class DeletePostViewService:
    def __init__(self, post_id, user, check_csrf):
        self._post_id = post_id
        self._user = user
        self._check_csrf = check_csrf

    def execute(self):
        post = GetManagedPostService(self._post_id, self._user).execute()
        self._check_csrf()
        DeletePostService(post, self._user).execute()
        flash("Публикация удалена.", "success")
        return redirect(url_for("posts.index"))


class PostListApiService:
    def execute(self):
        posts = ListPostsService(request.args.get("author", ""), request.args.get("q", "")).execute()
        return jsonify([dict(post) for post in posts])


class PostDetailApiService:
    def __init__(self, post_id):
        self._post_id = post_id

    def execute(self):
        post = GetPostService(self._post_id).execute()
        return jsonify(dict(post))


class CreatePostApiService:
    def __init__(self, user, check_csrf):
        self._user = user
        self._check_csrf = check_csrf

    def execute(self):
        if self._user is None:
            abort(401, description="Войдите в аккаунт.")
        self._check_csrf()
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            abort(400, description="Ожидается объект JSON.")

        post = CreatePostService(self._user["id"], data.get("title"), data.get("content")).execute()
        response = jsonify(dict(post))
        response.status_code = 201
        response.headers["Location"] = url_for("posts.api_detail", post_id=post["id"])
        return response
