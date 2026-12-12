"""Offline multi-frame red-region observer.

This module analyzes a prerecorded video only. It does not capture the screen,
send inputs, control a game, or identify a detected region as an enemy.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np


@dataclass
class Region:
    x: int
    y: int
    width: int
    height: int
    area: float
    center_x: float
    center_y: float


@dataclass
class Track:
    track_id: int
    first_frame: int
    last_frame: int
    positions: list[tuple[float, float]]
    last_region: Region

    @property
    def displacement(self) -> float:
        if len(self.positions) < 2:
            return 0.0
        x0, y0 = self.positions[0]
        x1, y1 = self.positions[-1]
        return float(np.hypot(x1 - x0, y1 - y0))


def red_regions(
    frame_bgr: np.ndarray,
    min_area: int = 12,
    max_static_area: int = 18000,
) -> list[Region]:
    """Return red connected regions in one BGR video frame."""
    if not isinstance(frame_bgr, np.ndarray) or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
        raise ValueError("frame must be a BGR image with shape (height, width, 3)")
    if min_area <= 0 or max_static_area < min_area:
        raise ValueError("area thresholds must be positive and ordered")

    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    low1 = np.array([0, 75, 65], dtype=np.uint8)
    high1 = np.array([12, 255, 255], dtype=np.uint8)
    low2 = np.array([168, 75, 65], dtype=np.uint8)
    high2 = np.array([180, 255, 255], dtype=np.uint8)
    mask = cv2.bitwise_or(
        cv2.inRange(hsv, low1, high1),
        cv2.inRange(hsv, low2, high2),
    )
    mask = cv2.morphologyEx(
        mask, cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)),
    )
    count, labels, stats, centers = cv2.connectedComponentsWithStats(mask, 8)
    found: list[Region] = []
    for idx in range(1, count):
        x, y, width, height, area = (int(v) for v in stats[idx])
        if area < min_area or area > max_static_area:
            continue
        cx, cy = centers[idx]
        found.append(Region(x, y, width, height, float(area), float(cx), float(cy)))
    return found


def update_tracks(
    tracks: list[Track],
    regions: list[Region],
    frame_index: int,
    next_id: int,
    max_match_distance: float = 65.0,
    history_size: int = 8,
) -> tuple[list[Track], int]:
    """Greedy nearest-centre association for short offline clips."""
    unmatched = set(range(len(regions)))
    updated: list[Track] = []

    for track in tracks:
        best_idx = None
        best_distance = max_match_distance
        px, py = track.positions[-1]
        for idx in unmatched:
            region = regions[idx]
            distance = float(np.hypot(region.center_x - px, region.center_y - py))
            if distance < best_distance:
                best_idx, best_distance = idx, distance
        if best_idx is None:
            continue
        region = regions[best_idx]
        unmatched.remove(best_idx)
        positions = (track.positions + [(region.center_x, region.center_y)])[-history_size:]
        updated.append(Track(
            track_id=track.track_id,
            first_frame=track.first_frame,
            last_frame=frame_index,
            positions=positions,
            last_region=region,
        ))

    for idx in unmatched:
        region = regions[idx]
        updated.append(Track(
            track_id=next_id,
            first_frame=frame_index,
            last_frame=frame_index,
            positions=[(region.center_x, region.center_y)],
            last_region=region,
        ))
        next_id += 1
    return updated, next_id


def classify_track(track: Track, motion_threshold_px: float = 5.0) -> str:
    """Classify visual motion only; never infer enemy identity."""
    if len(track.positions) < 3:
        return "unconfirmed"
    if track.displacement >= motion_threshold_px:
        return "moving_red_candidate"
    return "stationary_or_unconfirmed"


def analyze_video(
    video_path: Path,
    output_dir: Path,
    max_frames: int | None = None,
    motion_threshold_px: float = 5.0,
) -> dict[str, Any]:
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise FileNotFoundError(f"Could not open video: {video_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if fps <= 0:
        fps = 20.0

    output_video = output_dir / "annotated_video.mp4"
    writer = cv2.VideoWriter(
        str(output_video),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )
    if not writer.isOpened():
        capture.release()
        raise OSError("Could not create annotated_video.mp4")

    tracks: list[Track] = []
    next_id = 1
    frame_index = 0
    records: list[dict[str, Any]] = []
    try:
        while max_frames is None or frame_index < max_frames:
            ok, frame = capture.read()
            if not ok:
                break
            regions = red_regions(frame)
            tracks, next_id = update_tracks(tracks, regions, frame_index, next_id)

            frame_tracks = []
            for track in tracks:
                if track.last_frame != frame_index:
                    continue
                label = classify_track(track, motion_threshold_px)
                region = track.last_region
                color = (0, 220, 255) if label == "moving_red_candidate" else (180, 180, 180)
                cv2.rectangle(
                    frame,
                    (region.x, region.y),
                    (region.x + region.width, region.y + region.height),
                    color,
                    2,
                )
                cv2.putText(
                    frame,
                    f"#{track.track_id} {label}",
                    (region.x, max(16, region.y - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42,
                    color,
                    1,
                    cv2.LINE_AA,
                )
                frame_tracks.append({
                    "track_id": track.track_id,
                    "label": label,
                    "displacement_px": round(track.displacement, 2),
                    "region": asdict(region),
                })

            records.append({"frame": frame_index, "regions": frame_tracks})
            writer.write(frame)
            frame_index += 1
    finally:
        capture.release()
        writer.release()

    report = {
        "video": str(video_path),
        "frames_processed": frame_index,
        "fps": fps,
        "frame_size": [width, height],
        "note": "Visual motion labels are not enemy identification.",
        "frames": records,
    }
    (output_dir / "report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze a prerecorded video offline")
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--max-frames", type=int, default=None)
    parser.add_argument("--motion-threshold", type=float, default=5.0)
    args = parser.parse_args()
    report = analyze_video(args.video, args.out, args.max_frames, args.motion_threshold)
    print(f"Processed {report['frames_processed']} frame(s).")
    print(f"Annotated video: {args.out / 'annotated_video.mp4'}")
    print(f"JSON report: {args.out / 'report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
