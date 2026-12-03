-- Кадр сравнения каньонов зон 1–4 с видео владельца (только Studio с GameConfig.DevMode; docs/LEVELS_VIDEO_SPEC.md
-- §8 п.4–5). Сервер (DevTools «CanyonCam») пишет игроку атрибуты DevCanyonCam (CFrame камеры §x.8), DevCanyonFov,
-- DevCanyonZone (номер зоны) и DevCanyonOrigin (CFrame входа зоны на уровне пола: длинная зона вне карты или зона
-- карты). Здесь — своя камера (Scriptable, после игровой), интерфейс (свой и системный Roblox) и свой персонаж скрыты,
-- свет, небо, частицы и острова — зоны DevCanyonZone (ZoneAtmosphereController.Hold), а не зоны под игроком. Атрибут
-- DevCanyonCam снят — всё возвращается. Ничего не шлёт серверу.
-- Зависит от Config/GameConfig, Controllers/ZoneAtmosphereController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))
local ZoneAtmosphereController = require(script.Parent:WaitForChild("ZoneAtmosphereController"))

local DevCanyonController = {}

local BIND = "DevCanyonCam"
local CORE = {
	Enum.CoreGuiType.PlayerList,
	Enum.CoreGuiType.Chat,
	Enum.CoreGuiType.Backpack,
	Enum.CoreGuiType.EmotesMenu,
	Enum.CoreGuiType.Health,
}

type Saved = { guis: { ScreenGui }, core: { Enum.CoreGuiType }, fov: number, cameraType: Enum.CameraType }
local saved: Saved? = nil

local function hideCharacter(hidden: boolean)
	local character = Players.LocalPlayer.Character
	if not character then
		return
	end
	for _, d in character:GetDescendants() do
		if d:IsA("BasePart") or d:IsA("Decal") then
			d.LocalTransparencyModifier = if hidden then 1 else 0
		end
	end
end

local function stop()
	RunService:UnbindFromRenderStep(BIND)
	local s = saved
	saved = nil
	if not s then
		return
	end
	for _, gui in s.guis do
		gui.Enabled = true
	end
	for _, kind in s.core do
		pcall(StarterGui.SetCoreGuiEnabled, StarterGui, kind, true)
	end
	hideCharacter(false)
	local camera = workspace.CurrentCamera
	camera.FieldOfView = s.fov
	camera.CameraType = s.cameraType
	ZoneAtmosphereController.Hold(nil)
end

local function start()
	local player = Players.LocalPlayer
	local cframe = player:GetAttribute("DevCanyonCam")
	if typeof(cframe) ~= "CFrame" then
		stop()
		return
	end
	local camera = workspace.CurrentCamera
	if not saved then
		local s: Saved = { guis = {}, core = {}, fov = camera.FieldOfView, cameraType = camera.CameraType }
		for _, gui in player:WaitForChild("PlayerGui"):GetChildren() do
			if gui:IsA("ScreenGui") and gui.Enabled then
				gui.Enabled = false
				table.insert(s.guis, gui)
			end
		end
		for _, kind in CORE do
			local ok, on = pcall(StarterGui.GetCoreGuiEnabled, StarterGui, kind)
			if ok and on then
				pcall(StarterGui.SetCoreGuiEnabled, StarterGui, kind, false)
				table.insert(s.core, kind)
			end
		end
		saved = s
	end
	hideCharacter(true)
	local zone = player:GetAttribute("DevCanyonZone")
	local origin = player:GetAttribute("DevCanyonOrigin")
	ZoneAtmosphereController.Hold(
		if type(zone) == "number" then zone else nil,
		if typeof(origin) == "CFrame" then origin else nil
	)
	local fov = player:GetAttribute("DevCanyonFov")
	RunService:UnbindFromRenderStep(BIND)
	RunService:BindToRenderStep(BIND, Enum.RenderPriority.Last.Value + 1, function()
		camera.CameraType = Enum.CameraType.Scriptable
		camera.CFrame = cframe :: CFrame
		if type(fov) == "number" then
			camera.FieldOfView = fov
		end
	end)
end

function DevCanyonController.Init()
	if not (RunService:IsStudio() and GameConfig.DevMode) then
		return
	end
	local player = Players.LocalPlayer
	player:GetAttributeChangedSignal("DevCanyonCam"):Connect(start)
	player:GetAttributeChangedSignal("DevCanyonZone"):Connect(function()
		if saved then
			start()
		end
	end)
end

return DevCanyonController
