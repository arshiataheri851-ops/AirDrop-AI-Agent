-- ModuleScript: TrainingAgentModules.SafetyController
-- Survival-first policy. No promise of invulnerability: reacts to observable health and hazards.
local SafetyController = {}
SafetyController.__index = SafetyController

function SafetyController.new(config)
    return setmetatable({config=config, mode="NORMAL", lastThreat=nil, retreatUntil=0}, SafetyController)
end

function SafetyController:evaluate(humanoid, root, target, now, hazardDistance)
    if not humanoid or humanoid.Health <= 0 or not root then
        self.mode = "DISABLED"; return {mode=self.mode, allowFire=false, retreat=false, reason="dead_or_unavailable"}
    end
    local healthRatio = humanoid.Health / math.max(humanoid.MaxHealth, 1)
    if healthRatio <= self.config.criticalHealthRatio then
        self.mode = "CRITICAL_RETREAT"; self.retreatUntil = now + self.config.retreatSeconds
    elseif healthRatio <= self.config.lowHealthRatio then
        self.mode = "RETREAT"; self.retreatUntil = math.max(self.retreatUntil, now + self.config.retreatSeconds)
    elseif hazardDistance and hazardDistance <= self.config.hazardDistance then
        self.mode = "EVADE"; self.retreatUntil = now + self.config.evadeSeconds
    elseif now < self.retreatUntil then
        self.mode = "RETREAT"
    else
        self.mode = "NORMAL"
    end
    local retreat = self.mode == "RETREAT" or self.mode == "CRITICAL_RETREAT" or self.mode == "EVADE"
    local allowFire = not retreat and target ~= nil and healthRatio > self.config.lowHealthRatio
    return {mode=self.mode, allowFire=allowFire, retreat=retreat,
        reason=retreat and "survival_priority" or "normal"}
end

function SafetyController:retreatPosition(root, threatPosition, distance)
    local away = root.Position - threatPosition
    if away.Magnitude < 0.1 then away = -root.CFrame.LookVector end
    return root.Position + away.Unit * distance
end

return SafetyController
