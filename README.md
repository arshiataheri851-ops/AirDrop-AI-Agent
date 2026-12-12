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
- `src/agent_pipeline.py` — connects red-candidate analysis, optional YOLO person observations, camera compensation and Kalman tracking for caller-supplied frames.
- `src/yolo_detector.py` — optional Ultralytics pose adapter for person boxes and visible head keypoints; never determines team/enemy identity. Install with `python -m pip install -r requirements-yolo.txt`.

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
3. Inside it, create **all nine** ModuleScripts with these exact names and paste the corresponding source:
   - `MovementController` ← `movement_controller.lua`
   - `AimController` ← `aim_controller.lua`
   - `WeaponController` ← `weapon_controller.lua`
   - `SafetyController` ← `safety_controller.lua`
   - `NavigationController` ← `navigation_controller.lua`
   - `WorldState` ← `world_state.lua`
   - `IntegrationBridge` ← `integration_bridge.lua`
   - `DebugDashboard` ← `debug_dashboard.lua`
   - `TargetIdentity` ← `target_identity.lua`
   The ModuleScript instance names are case-sensitive and must match exactly; the source filenames are snake_case.
4. Place `agent_controller.lua` as a LocalScript in **StarterPlayer > StarterPlayerScripts**.
5. Tag each NPC Model with `TrainingTarget` and set `AgentRelation` to `Enemy` (or a string `Team` attribute different from the player's Team). Each needs a living Humanoid, HumanoidRootPart, and Head. Unknown metadata is rejected.
6. Optionally tag hazard BaseParts with `TrainingHazard` to enable the retreat/evade behavior.
7. Press Play in your own Studio experience. F6 toggles autonomy; hold right mouse to scope; C slides; Space jumps. The server script creates `TrainingAgentFire` automatically.

Do not run the old monolithic client LocalScript at the same time as the modular controller, because they would compete for camera and movement control.

## Optional YOLO person/head detection

Install separately to keep the base project lightweight:

    python -m pip install -r requirements-yolo.txt

The pose adapter reads person bounding boxes and, when available, visible COCO head keypoints. Generic pretrained weights cannot infer team allegiance; Roblox metadata remains authoritative. See [Ultralytics prediction docs](https://docs.ultralytics.com/modes/predict).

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
- Roblox target acquisition uses explicit NPC identity metadata, tagged Models and raycasts; YOLO observations remain visual-only and are not linked to live Roblox identity without a separate authenticated bridge.
- The Lua controller is an initial controlled-place implementation. It must be tested in Roblox Studio with tagged training NPCs; this repository cannot certify runtime behavior without a Studio play test.
- Navigation uses PathfindingService when available and falls back to Humanoid:MoveTo while a path is pending or unavailable. It is not a full tactical planner.
- The scope is a camera FOV zoom, not a weapon-specific scope overlay.
- These scripts are not for automating public Roblox matches or bypassing anti-cheat systems.

## Existing project history

The earlier experimental scripts (v12/v13, debug tools, input tests, and HUD calibration snippets) are not yet imported into this repository as their complete source files were not available. Keep originals archived unchanged when importing them.
