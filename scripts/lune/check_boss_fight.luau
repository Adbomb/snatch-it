--!nocheck
-- Проверка боя с Junkyard Dog (D139) без Roblox Studio: выключен до приёмки и только у пса; длина в Config/Throw — та же, что
-- у клипа; метки по порядку; модули данных меньше предела Roblox; поза не сглажена через склейку и не прыгает; камера в
-- пределах трассы; дорожки живы до конца; вспышки по бюджету World/CaptureGrade; разбор быстрый; картинки — не локальные.
-- Запуск из корня репозитория: lune run scripts/lune/check_boss_fight.luau.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Env = require("./env")

local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local Data = Env.Require("ReplicatedStorage.Shared.Config.BossFight")
local Clip = Env.Require("ReplicatedStorage.Shared.BossFightClip")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

print("· где идёт")
local Cfg = Throw.Show.BossFight
check(
	Cfg.Live == true and Throw.Show.BossScene.Live == false,
	"бой выключен в опубликованной игре или включена «Гроза босса» — владелец принял только бой"
)
local bosses = 0
for boss, on in Cfg.Bosses do
	bosses += 1
	check(boss == 1 and on == true, "бой у босса " .. tostring(boss))
end
check(bosses == 1, "бой — только у Junkyard Dog")
check(
	Cfg.Length == Clip.Duration and Clip.Duration == 43.753,
	"длина в Config/Throw и у клипа разная"
)
check(Data.Source == "58d9fce56181", "метка данных " .. tostring(Data.Source))
for _, name in fs.readDir("src/shared/Config/BossFight") do
	local size = #fs.readFile("src/shared/Config/BossFight/" .. name)
	check(size < 200000, ("%s: %d знаков — предел Roblox 200 000"):format(name, size))
end

print("· метки")
local M = Clip.Marks
local flat = {}
for name, at in M do
	if type(at) == "number" then
		table.insert(flat, { name = name, at = at })
	end
end
table.sort(flat, function(a, b)
	return a.at < b.at
end)
for _, mark in flat do
	check(mark.at >= 0 and mark.at <= Clip.Duration, "метка вне показа: " .. mark.name)
end
local function at(name: string): number
	return M[name]
end
check(
	at("caught") < at("sun") and at("sun") < at("card") and at("card") < at("finish"),
	"порядок: поймал → солнце → карточка → конец"
)
check(math.abs(at("finish") - Clip.Duration) < 0.01, "finish — конец клипа")

print("· поза")
local cuts: { [number]: boolean } = {}
for _, list in { Data.Cuts, Data.Jumps } do
	for _, frame in list do
		cuts[frame] = true
	end
end
local started = os.clock()
Clip.Prepare()
local prepared = os.clock() - started
local last = math.floor(Clip.Duration * 60)
local before = nil
local worst = { place = 0, dog = 0, hero = 0 }
local where = {}
local function note(key: string, value: number, t: number, what: string)
	if value > worst[key] then
		worst[key] = value
		where[key] = ("%s на T %.2f"):format(what, t)
	end
end
local function angle(a: CFrame, b: CFrame): number
	local _, turn = (a:Inverse() * b):ToAxisAngle()
	return math.deg(math.abs(turn))
end
for frame = 0, last do
	local t = frame / 60
	local pose = Clip.Pose(t)
	check(
		pose.eye.Z <= 85 and math.abs(pose.eye.X) <= 25.5,
		("камера вне пределов на T %.2f"):format(t)
	)
	check(pose.fov > 10 and pose.fov < 90, ("угол обзора %.1f на T %.2f"):format(pose.fov, t))
	check(Clip.Fx("World", t) ~= nil, ("World пропал на T %.2f"):format(t))
	if before and not cuts[frame] then
		note("place", (pose.torso.Position - before.torso.Position).Magnitude, t, "пёс")
		note("place", (pose.hips.Position - before.hips.Position).Magnitude, t, "игрок")
		note("place", (pose.ball.Position - before.ball.Position).Magnitude, t, "Ловибум")
		for name, cf in pose.dog do
			note("dog", angle(before.dog[name], cf), t, name)
		end
		for name, cf in pose.hero do
			note("hero", angle(before.hero[name], cf), t, name)
		end
	end
	before = pose
end
check(Clip.Fx("World", Clip.Duration) ~= nil, "World пропал в конце")
check(worst.place <= 3, ("прыжок места %.2f: %s"):format(worst.place, tostring(where.place)))
check(worst.dog <= 58, ("сустав пса %.1f°: %s"):format(worst.dog, tostring(where.dog)))
check(worst.hero <= 35, ("сустав игрока %.1f°: %s"):format(worst.hero, tostring(where.hero)))
-- через склейку поза не сглажена: за полкадра до неё — ещё старый план
for _, frame in Data.Cuts do
	local a, b = Clip.Pose((frame - 0.5) / 60), Clip.Pose((frame - 1) / 60)
	check((a.eye - b.eye).Magnitude < 0.05, ("склейка %d сглажена"):format(frame))
end
local spent = os.clock() - started
check(spent < 1.5, ("разбор и кадры: %.2f с"):format(spent))
print(
	("  место ≤ %.2f (%s), пёс ≤ %.1f° (%s), игрок ≤ %.1f° (%s); разбор %.2f с, всё %.2f с"):format(
		worst.place,
		tostring(where.place),
		worst.dog,
		tostring(where.dog),
		worst.hero,
		tostring(where.hero),
		prepared,
		spent
	)
)

print("· вспышки (бюджет World/CaptureGrade)")
do
	local Grade = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureGrade")
	-- сильные (≥ 0.7) — на весь экран, остальные и смены рисунка — в четверть силы
	local EVENTS = {
		{ 3.233, true, "full" },
		{ 6.234, true, "full" },
		{ 8.43, false, "edge" },
		{ 11.608, false, "edge" },
		{ 12.349, false, "edge" },
		{ 15.591, false, "edge" },
		{ 19.428, true, "full" },
		{ 20.301, false, "edge" },
		{ 22.856, true, "full" },
		{ 27.804, true, "full" },
		{ 30.656, true, "full" },
		{ 32.162, false, "edge" },
		{ 32.943, false, "edge" },
		{ 33.706, false, "edge" },
		{ 35.273, false, "edge" },
		{ 36.49, true, "full" },
	}
	local log = Grade.NewLog()
	for _, e in EVENTS do
		local verdict = Grade.Admit(log, e[1], e[2])
		check(verdict == e[3], ("вспышка %.2f: %s, а ждали %s"):format(e[1], verdict, e[3]))
	end
end

if fs.isFile("src/shared/Config/BossFightFx.luau") then
	local source = fs.readFile("src/shared/Config/BossFightFx.luau")
	local loaded = Env.Require("ReplicatedStorage.Shared.Config.BossFightFx")
	if loaded.Uploaded == true then
		check(
			string.find(source, "rbxasset://textures/snatch/", 1, true) == nil,
			"BossFightFx: остался локальный адрес картинки"
		)
	end
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
