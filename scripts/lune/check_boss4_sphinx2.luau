--!nocheck
-- Проверка нового Сфинкса (босс 4, вид 104, D142 п. 17) без Roblox Studio: переключатель выключен и ведёт на новые меши,
-- карты и скелет, прежний Сфинкс на месте; 36 частей сходятся в скелете, мешах и позах; клипы идут в ногу с Config/Battle
-- и стыкуются (засыпание длиннее, чем даёт игра, — его конец идёт уже во сне); состояния подряд — без скачков и пустых
-- чисел; на крыше музея рост — по макушке (Crown), место (Room) — по телу, лапам и хвосту, крылья — отдельно (Wings);
-- живёт там сам, без грозы пса. Кино-боя у него нет. Крылья и соседние Легендарные — check_roof_wings.luau.
-- Пока модель не загружена (нет assets/models/Boss4Sphinx2_meshids.json), меши и карты не проверяются, а вид обязан быть
-- выключен. Источники — Config/BossLooks, Config/Boss4Sphinx2Rig, Config/Boss4Sphinx2Clips, Config/BossModels,
-- Shared/BossClips, Shared/RoofBossRules, Shared/RoofBossLife.
-- Запуск из корня репозитория: lune run scripts/lune/check_boss4_sphinx2.luau [Old | X3]. Ошибка — код 1.

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Env = require("./env")
local SET = Env.UseArgSet() -- набор музея: Old или X3 (D117)
local CFrame, Vector3 = Env.roblox.CFrame, Env.roblox.Vector3
local Config = "ReplicatedStorage.Shared.Config."
local ZONE, LOOK = 4, 104
local ON = false -- включён ли новый вид в игре; когда включат (Config/BossLooks) — поменять и здесь

local failed, passed = 0, 0
local shown: { [string]: boolean } = {}
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		if not shown[message] then -- одна и та же ошибка на тысяче кадров — одной строкой
			shown[message] = true
			print("  ОШИБКА " .. message)
		end
	end
end
local function finite(x: any): boolean
	return type(x) == "number" and x == x and math.abs(x) < math.huge
end
local function angle(a, b): number
	local _, turn = (a:Inverse() * b):ToAxisAngle()
	local d = math.deg(math.abs(turn)) % 360
	return if d > 180 then 360 - d else d
end
local function count(list: any): number
	local n = 0
	for _ in list do
		n += 1
	end
	return n
end

print("· переключатель")
do
	-- настоящий модуль: в игре атрибут NewBoss4 не действует, в Studio — выбирает вид
	local source = fs.readFile("src/shared/Config/BossLooks.luau")
	local function looks(studio: boolean, own: any): any
		local env = {
			type = type,
			game = {
				GetService = function()
					return {
						IsStudio = function()
							return studio
						end,
					}
				end,
			},
			workspace = {
				GetAttribute = function(_, name)
					return if name == "NewBoss" .. ZONE then own else nil
				end,
			},
		}
		return luau.load(source, { debugName = "BossLooks", environment = env })()
	end
	local function is(got: any, on: boolean, title: string)
		check(
			got.IsNew(ZONE) == on and got.Id(ZONE) == (if on then LOOK else ZONE),
			("%s: IsNew %s, Id %s"):format(title, tostring(got.IsNew(ZONE)), tostring(got.Id(ZONE)))
		)
	end
	is(looks(false, nil), ON, "в игре")
	is(looks(false, not ON), ON, "в игре, атрибут NewBoss4 не должен действовать")
	is(looks(true, nil), ON, "в Studio без атрибута")
	is(looks(true, true), true, "в Studio, NewBoss4 = true")
	is(looks(true, false), false, "в Studio, NewBoss4 = false")
	is(looks(true, "да"), ON, "в Studio, NewBoss4 — не true и не false")
	-- переключатель читают и сервер, и клиент
	for _, file in { "src/server/Services/BossService.luau", "src/client/Controllers/BossAnimController.luau" } do
		local text = fs.readFile(file)
		check(
			string.find(text, "IsNew%(4%) then%s+RIGS%[4%] = Boss4Sphinx2Rig") ~= nil,
			"вид 104 берёт не новый скелет: " .. file
		)
	end
end
Env.UseNewBoss(ZONE)
local Looks = Env.Require(Config .. "BossLooks")
check(Looks.IsNew(ZONE) and Looks.Id(ZONE) == LOOK and not Looks.IsNew(1), "Env.UseNewBoss(4) — не вид 104")
local BossModels = Env.Require(Config .. "BossModels")
local rig = Env.Require(Config .. "Boss4Sphinx2Rig")
local model = BossModels[LOOK]
local LOADED = fs.isFile("assets/models/Boss4Sphinx2_meshids.json") -- модель и карты уже в Roblox
local WING = { WingL = true, WingR = true, WingTipL = true, WingTipR = true }
if not LOADED then
	print(
		"  модель ещё не загружена: меши и карты не проверяются, вид 104 должен быть выключен"
	)
	check(
		not ON and model == nil,
		"вид 104 включён или записан в BossModels до загрузки"
	)
end
do
	local Old = Env.Require(Config .. "Boss4SphinxRig")
	local old = BossModels[ZONE]
	check(old ~= nil and #Old.Order > 0, "прежнего Сфинкса нет")
	for _, name in Old.Order do
		check(type(old.meshes[name]) == "string", "у прежнего Сфинкса нет меша " .. name)
	end
	for group, maps in old.maps do
		check(
			fs.isFile(("src/server/Looks/Boss%d_%s.model.json"):format(ZONE, group)),
			"у прежнего Сфинкса нет шаблона карт " .. group
		)
		check(maps.color ~= nil, "у прежнего Сфинкса нет карты цвета " .. group)
	end
	if LOADED then
		check(model ~= nil and model.name == old.name, "имя нового — не прежнее")
		check(model.turn == old.turn, "поворот мешей — не прежний")
	end
end

print("· скелет, меши, карты")
do
	check(#rig.Order == 36, ("частей %d, а не 36"):format(#rig.Order))
	check(count(rig.Parts) == #rig.Order, ("в Parts частей %d"):format(count(rig.Parts)))
	local ids = if LOADED then serde.decode("json", fs.readFile("assets/models/Boss4Sphinx2_meshids.json")) else {}
	if LOADED then
		check(count(model.meshes) == #rig.Order, ("мешей %d"):format(count(model.meshes)))
		check(count(ids) == #rig.Order, ("в списке загрузки мешей %d"):format(count(ids)))
	end
	local seen, mesh, groups, roots = {}, {}, {}, 0
	for _, name in rig.Order do
		local info = rig.Parts[name]
		check(not seen[name], "часть в Order дважды: " .. name)
		if not info then
			check(false, "в Parts нет части " .. name)
			continue
		end
		roots += if info.parent then 0 else 1
		check(info.parent == nil or seen[info.parent] == true, "родитель позже части: " .. name)
		seen[name] = true
		if LOADED then
			local id = model.meshes[name]
			check(type(id) == "string" and string.match(id, "^rbxassetid://%d+$") ~= nil, "нет меша " .. name)
			check(
				mesh[id] == nil,
				("один меш у двух частей: %s и %s"):format(name, tostring(mesh[id]))
			)
			mesh[id or name] = name
			check(
				id == ("rbxassetid://%.0f"):format(ids[name] or 0),
				"меш не тот, что загружен: " .. name
			)
		end
		groups[info.map] = true
		check(
			finite(info.size.Magnitude) and info.size.X > 0 and info.size.Y > 0 and info.size.Z > 0,
			"пустой габарит: " .. name
		)
		check(finite(info.pivot.Magnitude) and finite(info.center.Magnitude), "пустая точка: " .. name)
	end
	check(roots == 1, ("корней скелета %d"):format(roots))
	for _, id in BossModels[ZONE].meshes do
		check(mesh[id] == nil, "меш прежнего Сфинкса у нового: " .. id)
	end

	-- карты: группы скелета = группы модели = шаблоны Looks, номера те же, что загружены
	local uploaded = if LOADED
		then serde.decode("json", fs.readFile("assets/textures/art/Boss4Sphinx2_maps.json"))
		else {}
	local GLOW = { Head = true, Body = true, Wings = true, Limbs = true } -- глаза и камни: светится что-то в каждой группе
	local paints = {}
	check(count(groups) == 4, "групп карт в скелете не четыре")
	check(not LOADED or count(model.maps) == 4, "групп карт у модели не четыре")
	for group in groups do
		check(GLOW[group] ~= nil, "чужая группа карт " .. group)
		if not LOADED then
			for _, kind in { "color", "normal", "glow" } do
				local file = ("assets/textures/art/Boss4Sphinx2/Boss4Sphinx2_%s_%s.png"):format(group, kind)
				check(fs.isFile(file), "нет карты к загрузке: " .. file)
			end
			continue
		end
		local maps, file = model.maps[group], ("src/server/Looks/Boss%d_%s.model.json"):format(LOOK, group)
		check(maps ~= nil, "нет карт группы " .. group)
		check(fs.isFile(file), "нет шаблона " .. file)
		if not maps or not fs.isFile(file) then
			continue
		end
		local look = serde.decode("json", fs.readFile(file))
		local own = look.Properties
		check(look.ClassName == "SurfaceAppearance", "шаблон — не SurfaceAppearance: " .. group)
		check((maps.glow ~= nil) == (GLOW[group] == true), "свечение не у той группы: " .. group)
		check(own.ColorMap == maps.color, "в шаблоне другая карта цвета: " .. group)
		check(own.NormalMap == maps.normal, "в шаблоне другая карта рельефа: " .. group)
		check(
			own.EmissiveMaskContent == maps.glow,
			"в шаблоне другая карта свечения: " .. group
		)
		check(
			if maps.glow then (own.EmissiveStrength or 0) > 0 else own.EmissiveStrength == nil,
			"сила свечения не по карте: " .. group
		)
		check(maps.color ~= nil and maps.normal ~= nil, "нет карты цвета или рельефа: " .. group)
		for kind, id in maps do
			check(string.match(id, "^rbxassetid://%d+$") ~= nil, ("пустая карта %s %s"):format(group, kind))
			check(paints[id] == nil, "карта повторяется: " .. id)
			paints[id] = true
			check(
				id == ("rbxassetid://%.0f"):format(uploaded[group][kind] or 0),
				("карта не та, что загружена: %s %s"):format(group, kind)
			)
		end
		for key, value in own do
			check(value ~= "" and value ~= "rbxassetid://0", ("в шаблоне %s пусто: %s"):format(group, key))
		end
	end

	-- части, названные в таблицах скелета, — настоящие
	local function real(list: any, title: string)
		local named = {}
		for _, name in list do
			check(rig.Parts[name] ~= nil, ("%s: нет части %s"):format(title, tostring(name)))
			check(not named[name], ("%s: дважды %s"):format(title, tostring(name)))
			named[name] = true
		end
		check(next(named) ~= nil, title .. ": пусто")
	end
	local function keys(map: any): { string }
		local out = {}
		for name in map do
			table.insert(out, name)
		end
		return out
	end
	real(rig.Still, "Still")
	real(rig.HeadParts, "HeadParts")
	real(keys(rig.DoubleSided), "DoubleSided")
	for name in WING do
		check(rig.Parts[name] ~= nil, "нет крыла " .. name)
		check(table.find(rig.Still, name) ~= nil, "в показе поимки крыло качается: " .. name)
	end
	for name, own in rig.DoubleSided do
		check(own == true, "DoubleSided — не true: " .. name)
	end

	-- позы: все части, только числа, поворот без растяжения
	for _, name in { "combat", "stand", "sleep" } do
		local pose = rig.Poses[name]
		check(pose ~= nil, "нет позы " .. name)
		check(count(pose or {}) == #rig.Order, ("в позе %s частей %d"):format(name, count(pose or {})))
		for _, part in rig.Order do
			local n = pose and pose[part]
			local whole = n ~= nil and #n == 12
			for i = 1, 12 do
				whole = whole and finite(n[i])
			end
			check(whole, ("поза %s, %s: не двенадцать чисел"):format(name, part))
			if whole then
				local off = 0
				for a = 0, 2 do
					for b = a, 2 do
						local dot = 0
						for c = 1, 3 do
							dot += n[3 + a * 3 + c] * n[3 + b * 3 + c]
						end
						off = math.max(off, math.abs(dot - (if a == b then 1 else 0)))
					end
				end
				check(off < 1e-3, ("поза %s, %s: поворот искажён на %.4f"):format(name, part, off))
			end
		end
	end
end

print("· клипы")
local BossAnim = Env.Require("ReplicatedStorage.Shared.BossAnim")
local BossClips = Env.Require("ReplicatedStorage.Shared.BossClips")
local Battle = Env.Require(Config .. "Battle")
local tl = Battle.Timeline
local LIDS = { EyelidL = true, EyelidR = true } -- веки моргают быстро, так и надо
local function gap(a, b): (number, number, string)
	local deg, pos, who = 0, 0, ""
	for _, name in rig.Order do
		if LIDS[name] then
			continue
		end
		local turn = angle(a[name], b[name])
		if turn > deg then
			deg, who = turn, name
		end
		pos = math.max(pos, (a[name].Position - b[name].Position).Magnitude)
	end
	return deg, pos, who
end
local function whole(pose: any): boolean
	for _, name in rig.Order do
		local cf = pose[name]
		if cf == nil then
			return false
		end
		for _, n in { cf:GetComponents() } do
			if not finite(n) then
				return false
			end
		end
	end
	return true
end
-- Части в осях модели: точка вращения и поворот каждой.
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
-- Габарит части в осях модели: наименьшие и наибольшие числа углов коробки.
local function boxOf(at: any, part: string): (any, any)
	local info = rig.Parts[part]
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for i = 0, 7 do
		local corner = Vector3.new(i % 2 - 0.5, i // 2 % 2 - 0.5, i // 4 - 0.5) * info.size
		local p = at[part] * (info.center + corner)
		lo, hi = lo:Min(p), hi:Max(p)
	end
	return lo, hi
end

-- имя: длина в секундах, по кругу ли
local CLIPS = {
	sleep_idle = { 6.4, true },
	wake = { 2.4, false },
	combat_idle = { 6.4, true },
	walk = { 1.1, true },
	heavy_paw = { 1.3, false },
	tail_strike = { 1.4, false },
	hit = { 0.467, false },
	victory = { 2.2, false },
	defeat = { 2.4, false },
	fall_asleep = { 2.4, false }, -- игра даёт 1,6: конец идёт уже во сне (Shared/BossClips, sleeping)
	idle_yawn = { 3.4, false },
	idle_stretch = { 4.4, false },
	idle_wings = { 3, false },
	idle_tail = { 3.8, false },
	roof_wings = { 3, false }, -- то же дело на крыше: крылья выше и уже, рядом Легендарные
}
do
	check(#rig.Clips.Names == count(CLIPS), ("клипов %d"):format(#rig.Clips.Names))
	for _, name in rig.Clips.Names do
		local own = CLIPS[name]
		check(own ~= nil, "лишний клип " .. name)
		-- числа — до разбора: BossClips.Get выравнивает кватернионы и убирает массив
		local data = rig.Clips.Load(name)
		local bad, long, k = 0, 0, 1
		local moved = {}
		for _, part in data.moved do
			check(
				rig.Parts[part] ~= nil,
				("%s: сдвиг у несуществующей части %s"):format(name, part)
			)
			moved[part] = true
		end
		for _ = 1, data.frames do
			for _, part in rig.Order do
				local sum = 0
				for i = 0, 3 do
					local n = data.data[k + i]
					bad += if finite(n) then 0 else 1
					sum += (n or 0) ^ 2
				end
				long = math.max(long, math.abs(math.sqrt(sum) - 1))
				k += 4
				if moved[part] then
					for i = 0, 2 do
						bad += if finite(data.data[k + i]) then 0 else 1
					end
					k += 3
				end
			end
		end
		check(bad == 0 and k == #data.data + 1, ("%s: пустых чисел %d"):format(name, bad))
		check(long < 2e-3, ("%s: кватернион длиной не 1, на %.4f"):format(name, long))
		local clip = BossClips.Get(rig, name)
		check(clip.name == name, "клип под чужим именем: " .. name)
		check(own == nil or clip.loop == own[2], name .. ": по кругу или нет — не так")
		check(
			own == nil or own[1] == nil or math.abs(clip.duration - own[1]) < 1e-3,
			("%s: длина %.3f"):format(name, clip.duration)
		)
		local frames = clip.duration * clip.fps + (if clip.loop then 0 else 1)
		check(
			math.abs(frames - clip.count) < 0.02,
			("%s: кадров %d, а надо %.2f"):format(name, clip.count, frames)
		)
	end
	check(rig.Clips.Load("нет такого") == nil, "Load неизвестного клипа — не nil")

	-- в ногу с Config/Battle
	local function long(name: string): number
		return BossClips.Get(rig, name).duration
	end
	for _, own in
		{
			{ "wake", tl.Wake + tl.StandUp + tl.ToCombat },
			{ "victory", tl.Victory },
			{ "defeat", tl.Defeat },
		}
	do
		check(
			math.abs(long(own[1]) - own[2]) < 1e-3,
			("%s: %.2f с, а в Battle.Timeline %.2f"):format(own[1], long(own[1]), own[2])
		)
	end
	-- засыпание длиннее часов игры: конец клипа идёт в начале сна и переходит в его цикл
	do
		local rest = long("fall_asleep") - tl.FallAsleep
		local fall, sleep = BossClips.Get(rig, "fall_asleep"), BossClips.Get(rig, "sleep_idle")
		check(rest > 0.5 and rest < 1, ("засыпание доигрывает во сне %.2f с"):format(rest))
		local function asleep(t: number): any
			return BossAnim.Sample(rig, { state = "Sleep", t = t, clock = t, moving = false })
		end
		check(
			(gap(asleep(0), BossClips.At(rig, fall, tl.FallAsleep))) < 0.01,
			"сон начинается не там, где лёг"
		)
		for _, t in { rest, rest + 0.5, sleep.duration + rest } do
			check(
				(gap(asleep(t), BossClips.At(rig, sleep, t))) < 0.01,
				("на %.1f с сна — ещё засыпание"):format(t)
			)
		end
		-- у остальных боссов клип не длиннее часов игры — для них сон прежний
		for _, name in { "Boss1Dog2Rig", "Boss2Brute2Rig", "Boss4SphinxRig", "Boss5YetiRig", "Boss10DragonRig" } do
			local other = Env.Require(Config .. name)
			check(
				BossClips.Get(other, "fall_asleep").duration <= tl.FallAsleep + 1e-3,
				name .. ": засыпание тоже длиннее часов игры"
			)
		end
	end
	local boss = Battle.Bosses[ZONE]
	check(
		count(rig.AttackClips) == 2 and rig.AttackDefault == rig.AttackClips.bite,
		"выпады — не heavy_paw и tail_strike"
	)
	for kind, own in
		{
			bite = { "heavy_paw", 0.45, "лапа в землю" },
			swipe = { "tail_strike", 0.5, "хвост попал" },
		}
	do
		local name, lead, event = own[1], own[2], own[3]
		check(rig.AttackClips[kind] == name, ("выпад %s — не клип %s"):format(kind, name))
		local clip = BossClips.Get(rig, name)
		check(math.abs(clip.lead - lead) < 1e-6, ("%s: начало выпада %.3f"):format(name, clip.lead))
		local blow = lead + Battle.HitDelay -- миг урона на часах клипа
		for _, input in
			{
				{ attackKind = kind, attackT = Battle.HitDelay, attackSeq = 1 }, -- без плана догоняет к попаданию
				{ attackKind = kind, attackT = Battle.HitDelay, attackSeq = 1, attackPlanT = Battle.HitDelay },
			}
		do
			local got, tau, weight = BossClips.Attack(rig, input)
			check(
				got == clip and math.abs(tau - blow) < 1e-6 and weight == 1,
				("%s: в миг урона клип на %.3f с, сила %.2f"):format(name, tau, weight)
			)
		end
		check(
			clip.lead <= Battle.AttackPlan.Freeze,
			name .. ": замах длиннее, чем застывает план"
		)
		check(
			clip.duration <= boss.AttackInterval + 1e-6,
			name .. ": клип длиннее, чем между выпадами"
		)
		-- касание по событию и на деле: лапа после замаха снова на земле; кисть хвоста хлестнула вокруг тела и дальше всего впереди
		local touch = clip.events[event]
		check(touch ~= nil, ("%s: нет события «%s»"):format(name, event))
		local track, last = {}, math.floor(clip.duration * 60 + 0.5)
		for i = 0, last do
			local lo, hi =
				boxOf(pointsOf(BossClips.At(rig, clip, i / 60)), if name == "heavy_paw" then "FPawR" else "Tassel")
			track[i] = if name == "heavy_paw" then lo.Y else -hi.Z
		end
		local when, best = 0, -math.huge
		if name == "heavy_paw" then
			for i = 0, math.floor(blow * 60) do
				if track[i] > best then
					when, best = i, track[i]
				end
			end
			while when < last and track[when] > 0.35 do
				when += 1
			end
		else
			for i = 0, last do
				if -track[i] > best + 1e-3 then
					when, best = i, -track[i]
				end
			end
		end
		when /= 60
		check(
			touch ~= nil and touch <= blow and blow - touch <= 0.1,
			("%s: касание по событию %.2f, урон %.2f"):format(name, touch or -1, blow)
		)
		print(
			("  %s: выпад %.2f, касание %.2f (по модели — %.2f), урон %.2f с от начала клипа"):format(
				name,
				clip.lead,
				touch or -1,
				when,
				blow
			)
		)
		check(
			math.abs(when - blow) <= 0.1,
			("%s: касание по модели на %.2f, урон на %.2f"):format(name, when, blow)
		)
	end
end

-- стыки: края клипов — в позах, и конец каждого — начало следующего
local function edge(name: string, last: boolean): any
	local clip = BossClips.Get(rig, name)
	return BossClips.At(rig, clip, if last then clip.duration else 0)
end
do
	local worst, worstPos = 0, 0
	local function same(a: any, b: any, title: string)
		local d, p, who = gap(a, b)
		check(d < 3 and p < 0.08, ("%s: %.2f° (%s), %.3f ст."):format(title, d, who, p))
		worst, worstPos = math.max(worst, d), math.max(worstPos, p)
	end
	local pose = {
		combat = BossAnim.Pose(rig, "combat"),
		stand = BossAnim.Pose(rig, "stand"),
		sleep = BossAnim.Pose(rig, "sleep"),
	}
	same(pose.combat, pose.stand, "стойка и поза stand")
	local ends = {
		{ "sleep_idle", "sleep", "sleep" },
		{ "wake", "sleep", "combat" },
		{ "combat_idle", "combat", "combat" },
		{ "heavy_paw", "combat", "combat" },
		{ "tail_strike", "combat", "combat" },
		{ "hit", "combat", "combat" },
		{ "victory", "combat", "stand" },
		{ "defeat", "combat", "stand" },
		{ "fall_asleep", "stand", "sleep" },
	}
	for _, name in rig.Idle.Clips do
		table.insert(ends, { name, "combat", "combat" })
	end
	table.insert(ends, { "roof_wings", "combat", "combat" })
	for _, own in ends do
		same(edge(own[1], false), pose[own[2]], ("начало %s — поза %s"):format(own[1], own[2]))
		same(edge(own[1], true), pose[own[3]], ("конец %s — поза %s"):format(own[1], own[3]))
	end
	for _, own in
		{
			{ "sleep_idle", "wake" },
			{ "wake", "combat_idle" },
			{ "combat_idle", "heavy_paw" },
			{ "heavy_paw", "combat_idle" },
			{ "combat_idle", "tail_strike" },
			{ "tail_strike", "combat_idle" },
			{ "combat_idle", "victory" },
			{ "combat_idle", "defeat" },
			{ "victory", "fall_asleep" },
			{ "defeat", "fall_asleep" },
			{ "combat_idle", "fall_asleep" },
			{ "fall_asleep", "sleep_idle" },
		}
	do
		same(edge(own[1], true), edge(own[2], false), ("%s → %s"):format(own[1], own[2]))
	end
	-- круг замкнут: последний кадр → первый не быстрее соседних кадров
	for _, name in { "sleep_idle", "combat_idle", "walk" } do
		local clip = BossClips.Get(rig, name)
		local step = 0
		for i = 1, clip.count - 1 do
			step = math.max(step, (gap(clip.frames[i], clip.frames[i + 1])))
		end
		local d = gap(clip.frames[clip.count], clip.frames[1])
		check(
			d <= step * 1.05 + 0.1,
			("%s: круг не замкнут, %.1f° против %.1f°"):format(name, d, step)
		)
	end
	print(("  стыки: до %.2f° и %.3f ст."):format(worst, worstPos))
end

print("· состояния подряд")
-- быстрее, чем сами клипы, состояния не сменяются; в самих клипах — ни рывка: кадр, где часть повернулась много больше,
-- чем в соседних
local native, nativePos, nativeWhere = 0, 0, ""
do
	local jolts, joltAt = 0, ""
	for _, name in rig.Clips.Names do
		local clip = BossClips.Get(rig, name)
		local prev, before, was = nil, {}, {}
		for i = 0, math.floor(clip.duration * 60) do
			local pose = BossClips.At(rig, clip, i / 60)
			if prev then
				local d, p, who = gap(prev, pose)
				if d > native then
					native, nativeWhere = d, ("%s, %s, %.2f с"):format(name, who, i / 60)
				end
				nativePos = math.max(nativePos, p)
				for _, part in rig.Order do
					local turn = angle(prev[part], pose[part])
					if not LIDS[part] and was[part] and before[part] then
						local calm = math.max(turn, before[part])
						if was[part] > 25 and was[part] > 3 * calm then
							jolts += 1
							joltAt = ("%s, %s, %.2f с, %.1f°"):format(name, part, (i - 1) / 60, was[part])
						end
					end
					before[part], was[part] = was[part], turn
				end
			end
			prev = pose
		end
	end
	check(jolts == 0, ("рывков в клипах %d: %s"):format(jolts, joltAt))
	check(
		native <= 45, -- больше всего — лапа в миг удара о землю: ложится на неё всей подошвой
		("в клипе часть поворачивается на %.1f° за кадр: %s"):format(
			native,
			nativeWhere
		)
	)
	print(("  клипы: до %.1f° (%s) и %.2f ст. за кадр"):format(native, nativeWhere, nativePos))
end
-- { состояние, секунд, { attack, plan, moving, hit } }; возвращает самый большой поворот и сдвиг за кадр
-- (без дела: deed = false — выпады посреди дел проверяются отдельно)
local function run(states: { any }, deed: boolean?): (number, number, string)
	local prev, state, from = nil, nil, nil
	local clock, stateAt, lasted = 0, 0, 0
	local seq, attackAt, attack, planned = 0, nil, nil, false
	local moving, movingAt = false, -math.huge
	local worst, worstPos, where = 0, 0, ""
	for index, own in states do
		local extra = own[3] or {}
		if own[1] ~= state then
			from, lasted = state, clock - stateAt
			state, stateAt = own[1], clock
		end
		if (extra.moving == true) ~= moving then
			moving, movingAt = extra.moving == true, clock
		end
		if extra.attack then
			seq, attackAt, attack, planned = seq + 1, clock, extra.attack, extra.planned == true
		end
		local follow = states[index + 1]
		local plan = follow and follow[3] and follow[3].planned and follow[3].attack or nil
		local steps = math.floor(own[2] * 60 + 0.5)
		for i = 0, steps - 1 do
			local pose = BossAnim.Sample(rig, {
				state = state,
				t = clock - stateAt,
				moving = moving,
				movingT = if movingAt > -math.huge then clock - movingAt else nil,
				fromState = from,
				fromT = lasted,
				clock = clock,
				attackKind = attack,
				attackT = if attackAt then clock - attackAt else nil,
				attackPlanT = if attackAt and planned then clock - attackAt else nil,
				attackSeq = seq,
				planKind = plan,
				planT = if plan then (i - steps) / 60 else nil,
				planSeq = if plan then seq + 1 else nil,
				hitT = if extra.hit then i / 60 else nil,
				deed = deed,
			})
			check(whole(pose), "в позе пусто или не число: " .. own[1])
			if prev then
				local d, p, who = gap(prev, pose)
				if d > worst then
					worst, where = d, ("%s, %s, %.2f с"):format(own[1], who, i / 60)
				end
				worstPos = math.max(worstPos, p)
			end
			prev = pose
			clock += 1 / 60
		end
	end
	return worst, worstPos, where
end
do
	local WAKE = { { "Sleep", 2 }, { "Wake", tl.Wake }, { "StandUp", tl.StandUp }, { "ToCombat", tl.ToCombat } }
	local function after(list: { any }): { any }
		local out = table.clone(WAKE)
		for _, own in list do
			table.insert(out, own)
		end
		return out
	end
	local function calm(title: string, states: { any })
		local d, p, where = run(states)
		check(
			d <= native * 1.25,
			("%s быстрее клипов: %.1f° за кадр (%s), клипы — %.1f°"):format(
				title,
				d,
				where,
				native
			)
		)
		check(
			p <= nativePos * 1.25,
			("%s сдвигает на %.2f ст. за кадр, клипы — на %.2f"):format(title, p, nativePos)
		)
		print(("  %s: до %.1f° (%s) и %.2f ст. за кадр"):format(title, d, where, p))
	end
	calm(
		"погоня, удар по нему, победа",
		after({
			{ "Combat", 1.5 },
			{ "Combat", 2.3, { moving = true } },
			{ "Combat", 0.6, { moving = true, hit = true } },
			{ "Combat", 1 },
			{ "Combat", 0.6, { hit = true } },
			{ "Combat", 0.5 },
			{ "Victory", tl.Victory },
			{ "Return", 1.5, { moving = true } },
			{ "Return", 0.4 },
			{ "FallAsleep", tl.FallAsleep },
			{ "Sleep", 1 },
		})
	)
	calm(
		"победа и поражение, домой не ходил",
		after({
			{ "Combat", 0.7 },
			{ "Victory", tl.Victory },
			{ "FallAsleep", tl.FallAsleep },
			{ "Sleep", 1 },
			{ "Wake", tl.Wake },
			{ "StandUp", tl.StandUp },
			{ "ToCombat", tl.ToCombat },
			{ "Combat", 2 },
			{ "Defeat", tl.Defeat },
			{ "FallAsleep", tl.FallAsleep },
			{ "Sleep", 1 },
		})
	)
	calm("разбудили, пока засыпал", {
		{ "Combat", 1 },
		{ "FallAsleep", 0.8 },
		{ "Wake", tl.Wake },
		{ "StandUp", tl.StandUp },
		{ "ToCombat", tl.ToCombat },
		{ "Combat", 1 },
	})
	calm("выпады по плану, стоя и на ходу", {
		{ "Combat", 2 },
		{ "Combat", 1.4, { attack = "bite", planned = true } },
		{ "Combat", 1.4, { attack = "swipe", planned = true } },
		{ "Combat", 0.6, { attack = "bite", planned = true, hit = true } },
		{ "Combat", 1.4 },
		{ "Combat", 2, { moving = true } },
		{ "Combat", 1.4, { attack = "swipe", planned = true, moving = true } },
		{ "Combat", 1, { moving = true } },
		{ "Defeat", tl.Defeat },
	})
	-- выпад без плана начинается сразу с замаха: быстрее клипа, но не вдвое
	local d, _, where = run({
		{ "Combat", 1 },
		{ "Combat", 1.6, { attack = "bite" } },
		{ "Combat", 1.6, { attack = "swipe" } },
		{ "Combat", 1 },
	}, false)
	check(d <= native * 2, ("выпад без плана: %.1f° за кадр (%s)"):format(d, where))
	print(("  выпад без плана: до %.1f° за кадр (%s)"):format(d, where))
end

print("· случайные дела в стойке")
do
	local idle, last, was, gaps, seen = rig.Idle, nil, nil, {}, {}
	local base = 1.8e9 + 3.3 -- часы сервера — секунды с 1970 года
	for i = 0, 30 * 600 do
		local clock = base + i / 30
		local clip, t, w = BossClips.Deed(rig, clock)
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
	for _, own in gaps do
		few, many = math.min(few, own), math.max(many, own)
	end
	check(
		few >= idle.Every - idle.Spread - 0.05 and many <= idle.Every + idle.Spread + 0.05,
		("между делами %.1f…%.1f с"):format(few, many)
	)
	for _, name in idle.Clips do
		check(seen[name] == true, "за десять минут ни разу: " .. name)
	end
	-- начался шаг или выпад — дело гаснет, а не обрывается: в каждом деле — на каждой 0,2 с. Предел — как у пса: шаг и выпад
	-- по плану не быстрее клипов, выпад без плана — не быстрее двух.
	for _, how in { "шаг", "выпад по плану", "выпад без плана" } do
		local limit = if how == "выпад без плана" then native * 2 else native
		local top, topAt = 0, ""
		for _, name in idle.Clips do
			local clip = BossClips.Get(rig, name)
			for start = 0.2, clip.duration - 0.2, 0.2 do
				local prev = nil
				-- до смены — кадр; после — пока дело гаснет: полцикла шага, у плана — вся его подводка
				for i = -1, if how == "выпад по плану" then 75 elseif how == "шаг" then 34 else 9 do
					local t = i / 60
					local on = t >= 0
					local pose = BossAnim.Sample(rig, {
						state = "Combat",
						t = 20 + t,
						clock = base + t,
						deed = if start + t < clip.duration then { name = name, t = start + t } else false,
						moving = how == "шаг" and on,
						movingT = if how == "шаг" and on then t else nil,
						planKind = if how == "выпад по плану" and on then "bite" else nil,
						planT = if how == "выпад по плану" and on then t - 1.2 else nil,
						attackKind = if how == "выпад без плана" and on then "bite" else nil,
						attackT = if how == "выпад без плана" and on then t else nil,
						attackSeq = 1,
					})
					if prev then
						for _, part in rig.Order do
							if LIDS[part] then
								continue
							end
							local d = angle(prev[part], pose[part])
							if d > top then
								top, topAt = d, ("%s, %s, на %.2f с"):format(name, part, start + t)
							end
						end
					end
					prev = pose
				end
			end
		end
		check(
			top <= limit,
			("дело обрывается скачком, %s: %.1f° за кадр (%s), можно %.1f°"):format(
				how,
				top,
				topAt,
				limit
			)
		)
		print(("  дело гаснет, %s: до %.1f° за кадр"):format(how, top))
	end
	print(("  между делами %.1f…%.1f с"):format(few, many))
end

print("· крыша, набор " .. SET)
local ROOF_POSES = { "sleep_idle", "wake", "combat_idle", "fall_asleep", "victory" }
for _, deed in rig.Roof do
	table.insert(ROOF_POSES, deed[1])
end
-- насколько середины частей и углы их коробок выходят за Room
local MIN, MAX = rig.Room.Min, rig.Room.Max
local function over(p: any): number
	return math.max(MIN.X - p.X, p.X - MAX.X, MIN.Y - p.Y, p.Y - MAX.Y, MIN.Z - p.Z, p.Z - MAX.Z)
end
local function outside(at: any, boxes: boolean?): (number, number)
	local out, corners = -math.huge, -math.huge
	for _, part in rig.Order do
		if WING[part] then
			continue -- раскрытые крылья выходят за край места (решение владельца, D142 п. 17)
		end
		out = math.max(out, over(at[part] * rig.Parts[part].center))
		if boxes then
			local lo, hi = boxOf(at, part)
			corners = math.max(corners, over(lo), over(hi))
		end
	end
	return out, corners
end
do
	local L = Env.Require(Config .. "MuseumSet").Layout
	local Rules = Env.Require("ReplicatedStorage.Shared.RoofBossRules")
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, info in rig.Parts do
		lo = lo:Min(info.pivot + info.center - info.size / 2)
		hi = hi:Max(info.pivot + info.center + info.size / 2)
	end
	local rest, room = hi - lo, rig.Room.Max - rig.Room.Min -- габарит в покое — как у Services/RoofBossService
	check(finite(room.Magnitude) and room.X > 0 and room.Y > 0 and room.Z > 0, "Room пуст")
	check(rig.Room.Min.Y == 0, "низ места на крыше — не подошвы")
	check(finite(rig.Crown) and rig.Crown > 0 and rig.Crown < rest.Y, "макушка не ниже крыльев")
	-- Crown — и правда макушка: верх головы в стойке
	local stand = pointsOf(BossAnim.Pose(rig, "combat"))
	local _, top = boxOf(stand, "Head")
	check(
		rig.Crown <= top.Y + 0.01 and rig.Crown > (stand.Head * rig.Parts.Head.center).Y,
		("Crown %.2f — не макушка: коробка головы до %.2f"):format(rig.Crown, top.Y)
	)
	-- масштаб своими силами: рост по макушке, ширина и глубина — по всем позам
	local B = L.Boss
	local by = {
		{ "рост", B.Height / rig.Crown },
		{ "ширина", B.MaxWidth / room.X },
		{ "глубина", B.MaxDepth / room.Z },
	}
	table.sort(by, function(a, b)
		return a[2] < b[2]
	end)
	local k = Rules.Fit(rest, room, rig.Crown)
	check(
		k > 0 and math.abs(k - by[1][2]) < 1e-4,
		("масштаб %.4f, а по пределам %.4f"):format(k, by[1][2])
	)
	local all = room * k
	check(all.X <= B.MaxWidth + 1e-3, ("ширина %.2f из %.1f"):format(all.X, B.MaxWidth))
	check(all.Z <= B.MaxDepth + 1e-3, ("глубина %.2f из %.1f"):format(all.Z, B.MaxDepth))
	check(rig.Crown * k <= B.Height + 1e-3, ("макушка %.2f из %.0f"):format(rig.Crown * k, B.Height))
	check(by[1][1] == "глубина", "упёрлась не глубина, а " .. by[1][1])
	print(
		("  масштаб %.3f, упёрлась %s (до следующего предела — %s — ещё ×%.2f)"):format(
			k,
			by[1][1],
			by[2][1],
			by[2][2] / k
		)
	)
	print(
		("  фактический рост по макушке %.2f из %.0f; с крыльями в стойке %.1f; тело во всех позах: верх %.1f, ширина %.1f из %.1f, глубина %.1f из %.1f"):format(
			rig.Crown * k,
			B.Height,
			rest.Y * k,
			all.Y,
			all.X,
			B.MaxWidth,
			all.Z,
			B.MaxDepth
		)
	)
	local frame = Rules.BoxFrame(all)
	check(
		frame.Position.Z - all.Z / 2 >= L.Roof.BossFront and frame.Position.Z + all.Z / 2 <= L.Roof.BossBack,
		"место свешивается со своей площадки"
	)

	-- крылья — внутри своих пределов (Wings) и шире тела; рост — решение владельца: 64 при музее ×3
	local W = rig.Wings
	check(W.Min.X < rig.Room.Min.X and W.Max.X > rig.Room.Max.X and W.Max.Y > rig.Crown, "Wings — не крылья")
	if SET == "X3" then
		check(
			math.abs(rig.Crown * k - 64) <= 0.5,
			("рост на крыше %.1f, а решено 64"):format(rig.Crown * k)
		)
	end
	print(("  крылья: размах %.1f при месте %.1f"):format((W.Max.X - W.Min.X) * k, B.MaxWidth))

	local out, corners, foot, whereOut = -math.huge, -math.huge, 0, ""
	for _, name in ROOF_POSES do
		local clip = BossClips.Get(rig, name)
		for i = 0, math.floor(clip.duration * 10 + 1e-6) do
			local at = pointsOf(BossClips.At(rig, clip, i / 10))
			local a, b = outside(at, true)
			if a > out then
				out, whereOut = a, ("%s, %.2f с"):format(name, i / 10)
			end
			corners = math.max(corners, b)
			for _, part in { "FPawL", "FPawR", "BPawL", "BPawR" } do
				foot = math.min(foot, (boxOf(at, part)).Y)
			end
		end
	end
	check(out <= 0, ("часть вне места на крыше на %.2f: %s"):format(out, whereOut))
	print(
		("  середины частей — внутри Room, до края не меньше %.2f ст. модели (%s); углы коробок выходят до %.2f, у лап вниз — до %.2f"):format(
			-out,
			whereOut,
			math.max(corners, 0),
			-foot
		)
	)
end

print("· жизнь на крыше")
do
	local Life = Env.Require("ReplicatedStorage.Shared.RoofBossLife")
	local GameConfig = Env.Require(Config .. "GameConfig")
	local C = GameConfig.RoofBossLife
	local UP = tl.Wake + tl.StandUp + tl.ToCombat
	check(#rig.Roof == 4, ("дел на крыше %d"):format(#rig.Roof))
	for _, deed in rig.Roof do
		check(math.abs(BossClips.Get(rig, deed[1]).duration - deed[2]) < 1e-3, "длина дела: " .. deed[1])
		check(
			table.find(rig.Idle.Clips, if deed[1] == "roof_wings" then "idle_wings" else deed[1]) ~= nil,
			"дело крыши — не из дел стойки: " .. deed[1]
		)
	end
	-- гроза с рыком — только у того, с кем был кино-бой: атрибутов GrowlAt, RiseAt и LieAt у него не бывает
	check(GameConfig.Throw.Show.BossFight.Bosses[ZONE] ~= true, "у Сфинкса включена гроза пса")

	local base = 1.8e9 + 17.3
	local PLOTS, STEP = 5, 0.1
	local own = {}
	for plot = 1, PLOTS do
		own[plot] = { phase = (plot - 1) / PLOTS * C.Every, born = false }
	end
	local wakes, seen, up = {}, {}, {}
	local fewStand, manyStand, fewGap, manyGap, awake = math.huge, 0, math.huge, 0, 0
	local STATES = { Sleep = 1, Wake = 2, StandUp = 3, ToCombat = 4, Combat = 5, ToStand = 6, FallAsleep = 7 }
	for plot = 1, PLOTS do
		local spec = own[plot]
		check(Life.Down(rig, spec) == nil, "после грозы, которой не было, что-то есть")
		-- с начала сна: пробуждение посреди себя не меряется
		local start = Life.Plan(rig, spec, base).to
		local plan, state, combatAt, deeds, last = nil, nil, 0, 0, nil
		wakes[plot] = {}
		for i = 0, math.floor(3600 / STEP) do
			local clock = start + i * STEP
			if not plan or clock >= plan.to then
				plan = Life.Plan(rig, spec, clock)
			end
			check(clock >= plan.from and clock < plan.to, "порядок действий не о том миге")
			local got = Life.Read(plan, clock)
			if i % 7 == 0 then -- вошедший позже видит то же самое
				local again = Life.Read(Life.Plan(rig, spec, clock), clock)
				check(
					got.state == again.state
						and math.abs(got.t - again.t) < 1e-3
						and (got.deed and got.deed.name) == (again.deed and again.deed.name),
					"вошедший позже видит другое: " .. got.state .. " и " .. again.state
				)
			end
			check(STATES[got.state] ~= nil, "чужое состояние на крыше: " .. got.state)
			check(
				finite(got.t) and got.t >= 0 and got.moving == false,
				"время состояния — не число"
			)
			if got.state ~= state then
				check(
					state == nil or STATES[got.state] == STATES[state] % 7 + 1,
					("после %s сразу %s"):format(tostring(state), got.state)
				)
				if got.state == "Wake" then
					table.insert(wakes[plot], clock)
				elseif got.state == "Combat" then
					combatAt, deeds = clock, 0
				elseif got.state == "ToStand" then
					fewStand, manyStand = math.min(fewStand, clock - combatAt), math.max(manyStand, clock - combatAt)
					check(deeds >= 1 and deeds <= 2, "дел за пробуждение: " .. deeds)
				end
				state = got.state
			end
			-- «Z z z» над головой — ровно пока состояние Sleep (Controllers/BossAnimController): дел в это время нет
			local name = got.deed and got.deed.name
			if state ~= "Sleep" then
				awake += STEP / PLOTS
				local tick = math.floor(clock / STEP + 0.5)
				up[tick] = (up[tick] or 0) + 1
			end
			if name then
				check(state == "Combat", ("дело %s не в стойке: %s"):format(name, state))
			end
			if name and name ~= last then
				check(deeds > 0 or clock - combatAt >= C.Look[1] - STEP, "не осмотрелся")
				deeds += 1
				seen[name] = (seen[name] or 0) + 1
			end
			last = name
		end
		for i = 2, #wakes[plot] do
			local pause = wakes[plot][i] - wakes[plot][i - 1]
			fewGap, manyGap = math.min(fewGap, pause), math.max(manyGap, pause)
		end
		check(#wakes[plot] >= 40, ("за час проснулся %d раз"):format(#wakes[plot]))
	end
	check(
		fewGap >= C.Every - 2 * C.Spread - 0.2 and manyGap <= C.Every + 2 * C.Spread + 0.2,
		("просыпается раз в %.1f…%.1f с"):format(fewGap, manyGap)
	)
	check(
		fewStand >= C.Stand[1] - 0.2 and manyStand <= C.Stand[2] + 0.2,
		("стоит %.1f…%.1f с"):format(fewStand, manyStand)
	)
	local few = math.huge
	for _, deed in rig.Roof do
		few = math.min(few, seen[deed[1]] or 0)
		check((seen[deed[1]] or 0) >= 10, "за час ни разу или редко: " .. deed[1])
	end
	check(count(seen) == #rig.Roof, "на крыше чужое дело")
	local together, apart = 0, math.huge
	for _, n in up do
		together = math.max(together, n)
	end
	for a = 1, PLOTS do
		for b = a + 1, PLOTS do
			for _, x in wakes[a] do
				for _, y in wakes[b] do
					apart = math.min(apart, math.abs(x - y))
				end
			end
		end
	end
	check(together < PLOTS, "на всех крышах не спят разом")
	check(apart >= 4, ("две крыши просыпаются почти разом: %.1f с"):format(apart))
	print(
		("  раз в %.0f…%.0f с, стоит %.1f…%.1f с, не спит %.0f %% времени; разом не спят не больше %d из %d; крыши врозь на %.1f с и больше; каждое дело — %d раз и больше"):format(
			fewGap,
			manyGap,
			fewStand,
			manyStand,
			awake / 36,
			together,
			PLOTS,
			apart,
			few
		)
	)

	-- позы: без скачков, всё внутри места на крыше, лапы не едут по плите
	local FEET = { "FPawL", "FPawR", "BPawL", "BPawR" }
	local function soles(at: any): any
		local out = {}
		for _, name in FEET do
			local info = rig.Parts[name]
			out[name] = at[name] * (info.center - Vector3.new(0, info.size.Y / 2, 0))
		end
		return out
	end
	local rest = soles(pointsOf(BossAnim.Pose(rig, "combat")))
	local fast, whereFast, shift, whereShift, out = 0, "", 0, "", -math.huge
	for plot = 1, PLOTS do
		local spec = own[plot]
		local clock = Life.Plan(rig, spec, base).to
		for _ = 1, 2 do -- два пробуждения подряд: дела разные
			local plan = Life.Plan(rig, spec, clock)
			local prev, planted = nil, {}
			local from = plan.to - (UP + C.Stand[2] + tl.ToCombat + tl.FallAsleep + 1)
			for i = 0, math.floor((plan.to + 1 - from) * 60) do
				local now = from + i / 60
				local input = Life.Read(if now < plan.to then plan else Life.Plan(rig, spec, now), now)
				local pose = BossAnim.Sample(rig, input)
				check(whole(pose), "на крыше в позе пусто или не число: " .. input.state)
				local at = pointsOf(pose)
				out = math.max(out, (outside(at)))
				local feet = soles(at)
				if prev then
					local d, _, who = gap(prev, pose)
					if d > fast then
						fast, whereFast = d, ("%s, %s, %.2f с"):format(input.state, who, input.t)
					end
				end
				for _, name in FEET do
					-- на плите — не выше стойки больше чем на 0,05: место касания не меняется
					local p = feet[name]
					if input.state == "Sleep" or p.Y > rest[name].Y + 0.05 then
						planted[name] = nil
					elseif not planted[name] then
						planted[name] = p
					else
						local go = Vector3.new(p.X - planted[name].X, 0, p.Z - planted[name].Z).Magnitude
						if go > shift then
							shift, whereShift = go, ("%s, %s, %.2f с"):format(name, input.state, input.t)
						end
					end
				end
				prev = pose
			end
			clock = plan.to
		end
	end
	check(
		fast <= native * 1.25,
		("скачок позы: %.1f° за кадр (%s), клипы — %.1f°"):format(fast, whereFast, native)
	)
	check(out <= 0, ("часть вне места на крыше на %.2f"):format(out))
	print(
		("  поза: до %.1f° за кадр (%s); лапа проезжает по плите до %.2f ст. модели (%s)"):format(
			fast,
			whereFast,
			shift,
			whereShift
		)
	)
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
