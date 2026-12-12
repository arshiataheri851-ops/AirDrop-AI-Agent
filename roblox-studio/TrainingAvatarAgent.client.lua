--!strict
-- Autonomous avatar controller for an experience you own in Roblox Studio.
-- Install as a LocalScript in StarterPlayer > StarterPlayerScripts.
-- Only Models tagged "TrainingTarget" are eligible targets.

local Players = game:GetService("Players")
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local camera = Workspace.CurrentCamera

local CONFIG = {
    TargetTag = "TrainingTarget",
    ScanInterval = 0.08,
    MaxTargetDistance = 350,
    MaxAimAngleDegrees = 42,
    AimResponsiveness = 14,
    NormalFOV = 70,
    ScopeFOV = 28,
    ScopeDistance = 220,
    FireInterval = 0.22,
    ShotRange = 350,
    MoveSpeed = 20,
    SprintSpeed = 26,
    SlideSpeed = 38,
    SlideDuration = 0.65,
    ThreatMemorySeconds = 2.5,
    ReacquireBonus = 0.7,
}

local remote = ReplicatedStorage:WaitForChild("TrainingAgentFire") :: RemoteEvent
local character: Model? = nil
local humanoid: Humanoid? = nil
local root: BasePart? = nil
local head: BasePart? = nil

local enabled = true
local scoped = false
local lastScan = 0
local lastShot = 0
local lastSlide = 0
local slideUntil = 0
local currentTarget: Model? = nil
local lastSeen: {[Model]: {position: Vector3, time: number}} = {}
local targetInfo: {model: Model, humanoid: Humanoid, root: BasePart, head: BasePart, distance: number, score: number}? = nil

local function bindCharacter(char: Model)
    character = char
    humanoid = char:WaitForChild("Humanoid") :: Humanoid
    root = char:WaitForChild("HumanoidRootPart") :: BasePart
    head = char:FindFirstChild("Head") :: BasePart?
    humanoid.WalkSpeed = CONFIG.MoveSpeed
end

if player.Character then bindCharacter(player.Character) end
player.CharacterAdded:Connect(bindCharacter)

local function validTarget(instance: Instance)
    if not instance:IsA("Model") or not instance:IsDescendantOf(Workspace) then return nil end
    local h = instance:FindFirstChildOfClass("Humanoid")
    local r = instance:FindFirstChild("HumanoidRootPart")
    local hd = instance:FindFirstChild("Head")
    if not h or h.Health <= 0 or not r or not r:IsA("BasePart") or not hd or not hd:IsA("BasePart") then return nil end
    if root and (r.Position - root.Position).Magnitude > CONFIG.MaxTargetDistance then return nil end
    return h, r, hd
end

local function visible(part: BasePart, model: Model)
    if not camera then return false end
    local origin = camera.CFrame.Position
    local direction = part.Position - origin
    local params = RaycastParams.new()
    params.FilterType = Enum.RaycastFilterType.Exclude
    params.FilterDescendantsInstances = {character :: any}
    params.IgnoreWater = true
    local hit = Workspace:Raycast(origin, direction, params)
    return hit ~= nil and hit.Instance:IsDescendantOf(model)
end

local function acquire()
    if not root or not camera then return nil end
    local best = nil
    local now = os.clock()
    for _, model in CollectionService:GetTagged(CONFIG.TargetTag) do
        local h, r, hd = validTarget(model)
        if h and r and hd then
            local offset = hd.Position - camera.CFrame.Position
            local distance = offset.Magnitude
            local dot = math.clamp(camera.CFrame.LookVector:Dot(offset.Unit), -1, 1)
            local angle = math.deg(math.acos(dot))
            if visible(hd, model) then
                local previous = lastSeen[model]
                local motionBonus = 0
                if previous and now - previous.time < CONFIG.ThreatMemorySeconds then
                    local moved = (r.Position - previous.position).Magnitude
                    motionBonus = math.clamp(moved / 12, 0, 1.5)
                end
                local reacquire = if currentTarget == model then CONFIG.ReacquireBonus else 0
                local score = distance + angle * 0.55 - motionBonus * 8 - reacquire * 5
                lastSeen[model] = {position = r.Position, time = now}
                if not best or score < best.score then
                    best = {model = model, humanoid = h, root = r, head = hd, distance = distance, score = score}
                end
            end
        end
    end
    for model, record in lastSeen do
        if now - record.time > CONFIG.ThreatMemorySeconds then lastSeen[model] = nil end
    end
    return best
end

local function setScope(value: boolean)
    scoped = value
    if camera then
        camera.FieldOfView = if scoped then CONFIG.ScopeFOV else CONFIG.NormalFOV
    end
end

local function fire(info)
    if os.clock() - lastShot < CONFIG.FireInterval then return end
    if info.distance > CONFIG.ShotRange then return end
    lastShot = os.clock()
    remote:FireServer(info.model, info.head.Position, scoped)
end

local function moveAgent(dt: number)
    if not humanoid or not root or not camera then return end
    if os.clock() < slideUntil then
        humanoid.WalkSpeed = CONFIG.SlideSpeed
        local forward = Vector3.new(camera.CFrame.LookVector.X, 0, camera.CFrame.LookVector.Z)
        if forward.Magnitude > 0.01 then
            root.AssemblyLinearVelocity = Vector3.new(forward.Unit.X * CONFIG.SlideSpeed, root.AssemblyLinearVelocity.Y, forward.Unit.Z * CONFIG.SlideSpeed)
        end
        return
    end

    local direction = Vector3.zero
    local forward = Vector3.new(camera.CFrame.LookVector.X, 0, camera.CFrame.LookVector.Z)
    local right = Vector3.new(camera.CFrame.RightVector.X, 0, camera.CFrame.RightVector.Z)
    if forward.Magnitude > 0 then forward = forward.Unit end
    if right.Magnitude > 0 then right = right.Unit end

    local target = targetInfo
    if target then
        local delta = target.root.Position - root.Position
        local flat = Vector3.new(delta.X, 0, delta.Z)
        if flat.Magnitude > 38 then
            direction += flat.Unit
        elseif flat.Magnitude < 12 then
            direction -= flat.Unit * 0.65
        end
    end

    -- Keep a small amount of evasive lateral movement when a target is close.
    if target and target.distance < 65 then
        local side = right * (math.sin(os.clock() * 2.4) * 0.35)
        direction += side
    end

    if direction.Magnitude > 1 then direction = direction.Unit end
    humanoid.WalkSpeed = UserInputService:IsKeyDown(Enum.KeyCode.LeftShift) and CONFIG.SprintSpeed or CONFIG.MoveSpeed
    humanoid:Move(direction, false)
end

UserInputService.InputBegan:Connect(function(input, processed)
    if processed then return end
    if input.KeyCode == Enum.KeyCode.F6 then
        enabled = not enabled
        if not enabled then
            setScope(false)
            if humanoid then humanoid:Move(Vector3.zero, false) end
        end
    elseif input.KeyCode == Enum.KeyCode.C and enabled and root and os.clock() - lastSlide > 1.1 then
        lastSlide = os.clock()
        slideUntil = os.clock() + CONFIG.SlideDuration
    elseif input.KeyCode == Enum.KeyCode.Space and enabled and humanoid then
        humanoid.Jump = true
    elseif input.UserInputType == Enum.UserInputType.MouseButton2 and enabled then
        setScope(true)
    end
end)

UserInputService.InputEnded:Connect(function(input)
    if input.UserInputType == Enum.UserInputType.MouseButton2 then
        setScope(false)
    end
end)

RunService:BindToRenderStep("TrainingAvatarAgentAim", Enum.RenderPriority.Camera.Value + 1, function(dt)
    camera = Workspace.CurrentCamera
    if not enabled or not character or not humanoid or humanoid.Health <= 0 or not camera then return end
    if os.clock() - lastScan >= CONFIG.ScanInterval then
        lastScan = os.clock()
        targetInfo = acquire()
        currentTarget = if targetInfo then targetInfo.model else nil
    end

    if targetInfo and targetInfo.model.Parent then
        local aimPosition = targetInfo.head.Position
        local desired = CFrame.lookAt(camera.CFrame.Position, aimPosition)
        local alpha = 1 - math.exp(-CONFIG.AimResponsiveness * dt)
        camera.CFrame = camera.CFrame:Lerp(desired, alpha)
        fire(targetInfo)
    end
    moveAgent(dt)
end)

print("[TrainingAvatarAgent] Ready. F6 toggles autonomy; right mouse scopes while held; targets require TrainingTarget tag.")
