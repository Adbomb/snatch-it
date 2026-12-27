--!nocheck
-- Старый пёс в конце боя (D140) по кадрам 1/60 с: откуда scripts/bosses2/dog2_fight.py берёт движение для нового пса
-- (D142). Переключатель моделей (Config/BossLooks) должен стоять на старом псе.
-- Запуск из корня репозитория: lune run scripts/lune/dog_end_dump.luau <файл.json>

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Env = require("./env")
local End = Env.Require("ReplicatedStorage.Shared.BossFightEnd")
local Data = Env.Require("ReplicatedStorage.Shared.Config.BossFight")

local function numbers(cf)
	local p = cf.Position
	local axis, angle = cf:ToAxisAngle()
	local s = math.sin(angle / 2)
	return { p.X, p.Y, p.Z, axis.X * s, axis.Y * s, axis.Z * s, math.cos(angle / 2) }
end

local rows = {}
local from, to = math.floor(End.Marks.start * 60), math.ceil(End.Marks.snap * 60)
for frame = from, to do
	local t = math.clamp(frame / 60, End.Marks.start, End.Marks.snap - 1e-3)
	local pose = End.At(t, { shake = 0 }).pose
	local dog, hero = {}, {}
	for _, name in Data.Dog do
		dog[name] = numbers(pose.dog[name])
	end
	for _, name in Data.Hero do
		hero[name] = numbers(pose.hero[name])
	end
	table.insert(rows, {
		frame = frame,
		torso = numbers(pose.torso),
		size = pose.size,
		lid = pose.lid,
		dog = dog,
		hips = numbers(pose.hips),
		hero = hero,
		ball = numbers(pose.ball),
		eye = { pose.eye.X, pose.eye.Y, pose.eye.Z },
		look = { pose.look.X, pose.look.Y, pose.look.Z },
		fov = pose.fov,
	})
end
fs.writeFile(process.args[1], serde.encode("json", rows))
print("кадров", #rows, from, to)
