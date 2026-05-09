from __future__ import annotations

import logging
import math
import threading
from dataclasses import dataclass

import pyautogui

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MoveRequest:
    dx: float
    dy: float


class MouseService:
    """Small wrapper around PyAutoGUI with input validation and locking."""

    def __init__(self, sensitivity: float = 1.0, max_delta: int = 250, max_scroll: int = 20000) -> None:
        self._sensitivity = sensitivity
        self._max_delta = max_delta
        self._max_scroll = max_scroll
        self._lock = threading.Lock()
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0

    def move(self, request: MoveRequest) -> None:
        dx = self._clamp(request.dx) * self._sensitivity
        dy = self._clamp(request.dy) * self._sensitivity

        if dx == 0 and dy == 0:
            return

        with self._lock:
            try:
                pyautogui.moveRel(dx, dy, duration=0)
            except pyautogui.FailSafeException:
                logger.warning("PyAutoGUI failsafe triggered while moving mouse")
                raise
            except Exception:
                logger.exception("Failed to move mouse")
                raise

    def left_click(self) -> None:
        self._click(button="left")

    def double_click(self) -> None:
        with self._lock:
            try:
                pyautogui.doubleClick(button="left")
            except pyautogui.FailSafeException:
                logger.warning("PyAutoGUI failsafe triggered during double click")
                raise
            except Exception:
                logger.exception("Failed to double click")
                raise

    def right_click(self) -> None:
        self._click(button="right")

    def mouse_down(self, button: str) -> None:
        self._validate_button(button)
        with self._lock:
            try:
                pyautogui.mouseDown(button=button)
            except pyautogui.FailSafeException:
                logger.warning("PyAutoGUI failsafe triggered during %s mouse down", button)
                raise
            except Exception:
                logger.exception("Failed to press %s mouse button", button)
                raise

    def mouse_up(self, button: str) -> None:
        self._validate_button(button)
        with self._lock:
            try:
                pyautogui.mouseUp(button=button)
            except pyautogui.FailSafeException:
                logger.warning("PyAutoGUI failsafe triggered during %s mouse up", button)
                raise
            except Exception:
                logger.exception("Failed to release %s mouse button", button)
                raise

    def scroll(self, amount: float) -> None:
        clicks = int(round(self._clamp_scroll(amount)))
        if clicks == 0:
            return

        with self._lock:
            try:
                for chunk in self._scroll_chunks(clicks):
                    pyautogui.scroll(chunk)
            except pyautogui.FailSafeException:
                logger.warning("PyAutoGUI failsafe triggered during scroll")
                raise
            except Exception:
                logger.exception("Failed to scroll")
                raise

    def _click(self, button: str) -> None:
        self._validate_button(button)
        with self._lock:
            try:
                pyautogui.click(button=button)
            except pyautogui.FailSafeException:
                logger.warning("PyAutoGUI failsafe triggered during %s click", button)
                raise
            except Exception:
                logger.exception("Failed to perform %s click", button)
                raise

    def _clamp(self, value: float) -> float:
        return max(-self._max_delta, min(self._max_delta, value))

    def _clamp_scroll(self, value: float) -> float:
        return max(-self._max_scroll, min(self._max_scroll, value))

    def _validate_button(self, button: str) -> None:
        if button not in {"left", "right"}:
            raise ValueError(f"Unsupported mouse button: {button}")

    def _scroll_chunks(self, clicks: int) -> list[int]:
        chunk_size = 120
        chunks: list[int] = []
        remaining = clicks
        while remaining != 0:
            direction = int(math.copysign(1, remaining))
            chunk = direction * min(abs(remaining), chunk_size)
            chunks.append(chunk)
            remaining -= chunk
        return chunks
