"""Convert one document from stdin to stdout, in a disposable process.

Input is one JSON line ({"filename": ...}) followed by the document's bytes.
The process never writes the document to disk, and it is limited in memory
and CPU time so that a hostile or broken file cannot take the server down.
"""

import io
import json
import os
import resource
import sys

EXIT_OK = 0
EXIT_UNSUPPORTED = 3
EXIT_LIMIT = 4
EXIT_FAILED = 5

MAX_OUTPUT_BYTES = 50 * 1024 * 1024


def _limit_resources(memory_bytes: int, cpu_seconds: int) -> None:
    resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
    # A core dump would leave the document on disk.
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    # Any attempt to write file contents fails.
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))


def _build_converter():  # type: ignore[no-untyped-def]
    from markitdown import MarkItDown
    from markitdown import converters as c
    from markitdown import PRIORITY_GENERIC_FILE_FORMAT as GENERIC

    # An explicit list instead of the defaults. AudioConverter is left out
    # because it uploads the recording to Google, and ImageConverter because it
    # only runs exiftool here. Plugins stay off.
    md = MarkItDown(enable_builtins=False, enable_plugins=False)
    md.register_converter(c.PlainTextConverter(), priority=GENERIC)
    md.register_converter(c.ZipConverter(markitdown=md), priority=GENERIC)
    md.register_converter(c.HtmlConverter(), priority=GENERIC)
    for converter in (
        c.RssConverter(),
        c.DocxConverter(),
        c.XlsxConverter(),
        c.XlsConverter(),
        c.PptxConverter(),
        c.IpynbConverter(),
        c.PdfConverter(),
        c.OutlookMsgConverter(),
        c.EpubConverter(),
        c.CsvConverter(),
    ):
        md.register_converter(converter)
    return md


def main() -> int:
    _limit_resources(int(sys.argv[1]), int(sys.argv[2]))

    # Keep the result channel clean if a library prints something.
    output = os.fdopen(os.dup(sys.stdout.fileno()), "wb")
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())

    filename = json.loads(sys.stdin.buffer.readline())["filename"]
    document = io.BytesIO(sys.stdin.buffer.read())

    try:
        from markitdown import (
            ResourceLimitExceeded,
            StreamInfo,
            UnsupportedFormatException,
        )

        try:
            result = _build_converter().convert_stream(
                document,
                stream_info=StreamInfo(
                    filename=filename,
                    extension=os.path.splitext(filename)[1].lower() or None,
                ),
            )
        except UnsupportedFormatException:
            return EXIT_UNSUPPORTED
        except ResourceLimitExceeded:
            return EXIT_LIMIT
        data = result.markdown.encode("utf-8", "replace")
    except MemoryError:
        return EXIT_LIMIT
    except Exception:
        return EXIT_FAILED

    if len(data) > MAX_OUTPUT_BYTES:
        return EXIT_LIMIT
    output.write(data)
    output.flush()
    return EXIT_OK


if __name__ == "__main__":
    code = main()
    sys.stderr.flush()
    # Skip interpreter teardown: native libraries may still own threads.
    os._exit(code)
