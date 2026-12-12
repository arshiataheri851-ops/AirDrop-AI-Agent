# Roblox Studio integration

Use only in an experience you own and control. This code is a training prototype, not a public-game automation tool and not a guarantee of invulnerability.

## Install

1. Put `TrainingAvatarAgent.server.lua` as a Script in ServerScriptService.
2. Create ReplicatedStorage/TrainingAgentModules.
3. Create ModuleScripts with exact names and paste the matching files from `modules/`:
   - MovementController, AimController, WeaponController
   - SafetyController, NavigationController, WorldState
   - IntegrationBridge, DebugDashboard
4. Put `agent_controller.lua` as a LocalScript in StarterPlayerScripts.
5. Tag your training NPC models with CollectionService tag `TrainingTarget`.
6. Optionally tag hazard BaseParts with `TrainingHazard`.
7. Press Play in Studio. F6 toggles autonomy; right mouse scopes; C slides; Space jumps.

Do not run the old `TrainingAvatarAgent.client.lua` alongside the modular controller.

## Safety and integration boundaries

- SafetyController prioritizes retreat at low health and avoids firing while retreating.
- NavigationController uses PathfindingService and recalculates paths with throttling.
- WorldState stores short-lived observations keyed by Model instances.
- IntegrationBridge is an in-process typed/advisory contract only. It does not create a network connection to Python. External observations must never authorize firing.
- DebugDashboard displays current mode, health, target and decision.
- The server validates alive state, target tag, range, line of sight and fire cooldown before applying damage.
- This remains unvalidated in a live Roblox Studio runtime. Tune pathfinding and hazard tags for your map.
