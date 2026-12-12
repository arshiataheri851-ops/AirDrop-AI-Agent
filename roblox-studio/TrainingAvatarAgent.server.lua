--!strict
-- Server-authoritative damage validation for the owned Studio training place.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local REMOTE_NAME = "TrainingAgentFire"
local MAX_RANGE, BASE_DAMAGE, HEADSHOT_MULTIPLIER, FIRE_COOLDOWN = 350, 20, 3, 0.20
local remoteInstance = ReplicatedStorage:FindFirstChild(REMOTE_NAME)
if remoteInstance and not remoteInstance:IsA("RemoteEvent") then
    error(REMOTE_NAME .. " exists but is not a RemoteEvent")
end
local remote = remoteInstance or Instance.new("RemoteEvent")
remote.Name = REMOTE_NAME
remote.Parent = ReplicatedStorage
local lastFire: {[Player]: number} = {}

remote.OnServerEvent:Connect(function(player, targetModel, _claimedAimPosition, _scoped)
    if typeof(targetModel) ~= "Instance" or not targetModel:IsA("Model") then return end
    if not CollectionService:HasTag(targetModel, "TrainingTarget") or not targetModel:IsDescendantOf(Workspace) then return end
    -- Server independently confirms hostile identity; client claims never authorize damage.
    local explicitRelation = targetModel:GetAttribute("AgentRelation")
    local targetTeam = targetModel:GetAttribute("Team")
    local ownTeam = player.Team and player.Team.Name or nil
    local isEnemy = explicitRelation == "Enemy" or
        (type(targetTeam) == "string" and targetTeam ~= "" and ownTeam ~= nil and targetTeam ~= ownTeam)
    if not isEnemy then return end
    local now = os.clock()
    if now - (lastFire[player] or -math.huge) < FIRE_COOLDOWN then return end
    local character = player.Character
    if not character then return end
    local shooterHumanoid = character:FindFirstChildOfClass("Humanoid")
    local shooterRoot = character:FindFirstChild("HumanoidRootPart")
    local shooterHead = character:FindFirstChild("Head")
    local targetHumanoid = targetModel:FindFirstChildOfClass("Humanoid")
    local targetHead = targetModel:FindFirstChild("Head")
    if not shooterHumanoid or shooterHumanoid.Health <= 0 then return end
    if not shooterRoot or not shooterRoot:IsA("BasePart") or not shooterHead or not shooterHead:IsA("BasePart") then return end
    if not targetHumanoid or targetHumanoid.Health <= 0 or not targetHead or not targetHead:IsA("BasePart") then return end
    local origin = shooterHead.Position
    local delta = targetHead.Position - origin
    if delta.Magnitude > MAX_RANGE or delta.Magnitude < 0.1 then return end
    local params = RaycastParams.new()
    params.FilterType = Enum.RaycastFilterType.Exclude
    params.FilterDescendantsInstances = {character}
    params.IgnoreWater = true
    local result = Workspace:Raycast(origin, delta, params)
    if not result or not result.Instance:IsDescendantOf(targetModel) then return end
    lastFire[player] = now
    local damage = BASE_DAMAGE
    if result.Instance.Name == "Head" then damage *= HEADSHOT_MULTIPLIER end
    targetHumanoid:TakeDamage(damage)
end)

Players.PlayerRemoving:Connect(function(player) lastFire[player] = nil end)
print("[TrainingAvatarAgentServer] Server-side training damage validation ready.")
