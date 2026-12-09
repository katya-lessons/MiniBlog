"""Проверка, сохранение и выбор файла аватара."""

from pathlib import Path
from struct import error as StructError
from uuid import uuid4

from flask import current_app
from PIL import Image
from werkzeug.utils import secure_filename

from database import get_db
from database.profiles import ProfileRepository

from .accounts import GetProfileService
from .errors import NotFoundError, ValidationError


def allowed_file(filename):
    return isinstance(filename, str) and Path(filename).suffix.lower() in {".png", ".jpg", ".jpeg"}


class ReplaceAvatarService:
    def __init__(self, user_id, upload):
        self._user_id = user_id
        self._upload = upload

    def execute(self):
        image, image_format, extension = self._read_avatar()
        with image:
            folder = Path(current_app.config["UPLOAD_FOLDER"])
            name = f"{uuid4().hex}{extension}"
            destination = folder / name
            profiles = ProfileRepository(get_db())
            file = destination.open("xb")
            try:
                with file:
                    image.save(file, format=image_format)
                profile = profiles.replace_avatar(self._user_id, name)
                if profile is None:
                    raise NotFoundError("Профиль не найден.")
            except Exception:
                destination.unlink(missing_ok=True)
                raise

        previous = profile["avatar_path"]
        if previous:
            try:
                (folder / previous).unlink(missing_ok=True)
            except OSError:
                current_app.logger.warning("Не удалось удалить прежний аватар user_id=%d", self._user_id)
        current_app.logger.info("Загрузка аватара user_id=%d", self._user_id)

    def _read_avatar(self):
        if self._upload is None:
            raise ValidationError("Выберите изображение.")

        name = secure_filename(self._upload.filename or "")
        if not allowed_file(name):
            raise ValidationError("Разрешены только файлы PNG и JPEG.")

        extension = Path(name).suffix.lower()
        image_format = "PNG" if extension == ".png" else "JPEG"
        stream = self._upload.stream
        try:
            with Image.open(stream, formats=["PNG", "JPEG"]) as image:
                if image.format != image_format or max(image.size) > 2048:
                    raise ValidationError("Формат должен совпадать с расширением. Максимум 2048 × 2048 пикселей.")
                image.verify()

            stream.seek(0)
            with Image.open(stream, formats=["PNG", "JPEG"]) as image:
                pixels = image.convert("RGBA" if image_format == "PNG" else "RGB")
                pixels.info.clear()
                return pixels, image_format, extension
        except ValidationError:
            raise
        except (OSError, EOFError, SyntaxError, ValueError, StructError, Image.DecompressionBombError) as error:
            raise ValidationError("Файл не удалось прочитать как изображение.") from error


class GetAvatarFileService:
    def __init__(self, user_id):
        self._user_id = user_id

    def execute(self):
        profile = GetProfileService(self._user_id).execute()
        folder = Path(current_app.config["UPLOAD_FOLDER"])
        name = profile["avatar_path"]
        if name and (folder / name).is_file():
            return folder, name
        return current_app.static_folder, "default-avatar.png"
