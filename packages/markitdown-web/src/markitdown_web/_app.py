import asyncio
import logging
from importlib.resources import files
from urllib.parse import parse_qs, unquote

from starlette.applications import Starlette
from starlette.datastructures import MutableHeaders
from starlette.requests import ClientDisconnect, Request
from starlette.responses import (
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from starlette.routing import Route
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ._auth import SESSION_SECONDS, Auth
from ._convert import ConversionError, convert
from ._settings import Settings

logger = logging.getLogger("uvicorn.error")

# The __Host- prefix makes browsers insist on HTTPS (or localhost).
COOKIE = "__Host-markitdown"
MAX_LOGIN_BYTES = 4096
UPLOAD_TIMEOUT_SECONDS = 300

SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; "
        "connect-src 'self'; form-action 'self'; base-uri 'none'; "
        "frame-ancestors 'none'"
    ),
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Robots-Tag": "noindex, nofollow",
}


class SecurityHeaders:
    def __init__(self, app: ASGIApp):
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS.items():
                    headers[name] = value
            await send(message)

        await self._app(scope, receive, send_with_headers)


class BodyTooLarge(Exception):
    pass


async def read_body(request: Request, limit: int) -> bytes:
    """Read a body into memory, stopping as soon as it exceeds the limit."""
    declared = request.headers.get("content-length", "")
    if declared.isascii() and declared.isdigit() and int(declared) > limit:
        raise BodyTooLarge
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            raise BodyTooLarge
        body += chunk
    return bytes(body)


def _static(name: str) -> str:
    return (files(__package__) / "static" / name).read_text(encoding="utf-8")


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


def create_app(settings: Settings) -> Starlette:
    auth = Auth(settings.password)
    # One conversion at a time keeps memory use predictable on a small server.
    busy = asyncio.Lock()
    max_mb = settings.max_upload_bytes // (1024 * 1024)

    login_html = _static("login.html")
    app_html = (
        _static("app.html")
        .replace("{{max_bytes}}", str(settings.max_upload_bytes))
        .replace("{{max_mb}}", str(max_mb))
    )
    script = _static("app.js")
    style = _static("style.css")

    def signed_in(request: Request) -> bool:
        return auth.valid_session(request.cookies.get(COOKIE, ""))

    def login_page(error: str = "", status: int = 200) -> Response:
        return HTMLResponse(login_html.replace("{{error}}", error), status_code=status)

    async def index(request: Request) -> Response:
        if not signed_in(request):
            return RedirectResponse("/login", status_code=303)
        return HTMLResponse(app_html)

    async def login(request: Request) -> Response:
        if request.method != "POST":
            if signed_in(request):
                return RedirectResponse("/", status_code=303)
            return login_page()
        if auth.login_blocked():
            return login_page(
                "Demasiados intentos. Espera 15 minutos y vuelve a probar.", 429
            )
        try:
            body = await read_body(request, MAX_LOGIN_BYTES)
        except BodyTooLarge:
            return login_page("Contraseña incorrecta.", 413)
        fields = parse_qs(body.decode("utf-8", "replace"))
        if not auth.check_password(fields.get("password", [""])[0]):
            return login_page("Contraseña incorrecta.", 401)
        response = RedirectResponse("/", status_code=303)
        response.set_cookie(
            COOKIE,
            auth.create_session(),
            max_age=SESSION_SECONDS,
            path="/",
            secure=True,
            httponly=True,
            samesite="lax",
        )
        return response

    async def logout(request: Request) -> Response:
        response = RedirectResponse("/login", status_code=303)
        response.delete_cookie(
            COOKIE, path="/", secure=True, httponly=True, samesite="lax"
        )
        return response

    async def convert_file(request: Request) -> Response:
        # Checked before reading the body, so strangers cannot upload anything.
        if not signed_in(request):
            return _error(401, "La sesión ha caducado. Vuelve a entrar.")
        # Requiring a custom header also stops other sites from posting here:
        # browsers only send it cross-origin after a CORS check, which fails.
        encoded_name = request.headers.get("x-filename")
        if not encoded_name:
            return _error(400, "Falta el nombre del archivo.")
        filename = unquote(encoded_name).replace("\\", "/").rsplit("/", 1)[-1][:255]
        if busy.locked():
            return _error(429, "Ya hay una conversión en curso. Espera a que termine.")
        async with busy:
            try:
                data = await asyncio.wait_for(
                    read_body(request, settings.max_upload_bytes),
                    UPLOAD_TIMEOUT_SECONDS,
                )
            except BodyTooLarge:
                return _error(413, f"El archivo supera el límite de {max_mb} MB.")
            except asyncio.TimeoutError:
                return _error(408, "La subida ha tardado demasiado.")
            except ClientDisconnect:
                return _error(400, "La subida se interrumpió.")
            if not data:
                return _error(400, "El archivo está vacío.")
            try:
                markdown = await convert(data, filename, settings)
            except ConversionError as error:
                # Never log the name or the contents of a document.
                logger.info("Conversion failed with status %d", error.status)
                return _error(error.status, error.message)
        return Response(markdown, media_type="text/markdown; charset=utf-8")

    async def app_js(request: Request) -> Response:
        return Response(script, media_type="text/javascript")

    async def style_css(request: Request) -> Response:
        return Response(style, media_type="text/css")

    async def health(request: Request) -> Response:
        return PlainTextResponse("ok")

    app = Starlette(
        routes=[
            Route("/", index),
            Route("/login", login, methods=["GET", "POST"]),
            Route("/logout", logout, methods=["POST"]),
            Route("/convert", convert_file, methods=["POST"]),
            Route("/app.js", app_js),
            Route("/style.css", style_css),
            Route("/healthz", health),
        ]
    )
    app.add_middleware(SecurityHeaders)
    return app
