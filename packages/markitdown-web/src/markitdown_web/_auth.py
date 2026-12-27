"""Single-password login with a stateless, signed session cookie."""

import hashlib
import hmac
import time
from collections import deque
from typing import Callable, Deque

SESSION_SECONDS = 7 * 24 * 60 * 60
MAX_FAILURES = 10
FAILURE_WINDOW_SECONDS = 15 * 60


class Auth:
    def __init__(self, password: str, *, clock: Callable[[], float] = time.time):
        self._password = password.encode("utf-8")
        self._clock = clock
        # Deriving the key from the password means that changing the password
        # ends every session. scrypt keeps a leaked cookie from being a cheap
        # way to guess the password offline.
        self._key = hashlib.scrypt(
            self._password, salt=b"markitdown-web session v1", n=2**14, r=8, p=1
        )
        self._failures: Deque[float] = deque()

    def login_blocked(self) -> bool:
        """True after too many wrong passwords. Open sessions are unaffected.

        The count is global because the client address is not trustworthy
        behind an unknown proxy.
        """
        oldest_allowed = self._clock() - FAILURE_WINDOW_SECONDS
        while self._failures and self._failures[0] <= oldest_allowed:
            self._failures.popleft()
        return len(self._failures) >= MAX_FAILURES

    def check_password(self, candidate: str) -> bool:
        if hmac.compare_digest(candidate.encode("utf-8", "replace"), self._password):
            return True
        self._failures.append(self._clock())
        return False

    def _sign(self, expires: str) -> str:
        return hmac.new(self._key, expires.encode("ascii"), hashlib.sha256).hexdigest()

    def create_session(self) -> str:
        expires = str(int(self._clock()) + SESSION_SECONDS)
        return f"{expires}.{self._sign(expires)}"

    def valid_session(self, token: str) -> bool:
        expires, _, signature = token.partition(".")
        if not (expires.isascii() and expires.isdigit() and len(expires) <= 12):
            return False
        if not hmac.compare_digest(
            signature.encode("utf-8", "replace"), self._sign(expires).encode("ascii")
        ):
            return False
        return int(expires) > self._clock()
