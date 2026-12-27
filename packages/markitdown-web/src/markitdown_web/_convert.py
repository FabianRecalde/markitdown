import asyncio
import json
import os
import signal
import sys

from . import _worker
from ._settings import Settings


class ConversionError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


UNSUPPORTED = ConversionError(415, "Este tipo de archivo no se puede convertir.")
TOO_COMPLEX = ConversionError(
    422, "El archivo necesita demasiada memoria o tiempo para convertirlo."
)
FAILED = ConversionError(
    422, "No se pudo leer el archivo. Puede estar dañado o protegido con contraseña."
)


async def convert(data: bytes, filename: str, settings: Settings) -> bytes:
    """Convert a document to UTF-8 Markdown in a disposable process."""
    # The worker does not need the password, so it does not inherit it.
    env = {k: os.environ[k] for k in ("PATH", "LANG") if k in os.environ}
    env["ORT_DISABLE_TELEMETRY"] = "1"
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-I",
        "-B",
        "-m",
        _worker.__name__,
        str(settings.worker_memory_bytes),
        str(settings.convert_timeout_seconds),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        env=env,
    )
    header = json.dumps({"filename": filename}).encode("ascii") + b"\n"
    try:
        output, _ = await asyncio.wait_for(
            process.communicate(header + data), settings.convert_timeout_seconds
        )
    except asyncio.TimeoutError:
        raise TOO_COMPLEX from None
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()

    if process.returncode == _worker.EXIT_OK:
        return output
    if process.returncode == _worker.EXIT_UNSUPPORTED:
        raise UNSUPPORTED
    if process.returncode in (
        _worker.EXIT_LIMIT,
        -signal.SIGKILL,
        -signal.SIGXCPU,
    ):
        raise TOO_COMPLEX
    raise FAILED
