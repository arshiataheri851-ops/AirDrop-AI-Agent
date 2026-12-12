-- ModuleScript: TrainingAgentModules.DebugDashboard
-- Lightweight on-screen status panel; diagnostics only.
local Dashboard = {}
Dashboard.__index = Dashboard

function Dashboard.new(player)
    local gui = Instance.new("ScreenGui")
    gui.Name = "TrainingAgentDebug"; gui.ResetOnSpawn = false
    local label = Instance.new("TextLabel")
    label.Name = "Status"; label.Size = UDim2.fromOffset(330, 150)
    label.Position = UDim2.fromOffset(12, 12); label.BackgroundTransparency = 0.2
    label.BackgroundColor3 = Color3.fromRGB(18, 22, 28); label.TextColor3 = Color3.new(1,1,1)
    label.TextXAlignment = Enum.TextXAlignment.Left; label.TextYAlignment = Enum.TextYAlignment.Top
    label.Font = Enum.Font.Code; label.TextSize = 14; label.Parent = gui
    gui.Parent = player:WaitForChild("PlayerGui")
    return setmetatable({gui=gui, label=label}, Dashboard)
end

function Dashboard:update(state)
    self.label.Text = string.format("TRAINING AGENT\nMode: %s\nHealth: %.0f%%\nTarget: %s\nDistance: %s\nDecision: %s",
        tostring(state.mode), (state.healthRatio or 0) * 100, tostring(state.targetId or "none"),
        state.distance and string.format("%.1f", state.distance) or "--", tostring(state.decision or "observe"))
end

function Dashboard:destroy()
    if self.gui then self.gui:Destroy() end
end

return Dashboard
