--!strict
-- Server-authoritative hit validation for the owned Studio training place.
-- Install as a Script in ServerScriptService.
-- Damage is applied only to NPC Models tagged "TrainingTarget".

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local REMOTE_NAME = "TrainingAgentFire"
local MAX_RANGE = 350
local BASE_DAMAGE = 20
local HEADSHOT_MULTIPLIER = 3
local FIRE_COOLDOWN = 0.20

local remote = ReplicatedStorage:FindFirstChild(REMOTE_NAME) :: RemoteEvent?
if not remote then
    remote = Instance.new("RemoteEvent")
    remote.Name = REMOTE_NAME
    remote.Parent = ReplicatedStorage
end

local lastFire: {[Player]: number} = {}

remote.OnServerEvent:Connect(function(player, targetModel, claimedAimPosition, scoped)
    if typeof(targetModel) ~= "Instance" or not targetModel:IsA("Model") then return end
    if not CollectionService:HasTag(targetModel, "TrainingTarget") then return end
    if not targetModel:IsDescendantOf(Workspace) then return end

    local now = os.clock()
    if now - (lastFire[player] or 0) < FIRE_COOLDOWN then return end
    lastFire[player] = now

    local character = player.Character
    if not character then return end
    local shooterRoot = character:FindFirstChild("HumanoidRootPart")
    local shooterHead = character:FindFirstChild("Head")
    local targetHumanoid = targetModel:FindFirstChildOfClass("Humanoid")
    local targetHead = targetModel:FindFirstChild("Head")
    if not shooterRoot or not shooterRoot:IsA("BasePart") or not shooterHead or not shooterHead:IsA("BasePart") then return end
    if not targetHumanoid or targetHumanoid.Health <= 0 or not targetHead or not targetHead:IsA("BasePart") then return end

    local origin = shooterHead.Position
    local delta = targetHead.Position - origin
    if delta.Magnitude > MAX_RANGE or delta.Magnitude < 0.1 then return end

    local params = RaycastParams.new()
    params.FilterType = Enum.RaycastFilterType.Exclude
    params.FilterDescendantsInstances = {character}
    params.IgnoreWater = true
    local result = Workspace:Raycast(origin, delta.Unit * MAX_RANGE, params)
    if not result or not result.Instance:IsDescendantOf(targetModel) then return end

    local damage = BASE_DAMAGE
    if result.Instance.Name == "Head" then
        damage *= HEADSHOT_MULTIPLIER
    end
    targetHumanoid:TakeDamage(damage)
end)

game:GetService("Players").PlayerRemoving:Connect(function(player)
    lastFire[player] = nil
end)

print("[TrainingAvatarAgentServer] Ready. Server validates every training shot.")
