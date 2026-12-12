-- LocalScript: StarterPlayerScripts.TrainingAgentController
-- Requires ModuleScripts named MovementController, AimController, WeaponController
-- inside ReplicatedStorage.TrainingAgentModules.
-- Use only in an experience you own and control in Roblox Studio.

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
local remote = ReplicatedStorage:WaitForChild("TrainingAgentFire")

local CONFIG = {
    targetTag = "TrainingTarget", scanInterval = 0.08, maxDistance = 350,
    maxShotRange = 350, aimResponsiveness = 14, normalFov = 70, scopeFov = 28,
    fireInterval = 0.22, walkSpeed = 20, slideSpeed = 38,
    slideDuration = 0.65, slideCooldown = 1.1, preferredDistance = 32,
    minAimAngle = 55,
}
local function camera() return Workspace.CurrentCamera end
local character, humanoid, root
local movement, aim, weapon
local enabled, lastScan, target = true, 0, nil

local function bind(char)
    character = char
    humanoid = char:WaitForChild("Humanoid")
    root = char:WaitForChild("HumanoidRootPart")
    movement = MovementController.new(humanoid, root, camera, CONFIG)
    aim = AimController.new(camera, CONFIG)
    weapon = WeaponController.new(remote, CONFIG)
end
if player.Character then bind(player.Character) end
player.CharacterAdded:Connect(bind)

local function acquire()
    if not root or not camera() then return nil end
    local best, bestScore = nil, math.huge
    for _, model in CollectionService:GetTagged(CONFIG.targetTag) do
        if model:IsA("Model") and model:IsDescendantOf(Workspace) then
            local h = model:FindFirstChildOfClass("Humanoid")
            local r = model:FindFirstChild("HumanoidRootPart")
            local head = model:FindFirstChild("Head")
            if h and h.Health > 0 and r and r:IsA("BasePart") and head and head:IsA("BasePart") then
                local distance = (r.Position - root.Position).Magnitude
                if distance <= CONFIG.maxDistance then
                    local cam = camera()
                    local offset = head.Position - cam.CFrame.Position
                    local angle = math.deg(math.acos(math.clamp(cam.CFrame.LookVector:Dot(offset.Unit), -1, 1)))
                    local params = RaycastParams.new()
                    params.FilterType = Enum.RaycastFilterType.Exclude
                    params.FilterDescendantsInstances = {character}
                    local hit = Workspace:Raycast(cam.CFrame.Position, offset, params)
                    if angle <= CONFIG.minAimAngle and hit and hit.Instance:IsDescendantOf(model) then
                        local score = distance + angle * 0.5
                        if score < bestScore then
                            bestScore = score
                            best = {model = model, humanoid = h, root = r, head = head, distance = distance}
                        end
                    end
                end
            end
        end
    end
    return best
end

UserInputService.InputBegan:Connect(function(input, processed)
    if processed then return end
    if input.KeyCode == Enum.KeyCode.F6 then
        enabled = not enabled
        if not enabled and aim then aim:setScope(false) end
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
    if not enabled or not humanoid or humanoid.Health <= 0 then return end
    local now = os.clock()
    if now - lastScan >= CONFIG.scanInterval then
        lastScan = now
        target = acquire()
    end
    if aim then aim:step(target, dt) end
    if movement then movement:step(now, target) end
    if weapon and target then weapon:fire(target, now, aim and aim.scoped) end
end)

print("[TrainingAgentController] Modular avatar controller initialized.")
