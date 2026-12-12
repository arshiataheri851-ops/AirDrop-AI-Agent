"""Live desktop perception preview with optional, explicitly armed input control."""
from __future__ import annotations
import argparse
import time
import threading
import cv2
import numpy as np
import mss
from src.agent_pipeline import OfflineAgentPipeline
from src.yolo_detector import YoloPersonDetector
from src.desktop_controller import DesktopGameController


def main() -> int:
    parser = argparse.ArgumentParser(description="AirDrop AI Agent desktop runner")
    parser.add_argument("--monitor", type=int, default=1)
    parser.add_argument("--yolo", action="store_true", help="enable person/head detection")
    parser.add_argument("--control", action="store_true", help="enable opt-in keyboard/mouse control (requires --yolo)")
    parser.add_argument("--scale", type=float, default=0.75)
    args = parser.parse_args()
    if not 0.2 <= args.scale <= 1.0:
        parser.error("--scale must be between 0.2 and 1.0")
    if args.control and not args.yolo:
        parser.error("--control requires --yolo; red pixels alone are not reliable targets")

    detector = YoloPersonDetector() if args.yolo else None
    # The detector is run once below. Passing it into the pipeline as well caused
    # two full YOLO inferences for every captured frame on slower machines.
    pipeline = OfflineAgentPipeline()
    controller = DesktopGameController() if args.control else None
    stop = threading.Event()
    keyboard_module = None
    if args.control:
        try:
            import keyboard as keyboard_module
        except ImportError as exc:
            raise RuntimeError("Install control dependencies: pip install -r requirements-control.txt") from exc

        def arm_toggle():
            if controller:
                controller.arm(not controller.state.armed)
                print("[CONTROL] " + ("ARMED" if controller.state.armed else "DISARMED"))

        def emergency():
            if controller:
                controller.stop()
                print("[CONTROL] EMERGENCY RELEASE - all inputs released")

        keyboard_module.add_hotkey("F8", arm_toggle)
        keyboard_module.add_hotkey("F9", emergency)
        keyboard_module.add_hotkey("F10", stop.set)

    frame_index = 0
    started = time.perf_counter()
    print("[AirDrop AI Agent] Preview started. Q/ESC exits.")
    if controller:
        print("[CONTROL] OFF by default. F8 arm/disarm | F9 emergency release | F10 quit.")
        print("[WARNING] YOLO sees people, not enemies. This is not a game-specific target detector.")
    else:
        print("[INFO] Observation only. Use --yolo --control to enable opt-in input control.")

    try:
        # MSS is a context manager; the capitalized class avoids the deprecated alias.
        with mss.MSS() as capture:
            if args.monitor < 1 or args.monitor >= len(capture.monitors):
                raise ValueError(f"Monitor {args.monitor} unavailable; detected {len(capture.monitors)-1} monitor(s).")
            monitor = capture.monitors[args.monitor]
            while not stop.is_set():
                shot = np.asarray(capture.grab(monitor))
                frame = cv2.cvtColor(shot, cv2.COLOR_BGRA2BGR)
                result = pipeline.process(frame, frame_index)
                observations = detector.predict(frame) if detector else []
                view = frame.copy()

                for track in result.tracks:
                    current = pipeline.tracker.tracks.get(track["track_id"])
                    if current is None or current.missed:
                        continue
                    d = current.detection
                    color = (0, 210, 255) if track["hits"] >= 2 else (150, 150, 150)
                    cv2.rectangle(view, (d.x, d.y), (d.x + d.width, d.y + d.height), color, 2)
                    cv2.putText(view, f'#{track["track_id"]}', (d.x, max(18, d.y - 5)),
                                cv2.FONT_HERSHEY_SIMPLEX, .45, color, 1)

                for person in observations:
                    x1, y1, x2, y2 = map(int, (person.x1, person.y1, person.x2, person.y2))
                    cv2.rectangle(view, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    if person.head_x is not None and person.head_y is not None:
                        cv2.circle(view, (int(person.head_x), int(person.head_y)), 5, (255, 255, 0), -1)

                control_status = controller.update(observations, frame.shape[1], frame.shape[0]) if controller else "OFF"
                elapsed = max(time.perf_counter() - started, 1e-6)
                lines = [
                    f"AIRDROP AI AGENT | {((frame_index + 1) / elapsed):.1f} FPS",
                    f"red candidates: {result.detection_count} | tracks: {len(result.tracks)} | people: {len(observations)}",
                    f"decision: {result.decision['action']} | input: {control_status}",
                    "F8 ARM/DISARM | F9 EMERGENCY RELEASE | F10 QUIT" if controller else "OBSERVATION ONLY - no game input",
                    "Q / ESC: quit",
                ]
                for i, line in enumerate(lines):
                    cv2.putText(view, line, (12, 24 + i * 25), cv2.FONT_HERSHEY_SIMPLEX, .56,
                                (40, 240, 240) if i == 0 else (245, 245, 245), 1, cv2.LINE_AA)
                if args.scale != 1.0:
                    view = cv2.resize(view, None, fx=args.scale, fy=args.scale, interpolation=cv2.INTER_AREA)
                cv2.imshow("AirDrop AI Agent - Desktop Runner", view)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27):
                    break
                frame_index += 1
    except KeyboardInterrupt:
        pass
    finally:
        if controller:
            controller.stop()
        if keyboard_module:
            keyboard_module.unhook_all()
        cv2.destroyAllWindows()
        print("[AirDrop AI Agent] Stopped; held inputs released.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
