from __future__ import annotations

import os
import socket
from dataclasses import dataclass


@dataclass(frozen=True)
class ServerConfig:
    host: str = "0.0.0.0"
    port: int = 8765
    debug: bool = False

    @classmethod
    def from_env(cls) -> "ServerConfig":
        return cls(
            host=os.getenv("WIFI_MOUSE_HOST", "0.0.0.0"),
            port=_read_port(os.getenv("WIFI_MOUSE_PORT"), default=8765),
            debug=_read_bool(os.getenv("WIFI_MOUSE_DEBUG"), default=False),
        )


def _read_port(value: str | None, default: int) -> int:
    if value is None or value.strip() == "":
        return default

    try:
        port = int(value)
    except ValueError as exc:
        raise ValueError(f"WIFI_MOUSE_PORT must be an integer, got {value!r}") from exc

    if not 1 <= port <= 65535:
        raise ValueError("WIFI_MOUSE_PORT must be between 1 and 65535")

    return port


def _read_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default

    return value.strip().lower() in {"1", "true", "yes", "on"}


def get_local_ip() -> str:
    """Return the best-effort LAN IPv4 address for this laptop."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        sock.close()
