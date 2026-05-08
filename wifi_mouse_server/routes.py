from __future__ import annotations

import logging
from typing import Any

from flask import Blueprint, Response, current_app, jsonify, render_template, request

from wifi_mouse_server.mouse_service import MouseService, MoveRequest

logger = logging.getLogger(__name__)


def create_routes(mouse: MouseService) -> Blueprint:
    bp = Blueprint("wifi_mouse", __name__)

    @bp.get("/")
    def index() -> str:
        return render_template("index.html")

    @bp.get("/health")
    def health() -> Response:
        return jsonify({"ok": True})

    @bp.post("/api/move")
    def move() -> tuple[Response, int] | Response:
        data = _json_body()
        if data is None:
            return _error("Expected JSON request body", status=400)

        try:
            dx = float(data["dx"])
            dy = float(data["dy"])
        except (KeyError, TypeError, ValueError):
            return _error("Move request must include numeric dx and dy", status=400)

        try:
            mouse.move(MoveRequest(dx=dx, dy=dy))
        except Exception:
            return _error("Mouse movement failed", status=500)

        return jsonify({"ok": True})

    @bp.post("/api/click")
    def click() -> tuple[Response, int] | Response:
        data = _json_body()
        if data is None:
            return _error("Expected JSON request body", status=400)

        action = data.get("action")
        try:
            if action == "left":
                mouse.left_click()
            elif action == "double":
                mouse.double_click()
            elif action == "right":
                mouse.right_click()
            else:
                return _error("Click action must be left, double, or right", status=400)
        except Exception:
            return _error("Mouse click failed", status=500)

        return jsonify({"ok": True})

    @bp.app_errorhandler(404)
    def not_found(_: Exception) -> tuple[Response, int]:
        return _error("Not found", status=404)

    @bp.app_errorhandler(500)
    def internal_error(error: Exception) -> tuple[Response, int]:
        logger.exception("Unhandled server error: %s", error)
        return _error("Internal server error", status=500)

    return bp


def _json_body() -> dict[str, Any] | None:
    if not request.is_json:
        return None
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else None


def _error(message: str, status: int) -> tuple[Response, int]:
    logger.warning("%s request failed: %s", request.path, message)
    response = jsonify({"ok": False, "error": message})
    response.status_code = status
    return response, status
