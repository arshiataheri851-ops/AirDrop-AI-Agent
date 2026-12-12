"""Live desktop perception preview. Captures pixels and displays detections; sends no inputs."""
from __future__ import annotations
import argparse
import time
import cv2
import numpy as np
import mss
from src.agent_pipeline import OfflineAgentPipeline
from src.yolo_detector import YoloPersonDetector


def main() -> int:
    parser = argparse.ArgumentParser(description="AirDrop AI Agent live visual preview")
    parser.add_argument("--monitor", type=int, default=1, help="mss monitor index (1 is primary)")
    parser.add_argument("--yolo", action="store_true", help="enable optional YOLO pose detector (downloads weights on first use)")
    parser.add_argument("--scale", type=float, default=0.75, help="preview resize factor")
    args = parser.parse_args()
    if not 0.2 <= args.scale <= 1.0:
        parser.error("--scale must be between 0.2 and 1.0")
    detector = YoloPersonDetector() if args.yolo else None
    pipeline = OfflineAgentPipeline(yolo_detector=detector)
    frame_index = 0
    started = time.perf_counter()
    print("[AirDrop AI Agent] Live preview started. Press Q or ESC in the preview window to stop.")
    print("[INFO] Visual candidates only. This program does NOT control mouse/keyboard or Roblox.")
    try:
        with mss.mss() as capture:
            if args.monitor < 1 or args.monitor >= len(capture.monitors):
                raise ValueError(f"Monitor {args.monitor} unavailable; detected {len(capture.monitors)-1} monitor(s).")
            monitor = capture.monitors[args.monitor]
            while True:
                shot = np.asarray(capture.grab(monitor))
                frame = cv2.cvtColor(shot, cv2.COLOR_BGRA2BGR)
                result = pipeline.process(frame, frame_index)
                view = frame.copy()
                for track in result.tracks:
                    x, y = map(int, track["position"])
                    # Current detection rectangle is represented by the track's latest box.
                    current = pipeline.tracker.tracks.get(track["track_id"])
                    if current is None or current.missed:
                        continue
                    d = current.detection
                    color = (0, 220, 255) if track["hits"] >= 2 else (170, 170, 170)
                    cv2.rectangle(view, (d.x, d.y), (d.x+d.width, d.y+d.height), color, 2)
                    cv2.putText(view, f'#{track["track_id"]} {d.label}', (d.x, max(18,d.y-6)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1, cv2.LINE_AA)
                elapsed = max(time.perf_counter() - started, 1e-6)
                fps = (frame_index + 1) / elapsed
                mode = result.decision["action"].upper()
                lines = [
                    "AIRDROP AI AGENT | LIVE PERCEPTION",
                    f"FPS: {fps:.1f} | detections: {result.detection_count} | tracks: {len(result.tracks)}",
                    f"YOLO people: {result.yolo_observation_count} | decision: {mode}",
                    "VISUAL ONLY - no enemy identity / no game input",
                    "Q / ESC: quit"
                ]
                for i, line in enumerate(lines):
                    cv2.putText(view, line, (12, 24 + i*25), cv2.FONT_HERSHEY_SIMPLEX,
                                0.58, (40, 240, 240) if i == 0 else (245,245,245), 1, cv2.LINE_AA)
                if args.scale != 1.0:
                    view = cv2.resize(view, None, fx=args.scale, fy=args.scale, interpolation=cv2.INTER_AREA)
                cv2.imshow("AirDrop AI Agent - Live Preview", view)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27):
                    break
                frame_index += 1
    except KeyboardInterrupt:
        print("\n[INFO] Stopped by user.")
    finally:
        cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
