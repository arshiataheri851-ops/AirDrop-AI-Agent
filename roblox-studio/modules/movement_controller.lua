-- ModuleScript: TrainingAgentModules.MovementController
local MovementController = {}
MovementController.__index = MovementController

function MovementController.new(humanoid, root, camera, config)
    return setmetatable({humanoid = humanoid, root = root, camera = camera, config = config,
        slideUntil = 0, lastSlide = -math.huge}, MovementController)
end

function MovementController:jump()
    self.humanoid.Jump = true
end

function MovementController:slide(now)
    if now - self.lastSlide < self.config.slideCooldown then return false end
    self.lastSlide = now
    self.slideUntil = now + self.config.slideDuration
    return true
end

function MovementController:step(now, target)
    local humanoid, root, camera = self.humanoid, self.root, self.camera()
    if not humanoid or not root or not camera or humanoid.Health <= 0 then return end
    if now < self.slideUntil then
        local forward = Vector3.new(camera.CFrame.LookVector.X, 0, camera.CFrame.LookVector.Z)
        if forward.Magnitude > 0.01 then
            forward = forward.Unit
            root.AssemblyLinearVelocity = Vector3.new(forward.X * self.config.slideSpeed,
                root.AssemblyLinearVelocity.Y, forward.Z * self.config.slideSpeed)
        end
        humanoid.WalkSpeed = self.config.slideSpeed
        return
    end
    local direction = Vector3.zero
    if target and target.root and target.root.Parent then
        local delta = target.root.Position - root.Position
        local flat = Vector3.new(delta.X, 0, delta.Z)
        if flat.Magnitude > self.config.preferredDistance + 8 then
            direction += flat.Unit
        elseif flat.Magnitude < self.config.preferredDistance - 8 then
            direction -= flat.Unit * 0.55
        end
    end
    humanoid.WalkSpeed = self.config.walkSpeed
    humanoid:Move(direction, false)
end

return MovementController
