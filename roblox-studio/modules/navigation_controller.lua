-- ModuleScript: TrainingAgentModules.NavigationController
-- Uses Roblox PathfindingService; computes paths asynchronously and follows waypoints.
local PathfindingService = game:GetService("PathfindingService")
local NavigationController = {}
NavigationController.__index = NavigationController

function NavigationController.new(humanoid, root, config)
    return setmetatable({humanoid=humanoid, root=root, config=config, path=nil,
        waypoints={}, waypointIndex=0, destination=nil, computing=false, lastCompute=0}, NavigationController)
end

function NavigationController:compute(destination, now)
    if self.computing or now - self.lastCompute < self.config.repathInterval then return end
    self.computing = true; self.lastCompute = now; self.destination = destination
    task.spawn(function()
        local path = PathfindingService:CreatePath({AgentRadius=2, AgentHeight=5, AgentCanJump=true,
            WaypointSpacing=4})
        local ok = pcall(function() path:ComputeAsync(self.root.Position, destination) end)
        if ok and path.Status == Enum.PathStatus.Success then
            self.path = path; self.waypoints = path:GetWaypoints(); self.waypointIndex = 2
        else
            self.path = nil; self.waypoints = {}
        end
        self.computing = false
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
    if waypoint then
        if (waypoint.Position - self.root.Position).Magnitude < 4 then
            self.waypointIndex += 1; waypoint = self.waypoints[self.waypointIndex]
        end
        if waypoint then
            if waypoint.Action == Enum.PathWaypointAction.Jump then self.humanoid.Jump = true end
            self.humanoid:MoveTo(waypoint.Position)
            return true
        end
    end
    return false
end

function NavigationController:stop()
    self.humanoid:Move(Vector3.zero, false)
    self.path = nil; self.waypoints = {}; self.destination = nil
end

return NavigationController
