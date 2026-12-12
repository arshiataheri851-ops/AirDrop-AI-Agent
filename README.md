# AirDrop AI Agent — Vision Research

A lightweight Python computer-vision research project for offline analysis of screenshots and prerecorded video.

## Scope

This repository supports passive perception, debugging, dataset inspection, and experiments in a controlled environment. It does not automate gameplay, aim, fire, inject input, read game memory, or bypass anti-cheat systems in public third-party games.

## Current features

- Load a screenshot from disk and detect red-coloured candidate regions.
- Analyze prerecorded video frame by frame.
- Associate nearby red regions across frames using a lightweight nearest-centre tracker.
- Label regions as `moving_red_candidate`, `stationary_or_unconfirmed`, or `unconfirmed`.
- Export annotated media and machine-readable JSON.
- Treat all detections as visual candidates, not confirmed enemies.

## Requirements

- Windows 10/11
- Python 3.10+
- See requirements.txt

## Setup (Command Prompt)

    py -3 -m venv .venv
    .venv\Scripts\activate
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt

## Analyze a screenshot

    python -m src.vision_observer --image path\to\screenshot.png --out outputs

Outputs: `outputs/annotated.png` and `outputs/detections.json`.

## Analyze a prerecorded video

    python -m src.video_observer --video path\to\recording.mp4 --out outputs

Optional arguments:

- `--max-frames 500`: process at most 500 frames.
- `--motion-threshold 5`: minimum centre displacement in pixels used for the motion label.

Outputs: `outputs/annotated_video.mp4` and `outputs/report.json`.

The video observer is offline-only. It does not capture the live screen or send any keyboard/mouse events. Camera motion, occlusion, frame-rate changes, and fragmented red outlines can affect tracking quality. A moving red region is not necessarily a player or enemy.

## Tests

    python -m pytest -v

## Project layout

    src/vision_observer.py
    src/video_observer.py
    src/__init__.py
    tests/test_vision_observer.py
    tests/test_video_observer.py
    requirements.txt

## Important

The earlier experimental scripts (v12/v13, debug tools, input tests, and HUD calibration snippets) are not yet imported into this repository as their complete source files were not available to this GitHub session. Add them from their original .py files before claiming they have been repaired or regression-tested. Keep original copies unchanged in an archive/ folder when importing them.

## Status

Offline screenshot and prerecorded-video analysis baseline. It has not yet been calibrated against a labelled dataset, so the visual candidate labels require validation before being treated as reliable classifications.
