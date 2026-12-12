# Roblox Studio FPS Training Agent

This project contains two experimental agent modes for a Roblox Studio experience that you own and control:

1. **Autonomous player-avatar controller** — controls the local player's character and camera.
2. **Server-side NPC controller** — a separate prototype NPC agent.

The avatar controller is the intended mode for camera aiming, scope zoom, movement, and firing. It only considers NPC models tagged with the CollectionService tag `TrainingTarget`.

## Avatar controller setup

1. In **ReplicatedStorage**, no manual RemoteEvent is required; the server script creates `TrainingAgentFire`.
2. Put `TrainingAvatarAgent.server.lua` as a normal **Script** under **ServerScriptService**.
3. Put `TrainingAvatarAgent.client.lua` as a **LocalScript** under **StarterPlayer > StarterPlayerScripts**.
4. Tag each NPC training dummy Model with CollectionService tag `TrainingTarget`. Each target must contain a living `Humanoid`, a `HumanoidRootPart`, and a BasePart named `Head`.
5. Press **Play** in your own Studio experience.

### Avatar controls

- **F6** — toggle autonomous control on/off.
- **Right mouse button (hold)** — scope zoom; release to return to normal field of view.
- **Left Shift (hold)** — sprint speed.
- **C** — short forward slide.
- **Space** — jump.
- While enabled, the agent scans tagged targets, checks line of sight, prioritizes a visible target, turns the camera toward its head, and requests a shot. It also moves toward or away from the selected target based on distance.

### Current behavior and limitations

- Target acquisition is based on explicit `TrainingTarget` tags, distance, camera-angle cone, and raycast line of sight. It does not yet visually interpret arbitrary red outlines or red markers in pixels.
- A short position history adds a basic movement/reacquisition preference. This is heuristic target selection, not a trained machine-learning model.
- Movement is a first-pass steering controller, not full obstacle-aware path planning. Complex maps may need a navigation upgrade.
- The scope is implemented by changing camera FieldOfView. A weapon-specific scope overlay/animation is not included.
- The server validates range, target tag, line of sight, and fire cooldown before applying damage. It applies a headshot multiplier when the ray actually hits a part named `Head`.
- This is an experimental code scaffold and has **not yet been run or validated in Roblox Studio**.

## Legacy NPC mode

`TrainingAgent.server.lua` creates a separate server-side NPC agent. It is not required for the player-avatar controller. Use it only if you specifically want to test the NPC prototype.

## Safety and scope

These scripts are intended for an experience you own and control in Roblox Studio. They are not designed to automate public Roblox matches, control another creator's experience, or bypass anti-cheat systems.
