from __future__ import annotations

import logging
from pathlib import Path
from threading import Thread

from flask import Flask
from werkzeug.serving import BaseWSGIServer, make_server

from wifi_mouse_server.config import ServerConfig, get_local_ip
from wifi_mouse_server.logging_config import configure_logging
from wifi_mouse_server.mouse_service import MouseService
from wifi_mouse_server.routes import create_routes

logger = logging.getLogger(__name__)


def create_app() -> Flask:
    package_dir = Path(__file__).resolve().parent
    app = Flask(
        __name__,
        template_folder=str(package_dir / "templates"),
        static_folder=str(package_dir / "static"),
    )
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
    app.register_blueprint(create_routes(MouseService()))
    return app


class ServerRunner:
    """Run the Flask app in a background thread for desktop app packaging."""

    def __init__(self, config: ServerConfig | None = None) -> None:
        self.config = config or ServerConfig.from_env()
        self.local_ip = get_local_ip()
        self.url = f"http://{self.local_ip}:{self.config.port}"
        self.local_url = f"http://127.0.0.1:{self.config.port}"
        self._server: BaseWSGIServer | None = None
        self._thread: Thread | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> "ServerRunner":
        if self.is_running:
            logger.info("Wouse is already running at %s", self.url)
            return self

        app = create_app()
        try:
            self._server = make_server(
                self.config.host,
                self.config.port,
                app,
                threaded=True,
            )
        except OSError:
            logger.exception("Could not start server on %s:%s", self.config.host, self.config.port)
            raise

        self._thread = Thread(target=self._server.serve_forever, name="wifi-mouse-server", daemon=True)
        self._thread.start()
        logger.info("Wouse running at %s", self.url)
        return self

    def stop(self) -> None:
        if self._server is None:
            return

        logger.info("Stopping WiFi Mouse Server")
        self._server.shutdown()
        if self._thread is not None:
            self._thread.join(timeout=3)
        self._server = None
        self._thread = None


def main() -> None:
    config = ServerConfig.from_env()
    configure_logging(debug=config.debug)

    app = create_app()
    local_ip = get_local_ip()
    url = f"http://{local_ip}:{config.port}"

    logger.info("Starting Wouse")
    logger.info("Open this URL on your phone while connected to the same WiFi:")
    logger.info("")
    logger.info("    %s", url)
    logger.info("")
    logger.info("Local laptop URL: http://127.0.0.1:%s", config.port)

    try:
        app.run(host=config.host, port=config.port, debug=config.debug, threaded=True)
    except OSError:
        logger.exception("Could not start server on %s:%s", config.host, config.port)
        raise
