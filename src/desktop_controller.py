"""Opt-in desktop input controller for a locally visible game window.

Safety: control is OFF by default. Press F8 in the preview window to arm/disarm.
F9 releases every held input immediately; F10 or Q exits.
Requires --control --yolo. YOLO detections are people, not enemy identity.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

import pyautogui


@dataclass
class ControlState:
    armed: bool = False
    last_fire: float = 0.0
    last_move: float = 0.0


class DesktopGameController:
    """Conservative aim/fire/approach controller; never runs unless explicitly armed."""

    def __init__(self, fire_interval: float = 0.22, aim_gain: float = 0.18,
                 deadzone_px: int = 34, max_mouse_step: int = 55) -> None:
        self.fire_interval = fire_interval
        self.aim_gain = aim_gain
        self.deadzone_px = deadzone_px
        self.max_mouse_step = max_mouse_step
        self.state = ControlState()
        self._held: set[str] = set()
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0

    def arm(self, enabled: bool) -> None:
        self.state.armed = enabled
        if not enabled:
            self.release_all()

    def release_all(self) -> None:
        for key in tuple(self._held):
            try:
                pyautogui.keyUp(key)
            except Exception:
                pass
        self._held.clear()
        try:
            pyautogui.mouseUp(button="left")
        except Exception:
            pass

    def stop(self) -> None:
        self.state.armed = False
        self.release_all()

    def _hold(self, key: str, enabled: bool) -> None:
        if enabled and key not in self._held:
            pyautogui.keyDown(key)
            self._held.add(key)
        elif not enabled and key in self._held:
            pyautogui.keyUp(key)
            self._held.discard(key)

    def update(self, observation, frame_width: int, frame_height: int) -> str:
        if not self.state.armed:
            return "DISARMED"
        if not observation:
            self.release_all()
            return "SEARCHING"
        # Pick the highest-confidence visible person; this is NOT enemy recognition.
        target = max(observation, key=lambda p: p.confidence)
        tx = target.head_x if target.head_x is not None else (target.x1 + target.x2) / 2
        ty = target.head_y if target.head_y is not None else (target.y1 + target.y2) / 2
        cx, cy = frame_width / 2, frame_height / 2
        dx, dy = tx - cx, ty - cy
        if abs(dx) > self.deadzone_px or abs(dy) > self.deadzone_px:
            mx = int(max(-self.max_mouse_step, min(self.max_mouse_step, dx * self.aim_gain)))
            my = int(max(-self.max_mouse_step, min(self.max_mouse_step, dy * self.aim_gain)))
            if mx or my:
                pyautogui.moveRel(mx, my, duration=0)
        # Close-range proxy: larger bounding-box height means nearer on a typical
        # third-person perspective. This is only a crude steering heuristic.
        box_h = max(1.0, target.y2 - target.y1)
        now = time.monotonic()
        if now - self.state.last_move > 0.15:
            self._hold("w", box_h < frame_height * 0.28)
            self._hold("s", box_h > frame_height * 0.58)
            self.state.last_move = now
        aligned = abs(dx) <= self.deadzone_px and abs(dy) <= self.deadzone_px
        if aligned and now - self.state.last_fire >= self.fire_interval:
            pyautogui.click(button="left")
            self.state.last_fire = now
        return "TRACKING" if aligned else "AIMING"
