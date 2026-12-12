-- ModuleScript: TrainingAgentModules.TargetIdentity
-- Explicit NPC metadata is authoritative. Unknown/missing metadata is never hostile.
local Players = game:GetService("Players")
local TargetIdentity = {}

function TargetIdentity.relation(model, localPlayer)
    if not model or not model:IsA("Model") then return "Unknown" end
    local explicit = model:GetAttribute("AgentRelation")
    if explicit == "Enemy" or explicit == "Ally" or explicit == "Neutral" then
        return explicit
    end
    local targetTeam = model:GetAttribute("Team")
    local ownTeam = localPlayer and localPlayer.Team and localPlayer.Team.Name
    if type(targetTeam) == "string" and targetTeam ~= "" and type(ownTeam) == "string" then
        return targetTeam == ownTeam and "Ally" or "Enemy"
    end
    return "Unknown"
end

function TargetIdentity.isEnemy(model, localPlayer)
    return TargetIdentity.relation(model, localPlayer) == "Enemy"
end

return TargetIdentity
