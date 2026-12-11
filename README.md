# AirDrop AI Agent — Vision Research

A lightweight Python computer-vision research project for offline analysis of screenshots and recorded frames.

## Scope

This repository is for passive perception, debugging, dataset inspection, and experiments in a controlled environment. It does not automate gameplay, aim, fire, inject input, read game memory, or bypass anti-cheat systems in public third-party games.

## Current baseline

- Load a screenshot from disk.
- Detect red-coloured candidate UI regions using OpenCV.
- Export an annotated image and machine-readable JSON.
- Keep thresholds configurable and report detections as uncertain candidates, not confirmed enemies.

## Requirements

- Windows 10/11
- Python 3.10+
- See requirements.txt

## Setup (PowerShell)

    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt

## Analyze a screenshot

    python -m src.vision_observer --image path\to\screenshot.png --out outputs

Outputs: outputs/annotated.png and outputs/detections.json

## Tests

    python -m unittest discover -s tests -v

## Project layout

    src/vision_observer.py
    src/__init__.py
    tests/test_vision_observer.py
    requirements.txt

## Important

The earlier experimental scripts (v12/v13, debug tools, input tests, and HUD calibration snippets) are not yet imported into this repository as their complete source files were not available to this GitHub session. Add them from their original .py files before claiming they have been repaired or regression-tested. Keep original copies unchanged in an archive/ folder when importing them.

## Status

Initial safe, offline vision baseline. Not yet validated against a labelled AirDrop Arena dataset; detection thresholds must be calibrated using representative screenshots.
