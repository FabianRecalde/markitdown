import asyncio
import io
import zipfile
from pathlib import Path
from urllib.parse import quote

import pytest
from starlette.testclient import TestClient

from markitdown_web._app import COOKIE, create_app
from markitdown_web._auth import MAX_FAILURES
from markitdown_web._settings import Settings

PASSWORD = "correct horse battery"
SAMPLES = Path(__file__).parents[2] / "markitdown" / "tests" / "test_files"


def make_client(**overrides) -> TestClient:
    app = create_app(Settings(password=PASSWORD, **overrides))
    return TestClient(app, base_url="https://testserver", follow_redirects=False)


def sign_in(client: TestClient) -> TestClient:
    response = client.post("/login", data={"password": PASSWORD})
    assert response.status_code == 303
    return client


@pytest.fixture
def client() -> TestClient:
    return sign_in(make_client())


def upload(client: TestClient, name: str, data: bytes):
    return client.post("/convert", content=data, headers={"X-Filename": quote(name)})


def test_everything_private_requires_a_session():
    client = make_client()
    response = client.get("/")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    assert upload(client, "a.txt", b"hello").status_code == 401


def test_upload_without_session_is_refused_before_reading_it():
    async def run() -> int:
        sent = []

        async def receive():
            raise AssertionError("the body was read")

        async def send(message):
            sent.append(message)

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/convert",
            "raw_path": b"/convert",
            "query_string": b"",
            "headers": [(b"x-filename", b"a.txt")],
        }
        await create_app(Settings(password=PASSWORD))(scope, receive, send)
        return sent[0]["status"]

    assert asyncio.run(run()) == 401


def test_wrong_password_and_lockout():
    client = make_client()
    signed_in = sign_in(make_client())
    for _ in range(MAX_FAILURES):
        response = client.post("/login", data={"password": "wrong"})
        assert response.status_code == 401
        assert "set-cookie" not in response.headers
    assert client.post("/login", data={"password": PASSWORD}).status_code == 429
    assert signed_in.get("/").status_code == 200


def test_cookie_and_security_headers():
    client = make_client()
    response = client.post("/login", data={"password": PASSWORD})
    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith(COOKIE.lower() + "=")
    for attribute in ("httponly", "secure", "samesite=lax", "path=/"):
        assert attribute in cookie
    for path in ("/", "/login", "/app.js", "/healthz", "/missing"):
        headers = client.get(path).headers
        assert headers["cache-control"] == "no-store"
        assert "default-src 'none'" in headers["content-security-policy"]


def test_logout(client):
    assert client.get("/").status_code == 200
    client.post("/logout")
    assert client.get("/").status_code == 303


@pytest.mark.parametrize(
    "name, expected",
    [
        ("test.pdf", "While there is contemporaneous exploration of multi-agent"),
        ("test.docx", "AutoGen: Enabling Next-Gen LLM Applications"),
        ("test.xlsx", "09060124-b5e7-4717-9d07-3c046eb"),
        ("test.pptx", "AutoGen: Enabling Next-Gen LLM Applications"),
    ],
)
def test_converts_documents(client, name, expected):
    response = upload(client, name, (SAMPLES / name).read_bytes())
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/markdown; charset=utf-8"
    assert expected in response.text


def test_non_ascii_name_and_text(client):
    response = upload(client, "../año nuevo.txt", "¡Feliz año!".encode())
    assert response.status_code == 200
    assert response.text == "¡Feliz año!"


def test_size_limit():
    client = sign_in(make_client(max_upload_bytes=1024 * 1024))
    too_big = b"a" * (1024 * 1024 + 1)
    assert upload(client, "a.txt", too_big).status_code == 413
    # Without a Content-Length, the limit applies while reading.
    chunks = (b"a" * 65536 for _ in range(17))
    response = client.post("/convert", content=chunks, headers={"X-Filename": "a.txt"})
    assert response.status_code == 413
    assert upload(client, "a.txt", b"a" * 1024).status_code == 200


def test_rejected_uploads(client):
    assert client.post("/convert", content=b"x").status_code == 400
    assert upload(client, "a.txt", b"").status_code == 400
    truncated = (SAMPLES / "test.docx").read_bytes()[:-2000]
    assert upload(client, "broken.docx", truncated).status_code == 422
    # Audio would be sent to Google for transcription, so it is not accepted.
    for name in ("random.bin", "test.mp3", "test.jpg"):
        data = (SAMPLES / name).read_bytes()
        assert upload(client, name, data).status_code == 415


def test_zip_bomb_is_refused(client):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        target.writestr("zeros.txt", b"0" * (40 * 1024 * 1024))
    assert upload(client, "bomb.zip", archive.getvalue()).status_code == 422


def test_memory_limit():
    client = sign_in(make_client(worker_memory_bytes=64 * 1024 * 1024))
    data = (SAMPLES / "test.pdf").read_bytes()
    assert upload(client, "test.pdf", data).status_code == 422


def test_timeout_and_recovery():
    client = sign_in(make_client(convert_timeout_seconds=1))
    slow = (b"<div>" * 200 + b"x" + b"</div>" * 200) * 2000
    assert upload(client, "slow.html", slow).status_code == 422
    # The lock was released.
    assert upload(client, "a.txt", b"").status_code == 400


def test_nothing_is_written_to_disk(client, tmp_path, monkeypatch):
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    upload(client, "test.docx", (SAMPLES / "test.docx").read_bytes())
    assert list(tmp_path.iterdir()) == []
