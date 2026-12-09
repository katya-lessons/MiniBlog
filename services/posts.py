"""Поиск, валидация, права доступа и изменение публикаций."""

from flask import current_app

from database import get_db
from database.posts import PostRepository

from .errors import NotFoundError, PermissionDeniedError, ValidationError


def validate_post_title(title):
    return isinstance(title, str) and 3 <= len(title.strip()) <= 100


def validate_post_content(content):
    return isinstance(content, str) and 10 <= len(content.strip()) <= 5000


def _get_post(repository, post_id):
    post = repository.get(post_id)
    if post is None:
        raise NotFoundError("Публикация не найдена.")
    return post


def _can_manage(post, user):
    return user is not None and (user["id"] == post["user_id"] or user["role"] == "admin")


def _require_permission(post, user):
    if not _can_manage(post, user):
        raise PermissionDeniedError()


def _validate_post(title, content):
    if not validate_post_title(title):
        raise ValidationError("Заголовок должен содержать от 3 до 100 символов.")
    if not validate_post_content(content):
        raise ValidationError("Текст публикации должен содержать от 10 до 5000 символов.")


class ListPostsService:
    def __init__(self, author="", search=""):
        self._author = author
        self._search = search

    def _normalize_search(self, value):
        """Ограничивает длину поисковой строки и приводит её к одному регистру."""
        value = value.strip()
        if len(value) > 100:
            raise ValidationError("Поисковый запрос должен содержать не более 100 символов.")
        return value.casefold()

    def execute(self):
        search = self._normalize_search(self._search)
        return PostRepository(get_db()).list(self._author, search)


class GetPostService:
    def __init__(self, post_id):
        self._post_id = post_id

    def execute(self):
        return _get_post(PostRepository(get_db()), self._post_id)


class GetManagedPostService:
    def __init__(self, post_id, user):
        self._post_id = post_id
        self._user = user

    def execute(self):
        post = _get_post(PostRepository(get_db()), self._post_id)
        _require_permission(post, self._user)
        return post


class GetPostDetailsService:
    def __init__(self, post_id, user):
        self._post_id = post_id
        self._user = user

    def execute(self):
        repository = PostRepository(get_db())
        post = _get_post(repository, self._post_id)
        tags = repository.list_tags(self._post_id)
        return post, tags, _can_manage(post, self._user)


class CreatePostService:
    def __init__(self, user_id, title, content):
        self._user_id = user_id
        self._title = title
        self._content = content

    def execute(self):
        _validate_post(self._title, self._content)
        with get_db() as db:
            repository = PostRepository(db)
            post_id = repository.create(self._user_id, self._title.strip(), self._content.strip())
            post = _get_post(repository, post_id)
        current_app.logger.info("Создание публикации post_id=%d user_id=%d", post_id, self._user_id)
        return post


class UpdatePostService:
    def __init__(self, post, user, title, content):
        self._post = post
        self._user = user
        self._title = title
        self._content = content

    def execute(self):
        _require_permission(self._post, self._user)
        _validate_post(self._title, self._content)
        with get_db() as db:
            PostRepository(db).update(self._post["id"], self._title.strip(), self._content.strip())


class DeletePostService:
    def __init__(self, post, user):
        self._post = post
        self._user = user

    def execute(self):
        _require_permission(self._post, self._user)
        post_id = self._post["id"]
        with get_db() as db:
            PostRepository(db).delete(post_id)
        current_app.logger.info("Удаление публикации post_id=%d user_id=%d", post_id, self._user["id"])
