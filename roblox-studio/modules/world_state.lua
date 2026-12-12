-- ModuleScript: TrainingAgentModules.WorldState
-- Short-lived, bounded memory of tagged training targets.
local WorldState = {}
WorldState.__index = WorldState

function WorldState.new(config)
    return setmetatable({config = config, records = {}, lastUpdate = 0}, WorldState)
end

function WorldState:update(targets, now)
    self.lastUpdate = now
    local seen = {}
    for _, target in ipairs(targets) do
        if target.model and target.model.Parent then
            local id = target.model:GetDebugId(16)
            seen[id] = true
            self.records[id] = {model = target.model, position = target.root.Position,
                headPosition = target.head.Position, health = target.humanoid.Health,
                lastSeen = now, distance = target.distance}
        end
    end
    for id, record in pairs(self.records) do
        if not record.model or not record.model.Parent or now - record.lastSeen > self.config.memorySeconds then
            self.records[id] = nil
        end
    end
end

function WorldState:getRecent(now)
    local result = {}
    for _, record in pairs(self.records) do
        if now - record.lastSeen <= self.config.memorySeconds then table.insert(result, record) end
    end
    return result
end

function WorldState:clear()
    table.clear(self.records)
end

return WorldState
