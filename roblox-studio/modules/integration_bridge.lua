-- ModuleScript: TrainingAgentModules.IntegrationBridge
-- Typed, bounded, in-process interface. External Python observations are optional/untrusted.
local HttpService = game:GetService("HttpService")
local Bridge = {}
Bridge.__index = Bridge

function Bridge.new(config)
    return setmetatable({config=config, sequence=0, lastPayload=nil, lastReceived=0}, Bridge)
end

function Bridge:publish(state)
    self.sequence += 1
    local payload = {version=1, sequence=self.sequence, timestamp=os.clock(),
        mode=state.mode, health=state.health, targetId=state.targetId,
        targetDistance=state.targetDistance, decision=state.decision}
    self.lastPayload = payload
    return payload
end

function Bridge:acceptExternal(payload, now)
    if type(payload) ~= "table" or payload.version ~= 1 then return false, "bad_version" end
    if type(payload.sequence) ~= "number" or payload.sequence <= self.sequence then return false, "stale_sequence" end
    if type(payload.timestamp) ~= "number" or now - payload.timestamp > self.config.maxExternalAge then
        return false, "stale_payload"
    end
    -- External perception may advise/visualize only; it cannot authorize firing or override server checks.
    self.sequence = payload.sequence; self.lastReceived = now
    return true, "accepted_advisory_only"
end

function Bridge:encode(payload)
    return HttpService:JSONEncode(payload)
end

return Bridge
