# Roblox Studio Controlled FPS Agent

This folder contains a training agent for a Roblox Studio experience you own and control. It is designed to interact only with NPC training targets tagged `TrainingTarget`. It does not read or control another Roblox experience.

## Studio setup

1. Create a new Baseplate experience in Roblox Studio.
2. In **ServerScriptService**, create a Script named `TrainingAgent.server.lua` and paste the contents of `TrainingAgent.server.lua`.
3. In **Workspace**, create a folder named `TrainingTargets`.
4. Put your own NPC dummy models in that folder. Each model must have a `Humanoid`, a `HumanoidRootPart`, and a BasePart named `Head`.
5. Add the CollectionService tag `TrainingTarget` to each dummy model (Model tag).
6. Ensure each dummy has `Humanoid` and `Head` parts. The script creates no targets and will only consider tagged models inside Workspace.
7. Press **Play**. The server-side agent spawns as an NPC and scans for tagged targets.

## What it demonstrates

- Perception: tagged target discovery and head/root part lookup.
- World awareness: distance and line-of-sight checks using raycasts.
- Decision: nearest visible target selection with a configurable scan interval.
- Action in this owned test place: pathfinding movement, facing, and server-side simulated hitscan fire.
- Headshot mechanic: ray hit on the target's Head applies a configurable damage multiplier.

## Configuration

Edit the CONFIG table in the script. It includes scan interval, range, movement speed, fire cooldown, damage, headshot multiplier, and pathfinding parameters.

## Safety and scope

This is a server-side NPC inside your own Roblox Studio place. It only targets Models tagged `TrainingTarget` under Workspace. It does not automate a player's mouse/keyboard, interact with public Roblox games, or bypass anti-cheat.

## Troubleshooting

- If the agent does not find a target, confirm the Model has the `TrainingTarget` tag and is under Workspace.
- If pathfinding fails, make sure the map has navigable floor geometry and the dummy has a valid HumanoidRootPart.
- For a first test, place one dummy 25–40 studs in front of the spawn point.
