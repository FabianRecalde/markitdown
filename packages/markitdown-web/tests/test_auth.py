import pytest

from markitdown_web._auth import (
    FAILURE_WINDOW_SECONDS,
    MAX_FAILURES,
    SESSION_SECONDS,
    Auth,
)
from markitdown_web._settings import ConfigurationError, Settings

PASSWORD = "correct horse battery"


class Clock:
    now = 1_000_000.0

    def __call__(self) -> float:
        return self.now


def test_session_expires():
    clock = Clock()
    auth = Auth(PASSWORD, clock=clock)
    token = auth.create_session()
    assert auth.valid_session(token)
    clock.now += SESSION_SECONDS + 1
    assert not auth.valid_session(token)


def test_tampered_sessions_are_rejected():
    auth = Auth(PASSWORD)
    expires, signature = auth.create_session().split(".")
    for token in (
        "",
        ".",
        expires,
        f"{int(expires) + 1}.{signature}",
        f"{expires}.",
        f"{expires}.é",
        f"²{expires}.{signature}",
        "9" * 5000 + "." + signature,
    ):
        assert not auth.valid_session(token)


def test_changing_the_password_ends_sessions():
    token = Auth(PASSWORD).create_session()
    assert Auth(PASSWORD).valid_session(token)
    assert not Auth(PASSWORD + "!").valid_session(token)


def test_login_is_blocked_after_repeated_failures():
    clock = Clock()
    auth = Auth(PASSWORD, clock=clock)
    for _ in range(MAX_FAILURES):
        assert not auth.login_blocked()
        assert not auth.check_password("wrong")
    assert auth.login_blocked()
    clock.now += FAILURE_WINDOW_SECONDS
    assert not auth.login_blocked()


@pytest.mark.parametrize(
    "env",
    [
        {},
        {"MARKITDOWN_WEB_PASSWORD": "short"},
        {"MARKITDOWN_WEB_PASSWORD": PASSWORD, "MARKITDOWN_WEB_MAX_MB": "many"},
        {"MARKITDOWN_WEB_PASSWORD": PASSWORD, "MARKITDOWN_WEB_MAX_MB": "0"},
    ],
)
def test_unsafe_configuration_is_refused(env):
    with pytest.raises(ConfigurationError):
        Settings.from_env(env)
