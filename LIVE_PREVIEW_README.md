# Live Preview Quick Start (Windows)

1. Extract the project ZIP into a normal folder (not inside the ZIP).
2. Double-click **RUN_AGENT.bat**.
3. Keep your Roblox Studio test window visible. The preview captures monitor 1.
4. A window opens with visual detections, track IDs, FPS and the current observation decision.
5. Press **Q** or **Esc** while the preview window is focused to stop.

Optional YOLO mode (larger install; first run may download model weights):
```powershell
.venv\Scripts\python.exe -m pip install -r requirements-yolo.txt
.venv\Scripts\python.exe run_agent.py --yolo
```

This live preview reads screen pixels and draws diagnostic overlays only. It does NOT press keys, move the mouse, aim, fire, or connect to Roblox Studio's internal Team/AgentRelation data. YOLO recognizes visual people; it cannot infer friend/enemy allegiance. The Roblox Lua controller remains a separate Studio-side component and must be installed as described in roblox-studio/README.md.

If the screen capture is black, run Studio in windowed mode and ensure the preview app has permission to capture the display. Close the preview with Q before changing display settings.
