-- ModuleScript: TrainingAgentModules.AimController
local AimController = {}
AimController.__index = AimController

function AimController.new(cameraProvider, config)
    return setmetatable({camera = cameraProvider, config = config, scoped = false}, AimController)
end

function AimController:setScope(enabled)
    self.scoped = enabled
    local camera = self.camera()
    if camera then camera.FieldOfView = enabled and self.config.scopeFov or self.config.normalFov end
end

function AimController:step(target, dt)
    local camera = self.camera()
    if not camera or not target or not target.head or not target.head.Parent then return end
    local desired = CFrame.lookAt(camera.CFrame.Position, target.head.Position)
    local alpha = 1 - math.exp(-self.config.aimResponsiveness * dt)
    camera.CFrame = camera.CFrame:Lerp(desired, alpha)
end

return AimController
