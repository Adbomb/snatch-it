-- Открытое сейчас окно меню Stud-UI: Get() — рамка «Fenetre» (при закрытии StudMotion прячет только её) или nil.
-- Берут NotifyController (место уведомлений) и TrainingController (при открытом окне гантель молчит).
-- Ни от чего не зависит.

local Players = game:GetService("Players")

local OpenWindow = {}

function OpenWindow.Get(): GuiObject?
	local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
	for _, gui in if playerGui then playerGui:GetChildren() else {} do
		local frame = gui:IsA("ScreenGui") and gui.Enabled and gui:FindFirstChild("Fenetre")
		if frame and frame:IsA("GuiObject") and frame.Visible then
			return frame
		end
	end
	return nil
end

return OpenWindow
