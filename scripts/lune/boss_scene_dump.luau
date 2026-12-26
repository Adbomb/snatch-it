--!nocheck
-- Кадры новой сцены босса (D138) в json без Studio: где каждая часть пса и камера в каждый миг. Рисует лист движения
-- scripts/review/boss_scene_sheet.py. Запуск: lune run scripts/lune/boss_scene_dump.luau <от> <до> <шаг> <файл.json>
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local Env = require("./env")
local Motion = Env.Require("ReplicatedStorage.Shared.BossSceneMotion")
local Rig = Env.Require("ReplicatedStorage.Shared.Config.Boss1DogRig")
local Vector3, CFrame = roblox.Vector3, roblox.CFrame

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
	local parts = {}
	for _, name in Rig.Order do
		local info = Rig.Parts[name]
		local cf = joints[name] * CFrame.new(info.center * Motion.Scale * dog.size)
		table.insert(parts, {
			name = name,
			cf = { cf:GetComponents() },
			size = list(info.size * Motion.Scale * dog.size),
			color = info.color,
		})
	end
	table.insert(out, {
		t = t,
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
