# AirDrop AI Agent — Modular Research Project

A modular computer-vision and decision research project, plus a separate Roblox Studio controller for an experience you own and control.

## Architecture

### Python: offline perception and analysis

The Python modules process saved screenshots or prerecorded video frames. They do not capture the live screen, send keyboard/mouse events, or control a game.

- `src/vision.py` — red visual candidate detection (not enemy identification).
- `src/tracker.py` — multi-object association, stable IDs, short position history, and brief dropout tolerance.
- `src/threat_analyzer.py` — heuristic ranking using motion, confidence, screen centrality, and recency.
- `src/decision_engine.py` — selects only moving visual candidates above configurable thresholds; otherwise returns observe.
- `src/telemetry.py` — append-only JSONL event logging.
- `src/agent_pipeline.py` — connects the above modules for each caller-supplied frame.

Existing `src/vision_observer.py` and `src/video_observer.py` remain available for standalone screenshot/video reports.

### Roblox Studio: owned-place avatar controller

The Lua scripts are intended only for a Roblox Studio experience you own and control. They use Models explicitly tagged `TrainingTarget`.

- `roblox-studio/agent_controller.lua` — LocalScript entry point coordinating target acquisition and modules.
- `roblox-studio/modules/movement_controller.lua` — approach/maintain-distance movement, sprint-ready speed configuration, jump, and slide.
- `roblox-studio/modules/aim_controller.lua` — camera aiming and hold-to-scope field-of-view control.
- `roblox-studio/modules/weapon_controller.lua` — fire cooldown and server RemoteEvent request.
- `roblox-studio/TrainingAvatarAgent.server.lua` — server-side range, line-of-sight, target-tag, and cooldown validation before damage.
- `roblox-studio/TrainingAvatarAgent.client.lua` — earlier monolithic prototype; do not run it alongside the modular `agent_controller.lua`.

#### Studio installation

1. Place `TrainingAvatarAgent.server.lua` as a Script in **ServerScriptService**.
2. In **ReplicatedStorage**, create a Folder named `TrainingAgentModules`.
3. Inside it, create three ModuleScripts named exactly `MovementController`, `AimController`, and `WeaponController`. Paste the matching source files from `roblox-studio/modules/`.
4. Place `agent_controller.lua` as a LocalScript in **StarterPlayer > StarterPlayerScripts**.
5. Tag each training NPC Model with CollectionService tag `TrainingTarget`. Each must contain a living Humanoid, HumanoidRootPart, and Head.
6. Press Play in your own Studio experience. F6 toggles autonomy; hold right mouse to scope; C slides; Space jumps.

Do not run the old monolithic client LocalScript at the same time as the modular controller, because they would compete for camera and movement control.

## Install Python dependencies

    py -3 -m venv .venv
    .venv\\Scripts\\activate
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt

## Analyze a screenshot

    python -m src.vision_observer --image path\\to\\screenshot.png --out outputs

## Analyze a prerecorded video

    python -m src.video_observer --video path\\to\\recording.mp4 --out outputs

## Run tests

    python -m pytest -v

## Important limitations

- Red pixels are visual candidates, not confirmed enemies. Motion helps reject stationary regions but camera movement, occlusion, UI effects, and fragmented outlines can still cause false detections.
- Python offline analysis and Roblox Lua control are separate pipelines; the offline Python model is not currently connected to the live Roblox client.
- Roblox target acquisition currently uses tagged NPC models and raycasts, not arbitrary red-marker visual recognition.
- The Lua controller is an initial controlled-place implementation and has not yet been executed or validated in Roblox Studio. The server validates the shot ray and applies damage only to tagged training NPCs.
- Movement is basic steering, not full obstacle-aware pathfinding. The scope is a camera FOV zoom, not a weapon-specific scope overlay.
- These scripts are not for automating public Roblox matches or bypassing anti-cheat systems.

## Existing project history

The earlier experimental scripts (v12/v13, debug tools, input tests, and HUD calibration snippets) are not yet imported into this repository as their complete source files were not available. Keep originals archived unchanged when importing them.
