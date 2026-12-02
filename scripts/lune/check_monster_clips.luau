--!nocheck
-- Проверка клипов монстров D78 (пилот П0) без Studio: настоящие Config/MonsterClips и Shared/BossClips против экспорта
-- assets/models/monsters/pilot/<ID>.anim.json (пишет scripts/blender/pilot_prod/clips.py):
--   1) четыре клипа (idle, run, walk, struggle), кадров = длительность × fps, у шага и бега есть groundSpeed;
--   2) проигрыватель разбирает данные и совпадает с экспортом кадр в кадр (поворот до 0.1°, сдвиг до 0.002 стада);
--   3) циклы замкнуты и без рывков: сустав поворачивается не больше чем на 35° за кадр, и на стыке конца с началом;
--   4) когда скелет подключён (Config/CreatureRigs.<ID>.Clips): Order и родители = anim.json, точки вращения =
--      rest.pivots, ClipSpeed = groundSpeed, EyeCam на своей части.
-- Ничего не пишет. Запуск из корня репозитория: lune run scripts/lune/check_monster_clips.luau

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Env = require("./env")
local CFrame = Env.roblox.CFrame

local BossClips = Env.Require("ReplicatedStorage.Shared.BossClips")
local CreatureRigs = Env.Require("ReplicatedStorage.Shared.Config.CreatureRigs")

local MONSTERS = { "DevourerVending", "CanteenCamel", "CanScorpion" }
local NAMES = { "idle", "run", "walk", "struggle" }
local JUMP = 35 -- градусов за кадр (1/30 с)

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

local function angle(a, b): number
	local _, ang = (a:Inverse() * b):ToAxisAngle()
	local d = math.deg(math.abs(ang)) % 360
	return if d > 180 then 360 - d else d
end

local function exported(v)
	return CFrame.new(v[1], v[2], v[3], v[4], v[5], v[6], v[7])
end

for _, id in MONSTERS do
	print(id)
	local anim = serde.decode("json", fs.readFile(("assets/models/monsters/pilot/%s.anim.json"):format(id)))
	local Clips = Env.Require("ReplicatedStorage.Shared.Config.MonsterClips." .. id)
	-- свой временный скелет: те же Order и Clips, что даст генератор CreatureRigs (BossClips кэширует по таблице рига)
	local rig = { Order = anim.order, Clips = Clips }
	local same = #Clips.Names == #NAMES
	for i, n in NAMES do
		same = same and Clips.Names[i] == n
	end
	check(same, "клипы idle, run, walk, struggle")
	for _, name in NAMES do
		local src = anim.clips[name]
		local raw = Clips.Load(name)
		local okFrames = raw.frames == #src.frames and math.abs(raw.frames - raw.duration * raw.fps) < 1e-6
		local okSpeed = (name ~= "run" and name ~= "walk")
			or (raw.groundSpeed ~= nil and math.abs(raw.groundSpeed - src.ground_speed) < 1e-3)
		local clip = BossClips.Get(rig, name)
		local maxAng, maxPos, maxJump = 0, 0, 0
		for f = 1, clip.count do
			for i, part in anim.order do
				local want = exported(src.frames[f][i])
				local got = clip.frames[f][part]
				maxAng = math.max(maxAng, angle(want, got))
				maxPos = math.max(maxPos, (want.Position - got.Position).Magnitude)
				local nextFrame = clip.frames[f % clip.count + 1][part] -- у последнего — первый (цикл)
				maxJump = math.max(maxJump, angle(got, nextFrame))
			end
		end
		check(
			okFrames and okSpeed and maxAng < 0.1 and maxPos < 0.002 and maxJump <= JUMP,
			("%-8s кадров %d, расхождение %.3f° / %.4f ст., рывок %.1f°%s"):format(
				name,
				clip.count,
				maxAng,
				maxPos,
				maxJump,
				if raw.groundSpeed then (", опора %.2f ст./с"):format(raw.groundSpeed) else ""
			)
		)
	end
	local live = CreatureRigs[id]
	if live and live.Clips then
		local okOrder = #live.Order == #anim.order
		for i, part in anim.order do
			local spec = live.Parts[part]
			okOrder = okOrder and live.Order[i] == part and spec ~= nil and spec.parent == anim.parents[part]
		end
		check(okOrder, "скелет игры: Order и родители = anim.json")
		local worst = 0
		for _, part in anim.order do
			local p = anim.rest.pivots[part]
			local spec = live.Parts[part]
			if p == nil or spec == nil or spec.pivot == nil then
				worst = math.huge -- части нет в скелете игры — ошибка, а не обрыв проверки
			else
				local q = spec.pivot
				worst = math.max(worst, math.abs(q.X - p[1]), math.abs(q.Y - p[2]), math.abs(q.Z - p[3]))
			end
		end
		check(worst < 1e-3, ("точки вращения = покой клипов (до %.4f)"):format(worst))
		local cs = live.ClipSpeed or {}
		check(
			cs.run and cs.walk and math.abs(cs.run - anim.clips.run.ground_speed) < 1e-3
				and math.abs(cs.walk - anim.clips.walk.ground_speed) < 1e-3,
			"ClipSpeed = скорость опоры бега и шага"
		)
		check(
			live.EyeCam ~= nil and live.Parts[live.EyeCam.part] ~= nil,
			"EyeCam на части скелета"
		)
	else
		print("  —    скелет игры ещё без клипов (шаг 3 плана)")
	end
end

print(("\nИтог: %d ок, %d ошибок"):format(passed, failed))
if failed > 0 then
	process.exit(1)
end
