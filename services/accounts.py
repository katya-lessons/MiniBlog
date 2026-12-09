"""Учётные записи, проверка пароля и профили."""

import re

from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db
from database.profiles import ProfileRepository
from database.users import UserRepository, UsernameTakenError

from .errors import ConflictError, NotFoundError, PermissionDeniedError, ValidationError


def validate_username(username):
    return isinstance(username, str) and re.fullmatch(r"[a-z0-9_]{3,24}", username) is not None


def validate_password(password):
    return isinstance(password, str) and 8 <= len(password) <= 64 and not password.isspace()


class RegisterUserService:
    def __init__(self, username, password):
        self._username = username
        self._password = password

    def execute(self):
        if not validate_username(self._username) or not validate_password(self._password):
            raise ValidationError("Логин: 3–24 строчных латинских буквы, цифры или «_». Пароль: 8–64 символа.")

        password_hash = generate_password_hash(self._password)
        try:
            with get_db() as db:
                user_id = UserRepository(db).create(self._username, password_hash)
                ProfileRepository(db).create(user_id, self._username)
        except UsernameTakenError as error:
            raise ConflictError("Этот логин уже занят.") from error


class AuthenticateUserService:
    def __init__(self, username, password):
        self._username = username
        self._password = password

    def execute(self):
        user = None
        if validate_username(self._username) and validate_password(self._password):
            user = UserRepository(get_db()).find_by_username(self._username)
        if user is None or not check_password_hash(user["password_hash"], self._password):
            current_app.logger.warning("Неудачная попытка входа")
            raise ValidationError("Неверный логин или пароль.")

        current_app.logger.info("Вход user_id=%d", user["id"])
        return user["id"]


class GetUserService:
    def __init__(self, user_id):
        self._user_id = user_id

    def execute(self):
        return UserRepository(get_db()).get(self._user_id)


class RequireAdminService:
    def __init__(self, user):
        self._user = user

    def execute(self):
        if self._user is None or self._user["role"] != "admin":
            raise PermissionDeniedError()


class GetProfileService:
    def __init__(self, user_id):
        self._user_id = user_id

    def execute(self):
        profile = ProfileRepository(get_db()).get(self._user_id)
        if profile is None:
            raise NotFoundError("Профиль не найден.")
        return profile


class ListUsersService:
    def execute(self):
        return UserRepository(get_db()).list()
