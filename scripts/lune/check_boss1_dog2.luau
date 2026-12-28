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
-- Настоящий модуль: строка [1] в таблице NEW. С 2026-12-28 — true (D142 п. 8).
local source = fs.readFile("src/shared/Config/BossLooks.luau")
check(string.find(source, "%[1%] = true") ~= nil, "новый пёс выключен")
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
check(#rig.Order == 25, ("частей %d"):format(#rig.Order)) -- прежние, две цепи и гибкие места: таз, шея, кисти, стопы, конец хвоста
for _, name in Old.Order do
	check(rig.Parts[name] ~= nil, "нет части " .. name)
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
local LAG = { ChainL = true, ChainR = true, Tail = true, TailTip = true } -- качаются с запаздыванием: в позу ровно не приходят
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

print("· случайные дела в стойке")
do
	local idle, last, was, gaps, seen = rig.Idle, nil, nil, {}, {}
	local base = 1.8e9 + 3.3 -- часы сервера — секунды с 1970 года
	for i = 0, 30 * 600 do
		local clock = base + i / 30
		local clip, t, w = BossClips.Deed(rig, clock)
		local again, t2 = BossClips.Deed(rig, clock)
		check(clip == again and t == t2, "на одних часах разные дела")
		if clip then
			check(t >= 0 and t < clip.duration and w >= 0 and w <= 1, "дело вне своего клипа")
			local start = clock - t
			if not last or start - last > 1 then
				if last then
					table.insert(gaps, start - last)
				end
				check(clip.name ~= was, "два одинаковых дела подряд: " .. clip.name)
				last, was, seen[clip.name] = start, clip.name, true
			end
		end
	end
	local few, many = math.huge, 0
	for _, gap in gaps do
		few, many = math.min(few, gap), math.max(many, gap)
	end
	check(few >= 5.95 and many <= 10.05, ("между делами %.1f…%.1f с"):format(few, many))
	for _, name in idle.Clips do
		check(seen[name] == true, "за десять минут ни разу: " .. name)
		for _, last_ in { false, true } do
			local d, p = gap(edge(name, last_), BossAnim.Pose(rig, "combat"), true)
			check(d < 3 and p < 0.08, ("%s: край не в стойке, %.1f°"):format(name, d))
		end
	end
	-- начался шаг или выпад — дело гаснет, а не обрывается: см. смену состояний ниже по часам, где дело идёт
	local at = base
	repeat
		at += 0.1
		local clip, t = BossClips.Deed(rig, at)
	until clip and clip.name == "idle_sniff" and t > 1 and t < 1.2
	for _, how in { "шаг", "выпад" } do
		local prev, top = nil, 0
		for i = -30, 60 do
			local t = i / 60
			local pose = BossAnim.Sample(rig, {
				state = "Combat",
				t = 20 + t,
				clock = at + t,
				moving = how == "шаг" and t >= 0,
				movingT = if how == "шаг" and t >= 0 then t else nil,
				planKind = if how == "выпад" then "bite" else nil,
				planT = if how == "выпад" then t - 0.95 else nil,
			})
			if prev then
				top = math.max(top, (gap(prev, pose)))
			end
			prev = pose
		end
		check(
			top <= native,
			("дело обрывается скачком (%s): %.1f° за кадр"):format(how, top)
		)
		print(
			("  дело гаснет, %s: до %.1f° за кадр; между делами %.1f…%.1f с"):format(
				how,
				top,
				few,
				many
			)
		)
	end
end

print("· крыша")
do
	local L = Env.Require(Config .. "MuseumSet").Layout
	local Rules = Env.Require("ReplicatedStorage.Shared.RoofBossRules")
	local size = rig.Room.Max - rig.Room.Min
	local rest = 11.725 -- рост модели в стойке (габарит BossPreviews.Boss1)
	local k = Rules.Fit(Vector3.new(size.X, rest, size.Z), size)
	local all = size * k
	check(
		k > 0 and all.X <= L.Boss.MaxWidth + 1e-3 and all.Z <= L.Boss.MaxDepth + 1e-3,
		"позы крыши шире площадки"
	)
	check(rest * k <= L.Boss.Height + 1e-3 and rest * k >= 68, ("рост на крыше %.1f"):format(rest * k)) -- D112: выше Легендарного (67,5)
	-- точки вращения и середины частей во всех позах крыши — внутри Room
	local out = 0
	local poses = { "sleep_idle", "wake", "combat_idle", "fall_asleep", "victory" }
	for _, deed in rig.Roof do
		table.insert(poses, deed[1])
	end
	for _, name in poses do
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
		("  масштаб %.2f: рост в стойке %.1f из %.0f, в рыке %.0f; ширина %.0f из %.0f, глубина %.0f из %.0f"):format(
			k,
			rest * k,
			L.Boss.Height,
			all.Y,
			all.X,
			L.Boss.MaxWidth,
			all.Z,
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
	check(T.Bytes == T.Count * T.Width * 2 and T.Width == 8 + 3 * #T.Joints, "размер дорожек")
	check(
		T.From == math.floor(Clip.Marks.dogShown[1] * 60 + 0.5),
		"дорожки — не с появления пса"
	)
	check(
		T.From + T.Count >= math.floor(End.Marks.snap * 60),
		"дорожки кончаются раньше захлопывания"
	)
	check(
		T.EndFrom == math.floor(End.Marks.start * 60),
		"конец боя — не с выхода из комикса"
	)
	for _, frame in T.Cuts do
		check(
			frame == T.EndFrom or table.find(Data.Cuts, frame) ~= nil,
			"склейка дорожек не на склейке клипа: " .. frame
		)
	end
	for _, name in fs.readDir("src/shared/Config/BossFightDog2") do
		local size = #fs.readFile("src/shared/Config/BossFightDog2/" .. name)
		check(size < 200000, ("%s: %d знаков — предел Roblox 200 000"):format(name, size))
	end
	local cuts = {}
	for _, list in { Data.Cuts, T.Cuts } do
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
	local LIMBS = {}
	for _, name in T.Joints do
		if string.sub(name, 1, 5) ~= "Chain" then
			table.insert(LIMBS, name)
		end
	end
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
	-- конец боя: пёс целиком в кадре (окно 16 : 9; у телефона — шире), камера едет плавно
	local widest, highest, when, sharp, was2, eye = 0, 0, 0, 0, nil, nil
	for frame = math.ceil(End.Marks.lift * 60), math.floor(End.Marks.snap * 60) do
		local t = frame / 60
		local pose = End.At(t, { shake = 0 }).pose
		local at, view = bodyOf(pose), CFrame.lookAt(pose.eye, pose.look)
		local k = 1 / math.tan(math.rad(pose.fov) / 2)
		for name, cf in at do
			local info = rig.Parts[name]
			for i = 0, 7 do
				local corner = Vector3.new(i % 2 - 0.5, i // 2 % 2 - 0.5, i // 4 - 0.5) * 0.8 * info.size
				local p = view:PointToObjectSpace(cf * ((info.center + corner) * S * pose.size))
				widest = math.max(widest, math.abs(p.X / -p.Z) * k)
				if math.abs(p.Y / -p.Z) * k > highest then
					highest, when = math.abs(p.Y / -p.Z) * k, t
				end
			end
		end
		if eye then
			local go = pose.eye - eye
			if was2 then
				sharp = math.max(sharp, (go - was2).Magnitude)
			end
			was2 = go
		end
		eye = pose.eye
	end
	check(
		widest <= 1.7 and highest <= 1.02,
		("конец боя: пёс за кадром, %.2f × %.2f на T %.2f"):format(widest, highest, when)
	)
	check(sharp <= 0.05, ("камера конца боя дёргается: %.3f"):format(sharp))
	print(
		("  конец боя: пёс в кадре до %.2f по ширине (край 1.78) и %.2f по высоте (край 1, T %.2f), ход камеры меняется до %.3f за кадр"):format(
			widest,
			highest,
			when,
			sharp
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

print("· жизнь на крыше (D142 п. 12)")
do
	local Life = Env.Require("ReplicatedStorage.Shared.RoofBossLife")
	local C = Env.Require(Config .. "GameConfig").RoofBossLife
	local base = 1.8e9 + 17.3
	local function spec(plot: number, extra: any?): any
		local out = { phase = (plot - 1) / 5 * C.Every, born = false }
		for key, value in extra or {} do
			out[key] = value
		end
		return out
	end
	local function now(own: any, clock: number): any
		return Life.Read(Life.Plan(rig, own, clock), clock)
	end
	for _, deed in rig.Roof do
		check(math.abs(BossClips.Get(rig, deed[1]).duration - deed[2]) < 1e-3, "длина дела: " .. deed[1])
	end

	-- обычный час на пяти крышах
	local wakes, seen = {}, {}
	local fewStand, manyStand, fewGap, manyGap, awake = math.huge, 0, math.huge, 0, 0
	for plot = 1, 5 do
		local own = spec(plot)
		-- с начала сна: пробуждение посреди себя не меряется
		local clock = Life.Plan(rig, own, base).to
		local plan, state, combatAt, count, last, tick_ = nil, nil, 0, 0, nil, 0
		wakes[plot] = {}
		while clock < base + 3600 do
			if not plan or clock >= plan.to then
				plan = Life.Plan(rig, own, clock)
			end
			check(clock >= plan.from and clock < plan.to, "порядок действий не о том миге")
			local got = Life.Read(plan, clock)
			tick_ += 1
			local again = if tick_ % 7 == 0 then now(own, clock) else got
			check(
				got.state == again.state
					and math.abs(got.t - again.t) < 1e-3
					and (got.deed and got.deed.name) == (again.deed and again.deed.name),
				"вошедший позже видит другое: " .. got.state .. " и " .. again.state
			)
			if got.state ~= state then
				if got.state == "Wake" then
					table.insert(wakes[plot], clock)
				elseif got.state == "Combat" then
					combatAt, count = clock, 0
				elseif got.state == "ToStand" then
					fewStand, manyStand = math.min(fewStand, clock - combatAt), math.max(manyStand, clock - combatAt)
					check(count >= 1 and count <= 2, "дел за пробуждение: " .. count)
				end
				state = got.state
			end
			awake += if state == "Sleep" then 0 else 0.1 / 5
			local name = got.deed and got.deed.name
			if name and name ~= last then
				check(state == "Combat", "дело не в стойке: " .. state)
				check(count > 0 or clock - combatAt >= C.Look[1] - 0.1, "не осмотрелся")
				count += 1
				seen[name] = (seen[name] or 0) + 1
			end
			last = name
			clock += 0.1
		end
		for i = 2, #wakes[plot] do
			local gap_ = wakes[plot][i] - wakes[plot][i - 1]
			fewGap, manyGap = math.min(fewGap, gap_), math.max(manyGap, gap_)
		end
	end
	check(fewGap >= 60 and manyGap <= 90, ("просыпается раз в %.1f…%.1f с"):format(fewGap, manyGap))
	check(fewStand >= 11.8 and manyStand <= 15.2, ("стоит %.1f…%.1f с"):format(fewStand, manyStand))
	for _, deed in rig.Roof do
		check((seen[deed[1]] or 0) >= 10, "за час ни разу или редко: " .. deed[1])
	end
	local apart = math.huge
	for a = 1, 5 do
		for b = a + 1, 5 do
			for _, x in wakes[a] do
				for _, y in wakes[b] do
					apart = math.min(apart, math.abs(x - y))
				end
			end
		end
	end
	check(apart >= 4, ("две крыши просыпаются почти разом: %.1f с"):format(apart))
	print(
		("  обычно: раз в %.0f…%.0f с, стоит %.1f…%.1f с, не спит %.0f %% времени; крыши врозь на %.1f с и больше"):format(
			fewGap,
			manyGap,
			fewStand,
			manyStand,
			awake / 36,
			apart
		)
	)

	-- своя гроза: рык, стойка до конца, сон
	local STORM = Env.Require(Config .. "BossStorm")
	check(C.Quiet < STORM.Cut, "обрыв грозы отменит начатый рык")
	local fewRoar, manyRoar, late, storms = math.huge, 0, 0, 0
	for i = 0, 119 do
		local growlAt = base + i * 45.7
		local lieAt = growlAt + (i * 7.31) % 75
		local own =
			spec(i % 5 + 1, { growlAt = growlAt, riseAt = growlAt - (i % 4) * 0.4, lieAt = lieAt, born = i % 6 == 0 })
		storms += 1
		local clock, lastRoar, state, asleep = growlAt, nil, nil, nil
		check(now(own, growlAt + 0.001).state == "Victory", "молния — а рыка нет")
		local plan = Life.Plan(rig, own, clock)
		while clock < growlAt + 130 do
			if clock >= plan.to then
				plan = Life.Plan(rig, own, clock)
			end
			local got = Life.Read(plan, clock)
			if got.state ~= state then
				if got.state == "Victory" then
					if lastRoar then
						fewRoar, manyRoar = math.min(fewRoar, clock - lastRoar), math.max(manyRoar, clock - lastRoar)
						check(clock <= lieAt - C.Quiet + 0.15, "рык под самый конец грозы")
					end
					lastRoar = clock
				elseif got.state == "Sleep" and not asleep then
					asleep = clock
				elseif got.state == "Wake" then
					check(
						asleep ~= nil and clock - asleep >= C.Rest - 0.2,
						"проснулся сразу после грозы"
					)
				end
				state = got.state
			end
			if clock < lieAt then
				check(
					state == "Victory" or state == "ToCombat" or state == "Combat",
					"лёг до конца грозы: " .. state
				)
			end
			clock += 0.1
		end
		check(asleep ~= nil, "после грозы не уснул")
		late = math.max(late, (asleep or 0) - lieAt)
		-- гроза оборвалась в миг cut: до него всё как было
		local cut = growlAt + (lieAt - growlAt) * 0.6
		local short = table.clone(own)
		short.lieAt = math.min(lieAt, cut + STORM.Cut)
		for k = 0, 20 do
			local at = growlAt - 1.5 + (cut - growlAt + 1.5) * k / 20.001
			local a, b = now(own, at), now(short, at)
			check(
				a.state == b.state
					and math.abs(a.t - b.t) < 1e-3
					and (a.deed and a.deed.name) == (b.deed and b.deed.name),
				"обрыв грозы меняет прошлое: " .. a.state .. " и " .. b.state
			)
		end
		check(math.abs(Life.Down(rig, own) - (asleep or 0)) < 0.2, "Down не о том миге")
	end
	check(fewRoar >= 19.8 and manyRoar <= 25.2, ("рык раз в %.1f…%.1f с"):format(fewRoar, manyRoar))
	check(late <= 6, ("после грозы не спит ещё %.1f с"):format(late))
	print(
		("  гроза (%d проверено): рык раз в %.1f…%.1f с; после её конца спит не позже %.1f с"):format(
			storms,
			fewRoar,
			manyRoar,
			late
		)
	)

	-- поза: без скачков, кулаки и ступни не едут по плите, всё внутри места на крыше
	local function pointsOf(pose: any): any
		local at = {}
		for _, part in rig.Order do
			local info = rig.Parts[part]
			at[part] = (
				if info.parent
					then at[info.parent] * CFrame.new(info.pivot - rig.Parts[info.parent].pivot)
					else CFrame.new(info.pivot)
			) * pose[part]
		end
		return at
	end
	local HOLD = { "FHandL", "FHandR", "BFootL", "BFootR" }
	local function soles(at: any): any
		local out = {}
		for _, name in HOLD do
			local info = rig.Parts[name]
			out[name] = at[name] * (info.center - Vector3.new(0, info.size.Y / 2, 0))
		end
		return out
	end
	local rest = soles(pointsOf(BossAnim.Pose(rig, "combat")))
	local fast, whereFast, shift, whereShift, out = 0, "", 0, "", 0
	local jump = 0 -- вскакивает к молнии: быстрее обычного подъёма, так и надо
	local function watch(own: any, from: number, to: number, title: string)
		local prev, planted = nil, {}
		local plan = Life.Plan(rig, own, from)
		for i = 0, math.floor((to - from) * 60) do
			local clock = from + i / 60
			if clock >= plan.to then
				plan = Life.Plan(rig, own, clock)
			end
			local input = Life.Read(plan, clock)
			local pose = BossAnim.Sample(rig, input)
			local at = pointsOf(pose)
			local own_ = soles(at)
			if prev then
				local d = gap(prev, pose)
				if input.state == "Wake" and own.growlAt and clock < own.growlAt then
					jump = math.max(jump, d)
				elseif d > fast then
					fast, whereFast = d, ("%s, %s %.2f с"):format(title, input.state, input.t)
				end
			end
			for _, name in HOLD do
				-- на плите — не выше стойки больше чем на 0,05: место касания не меняется
				local p = own_[name]
				if input.state == "Sleep" or p.Y > rest[name].Y + 0.05 then
					planted[name] = nil
				elseif not planted[name] then
					planted[name] = p
				else
					local go = Vector3.new(p.X - planted[name].X, 0, p.Z - planted[name].Z).Magnitude
					if go > shift then
						shift, whereShift = go, ("%s, %s, %s %.2f с"):format(title, name, input.state, input.t)
					end
				end
			end
			for _, part in rig.Order do
				local p = at[part] * rig.Parts[part].center
				for _, axis in { "X", "Y", "Z" } do
					out = math.max(out, rig.Room.Min[axis] - p[axis], p[axis] - rig.Room.Max[axis])
				end
			end
			prev = pose
		end
	end
	for plot = 1, 5 do
		local own = spec(plot)
		local plan = Life.Plan(rig, own, base)
		watch(own, plan.to - 24, plan.to + 1, "пробуждение " .. plot)
	end
	for i = 1, 6 do
		local growlAt = base + i * 31.7
		local own = spec(i % 5 + 1, { growlAt = growlAt, riseAt = growlAt - 1, lieAt = growlAt + i * 9.3 })
		watch(own, growlAt - 3, growlAt + i * 9.3 + 9, "гроза " .. i)
	end
	check(
		fast <= native * 1.25,
		("скачок позы: %.1f° за кадр (%s), клипы — %.1f°"):format(fast, whereFast, native)
	)
	check(jump <= native * 2, ("вскакивает рывком: %.1f° за кадр"):format(jump))
	check(out <= 0, ("часть вне места на крыше на %.2f"):format(out))
	print(("  поза: до %.1f° за кадр (%s)"):format(fast, whereFast))
	print(
		("  опора проезжает по плите до %.2f ст. модели (%s)"):format(shift, whereShift)
	)
	check(rig.Room.Min.Y == 0, "низ места на крыше — не подошвы")
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
