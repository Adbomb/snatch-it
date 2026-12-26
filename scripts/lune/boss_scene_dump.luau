--!nocheck
-- Кадры новой сцены босса (D138) в json без Studio: где каждая часть пса и камера в каждый миг. Рисует лист движения
-- scripts/review/boss_scene_sheet.py. Запуск: lune run scripts/lune/boss_scene_dump.luau <от> <до> <шаг> <файл.json> [fx]
-- [рост]
-- fx (или low — лёгкая версия) — ещё плиты и обломки World/BossSceneFx: пол, пыль и трещины — заглушки; рост — 1…1.4.
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local Env = require("./env")
local Motion = Env.Require("ReplicatedStorage.Shared.BossSceneMotion")
local Rig = Env.Require("ReplicatedStorage.Shared.Config.Boss1DogRig")
local Vector3, CFrame = roblox.Vector3, roblox.CFrame

local k = tonumber(process.args[6] or "1") -- рост аватара к обычному: все точки — умноженные на него
Motion.Fit(k)
local fx, slabsAndCubes, beams = nil, {}, {}
if process.args[5] then
	local folder = roblox.Instance.new("Folder")
	local floor = roblox.Instance.new("Part")
	floor.Color = roblox.Color3.fromHex("B0CD1F")
	roblox.implementMethod("Sound", "Play", function() end)
	Env.Globals.RaycastParams = {
		new = function()
			return {}
		end,
	}
	Env.Globals.workspace = {
		FindFirstChild = function()
			return nil
		end,
		GetAttribute = function()
			return nil
		end,
		Raycast = function(_, at)
			return { Instance = floor, Position = Vector3.new(at.X, 0, at.Z) }
		end,
		BulkMoveTo = function(_, parts, cfs)
			for i, part in parts do
				part.CFrame = cfs[i]
			end
		end,
	}
	local Epic = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureEpic")
	Epic.FloorCracks = function()
		return { Grow = function() end, Destroy = function() end }
	end
	local Vfx = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureVfx")
	Vfx.Event = function() end
	Vfx.Ring = function() end
	local BossSceneFx = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.BossSceneFx")
	fx = BossSceneFx.New({
		folder = folder,
		feet = Vector3.zero,
		k = k,
		low = process.args[5] == "low",
		grade = {
			Allow = function()
				return true
			end,
		},
		hud = { Speed = function() end },
		color = roblox.Color3.fromHex("FFB23E"),
		character = nil,
		outline = roblox.Instance.new("Highlight"),
		group = roblox.Instance.new("SoundGroup"),
		later = function() end,
	})
	for _, d in folder:GetDescendants() do
		if d.Name == "BossSlab" or d.Name == "BossCube" or d.Name == "BossFurrow" then
			table.insert(slabsAndCubes, d)
		elseif d:IsA("Beam") then
			table.insert(beams, d)
		end
	end
end

local from, to, step = tonumber(process.args[1]), tonumber(process.args[2]), tonumber(process.args[3])
local out = {}

local function list(v)
	return { v.X, v.Y, v.Z }
end

for i = 0, math.floor((to - from) / step + 1e-6) do
	local t = from + i * step
	local dog = Motion.Dog(t, Vector3.new(0, 4.5, -2.4))
	local joints = Motion.Joints(dog)
	local eye, look, fov, roll = Motion.Camera(t)
	eye, look = eye * k, look * k
	local parts = {}
	for _, name in Rig.Order do
		local info = Rig.Parts[name]
		local cf = joints[name] * CFrame.new(info.center * Motion.Scale * dog.size)
		table.insert(parts, {
			name = name,
			cf = { (cf.Rotation + cf.Position * k):GetComponents() },
			size = list(info.size * Motion.Scale * dog.size * k),
			color = info.color,
		})
	end
	local strips = {} -- ленты Beam: лучи рисованного удара и молния
	if fx then
		fx:Step(t, Vector3.new(0, 4.5, -2.4) * k, CFrame.lookAt(eye, look))
		for _, d in slabsAndCubes do
			if d.CFrame.Position.Y > -100 then
				table.insert(parts, {
					name = d.Name,
					cf = { d.CFrame:GetComponents() },
					size = list(d.Size),
					color = d.Color:ToHex(),
				})
			end
		end
	end
	for _, b in beams do
		if b.Enabled then
			table.insert(strips, {
				a = list(b.Attachment0.WorldPosition),
				b = list(b.Attachment1.WorldPosition),
				w = { b.Width0, b.Width1 },
				color = b.Color.Keypoints[1].Value:ToHex(),
			})
		end
	end
	table.insert(out, {
		beams = strips,
		drawn = fx ~= nil and dog.drawn ~= nil,
		t = t,
		k = k,
		eye = list(eye),
		look = list(look),
		fov = fov,
		roll = roll,
		storm = Motion.Storm(t),
		root = list(dog.root.Position),
		parts = parts,
	})
end
fs.writeFile(process.args[4], serde.encode("json", out))
