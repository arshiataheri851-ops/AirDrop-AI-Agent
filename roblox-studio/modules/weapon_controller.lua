-- ModuleScript: TrainingAgentModules.WeaponController
local WeaponController = {}
WeaponController.__index = WeaponController

function WeaponController.new(remote, config)
    return setmetatable({remote = remote, config = config, lastShot = -math.huge}, WeaponController)
end

function WeaponController:fire(target, now, scoped)
    if not target or not target.model or not target.head then return false end
    if now - self.lastShot < self.config.fireInterval then return false end
    if target.distance > self.config.maxShotRange then return false end
    self.lastShot = now
    self.remote:FireServer(target.model, target.head.Position, scoped == true)
    return true
end

return WeaponController
