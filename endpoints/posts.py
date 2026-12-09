"""HTML-маршруты и JSON API публикаций."""

from flask import Blueprint

from services.post_views import (
    CreatePostApiService, CreatePostViewService, DeletePostViewService, EditPostViewService,
    PostDetailApiService, PostDetailViewService, PostListApiService, PostListViewService,
)

from .auth import check_csrf, get_user, login_required

posts = Blueprint("posts", __name__)


@posts.get("/posts")
def index():
    service = PostListViewService()
    return service.execute()


@posts.get("/posts/<int:post_id>")
def detail(post_id):
    service = PostDetailViewService(post_id, get_user())
    return service.execute()


@posts.route("/posts/create", methods=["GET", "POST"])
@login_required
def create():
    service = CreatePostViewService(get_user(), check_csrf)
    return service.execute()


@posts.route("/posts/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit(post_id):
    service = EditPostViewService(post_id, get_user(), check_csrf)
    return service.execute()


@posts.post("/posts/<int:post_id>/delete")
@login_required
def delete(post_id):
    service = DeletePostViewService(post_id, get_user(), check_csrf)
    return service.execute()


@posts.get("/api/posts")
def api_list():
    service = PostListApiService()
    return service.execute()


@posts.get("/api/posts/<int:post_id>")
def api_detail(post_id):
    service = PostDetailApiService(post_id)
    return service.execute()


@posts.post("/api/posts")
def api_create():
    service = CreatePostApiService(get_user(), check_csrf)
    return service.execute()
