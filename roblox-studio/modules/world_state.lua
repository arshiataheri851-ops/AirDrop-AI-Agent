-- ModuleScript: TrainingAgentModules.WorldState
local WorldState = {}
WorldState.__index = WorldState

function WorldState.new(config)
    return setmetatable({config = config, records = {}, lastUpdate = 0}, WorldState)
end

function WorldState:update(targets, now)
    self.lastUpdate = now
    for _, target in ipairs(targets) do
        if target.model and target.model.Parent then
            self.records[target.model] = {model = target.model, position = target.root.Position,
                headPosition = target.head.Position, health = target.humanoid.Health,
                lastSeen = now, distance = target.distance}
        end
    end
    for model, record in pairs(self.records) do
        if not model.Parent or now - record.lastSeen > self.config.memorySeconds then
            self.records[model] = nil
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
