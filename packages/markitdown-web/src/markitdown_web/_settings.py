import os
from dataclasses import dataclass
from typing import Mapping, Optional

MIN_PASSWORD_LENGTH = 12


class ConfigurationError(Exception):
    """The server cannot start safely with the given configuration."""


@dataclass(frozen=True)
class Settings:
    password: str
    max_upload_bytes: int = 25 * 1024 * 1024
    convert_timeout_seconds: int = 90
    worker_memory_bytes: int = 1024 * 1024 * 1024

    def __post_init__(self) -> None:
        if len(self.password) < MIN_PASSWORD_LENGTH:
            raise ConfigurationError(
                "Set MARKITDOWN_WEB_PASSWORD to a password of at least "
                f"{MIN_PASSWORD_LENGTH} characters."
            )
        for name in (
            "max_upload_bytes",
            "convert_timeout_seconds",
            "worker_memory_bytes",
        ):
            if getattr(self, name) <= 0:
                raise ConfigurationError(f"{name} must be positive.")

    @classmethod
    def from_env(cls, env: Optional[Mapping[str, str]] = None) -> "Settings":
        source: Mapping[str, str] = os.environ if env is None else env

        def integer(name: str, default: int) -> int:
            raw = source.get(name, str(default))
            try:
                return int(raw)
            except ValueError:
                raise ConfigurationError(f"{name} must be an integer.") from None

        mib = 1024 * 1024
        return cls(
            password=source.get("MARKITDOWN_WEB_PASSWORD", ""),
            max_upload_bytes=integer("MARKITDOWN_WEB_MAX_MB", 25) * mib,
            convert_timeout_seconds=integer("MARKITDOWN_WEB_TIMEOUT_SECONDS", 90),
            worker_memory_bytes=integer("MARKITDOWN_WEB_WORKER_MEMORY_MB", 1024) * mib,
        )
