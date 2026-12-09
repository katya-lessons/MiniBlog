"""HTTP-маршруты загрузки и выдачи аватаров."""

from flask import Blueprint, flash, redirect, request, send_from_directory, url_for

from services.avatars import GetAvatarFileService, ReplaceAvatarService

from .auth import check_csrf, get_user, login_required

avatars = Blueprint("avatars", __name__)


@avatars.post("/profile/avatar")
@login_required
def upload():
    check_csrf()
    service = ReplaceAvatarService(get_user()["id"], request.files.get("avatar"))
    service.execute()
    flash("Аватар обновлён.", "success")
    return redirect(url_for("profile"))


@avatars.get("/avatars/<int:user_id>")
def show(user_id):
    service = GetAvatarFileService(user_id)
    folder, name = service.execute()
    return send_from_directory(folder, name, max_age=0)
