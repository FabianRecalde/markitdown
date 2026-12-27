import argparse
import os
import sys

import uvicorn

from ._app import create_app
from ._settings import ConfigurationError, Settings


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Private web page that converts files to Markdown."
    )
    parser.add_argument("--host", default="127.0.0.1", help="default: 127.0.0.1")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8080")),
        help="default: $PORT, or 8080",
    )
    args = parser.parse_args()
    try:
        settings = Settings.from_env()
    except ConfigurationError as error:
        sys.exit(f"markitdown-web: {error}")
    uvicorn.run(
        create_app(settings), host=args.host, port=args.port, server_header=False
    )


if __name__ == "__main__":
    main()
