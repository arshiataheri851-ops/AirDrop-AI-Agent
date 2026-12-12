--!strict
-- Training Agent for an owned Roblox Studio experience.
-- Only engages NPC Models tagged "TrainingTarget" under Workspace.
-- This is an NPC controller, not player input automation.

local PathfindingService = game:GetService("PathfindingService")
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CONFIG = {
    AgentName = "TrainingAgent",
    SpawnCFrame = CFrame.new(0, 5, 0),

    ScanInterval = 0.20,
    MaxRange = 350,
    MoveWhenFartherThan = 45,
    StopDistance = 35,
    WalkSpeed = 24,

    FireCooldown = 0.65,
    Damage = 20,
    HeadshotMultiplier = 3,
    ShotRange = 350,

    PathRecomputeInterval = 1.0,
    WaypointTimeout = 2.5,
    AgentHealth = 1000,
}

type TargetInfo = {
    model: Model,
    humanoid: Humanoid,
    root: BasePart,
    head: BasePart,
    distance: number,
}

local function makeAgent(): Model
    local model = Instance.new("Model")
    model.Name = CONFIG.AgentName

    local humanoid = Instance.new("Humanoid")
    humanoid.MaxHealth = CONFIG.AgentHealth
    humanoid.Health = CONFIG.AgentHealth
    humanoid.WalkSpeed = CONFIG.WalkSpeed
    humanoid.Parent = model

    local root = Instance.new("Part")
    root.Name = "HumanoidRootPart"
    root.Size = Vector3.new(2, 2, 1)
    root.Transparency = 1
    root.CanCollide = false
    root.Anchored = false
    root.CFrame = CONFIG.SpawnCFrame
    root.Parent = model

    local torso = Instance.new("Part")
    torso.Name = "Torso"
    torso.Size = Vector3.new(2, 2, 1)
    torso.Color = Color3.fromRGB(40, 120, 220)
    torso.CFrame = root.CFrame
    torso.Parent = model

    local head = Instance.new("Part")
    head.Name = "Head"
    head.Shape = Enum.PartType.Ball
    head.Size = Vector3.new(1.2, 1.2, 1.2)
    head.Color = Color3.fromRGB(255, 220, 180)
    head.CFrame = root.CFrame * CFrame.new(0, 1.8, 0)
    head.Parent = model

    local weldRootTorso = Instance.new("WeldConstraint")
    weldRootTorso.Part0 = root
    weldRootTorso.Part1 = torso
    weldRootTorso.Parent = root

    local weldHead = Instance.new("WeldConstraint")
    weldHead.Part0 = torso
    weldHead.Part1 = head
    weldHead.Parent = torso

    model.PrimaryPart = root
    model.Parent = Workspace
    return model
end

local agent = makeAgent()
local agentHumanoid = agent:WaitForChild("Humanoid") :: Humanoid
local agentRoot = agent:WaitForChild("HumanoidRootPart") :: BasePart
local lastShotAt = 0
local lastPathAt = 0
local currentTarget: Model? = nil

local function getTargetInfo(model: Instance): TargetInfo?
    if not model:IsA("Model") or not model:IsDescendantOf(Workspace) then
        return nil
    end
    if model == agent then
        return nil
    end

    local humanoid = model:FindFirstChildOfClass("Humanoid")
    local root = model:FindFirstChild("HumanoidRootPart")
    local head = model:FindFirstChild("Head")

    if not humanoid or humanoid.Health <= 0 then return nil end
    if not root or not root:IsA("BasePart") then return nil end
    if not head or not head:IsA("BasePart") then return nil end

    local distance = (root.Position - agentRoot.Position).Magnitude
    if distance > CONFIG.MaxRange then return nil end

    return {
        model = model,
        humanoid = humanoid,
        root = root,
        head = head,
        distance = distance,
    }
end

local function hasLineOfSight(target: TargetInfo): boolean
    local origin = agentRoot.Position + Vector3.new(0, 1.5, 0)
    local direction = target.head.Position - origin
    local params = RaycastParams.new()
    params.FilterType = Enum.RaycastFilterType.Exclude
    params.FilterDescendantsInstances = { agent }
    params.IgnoreWater = true

    local result = Workspace:Raycast(origin, direction, params)
    return result ~= nil and result.Instance:IsDescendantOf(target.model)
end

local function acquireTarget(): TargetInfo?
    local best: TargetInfo? = nil
    for _, instance in CollectionService:GetTagged("TrainingTarget") do
        local info = getTargetInfo(instance)
        if info and hasLineOfSight(info) then
            if not best or info.distance < best.distance then
                best = info
            end
        end
    end
    return best
end

local function moveToward(target: TargetInfo)
    if target.distance <= CONFIG.MoveWhenFartherThan then
        agentHumanoid:MoveTo(agentRoot.Position)
        return
    end
    if os.clock() - lastPathAt < CONFIG.PathRecomputeInterval then
        return
    end
    lastPathAt = os.clock()

    local path = PathfindingService:CreatePath({
        AgentRadius = 2,
        AgentHeight = 5,
        AgentCanJump = true,
        WaypointSpacing = 5,
    })

    local ok = pcall(function()
        path:ComputeAsync(agentRoot.Position, target.root.Position)
    end)
    if not ok or path.Status ~= Enum.PathStatus.Success then
        agentHumanoid:MoveTo(target.root.Position)
        return
    end

    local waypoints = path:GetWaypoints()
    local waypoint = waypoints[2]
    if waypoint then
        if waypoint.Action == Enum.PathWaypointAction.Jump then
            agentHumanoid.Jump = true
        end
        agentHumanoid:MoveTo(waypoint.Position)
    end
end

local function faceTarget(target: TargetInfo)
    local lookAt = Vector3.new(target.head.Position.X, agentRoot.Position.Y, target.head.Position.Z)
    if (lookAt - agentRoot.Position).Magnitude > 0.1 then
        agentRoot.CFrame = CFrame.lookAt(agentRoot.Position, lookAt)
    end
end

local function fireAtTarget(target: TargetInfo)
    if os.clock() - lastShotAt < CONFIG.FireCooldown then return end
    if target.distance > CONFIG.ShotRange or not hasLineOfSight(target) then return end
    lastShotAt = os.clock()

    local origin = agentRoot.Position + Vector3.new(0, 1.5, 0)
    local direction = (target.head.Position - origin).Unit * CONFIG.ShotRange
    local params = RaycastParams.new()
    params.FilterType = Enum.RaycastFilterType.Exclude
    params.FilterDescendantsInstances = { agent }
    params.IgnoreWater = true

    local result = Workspace:Raycast(origin, direction, params)
    if not result or not result.Instance:IsDescendantOf(target.model) then
        return
    end

    local hitPart = result.Instance
    local multiplier = if hitPart.Name == "Head" then CONFIG.HeadshotMultiplier else 1
    target.humanoid:TakeDamage(CONFIG.Damage * multiplier)

    -- Visible tracer for the controlled training place.
    local distance = (result.Position - origin).Magnitude
    local tracer = Instance.new("Part")
    tracer.Name = "TrainingShotVisual"
    tracer.Anchored = true
    tracer.CanCollide = false
    tracer.CanQuery = false
    tracer.Material = Enum.Material.Neon
    tracer.Color = Color3.fromRGB(255, 220, 80)
    tracer.Size = Vector3.new(0.06, 0.06, distance)
    tracer.CFrame = CFrame.lookAt(origin, result.Position) * CFrame.new(0, 0, -distance / 2)
    tracer.Parent = Workspace
    game:GetService("Debris"):AddItem(tracer, 0.08)
end

local function step()
    if agentHumanoid.Health <= 0 then return end
    local target = acquireTarget()
    if not target then
        currentTarget = nil
        agentHumanoid:MoveTo(agentRoot.Position)
        return
    end

    currentTarget = target.model
    moveToward(target)
    faceTarget(target)
    fireAtTarget(target)
end

task.spawn(function()
    while agent.Parent and agentHumanoid.Health > 0 do
        step()
        task.wait(CONFIG.ScanInterval)
    end
end)

print("[TrainingAgent] Ready. Only tagged TrainingTarget NPCs are eligible.")
