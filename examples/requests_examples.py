"""Выберите один пример. Запустите Flask до выполнения этого файла."""

import argparse
from io import BytesIO

import requests
from PIL import Image

TIMEOUT = 5


def get_page(base_url):
    response = requests.get(f"{base_url}/", timeout=TIMEOUT)
    print(response.status_code)
    print(response.headers["Content-Type"])
    print(response.text[:300])


def get_with_params(base_url):
    response = requests.get(
        f"{base_url}/api/posts", params={"author": "alice", "q": "Flask"}, timeout=TIMEOUT
    )
    response.raise_for_status()
    print(response.url)
    print(response.json())


def csrf_headers(session, base_url):
    response = session.get(f"{base_url}/login", timeout=TIMEOUT)
    response.raise_for_status()
    return {"X-CSRF-Token": response.headers["X-CSRF-Token"]}


def login(session, base_url):
    response = session.post(
        f"{base_url}/login",
        data={"username": "alice", "password": "DemoAlice123"},
        headers=csrf_headers(session, base_url),
        allow_redirects=False,
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    print("Вход:", response.status_code, response.headers["Location"])


def access_profile(base_url):
    with requests.Session() as session:
        login(session, base_url)
        response = session.get(f"{base_url}/profile", timeout=TIMEOUT)
        print("Профиль:", response.status_code)
        print("@alice" in response.text)


def create_json_post(base_url):
    with requests.Session() as session:
        login(session, base_url)
        response = session.post(
            f"{base_url}/api/posts",
            json={"title": "Заметка из requests", "content": "Текст отправлен с помощью json=."},
            headers=csrf_headers(session, base_url),
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        print(response.status_code, response.headers["Location"])
        print(response.json())


def upload_avatar(base_url):
    with requests.Session() as session, BytesIO() as stream:
        login(session, base_url)
        with Image.new("RGB", (32, 32), "teal") as image:
            image.save(stream, format="PNG")
        stream.seek(0)
        response = session.post(
            f"{base_url}/profile/avatar",
            files={"avatar": ("portrait.png", stream, "image/png")},
            headers=csrf_headers(session, base_url),
            allow_redirects=False,
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        print(response.status_code, response.headers["Location"])


EXAMPLES = {
    "get": get_page,
    "params": get_with_params,
    "profile": access_profile,
    "json": create_json_post,
    "file": upload_avatar,
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Примеры HTTP-запросов к MiniBlog")
    parser.add_argument("example", choices=EXAMPLES, help="имя примера")
    parser.add_argument("--base-url", default="http://127.0.0.1:5000", help="адрес локального Flask")
    args = parser.parse_args()
    EXAMPLES[args.example](args.base_url.rstrip("/"))
