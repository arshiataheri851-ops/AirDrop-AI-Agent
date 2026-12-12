-- LocalScript: StarterPlayerScripts.TrainingAgentController
-- Owned Roblox Studio training experience only. Survival-first modular controller.
local Players = game:GetService("Players")
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local modules = ReplicatedStorage:WaitForChild("TrainingAgentModules")
local MovementController = require(modules:WaitForChild("MovementController"))
local AimController = require(modules:WaitForChild("AimController"))
local WeaponController = require(modules:WaitForChild("WeaponController"))
local SafetyController = require(modules:WaitForChild("SafetyController"))
local NavigationController = require(modules:WaitForChild("NavigationController"))
local WorldState = require(modules:WaitForChild("WorldState"))
local IntegrationBridge = require(modules:WaitForChild("IntegrationBridge"))
local DebugDashboard = require(modules:WaitForChild("DebugDashboard"))
local TargetIdentity = require(modules:WaitForChild("TargetIdentity"))
local remote = ReplicatedStorage:WaitForChild("TrainingAgentFire")

local CONFIG = {
    targetTag="TrainingTarget", hazardTag="TrainingHazard",
    scanInterval=0.08, maxDistance=350, maxShotRange=350,
    aimResponsiveness=18, normalFov=70, scopeFov=28, fireInterval=0.22,
    walkSpeed=20, slideSpeed=38, slideDuration=0.65, slideCooldown=1.1,
    preferredDistance=32, minAimAngle=180, memorySeconds=2.5,
    criticalHealthRatio=0.20, lowHealthRatio=0.45, retreatSeconds=1.4,
    evadeSeconds=0.8, hazardDistance=12, retreatDistance=45,
    repathInterval=0.7, repathDistance=9, maxExternalAge=0.5,
}
local function camera() return Workspace.CurrentCamera end
local character, humanoid, root
local movement, aim, weapon, safety, navigation, world, bridge, dashboard
local enabled, lastScan, target = true, 0, nil
local currentMode = "STARTING"

local function nearestHazardDistance()
    if not root then return nil end
    local nearest = math.huge
    for _, hazard in ipairs(CollectionService:GetTagged(CONFIG.hazardTag)) do
        if hazard:IsA("BasePart") and hazard:IsDescendantOf(Workspace) then
            nearest = math.min(nearest, (hazard.Position - root.Position).Magnitude)
        end
    end
    return nearest < math.huge and nearest or nil
end

local function acquire()
    if not root or not camera() then return nil, {} end
    local best, bestScore, visible = nil, math.huge, {}
    for _, model in ipairs(CollectionService:GetTagged(CONFIG.targetTag)) do
        if model:IsA("Model") and model:IsDescendantOf(Workspace) and TargetIdentity.isEnemy(model, player) then
            local h = model:FindFirstChildOfClass("Humanoid")
            local r, head = model:FindFirstChild("HumanoidRootPart"), model:FindFirstChild("Head")
            if h and h.Health > 0 and r and r:IsA("BasePart") and head and head:IsA("BasePart") then
                local distance = (r.Position - root.Position).Magnitude
                if distance <= CONFIG.maxDistance then
                    local cam = camera()
                    local offset = head.Position - cam.CFrame.Position
                    local angle = 180
                    if offset.Magnitude > 0.01 then
                        angle = math.deg(math.acos(math.clamp(cam.CFrame.LookVector:Dot(offset.Unit), -1, 1)))
                    end
                    local params = RaycastParams.new()
                    params.FilterType = Enum.RaycastFilterType.Exclude
                    params.FilterDescendantsInstances = {character}
                    local hit = Workspace:Raycast(cam.CFrame.Position, offset, params)
                    if hit and hit.Instance:IsDescendantOf(model) then
                        local candidate = {model=model, humanoid=h, root=r, head=head, distance=distance, angle=angle}
                        table.insert(visible, candidate)
                        local score = distance + angle * 0.18 + (h.Health / math.max(h.MaxHealth, 1)) * 4
                        if score < bestScore then bestScore, best = score, candidate end
                    end
                end
            end
        end
    end
    return best, visible
end

local function bind(char)
    character = char
    humanoid = char:WaitForChild("Humanoid")
    root = char:WaitForChild("HumanoidRootPart")
    movement = MovementController.new(humanoid, root, camera, CONFIG)
    aim = AimController.new(camera, CONFIG)
    weapon = WeaponController.new(remote, CONFIG)
    safety = SafetyController.new(CONFIG)
    navigation = NavigationController.new(humanoid, root, CONFIG)
    world = WorldState.new(CONFIG)
    bridge = IntegrationBridge.new(CONFIG)
    if dashboard then dashboard:destroy() end
    dashboard = DebugDashboard.new(player)
    target = nil
end
if player.Character then bind(player.Character) end
player.CharacterAdded:Connect(bind)

UserInputService.InputBegan:Connect(function(input, processed)
    if processed then return end
    if input.KeyCode == Enum.KeyCode.F6 then
        enabled = not enabled
        if not enabled and aim then aim:setScope(false) end
        if not enabled and navigation then navigation:stop() end
    elseif input.KeyCode == Enum.KeyCode.C and enabled and movement then
        movement:slide(os.clock())
    elseif input.KeyCode == Enum.KeyCode.Space and enabled and movement then
        movement:jump()
    elseif input.UserInputType == Enum.UserInputType.MouseButton2 and enabled and aim then
        aim:setScope(true)
    end
end)
UserInputService.InputEnded:Connect(function(input)
    if input.UserInputType == Enum.UserInputType.MouseButton2 and aim then aim:setScope(false) end
end)

RunService:BindToRenderStep("TrainingAgentController", Enum.RenderPriority.Camera.Value + 1, function(dt)
    if not enabled or not humanoid or humanoid.Health <= 0 or not root then return end
    local now = os.clock()
    if now - lastScan >= CONFIG.scanInterval then
        lastScan = now
        local visible
        target, visible = acquire()
        world:update(visible, now)
    end
    local hazardDistance = nearestHazardDistance()
    local status = safety:evaluate(humanoid, root, target, now, hazardDistance)
    currentMode = status.mode

    if status.retreat then
        local threatPosition = target and target.root.Position or
            (root.Position + root.CFrame.LookVector * 10)
        local retreatPoint = safety:retreatPosition(root, threatPosition, CONFIG.retreatDistance)
        navigation:step(retreatPoint, now)
        if aim then aim:step(nil, dt) end
    else
        if target and target.root.Parent then
            local delta = target.root.Position - root.Position
            local flat = Vector3.new(delta.X, 0, delta.Z)
            local desired = target.root.Position
            if flat.Magnitude > 0.1 then
                desired = target.root.Position - flat.Unit * CONFIG.preferredDistance
            end
            navigation:step(desired, now)
        else
            navigation:stop()
            if movement then movement:step(now, nil) end
        end
        if aim then aim:step(target, dt) end
        if weapon and target and status.allowFire then weapon:fire(target, now, aim and aim.scoped) end
    end

    local snapshot = bridge:publish({mode=currentMode, health=humanoid.Health,
        targetId=target and target.model:GetFullName() or nil,
        targetDistance=target and target.distance or nil,
        decision=status.reason})
    if dashboard then dashboard:update({mode=currentMode,
        healthRatio=humanoid.Health / math.max(humanoid.MaxHealth, 1),
        targetId=target and target.model.Name or nil,
        distance=target and target.distance or nil, decision=status.reason}) end
end)

print("[TrainingAgentController] Survival-first modular controller initialized.")
