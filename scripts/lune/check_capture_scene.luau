--!nocheck
-- Проверка сцены поимки D79 без Roblox Studio: ступени на всех парах «редкость существа × этаж» (5 × 6) и с боссом,
-- источник цвета, метки сцены по порядку, бег глазами по ступеням, остановка кадра, план вспышек (≤ 3 в любую
-- секунду, полноэкранная — не чаще раза в секунду), подсказки звука Sounds.Scene ссылаются на метки, длина обычной
-- сцены, RevealAfter длиннее самого долгого показа, способ бега по ролям CreatureRigs, пропуск, такт перед раскрытием
-- (доли жеста, длина такта, детали жеста у трёх пилотных существ, возврат головы при втягивании).
-- Запуск из корня репозитория: lune run scripts/lune/check_capture_scene.luau.

local process = require("@lune/process")

local Env = require("./env")

local CaptureVfx = Env.Require("ReplicatedStorage.Shared.Config.CaptureVfx")
local CreatureRigs = Env.Require("ReplicatedStorage.Shared.Config.CreatureRigs")
local FloorRarity = Env.Require("ReplicatedStorage.Shared.Config.FloorRarity")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local Rarities = Env.Require("ReplicatedStorage.Shared.Config.Rarities")
local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")
local CaptureScene = Env.Require("ReplicatedStorage.Shared.CaptureScene")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if not ok then
		print("  ОШИБКА " .. message)
		failed += 1
	else
		passed += 1
	end
end
local function near(a: number, b: number, eps: number): boolean
	return math.abs(a - b) <= eps
end

local Show = Throw.Show
local Scene = Show.Scene
local TIERS = { "Common", "Rare", "Epic" }
local ALL = { "Common", "Rare", "Epic", "Boss" }
local RANK = { Common = 1, Rare = 2, Epic = 3 }

print("· ступени (вариант Б, ответ 1 владельца)")
local function expected(rarity: string, floor: string): string
	local c = if rarity == "Legendary" or rarity == "Secret"
		then "Epic"
		elseif rarity == "Epic" then "Rare"
		else "Common"
	local f = if floor == "Mythic" or floor == "Diamond" then "Epic" elseif floor == "Gold" then "Rare" else "Common"
	return if RANK[c] >= RANK[f] then c else f
end
check(
	#Rarities.Order == 5 and #FloorRarity.Order == 6,
	"лестницы: 5 редкостей существ и 6 этажей"
)
local counts = { Common = 0, Rare = 0, Epic = 0 }
for _, rarity in Rarities.Order do
	for _, floor in FloorRarity.Order do
		local r = { itemId = "X", rarity = rarity, floor = floor, oneIn = 10 }
		local tier = CaptureScene.Tier(r)
		counts[tier] += 1
		check(
			tier == expected(rarity, floor),
			("%s × %s → %s (ждали %s)"):format(rarity, floor, tier, expected(rarity, floor))
		)
		-- босс выпал: первый акт — ступень существа (ответ 2), второй — "Boss"
		local b = table.clone(r)
		b.boss = 3
		check(
			CaptureScene.Tier(b) == tier,
			("%s × %s с боссом — та же ступень первого акта"):format(rarity, floor)
		)
		-- цвет: не ниже старшего из двух
		local s = CaptureScene.Signal(r)
		local ct, ft = expected(rarity, "Wood"), expected("Common", floor)
		check(s.tier == tier, ("Signal %s × %s: ступень %s"):format(rarity, floor, s.tier))
		if tier == "Common" then
			check(
				s.source == "none" and s.color == UITokens.Rarity.Common.top,
				("%s × %s: почти без цвета"):format(rarity, floor)
			)
		elseif RANK[ct] > RANK[ft] then
			check(
				s.source == "creature" and s.key == rarity and s.color == UITokens.RarityColor(rarity),
				("%s × %s: цвет существа"):format(rarity, floor)
			)
		else
			check(
				s.source == "floor" and s.key == floor and s.color == UITokens.Throw.FloorColors[floor],
				("%s × %s: цвет этажа"):format(rarity, floor)
			)
		end
		local src = if s.source == "floor"
			then expected("Common", s.key)
			elseif s.source == "creature" then expected(s.key, "Wood")
			else "Common"
		check(
			RANK[src] >= math.max(RANK[ct], RANK[ft]),
			("%s × %s: цвет не ниже старшего"):format(rarity, floor)
		)
	end
end
print(("  пар: Common %d, Rare %d, Epic %d"):format(counts.Common, counts.Rare, counts.Epic))
check(CaptureScene.Tier({ rarity = "Common", floor = "Wood" }) == "Common", "Common × Wood — обычная")
check(CaptureScene.Tier({ rarity = "Common", floor = "Gold" }) == "Rare", "Золотой этаж — редкая")
check(CaptureScene.Tier({ rarity = "Epic", floor = "Wood" }) == "Rare", "Epic-существо — редкая")
check(
	CaptureScene.Tier({ rarity = "Rare", floor = "Marble" }) == "Common",
	"Rare × Marble — обычная (вариант Б)"
)
check(CaptureScene.Tier({ rarity = "Secret", floor = "Wood" }) == "Epic", "Secret — эпичная")
check(CaptureScene.Tier({ rarity = "Common", floor = "Diamond" }) == "Epic", "Алмазный — эпичная")
check(
	CaptureScene.Tier(nil) == "Common" and CaptureScene.Tier({ rarity = 5, floor = {} }) == "Common",
	"мусор — Common"
)
check(CaptureScene.Tier({ rarity = "Legendary" }) == "Epic", "без этажа — Деревянный")
check(CaptureScene.BossTier == "Boss", "BossTier = Boss")

print("· ключи ступеней")
local KEYS = {
	"LandHold",
	"Run",
	"ToneFrom",
	"Exit",
	"ArriveSteps",
	"Roll",
	"Beat",
	"Hold",
	"Pull",
	"Wobbles",
	"WobblePause",
	"WobbleRock",
	"HitStop",
	"After",
	"SkipAfter",
}
for _, name in TIERS do
	local t = Scene.Tiers[name]
	for _, key in KEYS do
		check(type(t[key]) == "number" and t[key] >= 0, ("%s.%s — число ≥ 0"):format(name, key))
	end
	check(type(t.Resist) == "boolean", name .. ".Resist")
	check(t.Slow == false or type(t.Slow) == "table", name .. ".Slow — false или таблица")
end
for _, name in ALL do
	check(type(Scene.Tiers[name]) == "table", "ступень " .. name)
	check(type(CaptureVfx.Grade[name]) == "table", "CaptureVfx.Grade." .. name)
	check(type(UITokens.Throw.VignetteTier[name]) == "number", "UITokens.Throw.VignetteTier." .. name)
	check(type(UITokens.Throw.VignettePulse[name]) == "number", "UITokens.Throw.VignettePulse." .. name)
	check(type(GameConfig.Sounds.Scene[name]) == "table", "GameConfig.Sounds.Scene." .. name)
	check(
		Scene.Tiers[name].HitStop > 0 and Scene.Tiers[name].HitStop <= 0.33,
		name .. ": остановка кадра ≤ 0.33 с"
	)
end

print("· числа владельца (2026-12-01)")
local T = Scene.Tiers
check(
	Scene.Pov == true,
	"шаг 2 (владелец 2026-12-02): Scene.Pov = true — после удара бег глазами монстра"
)
check(
	T.Common.Run == 0.8 and T.Rare.Run == 1.2 and T.Epic.Run == 1.8,
	"бег глазами 0.8 / 1.2 / 1.8 с (ответ 12)"
)
for _, name in TIERS do
	check(T[name].Run >= 0.8 and T[name].Run <= 1.8, name .. ": бег в [0.8, 1.8]")
	check(T[name].ToneFrom >= 0.4, name .. ": тон не раньше 40 % бега")
	check(T[name].Beat >= 0.15 and T[name].Beat <= 0.3, name .. ": такт тишины 0.15–0.3 с")
end
check(
	T.Common.Roll == 0 and T.Rare.Roll == 0.6 and T.Epic.Roll == 1.2,
	"счёт «1 из N»: 0 / 0.6 / 1.2 с (ответ 5)"
)
check(
	T.Common.SkipAfter == 0 and T.Rare.SkipAfter == 0 and T.Epic.SkipAfter == 2 and T.Boss.SkipAfter == 2,
	"пропуск: 0 / 0 / 2 / 2 с (ответ 3)"
)
check(T.Boss.SkipAfter == Show.BossAct.Skip, "пропуск босса = BossAct.Skip")
check(T.Common.Wobbles == 1 and T.Rare.Wobbles == 2 and T.Epic.Wobbles == 3, "качаний 1 / 2 / 3")
check(
	T.Common.Slow == false and T.Rare.Slow == false,
	"замедления нет у обычной и редкой (ответ 4)"
)
check(
	type(T.Epic.Slow) == "table" and T.Epic.Slow.At == "Reveal",
	"эпичная: одно замедление — на ударе раскрытия"
)
check(T.Boss.Slow and T.Boss.Slow.Time == Show.BossAct.FinalSlow, "босс: замедление = BossAct.FinalSlow")
check(
	T.Epic.Resist == true and T.Common.Resist == false and T.Rare.Resist == false,
	"позы сопротивления — только эпичная"
)
check(type(Scene.Pov) == "boolean", "Scene.Pov — флаг (блок бега — Scene.Eyes)")
local Eyes = Scene.Eyes
check(type(Eyes) == "table", "блок бега Scene.Eyes")
if type(Eyes) == "table" then
	check(Eyes.FovFrom == 76 and Eyes.FovTo == 68, "FOV бега 76 → 68 (ответ 6)")
	for _, key in { "Speed", "EyeShare", "Steps", "Bob", "Sway", "Roll", "RollPeriod", "Duck", "EndShare", "WallGap" } do
		check(type(Eyes[key]) == "number" and Eyes[key] > 0, "Eyes." .. key)
	end
	-- образец владельца (видео 2026-11-29, 54–58 с): тела в кадре нет, шаги ~2.5 в секунду, крен ±1.2°, вход через чёрное
	check(Eyes.ShowBody == false, "глазами — без тела монстра в кадре (образец)")
	check(
		Eyes.Steps > 2 and Eyes.Steps < 3.2 and Eyes.Roll <= 2 and Eyes.Duck < 0.2,
		"шаги, крен и приглушение — по образцу"
	)
	check(
		type(Eyes.Fade) == "table" and Eyes.Fade.Out > 0 and Eyes.Fade.In >= Eyes.Fade.Out and Eyes.Fade.Hold >= 0,
		"вход через чёрное"
	)
	check(Eyes.EyeShare < 1 and Eyes.EndShare < 1, "доли меньше 1")
	check(Eyes.Pitch < 0, "взгляд вниз")
	check(
		type(Eyes.Glide) == "table" and Eyes.Glide.Steps == 0 and Eyes.Glide.Rate > 0,
		"Glide: без шагов, плавно"
	)
	-- правки владельца 2026-12-02: выход из глаз — чёрный кадр и проявление ≤ 0.2 с (образец 58.9 с), у обычной —
	-- короче всего; вид сбоку застаёт монстра на бегу (2–3 шага), торможение у Ловибума на ~1 рост
	local A = Eyes.Arrive
	check(type(A) == "table", "Eyes.Arrive — добегание сбоку")
	if type(A) == "table" then
		check(A.Brake > 0 and A.Brake <= 0.4, "торможение — короткое")
		check(A.Gap >= 0.8 and A.Gap <= 1.2, "встаёт на ~1 рост от Ловибума")
		for _, key in { "Clear", "Up", "Ahead", "Fov", "Share", "Push" } do
			check(type(A[key]) == "number" and A[key] > 0, "Eyes.Arrive." .. key)
		end
	end
	for _, name in TIERS do
		local t = Scene.Tiers[name]
		check(t.Exit > 0 and t.Exit <= 0.2, name .. ": выход из глаз ≤ 0.2 с")
		check(t.ArriveSteps >= 2 and t.ArriveSteps <= 3, name .. ": сбоку 2–3 шага")
		check(t.Exit >= Scene.Tiers.Common.Exit, name .. ": у обычной выход короче всего")
	end
end
local sq = Scene.Squash
check(
	type(sq) == "table" and sq.Wide > 1 and sq.Flat < 1 and sq.In > 0 and sq.Back > 0,
	"Squash: ключи сплющивания"
)

print("· метки сцены")
local KEY_ORDER = { "Land", "RunStart", "Cut", "Arrive", "Reveal", "CaptureStart", "Snap", "Click", "End" }
for _, name in ALL do
	local marks = CaptureScene.Timeline(name)
	local order = CaptureScene.Order(name)
	check(#order > 0, name .. ": есть метки")
	local prev = -1
	local okOrder = true
	for _, key in order do
		local at = marks[key]
		if type(at) ~= "number" or at < prev or at < 0 then
			okOrder = false
		end
		prev = at or prev
	end
	check(okOrder, name .. ": метки по порядку не убывают")
	if name ~= "Boss" then
		local last = -1
		for _, key in KEY_ORDER do
			check(
				type(marks[key]) == "number" and marks[key] > last,
				("%s: %s позже предыдущей"):format(name, key)
			)
			last = marks[key] or last
		end
		local t = T[name]
		check(near(marks.Cut - marks.RunStart, t.Run, 1e-9), name .. ": бег = Run")
		check(marks.ToneStart - marks.RunStart >= 0.4 * t.Run - 1e-9, name .. ": тон с 40 % бега")
		for i = 1, t.Wobbles do
			check(type(marks["Wobble" .. i]) == "number", ("%s: Wobble%d"):format(name, i))
		end
		check(marks["Wobble" .. (t.Wobbles + 1)] == nil, name .. ": лишних качаний нет")
		check(
			marks.Plates < marks.Name and marks.Name < marks.OneIn,
			name .. ": слои раскрытия: плашки → имя → «1 из N»"
		)
		if t.Slow then
			check(marks[t.Slow.At] ~= nil, name .. ": метка замедления есть")
		end
	else
		local b = Show.BossAct
		check(near(marks.Thud, b.Pause + b.Dim + b.Fall, 1e-9), "Boss: удар о трассу как в bossTimes")
		check(marks.Caught < marks.End, "Boss: «ПОЙМАН!» до конца")
		check(marks[T.Boss.Slow.At] ~= nil, "Boss: метка замедления есть")
	end
end
local e = CaptureScene.Timeline("Epic")
local c = Show.Capture
check(
	near(e.Snap - e.CaptureStart, c.Jerks * c.Jerk + c.Pull, 1e-9),
	"эпичная: втягивание = прежнее «редкое»"
)
check(
	near(CaptureScene.Timeline("Unknown").End, CaptureScene.Timeline("Common").End, 1e-9),
	"чужая ступень — как Common"
)

print("· вспышки (≤ 3 в секунду, полноэкранная ≤ 1 в секунду)")
local fullEvery = UITokens.Throw.FlashFullEvery
check(fullEvery == 1, "FlashFullEvery = 1")
for _, name in ALL do
	local g = CaptureVfx.Grade[name]
	local marks = CaptureScene.Timeline(name)
	local times, full = {}, {}
	for _, f in g.Flashes do
		local at = marks[f.at]
		check(at ~= nil, ("%s: вспышка на метке %s — метка есть"):format(name, tostring(f.at)))
		check(type(f.alpha) == "number" and f.alpha > 0 and f.alpha <= 1, name .. ": alpha вспышки в (0, 1]")
		local time = (at or 0) + (f.dt or 0)
		table.insert(times, time)
		if f.full then
			table.insert(full, time)
		end
	end
	table.sort(times)
	table.sort(full)
	local worst = 0
	for i = 1, #times do
		local n = 0
		for j = i, #times do
			if times[j] - times[i] < 1 then
				n += 1
			end
		end
		worst = math.max(worst, n)
	end
	check(worst <= 3, ("%s: вспышек в окне 1 с — %d (≤ 3)"):format(name, worst))
	for i = 2, #full do
		check(
			full[i] - full[i - 1] >= fullEvery,
			name .. ": полноэкранные не чаще раза в секунду"
		)
	end
	check(g.Pulse >= 0 and g.Pulse < 0.1, name .. ": импульс яркости < 10 % (не вспышка)")
	check(g.SlowScale > 0 and g.SlowScale <= 1, name .. ": множитель замедления в (0, 1]")
	print(
		("  %s: вспышек %d, полноэкранных %d, в окне 1 с не больше %d"):format(
			name,
			#times,
			#full,
			worst
		)
	)
end
check(#CaptureVfx.Grade.Common.Flashes == 0, "обычная — без вспышек")
check(#CaptureVfx.Grade.Rare.Flashes == 1, "редкая — 1 мягкая вспышка")
local V = UITokens.Throw.VignetteTier
check(
	V.Common < V.Rare and V.Rare < V.Epic and V.Epic < V.Boss,
	"края экрана растут со ступенью"
)
check(
	CaptureVfx.Comfort.LessFlashes == false and CaptureVfx.Comfort.LessShake == false,
	"«меньше вспышек / тряски» по умолчанию выключены"
)
check(CaptureVfx.Comfort.FlashPulse < 0.1, "замена вспышки — импульс < 10 %")
local S = UITokens.Throw.Reveal.Stagger
check(S.Plates > 0 and S.Plates < S.Name and S.Name < S.OneIn, "Reveal.Stagger растёт")

print("· звук по меткам (Sounds.Scene)")
local function validId(id: any): boolean
	return type(id) == "string" and id:match("^rbxassetid://%d+$") ~= nil
end
local cues = GameConfig.Sounds.Scene
for _, name in ALL do
	local marks = CaptureScene.Timeline(name)
	for i, cue in cues[name] do
		local tag = ("%s[%d]"):format(name, i)
		check(
			type(cue.at) == "string" and marks[cue.at] ~= nil,
			("%s: метка %s есть"):format(tag, tostring(cue.at))
		)
		check(type(cue.dt) == "number", tag .. ": dt — число")
		check(validId(cue.id), tag .. ": id — rbxassetid://<цифры>")
		check(
			type(cue.volume) == "number" and cue.volume > 0 and cue.volume <= 3,
			tag .. ": громкость в (0, 3]"
		)
		local at = (marks[cue.at] or 0) + (cue.dt or 0)
		check(at >= 0, tag .. ": не раньше удара")
		if cue.stop ~= nil then
			check(
				marks[cue.stop] ~= nil and marks[cue.stop] > at,
				tag .. ": обрыв на метке позже начала"
			)
		end
		if cue.byFloor ~= nil then
			for floor, id in cue.byFloor do
				check(
					table.find(FloorRarity.Order, floor) ~= nil and validId(id),
					tag .. ": byFloor." .. tostring(floor)
				)
			end
		end
	end
end
local function has(name: string, at: string, id: string, dt: number?): boolean
	for _, cue in cues[name] do
		if cue.at == at and cue.id == "rbxassetid://" .. id and (dt == nil or near(cue.dt, dt, 1e-9)) then
			return true
		end
	end
	return false
end
for _, name in TIERS do
	check(has(name, "Reveal", "9116405618", 0), name .. ": удар раскрытия Magic Poof на Reveal")
	check(has(name, "Reveal", "9116384485", 0.52), name .. ": Magic Burst через 0.52 с")
end
check(has("Common", "Reveal", "1841172502"), "джингл обычной 1841172502")
check(has("Rare", "Reveal", "1848271878"), "джингл редкой 1848271878")
check(has("Epic", "Reveal", "1841185010"), "джингл эпичной 1841185010")
check(has("Boss", "Caught", "9043656149"), "джингл босса 9043656149")
check(
	has("Rare", "RunStart", "9125626602") and has("Epic", "ToneStart", "9125626602"),
	"нарастание Light Cone Suck"
)

print("· длительности")
local d = {}
for _, name in ALL do
	d[name] = CaptureScene.Duration(name)
	print(("  %s: %.2f с"):format(name, d[name]))
end
-- обычная сцена — не дольше ~4.0 с (владелец 2026-12-02, вопрос 12: короче только обычная ступень)
check(d.Common <= 4.0, ("обычная сцена ≤ 4.0 с (%.2f)"):format(d.Common))
check(d.Common < d.Rare and d.Rare < d.Epic, "длина растёт со ступенью")
local longest = Show.Windup + Show.FlightMax + d.Epic + d.Boss + 4 * Show.Dip
check(
	Show.RevealAfter > longest,
	("RevealAfter %d > самый долгий показ %.1f с"):format(Show.RevealAfter, longest)
)

print("· способ бега (CreatureRigs)")
local kinds = { legs = 0, wheels = 0, float = 0, glide = 0 }
for _, rig in CreatureRigs do
	local k = CaptureScene.Locomotion(rig)
	check(kinds[k] ~= nil, "известный способ: " .. tostring(k))
	kinds[k] = (kinds[k] or 0) + 1
end
print(
	("  ноги %d, колёса %d, парят %d, скользят %d"):format(
		kinds.legs,
		kinds.wheels,
		kinds.float,
		kinds.glide
	)
)
check(CaptureScene.Locomotion(CreatureRigs.LiveCheeseMonster) == "legs", "LiveCheeseMonster — ноги")
check(CaptureScene.Locomotion(CreatureRigs.CheeseSkater) == "wheels", "CheeseSkater — колёса")
check(CaptureScene.Locomotion(CreatureRigs.CheeseVaultHeart) == "float", "CheeseVaultHeart — парит")
check(CaptureScene.Locomotion(CreatureRigs.PizzaRat) == "glide", "PizzaRat — скользит")
check(CaptureScene.Locomotion(nil) == "glide", "без рига — плавно")
check(
	CaptureScene.Locomotion({ Parts = { A = { role = "leg", hidden = true } } }) == "glide",
	"скрытые части не в счёт"
)

print("· пропуск")
check(
	CaptureScene.SkipAllowed("Common", 0) and CaptureScene.SkipAllowed("Rare", 0),
	"обычная и редкая — сразу"
)
check(
	not CaptureScene.SkipAllowed("Epic", 1.99) and CaptureScene.SkipAllowed("Epic", 2),
	"эпичная — после 2 с"
)
check(
	not CaptureScene.SkipAllowed("Boss", 1.99) and CaptureScene.SkipAllowed("Boss", 2),
	"босс — после 2 с"
)
check(
	not CaptureScene.SkipAllowed("Epic", 0 / 0) and not CaptureScene.SkipAllowed("Epic", nil),
	"мусор — нельзя"
)

print("· такт перед раскрытием: голова и жест (владелец 2026-12-02)")
local G = Scene.Gesture
check(G ~= nil, "Show.Scene.Gesture есть")
for _, key in { "Turn", "Open", "Fire" } do
	check(type(G[key]) == "number" and G[key] > 0 and G[key] <= 1, key .. " — доля такта, в нём (0…1]")
end
check(G.Fire <= G.Open, "выброс — не позже, чем жест раскрылся")
check(G.MaxYaw > 0 and G.MaxYaw <= 90, "голова — не дальше 90° от корпуса")
check(G.Body >= 0 and G.Body <= 1, "доворот корпуса — доля")
check(G.Hop > 0 and G.Hop <= 0.25, "подскок — не выше четверти роста")
check(G.Close > 0 and G.Close <= 0.6, "жест закрывается быстро")
check(
	G.Release > 0 and G.Release <= 0.4,
	"втягивание возвращает голову от камеры быстро, без рывка"
)
check(
	G.MusicDuck >= 0 and G.MusicDuck < 1 and G.Duck > 0 and G.Duck <= 0.15,
	"музыка в такте тише, быстро"
)
for _, name in TIERS do
	local t = Scene.Tiers[name]
	check(t.Beat >= 0.15 and t.Beat <= 0.3, name .. ": такт 0.15–0.3 с (не растёт)")
	check(G.Duck <= t.Beat, name .. ": музыка стихает за такт")
end
-- жест — по частям скелета: суставы и детали есть у существа
local gags = CaptureVfx.Gag
for itemId, g in gags do
	local rig = CreatureRigs[itemId]
	check(rig ~= nil and rig.Clips ~= nil, itemId .. ": есть скелет со своими клипами")
	if rig then
		for _, key in { "Motor", "From", "Can", "Flower" } do
			if g[key] then
				check(rig.Parts[g[key]] ~= nil, ("%s: часть %s = %s есть"):format(itemId, key, g[key]))
			end
		end
	end
	check(g.Kind == "Cap" or g.Kind == "Water" or g.Kind == "Candy", itemId .. ": вид жеста известен")
	check(math.abs(g.Angle) <= 150, itemId .. ": угол жеста ≤ 150°")
	if g.Life then
		check(g.Life <= 1.5, itemId .. ": выброс живёт ≤ 1.5 с")
	end
end
check(gags.CanteenCamel and gags.CanScorpion and gags.DevourerVending, "жесты трёх пилотов D78")
for itemId, g in gags do
	if g.View then
		check(
			g.View.Yaw > 0 and g.View.Yaw <= 45,
			itemId .. ": камера такта сбоку — не больше 45°"
		)
		check(
			g.View.Back > 0 and g.View.Back <= 1,
			itemId .. ": камера возвращается не дольше 1 с"
		)
		check(
			g.Flower ~= nil or g.Can ~= nil,
			itemId .. ": есть деталь, к которой поворачивается камера"
		)
	end
end
check(
	gags.CanScorpion.View ~= nil,
	"Скорпион: камера такта сбоку (дизайнер 2026-12-02)"
)

print(
	"· надписи показа — целиком ниже полосы кнопок Roblox (дизайнер 2026-12-02)"
)
do
	local TT = UITokens.Throw
	local HH, RR, KK = TT.Header, TT.Reveal, TT.Card
	local bar = UITokens.Hud.TopBar
	-- верхние надписи: центр и высота в кадре 540, всплытие (pop) — как в UI/ThrowHud
	local labels = {
		{ "«Удача!»", RR.LuckyAt, RR.Lucky, 1.8 },
		{ "«1 из N»", RR.OneInAt, RR.OneIn * (1 + RR.Grow), 1.5 },
		{ "«БОСС ЗОНЫ»", HH.KickerAt, HH.Kicker, 1 },
		{ "плашка этажа", HH.At, HH.PillText + KK.PillPad.Y * 2, 1.5 },
		{ "имя босса", HH.At, HH.Boss, 1.6 },
	}
	for floor, size in HH.Size do
		table.insert(labels, { "заголовок " .. floor, HH.At, size, 1.6 })
	end
	for _, height in { 1080, 644, 540, 511, 390, 375, 360, 320 } do
		local unit = math.max(0.4, height / 540)
		local shift = math.max(0, math.round(bar + (TT.TopMargin - TT.TopEdge) * unit))
		check(
			math.round(TT.Flight.PlateTop * unit) + shift >= bar + 2,
			("%d px: подложка полёта ниже кнопок Roblox"):format(height)
		)
		for _, l in labels do
			local name, at, size, pop = l[1], l[2], l[3], l[4]
			local topEdge = math.round(at * unit) + shift - size * unit * pop / 2
			check(
				topEdge >= bar + 2,
				("%d px: %s — верх %.0f ниже кнопок (%d)"):format(height, name, topEdge, bar)
			)
		end
		-- «1 из N» под заголовком, имя внизу — не наезжает
		local headerBottom = math.round(HH.At * unit) + shift + HH.Size.Diamond * unit / 2
		local oneInTop = math.round(RR.OneInAt * unit) + shift - RR.OneIn * unit / 2
		check(oneInTop >= headerBottom - 2, ("%d px: «1 из N» под заголовком"):format(height))
		check(
			math.round(RR.OneInAt * unit) + shift + RR.OneIn * (1 + RR.Grow) * unit / 2 < math.round(KK.SubAt * unit),
			("%d px: «1 из N» выше плашек карточки"):format(height)
		)
	end
end

print(
	"· плита этажа: украшения по краю, не выше ступней, вне следа ног (дизайнер 2026-12-02)"
)
do
	local Vector3 = Env.roblox.Vector3
	local FloorPlate = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.FloorPlate")
	local PH = FloorPlate.Height
	-- след пилота в покое: масштаб показа как в adopt (рост MonsterHeight, ширина ≤ MonsterWidth), вылет частей,
	-- чей низ — в нижней полосе FootBand (стадов показа)
	local function footprint(rig)
		local size, c = rig.Size, rig.Center
		local fit = math.clamp(
			math.min(
				Show.MonsterHeight / math.max(0.5, size.Y),
				Show.MonsterWidth / math.max(0.5, math.max(size.X, size.Z))
			),
			0.05,
			9
		)
		local reach = 0
		for _, part in rig.Parts do
			local at, half = part.pivot + part.center, part.size / 2
			if (at.Y - half.Y) * fit <= Show.FootBand then
				local dx, dz = math.abs(at.X - c.X) + half.X, math.abs(at.Z - c.Z) + half.Z
				reach = math.max(reach, math.sqrt(dx * dx + dz * dz) * fit)
			end
		end
		return math.max(size.X, size.Z) * fit, reach
	end
	-- верх и ближняя к оси точка детали (решётка 5³ по объёму; клин — с запасом как блок)
	local function extent(part)
		local cf, half = part:GetAttribute("Local"), part.Size / 2
		local topY, inner, outer = -math.huge, math.huge, 0
		for i = -2, 2 do
			for j = -2, 2 do
				for k = -2, 2 do
					local q = cf * Vector3.new(half.X * i / 2, half.Y * j / 2, half.Z * k / 2)
					topY = math.max(topY, q.Y)
					local d = math.sqrt(q.X * q.X + q.Z * q.Z)
					inner, outer = math.min(inner, d), math.max(outer, d)
				end
			end
		end
		return topY, inner, outer
	end
	-- швы и прожилки (Inlay) — целиком над верхним диском на любом радиусе плиты (проверка кода 2026-12-02)
	for _, floor in { "Wood", "Marble" } do
		for r = FloorPlate.Min, FloorPlate.Max + 1e-6, 0.2 do
			local model = FloorPlate.Build(floor, r)
			for _, part in model:GetChildren() do
				if part:IsA("BasePart") and part.Name == "Inlay" then
					local _, _, outer = extent(part)
					check(
						outer <= r - FloorPlate.Inset + 1e-3,
						("%s r=%.1f: шов до %.2f за краем верха %.2f"):format(
							floor,
							r,
							outer,
							r - FloorPlate.Inset
						)
					)
				end
			end
			model:Destroy()
		end
	end
	for _, id in { "CanteenCamel", "CanScorpion", "DevourerVending" } do
		local width, reach = footprint(CreatureRigs[id])
		local r = FloorPlate.Radius(width, reach)
		check(
			reach <= r - FloorPlate.Inset - FloorPlate.Margin + 1e-3,
			("%s: след ног %.2f на площадке %.2f"):format(id, reach, r - FloorPlate.Inset)
		)
		for _, floor in { "Wood", "Stone", "Marble", "Gold", "Mythic", "Diamond" } do
			local model = FloorPlate.Build(floor, r)
			for _, part in model:GetChildren() do
				if part:IsA("BasePart") and part.Name ~= "Body" then
					local topY, inner = extent(part)
					local tag = ("%s × %s: %s"):format(id, floor, part.Name)
					check(
						topY <= PH + 1e-3,
						("%s — верх %.2f не выше ступней %.2f"):format(tag, topY, PH)
					)
					if part.Name == "Rim" then
						check(
							topY <= PH - FloorPlate.Below + 1e-3,
							tag .. " — верх украшения ниже ступней"
						)
						check(
							inner >= reach + FloorPlate.Margin - 1e-3,
							("%s — ближний край %.2f вне следа %.2f"):format(tag, inner, reach)
						)
					else
						check(
							part.Name == "Ring" or part.Name == "Inlay",
							tag .. " — деталь с меткой Body/Ring/Rim/Inlay"
						)
					end
				end
			end
			model:Destroy()
		end
	end
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
