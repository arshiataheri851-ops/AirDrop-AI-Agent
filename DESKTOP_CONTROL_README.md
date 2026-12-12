# Desktop control mode (Windows)

This mode connects screen capture + YOLO person/head observations to Windows mouse/keyboard input. It does not use Roblox Studio or install scripts into a place.

## Run it

1. Extract the repository ZIP.
2. Double-click **RUN_AGENT_CONTROL.bat**.
3. Wait for the first-time Python packages and YOLO pose weights to install/download.
4. Focus the game window. The controller starts **DISARMED**.

Hotkeys:
- **F8** — arm/disarm input control.
- **F9** — emergency release: immediately disarm and release held keys/mouse.
- **F10** — quit.
- **Q / Esc** — quit from the preview window.

The controller follows the highest-confidence visible person, uses visible head keypoints when available, nudges mouse aim toward screen center, fires when approximately aligned, and uses a crude distance proxy (person box height) to move forward/back. It is an initial generic visual controller, not a trained game-playing policy.

## Important limits

- YOLO detects people, not enemy/friendly identity. It can aim at teammates, spectators, NPCs, or unrelated people on screen.
- It cannot read health, ammo, map state, safe zones, objective state, weapon recoil, or game-specific movement rules. It therefore cannot reliably make survival decisions, loot, reload, choose routes, or guarantee wins.
- Mouse input behavior varies by game/window mode. If the game ignores normal Windows mouse events, this controller may not work without a different supported input backend.
- Use only where you are authorized to automate. No anti-cheat bypass or game-memory manipulation is included.
- The red-marker pipeline remains diagnostic only and is not used as proof of enemy identity.
- F8 arms control only after the preview is running. Keep F9 available; moving the mouse to the top-left triggers PyAutoGUI's failsafe.
