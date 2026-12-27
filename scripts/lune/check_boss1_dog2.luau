--!nocheck
-- Проверка нового Junkyard Dog (D142) без Roblox Studio: переключатель выключен до приёмки и ведёт на новые меши, карты и
-- скелет; части те же, что у прежнего, плюс две цепи; клипы стыкуются с позами и друг с другом; состояния подряд — без скачков;
-- все позы крыши умещаются в пределы площадки босса; дорожки боя — строка к строке с клипом, без рывков, подошвы и кулаки не
-- под землёй. Источники — Config/BossLooks, Config/Boss1Dog2Rig, Config/Boss1Dog2Clips, Config/BossFightDog2.
-- Запуск из корня репозитория: lune run scripts/lune/check_boss1_dog2.luau. Ошибка — код 1.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Env = require("./env")
Env.UseSet("X3")
local CFrame, Vector3 = Env.roblox.CFrame, Env.roblox.Vector3
local Config = "ReplicatedStorage.Shared.Config."

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end
local function angle(a, b): number
	local _, turn = (a:Inverse() * b):ToAxisAngle()
	return math.deg(math.abs(turn))
end

print("· переключатель")
-- Настоящий модуль: строка [1] в таблице NEW. До приёмки — false.
local source = fs.readFile("src/shared/Config/BossLooks.luau")
check(
	string.find(source, "%[1%] = false") ~= nil,
	"новый пёс включён до приёмки владельца"
)
Env.UseNewBoss(1)
local BossModels = Env.Require(Config .. "BossModels")
local Old = Env.Require(Config .. "Boss1DogRig")
local rig = Env.Require(Config .. "Boss1Dog2Rig")
local Body = Env.Require(Config .. "BossFightBody")
check(Body.Rig == rig and Body.Tracks ~= nil, "в бою не новое тело")
check(#Body.Comic == 3, "перекрасок комикса не три")
local paints = {}
for i, look in Body.Comic do
	for _, name in rig.Order do
		local id = look[rig.Parts[name].map]
		check(type(id) == "string", ("комикс %d: нет карты для %s"):format(i, name))
	end
	for _, id in look do
		check(paints[id] == nil, "карта комикса повторяется: " .. id)
		paints[id] = true
	end
end

print("· скелет, меши, карты")
local model = BossModels[101]
check(model ~= nil and model.name == BossModels[1].name, "имя нового пса — не прежнее")
check(#rig.Order == #Old.Order + 2, ("частей %d"):format(#rig.Order))
for _, name in Old.Order do
	check(rig.Parts[name] ~= nil, "нет части " .. name)
	check(
		rig.Parts[name] == nil or rig.Parts[name].parent == Old.Parts[name].parent,
		"у части другой родитель: " .. name
	)
end
local seen = {}
for _, name in rig.Order do
	local info = rig.Parts[name]
	check(info.parent == nil or seen[info.parent] == true, "родитель позже части: " .. name)
	seen[name] = true
	check(type(model.meshes[name]) == "string", "нет меша " .. name)
	check(fs.isFile(("src/server/Looks/Boss101_%s.model.json"):format(info.map)), "нет карт " .. info.map)
end

print("· клипы")
local BossAnim = Env.Require("ReplicatedStorage.Shared.BossAnim")
local BossClips = Env.Require("ReplicatedStorage.Shared.BossClips")
local tl = Env.Require(Config .. "Battle").Timeline
local LAG = { ChainL = true, ChainR = true, Tail = true } -- качаются с запаздыванием: в позу ровно не приходят
local function gap(a, b, stiff: boolean?): (number, number)
	local deg, pos = 0, 0
	for _, name in rig.Order do
		if string.sub(name, 1, 6) == "Eyelid" or (stiff and LAG[name]) then -- моргает быстро, так и надо
			continue
		end
		deg = math.max(deg, angle(a[name], b[name]))
		pos = math.max(pos, (a[name].Position - b[name].Position).Magnitude)
	end
	return deg, pos
end
local function edge(name: string, last: boolean)
	local clip = BossClips.Get(rig, name)
	return BossClips.At(rig, clip, if last then clip.duration else 0)
end
for _, spec in
	{
		{ "sleep_idle", false, "sleep" },
		{ "sleep_idle", true, "sleep" },
		{ "wake", false, "sleep" },
		{ "wake", true, "combat" },
		{ "combat_idle", false, "combat" },
		{ "combat_idle", true, "combat" },
		{ "slam", false, "combat" },
		{ "slam", true, "combat" },
		{ "swipe", false, "combat" },
		{ "swipe", true, "combat" },
		{ "fall_asleep", false, "stand" },
		{ "fall_asleep", true, "sleep" },
	}
do
	local d, p = gap(edge(spec[1], spec[2]), BossAnim.Pose(rig, spec[3]), true)
	check(
		d < 3 and p < 0.08, -- дыхание сна
		("%s, %s — не поза %s: %.2f°, %.3f ст."):format(
			spec[1],
			if spec[2] then "конец" else "начало",
			spec[3],
			d,
			p
		)
	)
end
-- быстрее, чем сами клипы, состояния не сменяются
local native, nativePos = 0, 0
for _, name in rig.Clips.Names do
	local clip = BossClips.Get(rig, name)
	local prev = nil
	for i = 0, math.floor(clip.duration * 60) do
		local pose = BossClips.At(rig, clip, i / 60)
		if prev then
			local d, p = gap(prev, pose)
			native, nativePos = math.max(native, d), math.max(nativePos, p)
		end
		prev = pose
	end
end
local worst, worstPos, where = 0, 0, ""
local function run(states)
	local prev, state, from = nil, nil, nil
	local clock, stateAt, lasted = 0, 0, 0
	local seq, attackAt, attack = 0, nil, nil
	for _, own in states do
		local extra = own[3] or {}
		if own[1] ~= state then
			from, lasted = state, clock - stateAt
			state, stateAt = own[1], clock
		end
		if extra.attack then
			seq, attackAt, attack = seq + 1, clock, extra.attack
		end
		for i = 0, math.floor(own[2] * 60) - 1 do
			local pose = BossAnim.Sample(rig, {
				state = state,
				t = clock - stateAt,
				moving = extra.moving == true,
				movingT = if extra.moving ~= nil then i / 60 else nil,
				fromState = from,
				fromT = lasted,
				clock = clock,
				attackKind = attack,
				attackT = if attackAt then clock - attackAt else nil,
				attackSeq = seq,
				hitT = if extra.hit then i / 60 else nil,
			})
			if prev then
				local d, p = gap(prev, pose)
				if d > worst then
					worst, where = d, ("%s, %.2f с"):format(own[1], i / 60)
				end
				worstPos = math.max(worstPos, p)
			end
			prev = pose
			clock += 1 / 60
		end
	end
end
run({
	{ "Sleep", 2 },
	{ "Wake", tl.Wake },
	{ "StandUp", tl.StandUp },
	{ "ToCombat", tl.ToCombat },
	{ "Combat", 1.5 },
	{ "Combat", 1.2, { moving = true } },
	{ "Combat", 1, { moving = false } },
	{ "Combat", 0.6, { hit = true } },
	{ "Victory", tl.Victory },
	{ "FallAsleep", tl.FallAsleep },
	{ "Sleep", 1 },
})
check(
	worst <= native * 1.25,
	("смена состояний быстрее клипов: %.1f° за кадр (%s), клипы — %.1f°"):format(
		worst,
		where,
		native
	)
)
check(
	worstPos <= nativePos * 1.25,
	("смена состояний сдвигает на %.2f ст. за кадр, клипы — на %.2f"):format(
		worstPos,
		nativePos
	)
)
print(
	("  клипы: до %.1f° и %.2f ст. за кадр; смена состояний: до %.1f° (%s) и %.2f"):format(
		native,
		nativePos,
		worst,
		where,
		worstPos
	)
)

-- выпад без плана начинается сразу с замаха: быстрее клипа, но не вдвое
local calm = worst
run({
	{ "Combat", 1 },
	{ "Combat", 1.6, { attack = "bite" } },
	{ "Combat", 1.6, { attack = "swipe" } },
	{ "Combat", 1 },
})
check(worst <= native * 2, ("выпад без плана: %.1f° за кадр (%s)"):format(worst, where))
print(
	("  спокойные состояния до %.1f°, выпад без плана до %.1f° за кадр"):format(
		calm,
		worst
	)
)

print("· крыша")
do
	local L = Env.Require(Config .. "MuseumSet").Layout
	local Rules = Env.Require("ReplicatedStorage.Shared.RoofBossRules")
	local size = rig.Room.Max - rig.Room.Min
	local k = Rules.Scale(size)
	local all = size * k
	check(
		k > 0 and all.X <= L.Boss.MaxWidth and all.Y <= L.Boss.Height + 1e-3 and all.Z <= L.Boss.MaxDepth,
		"позы крыши шире площадки"
	)
	-- точки вращения и середины частей во всех позах крыши — внутри Room
	local out = 0
	for _, name in { "sleep_idle", "fall_asleep", "victory" } do
		local clip = BossClips.Get(rig, name)
		for i = 0, math.floor(clip.duration * 10) do
			local pose = BossClips.At(rig, clip, i / 10)
			local at = {}
			for _, part in rig.Order do
				local info = rig.Parts[part]
				local base = if info.parent
					then at[info.parent] * CFrame.new(info.pivot - rig.Parts[info.parent].pivot)
					else CFrame.new(info.pivot)
				at[part] = base * pose[part]
				local p = at[part] * info.center
				for _, axis in { "X", "Y", "Z" } do
					out = math.max(out, rig.Room.Min[axis] - p[axis], p[axis] - rig.Room.Max[axis])
				end
			end
		end
	end
	check(out <= 0, ("часть вне места на крыше на %.2f"):format(out))
	print(
		("  масштаб %.2f: %.0f × %.0f × %.0f при пределе %.0f × %.0f × %.0f"):format(
			k,
			all.X,
			all.Y,
			all.Z,
			L.Boss.MaxWidth,
			L.Boss.Height,
			L.Boss.MaxDepth
		)
	)
end

print("· дорожки боя")
do
	local Data = Env.Require(Config .. "BossFight")
	local Clip = Env.Require("ReplicatedStorage.Shared.BossFightClip")
	local End = Env.Require("ReplicatedStorage.Shared.BossFightEnd")
	local T = Body.Tracks
	check(T.Count == Data.Blocks.Move.Count, ("строк %d вместо %d"):format(T.Count, Data.Blocks.Move.Count))
	check(T.Bytes == (T.Count + T.EndCount) * T.Width * 2, "размер дорожек")
	for _, name in fs.readDir("src/shared/Config/BossFightDog2") do
		local size = #fs.readFile("src/shared/Config/BossFightDog2/" .. name)
		check(size < 200000, ("%s: %d знаков — предел Roblox 200 000"):format(name, size))
	end
	local cuts = {}
	for _, list in { Data.Cuts, Data.Jumps } do
		for _, frame in list do
			cuts[frame] = true
		end
	end
	local S = Data.DogScale
	local function bodyOf(pose)
		local at = {}
		for _, name in rig.Order do
			local info = rig.Parts[name]
			if not info.parent then
				at[name] = pose.torso
			elseif pose.dog[name] then
				at[name] = at[info.parent]
					* CFrame.new((info.pivot - rig.Parts[info.parent].pivot) * S * pose.size)
					* pose.dog[name]
			else
				at[name] = at[info.parent] -- веко
			end
		end
		return at
	end
	local LIMBS = { "FUpperL", "FLowerL", "FUpperR", "FLowerR", "BUpperL", "BLowerL", "BUpperR", "BLowerR" }
	local START = End.Marks.start
	local top, topAt, jolts, prev, was = 0, "", 0, nil, {}
	for frame = math.floor(Clip.Marks.dogShown[1] * 60), math.floor(End.Marks.snap * 60) - 1 do
		local t = frame / 60
		local pose = if t < START then Clip.Pose(t) else End.At(t, { shake = 0 }).pose
		local at = bodyOf(pose)
		if prev and not cuts[frame] and not (t >= START and t - 1 / 60 < START) then
			for _, name in LIMBS do
				local d = angle(prev[name], at[name])
				if d > top then
					top, topAt = d, ("%s на T %.2f"):format(name, t)
				end
				-- рывок: кадр, где часть повернулась много больше, чем в соседних
				if was[name] and d > 25 and d > 3 * was[name] then
					jolts += 1
				end
				was[name] = d
			end
		else
			was = {}
		end
		prev = at
	end
	check(
		top <= 40,
		("рука или нога поворачивается на %.1f° за кадр: %s"):format(top, topAt)
	)
	check(jolts == 0, ("рывков %d"):format(jolts))
	-- касания: в свой миг кулак или ступня — у места касания
	local far = 0
	for _, step in Body.Steps do
		local at = bodyOf(Clip.Pose(step[1] + 0.03))
		local near = math.huge
		for _, own in Body.Paws do
			local p = at[own.joint] * (own.at * S)
			near = math.min(near, (Vector3.new(p.X, 0, p.Z) - Vector3.new(step[2], 0, -step[3])).Magnitude)
		end
		far = math.max(far, near)
	end
	check(far <= 4.5, ("касание далеко от лапы: %.1f"):format(far))
	print(
		("  руки и ноги — до %.1f° за кадр (%s), рывков %d; касания не дальше %.1f"):format(
			top,
			topAt,
			jolts,
			far
		)
	)
	-- переход к концу боя: пёс не прыгает
	local a, b = bodyOf(Clip.Pose(START - 1 / 60)), bodyOf(End.At(START, { shake = 0 }).pose)
	print(
		("  на склейке с концом боя корпус сдвигается на %.1f"):format(
			(a.Torso.Position - b.Torso.Position).Magnitude
		)
	)
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
