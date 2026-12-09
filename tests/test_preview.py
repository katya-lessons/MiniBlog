"""Короткие примеры для первого запуска pytest."""

from services.avatars import allowed_file


def test_png_extension_success():
    assert allowed_file("avatar.png")

def test_png_extension_failed():
    assert not allowed_file("avatar.pdf")


def test_homepage(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Заметки о веб-разработке" in response.get_data(as_text=True)


def test_html_headers(client):
    response = client.get("/")
    assert response.mimetype == "text/html"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_api_list_is_json(client):
    response = client.get("/api/posts")
    assert response.status_code == 200
    assert response.is_json
    assert isinstance(response.get_json(), list)


def test_api_missing_post_with_multidigit_id(client):
    response = client.get("/api/posts/9999")
    assert response.status_code == 404
    assert response.is_json
