"""
Main entry point for the Ping Pong game server.

Usage::

    python -m server.main [--host HOST] [--port PORT] [--tick-rate RATE]

Or simply::

    python server/main.py
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import os

# Ensure the project root is on the path so ``shared`` can be imported
# when running this file directly (e.g. ``python server/main.py``).
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from shared.constants import DEFAULT_HOST, DEFAULT_PORT, TICK_RATE
from server.tcp_server import GameServer


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ping Pong TCP Game Server")
    parser.add_argument(
        "--host",
        default=DEFAULT_HOST,
        help=f"Address to bind to (default: {DEFAULT_HOST})",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"TCP port to listen on (default: {DEFAULT_PORT})",
    )
    parser.add_argument(
        "--tick-rate",
        type=int,
        default=TICK_RATE,
        help=f"Game ticks per second (default: {TICK_RATE})",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    server = GameServer(host=args.host, port=args.port, tick_rate=args.tick_rate)

    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Server interrupted by user")


if __name__ == "__main__":
    main()
