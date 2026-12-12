-- ModuleScript: TrainingAgentModules.NavigationController
-- Uses PathfindingService where possible and a bounded direct MoveTo fallback.
local PathfindingService = game:GetService("PathfindingService")
local NavigationController = {}
NavigationController.__index = NavigationController

function NavigationController.new(humanoid, root, config)
    return setmetatable({
        humanoid=humanoid, root=root, config=config, path=nil,
        waypoints={}, waypointIndex=0, destination=nil,
        computing=false, lastCompute=-math.huge, generation=0,
    }, NavigationController)
end

function NavigationController:compute(destination, now)
    if self.computing or now - self.lastCompute < self.config.repathInterval then return end
    self.computing = true
    self.lastCompute = now
    self.destination = destination
    self.generation += 1
    local generation = self.generation
    task.spawn(function()
        local path = PathfindingService:CreatePath({
            AgentRadius=2, AgentHeight=5, AgentCanJump=true, WaypointSpacing=4,
        })
        local ok = pcall(function()
            path:ComputeAsync(self.root.Position, destination)
        end)
        if generation == self.generation then
            if ok and path.Status == Enum.PathStatus.Success then
                self.path = path
                self.waypoints = path:GetWaypoints()
                self.waypointIndex = (#self.waypoints >= 2) and 2 or 1
            else
                self.path = nil
                self.waypoints = {}
                self.waypointIndex = 0
            end
            self.computing = false
        end
    end)
end

function NavigationController:step(destination, now)
    if not self.root.Parent or self.humanoid.Health <= 0 then return false end
    if destination then
        if not self.destination or (destination - self.destination).Magnitude > self.config.repathDistance then
            self:compute(destination, now)
        end
    end

    local waypoint = self.waypoints[self.waypointIndex]
    if waypoint and (waypoint.Position - self.root.Position).Magnitude < 4 then
        self.waypointIndex += 1
        waypoint = self.waypoints[self.waypointIndex]
    end
    if waypoint then
        if waypoint.Action == Enum.PathWaypointAction.Jump then self.humanoid.Jump = true end
        self.humanoid:MoveTo(waypoint.Position)
        return true
    end

    -- Do not freeze while an async path is being calculated or if no path exists.
    -- The server-side target/shot validation remains authoritative.
    if destination then
        self.humanoid:MoveTo(destination)
        return true
    end
    self.humanoid:Move(Vector3.zero, false)
    return false
end

function NavigationController:stop()
    self.generation += 1 -- discard any in-flight path computation
    self.computing = false
    self.humanoid:Move(Vector3.zero, false)
    self.path = nil
    self.waypoints = {}
    self.waypointIndex = 0
    self.destination = nil
end

return NavigationController
