--!nocheck
-- Проверка сцены поимки D79 без Roblox Studio: ступени по редкости особи (4; этажи D74 сняты, D101 шаг 4) и с боссом,
-- источник цвета, метки сцены по порядку, бег глазами по ступеням, остановка кадра, план вспышек (≤ 3 в любую
-- секунду, полноэкранная — не чаще раза в секунду), подсказки звука Sounds.Scene ссылаются на метки, длина обычной
-- сцены, RevealAfter длиннее самого долгого показа, способ бега по ролям CreatureRigs, пропуска нет (D128), такт перед раскрытием
-- (доли жеста, длина такта, детали жеста у пилотов и Свалки, жест частями в такте и карточке обычной ступени, сторона
-- движений как в клипах, правило D82 п. 8 «жест у кого придуман, иначе подскок», возврат головы при втягивании), экран по ступени
-- World/CaptureGrade (бюджет вспышек, тряска, лучи, остановка кадра и замедление, прежнее настроение второго акта),
-- втягивание по ступеням (шаг 5: качания и щелчок как метки сцены, остановка кадра на щелчке, сплющивание Ловибума,
-- «меньше вспышек / тряски»), новая сцена босса D138 (метки, планы, камера, путь пса, угол на морду, плиты и обломки, вспышки).
-- Запуск из корня репозитория: lune run scripts/lune/check_capture_scene.luau.

local process = require("@lune/process")

local Env = require("./env")

local CaptureVfx = Env.Require("ReplicatedStorage.Shared.Config.CaptureVfx")
local CreatureRigs = Env.Require("ReplicatedStorage.Shared.Config.CreatureRigs")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local Rarities = Env.Require("ReplicatedStorage.Shared.Config.Rarities")
local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")
local CaptureScene = Env.Require("ReplicatedStorage.Shared.CaptureScene")
local BossClips = Env.Require("ReplicatedStorage.Shared.BossClips")
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")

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

print(
	"· ступени (вариант Б, ответ 1 владельца; этажи D74 сняты — D101 шаг 4)"
)
local function expected(rarity: string): string
	return if rarity == "Legendary" or rarity == "Secret" then "Epic" elseif rarity == "Epic" then "Rare" else "Common"
end
check(#Rarities.Order == 4, "лестница: 4 редкости особи (D101)")
local counts = { Common = 0, Rare = 0, Epic = 0 }
for _, rarity in Rarities.Order do
	local r = { itemId = "X", rarity = rarity, oneIn = 10 }
	local tier = CaptureScene.Tier(r)
	counts[tier] += 1
	check(tier == expected(rarity), ("%s → %s (ждали %s)"):format(rarity, tier, expected(rarity)))
	-- босс выпал: первый акт — ступень существа (ответ 2), второй — "Boss"
	local b = table.clone(r)
	b.boss = 3
	check(
		CaptureScene.Tier(b) == tier,
		("%s с боссом — та же ступень первого акта"):format(rarity)
	)
	-- этаж в результате (старые данные) ступень не меняет
	local old = table.clone(r)
	old.floor = "Diamond"
	check(CaptureScene.Tier(old) == tier, ("%s: этаж старых данных не влияет"):format(rarity))
	local s = CaptureScene.Signal(r)
	check(s.tier == tier, ("Signal %s: ступень %s"):format(rarity, s.tier))
	if tier == "Common" then
		check(
			s.source == "none" and s.color == UITokens.Rarity.Common.top,
			("%s: почти без цвета"):format(rarity)
		)
	else
		check(
			s.source == "creature" and s.key == rarity and s.color == UITokens.RarityColor(rarity),
			("%s: цвет редкости особи"):format(rarity)
		)
	end
end
print(("  редкостей: Common %d, Rare %d, Epic %d"):format(counts.Common, counts.Rare, counts.Epic))
check(
	CaptureScene.Tier({ rarity = "Secret" }) == "Epic",
	"Secret старых данных — как Легендарный, эпичная"
)
check(
	CaptureScene.Tier(nil) == "Common" and CaptureScene.Tier({ rarity = 5, floor = {} }) == "Common",
	"мусор — Common"
)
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
		-- D80: карточка держится, пока звучит джингл босса (через 0.5 с после «ПОЙМАН!», не дольше Jingle.Max)
		check(
			near(
				marks.End,
				marks.Caught + math.max(b.CaughtHold + b.Card, 0.5 + math.min(b.Jingle.Length, b.Jingle.Max)),
				1e-9
			),
			"Boss: конец — когда смолкнет джингл (D80)"
		)
		check(marks[T.Boss.Slow.At] ~= nil, "Boss: метка замедления есть")
	end
end
local e = CaptureScene.Timeline("Epic")
local c = Show.Capture
check(
	near(e.Snap - e.CaptureStart, c.Brace + c.Jerks * c.Jerk + c.Pull, 1e-9),
	"эпичная: втягивание = прежнее «редкое» (откинулось, позы, рывок внутрь)"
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

print("· экран по ступени (World/CaptureGrade, шаг 4)")
do
	local Grade = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureGrade")
	local G = CaptureVfx.Grade
	local UT = UITokens.Throw
	check(UT.FlashPerSecond == 3, "FlashPerSecond = 3")
	-- бюджет: 5 вспышек за 0.4 с — пропущены 3, остальные — импульс яркости
	local log = Grade.NewLog()
	local verdicts = {}
	for i = 0, 4 do
		table.insert(verdicts, Grade.Admit(log, i * 0.1, false))
	end
	check(
		verdicts[1] == "edge" and verdicts[3] == "edge" and verdicts[4] == "pulse" and verdicts[5] == "pulse",
		"бюджет: 3 вспышки в секунду, сверх — импульс ("
			.. table.concat(verdicts, ", ")
			.. ")"
	)
	check(Grade.Admit(log, 1.05, false) == "edge", "через секунду — снова вспышка")
	-- полноэкранная — не чаще раза в FlashFullEvery: вторая через 0.5 с — по краям, через 1 с — снова полноэкранная
	local full = Grade.NewLog()
	check(
		Grade.Admit(full, 0, true) == "full",
		"первая полноэкранная — полноэкранная"
	)
	check(
		Grade.Admit(full, 0.5, true) == "edge",
		"вторая полноэкранная через 0.5 с — по краям"
	)
	check(Grade.Admit(full, 1.6, true) == "full", "через ≥ 1 с — снова полноэкранная")
	check(
		Grade.Admit(Grade.NewLog(), 0, true, true) == "pulse",
		"«меньше вспышек» — только импульс яркости"
	)
	-- план каждой ступени через бюджет: всё, что запланировано, проходит (план уже в бюджете)
	for _, name in ALL do
		local marks = CaptureScene.Timeline(name)
		local plan = {}
		for _, f in G[name].Flashes do
			table.insert(plan, { at = (marks[f.at] or 0) + (f.dt or 0), full = f.full == true })
		end
		table.sort(plan, function(a, b)
			return a.at < b.at
		end)
		local l = Grade.NewLog()
		for _, f in plan do
			local v = Grade.Admit(l, f.at, f.full)
			check(
				v == (if f.full then "full" else "edge"),
				("%s: вспышка плана на %.2f с проходит"):format(name, f.at)
			)
		end
	end
	-- тряска: травма² ступени не больше 1, растёт со ступенью; импульсы < 10 %
	check(
		Grade.ShakeAmount(0) == 0 and Grade.ShakeAmount(1) == 1 and Grade.ShakeAmount(2) == 1,
		"тряска = травма², ≤ 1"
	)
	check(
		G.Common.Trauma < G.Rare.Trauma and G.Rare.Trauma < G.Epic.Trauma and G.Epic.Trauma < G.Boss.Trauma,
		"травма растёт со ступенью"
	)
	check(
		CaptureVfx.Shake.MaxAngle <= 3 and CaptureVfx.Shake.MaxShift <= 0.35 and CaptureVfx.Shake.Decay > 0,
		"тряска: ≤ 3°, ≤ 0.35 стада, спадает"
	)
	check(
		type(CaptureVfx.Shake.Rate) == "number" and CaptureVfx.Shake.Rate > 0,
		"тряска: скорость шума"
	)
	check(
		CaptureVfx.Comfort.ShakeScale > 0 and CaptureVfx.Comfort.ShakeScale < 1,
		"«меньше тряски» — слабее"
	)
	-- лучи: обычная — без лучей, редкая — 4 без вращения, эпичная — 10 вращаются
	check(G.Common.Spots == 0 and G.Rare.Spots == 4 and G.Rare.Spin == 0, "лучи: обычная 0, редкая 4")
	check(G.Epic.Spots == 10 and G.Epic.Spin > 0, "лучи: эпичная 10 с вращением")
	-- второй акт и прежний показ: те же числа, что прежний setMood и slowUntil
	local M = CaptureVfx.Mood
	check(
		G.Boss.Saturation == M.TintSaturation
			and G.Boss.Contrast == M.Contrast
			and G.Boss.Tint == M.Tint
			and G.Boss.Brightness == M.TintBrightness,
		"ступень «Босс» = прежнее настроение второго акта"
	)
	check(
		G.Boss.SlowScale == CaptureVfx.Post.Slow.Scale,
		"замедление босса — прежний множитель Post.Slow"
	)
	check(
		UT.VignettePulseFade > 0 and UT.VignettePulseFade <= 1,
		"пульс краёв гаснет за ≤ 1 шаг"
	)
	-- часы сцены: остановка кадра на щелчке (HitStop ступени), замедление эпичной на раскрытии
	for _, name in ALL do
		Grade.Clear()
		Grade.Begin(name, UITokens.Rarity.Common.top)
		check(Grade.Active() and Grade.Tier() == name, name .. ": сцена началась")
		Grade.Mark("Click")
		local hit = Scene.Tiers[name].HitStop
		local frozen, time = 0, 0
		while time < 1 do
			local dt = 1 / 60
			time += dt
			if Grade.TimeScale(dt) == 0 then
				frozen += dt
			end
		end
		check(
			near(frozen, hit, 1 / 60 + 1e-6),
			("%s: остановка кадра %.3f с (HitStop %.2f)"):format(name, frozen, hit)
		)
	end
	Grade.Clear()
	Grade.Begin("Epic", UITokens.Rarity.Common.top)
	Grade.Mark("Reveal")
	local slow = Scene.Tiers.Epic.Slow
	local scene, real = 0, 0
	while real < slow.Time + 0.5 do
		real += 1 / 60
		scene += Grade.TimeScale(1 / 60)
	end
	check(
		near(real - scene, slow.Time * (1 - G.Epic.SlowScale), 2 / 60),
		"эпичная: замедление на раскрытии растягивает сцену на Time × (1 − SlowScale)"
	)
	Grade.Clear()
	Grade.Begin("Common", UITokens.Rarity.Common.top)
	Grade.Mark("Reveal")
	check(Grade.TimeScale(0.1) == 0.1, "обычная: без замедления")
	Grade.Clear()
	check(
		not Grade.Active() and Grade.TimeScale(0.1) == 0.1,
		"после Clear — обычные часы, сцены нет"
	)
	-- вспышка по краям не зовёт Bloom (OnFlash) — иначе свечение на весь кадр делает её полноэкранной
	local Hud = Env.Require("StarterPlayer.StarterPlayerScripts.Client.UI.ThrowHud")
	local blooms = 0
	Hud.OnFlash = function()
		blooms += 1
	end
	Hud.Flash(0.5, UT.FlashMax, nil, true)
	check(blooms == 0, "вспышка по краям — без Bloom")
	Hud.OnFlash = nil
end

print(
	"· втягивание по ступеням (шаг 5: качания, щелчок, остановка кадра, сплющивание)"
)
do
	local fs = require("@lune/fs")
	-- D79: рывок, хлопок, 1 / 2 / 3 покачивания, щелчок с остановкой кадра 0.06 / 0.08 / 0.11 с
	check(
		T.Common.HitStop == 0.06 and T.Rare.HitStop == 0.08 and T.Epic.HitStop == 0.11,
		"остановка кадра на щелчке 0.06 / 0.08 / 0.11 с"
	)
	check(
		T.Common.Pull > 0 and T.Rare.Pull > 0,
		"обычная и редкая — обычное втягивание за Pull"
	)
	check(T.Common.Pull < T.Rare.Pull, "обычная втягивается быстрее редкой")
	check(
		Scene.PullLead > 0 and Scene.PullLead < 0.5,
		"PullLead: луч держит меньше половины втягивания"
	)
	check(
		type(c.Brace) == "number" and c.Brace > 0,
		"Capture.Brace — откидывается назад перед позами"
	)
	-- обычная: рывок и одно покачивание ≈ 0.94 с (D79, вопрос 12)
	local cm = CaptureScene.Timeline("Common")
	check(
		near(cm.Click - cm.CaptureStart, 0.94, 0.05),
		("обычная: втягивание до щелчка %.2f с (≈ 0.94)"):format(cm.Click - cm.CaptureStart)
	)
	-- качания в коде (CaptureScene.Rock) совпадают с метками WobbleN и Click
	local dt = 1 / 240
	local function rocks(count, pause, rock)
		local starts, clickAt, last = {}, nil, 0
		local after = 0
		while after < count * (pause + rock) + 1 do
			local n, q, click = CaptureScene.Rock(after, count, pause, rock)
			if n > last then
				starts[n] = after
				last = n
			end
			check(q >= 0 and q <= 1, "Rock: доля качания в [0, 1]")
			if click and not clickAt then
				clickAt = after
			end
			after += dt
		end
		return starts, clickAt, last
	end
	for _, name in TIERS do
		local t = T[name]
		local marks = CaptureScene.Timeline(name)
		local starts, clickAt, last = rocks(t.Wobbles, t.WobblePause, t.WobbleRock)
		check(last == t.Wobbles, ("%s: качаний в коде %d (ждали %d)"):format(name, last, t.Wobbles))
		for i = 1, t.Wobbles do
			check(
				starts[i] ~= nil and near(starts[i], marks["Wobble" .. i] - marks.Snap, 2 * dt),
				("%s: качание %d — на метке Wobble%d"):format(name, i, i)
			)
		end
		check(
			clickAt ~= nil and near(clickAt, marks.Click - marks.Snap, 2 * dt),
			name .. ": щелчок — на метке Click"
		)
	end
	-- второй акт босса: прежние 3 качания Show.Capture
	local _, bossClick, bossLast = rocks(3, c.Pause, c.Rock)
	check(
		bossLast == 3 and bossClick ~= nil and near(bossClick, 3 * (c.Pause + c.Rock), 2 * dt),
		"босс: 3 прежних качания и щелчок"
	)
	local nan = math.huge - math.huge
	local n0, q0, k0 = CaptureScene.Rock(nan, 2, 0.2, 0.3)
	check(n0 == 0 and q0 == 0 and k0 == false, "Rock: NaN — тихо, без щелчка")
	-- сплющивание: до и после — 1; пик — Wide × Flat на In; перехлёст ≤ Overshoot; без скачков
	local q = Scene.Squash
	check(type(q.Overshoot) == "number" and q.Overshoot >= 0 and q.Overshoot < 0.5, "Squash.Overshoot")
	local w0, f0 = CaptureScene.Squash(0)
	local wb, fb = CaptureScene.Squash(-0.1)
	local wp, fp = CaptureScene.Squash(q.In)
	local we, fe = CaptureScene.Squash(q.In + q.Back)
	check(
		w0 == 1 and f0 == 1 and wb == 1 and fb == 1,
		"сплющивание: на щелчке и до него — 1 × 1"
	)
	check(
		near(wp, q.Wide, 1e-6) and near(fp, q.Flat, 1e-6),
		"сплющивание: пик Wide × Flat через In"
	)
	check(we == 1 and fe == 1, "сплющивание: после In + Back — 1 × 1")
	local maxJump, tallest = 0, 1
	local pw, pf = 1, 1
	local u = 0
	while u < q.In + q.Back + 0.05 do
		local w, f = CaptureScene.Squash(u)
		maxJump = math.max(maxJump, math.abs(w - pw), math.abs(f - pf))
		if u > q.In then
			tallest = math.max(tallest, f)
		end
		pw, pf = w, f
		u += dt
	end
	check(maxJump < 0.05, ("сплющивание без скачков (шаг %.3f)"):format(maxJump))
	check(
		tallest <= 1 + (1 - q.Flat) * q.Overshoot + 1e-6,
		("перехлёст не больше Overshoot (%.3f)"):format(tallest)
	)
	-- пик сплющивания — в остановке кадра щелчка или сразу после неё
	for _, name in TIERS do
		check(
			q.In <= T[name].HitStop + 0.05,
			name .. ": пик сплющивания — около остановки кадра"
		)
	end
	-- модель: низ на месте, высота × Flat, ширина × Wide; без squash — прежние размеры
	local LovibumModel = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.LovibumModel")
	local CF, V3 = Env.roblox.CFrame, Env.roblox.Vector3
	local function bounds(model)
		local lo, hi = V3.new(math.huge, math.huge, math.huge), V3.new(-math.huge, -math.huge, -math.huge)
		for _, part in model:GetChildren() do
			if part:IsA("BasePart") then
				local h = part.Size / 2
				for _, sx in { -1, 1 } do
					for _, sy in { -1, 1 } do
						for _, sz in { -1, 1 } do
							local p = part.CFrame * V3.new(sx * h.X, sy * h.Y, sz * h.Z)
							lo = V3.new(math.min(lo.X, p.X), math.min(lo.Y, p.Y), math.min(lo.Z, p.Z))
							hi = V3.new(math.max(hi.X, p.X), math.max(hi.Y, p.Y), math.max(hi.Z, p.Z))
						end
					end
				end
			end
		end
		return lo, hi
	end
	for _, kind in LovibumModel.Kinds do
		local model = LovibumModel.Build(kind)
		local scale = Show.LovibumScale
		LovibumModel.Place(model, CF.new(), 0, scale, true)
		local lo, hi = bounds(model)
		local sizes = {}
		for _, part in model:GetChildren() do
			sizes[part] = part.Size
		end
		LovibumModel.Place(model, CF.new(), 0, scale, true, V3.new(q.Wide, q.Flat, q.Wide))
		local slo, shi = bounds(model)
		local h0, h1 = hi.Y - lo.Y, shi.Y - slo.Y
		local x0, x1 = hi.X - lo.X, shi.X - slo.X
		check(
			near(slo.Y, lo.Y * q.Flat, 0.05 * h0),
			kind .. ": сплющенный стоит на месте (низ)"
		)
		check(
			math.abs(h1 / h0 - q.Flat) <= 0.08,
			("%s: высота × %.2f (ждали %.2f)"):format(kind, h1 / h0, q.Flat)
		)
		check(
			math.abs(x1 / x0 - q.Wide) <= 0.08,
			("%s: ширина × %.2f (ждали %.2f)"):format(kind, x1 / x0, q.Wide)
		)
		LovibumModel.Place(model, CF.new(), 0, scale, true)
		local same = true
		for part, size in sizes do
			if (part.Size - size).Magnitude > 1e-4 then
				same = false
			end
		end
		check(same, kind .. ": после сплющивания размеры деталей прежние")
		model:Destroy()
	end
	-- «меньше вспышек / тряски»: в сцене — кадр-удар снят, толчки × ShakeScale; без сцены — как было
	local Grade = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureGrade")
	local Comfort = CaptureVfx.Comfort
	Grade.Clear()
	Grade.SetComfort(true, true)
	check(
		not Grade.LessFlashes() and Grade.ShakeScale() == 1,
		"без сцены D79 настройки не трогают прежний показ"
	)
	Grade.Begin("Epic", UITokens.Rarity.Common.top)
	check(Grade.LessFlashes(), "«меньше вспышек» — без кадра-удара")
	check(Grade.ShakeScale() == Comfort.ShakeScale, "«меньше тряски» — толчки × ShakeScale")
	Grade.SetComfort(Comfort.LessFlashes, Comfort.LessShake)
	check(
		not Grade.LessFlashes() and Grade.ShakeScale() == 1,
		"по умолчанию — полные эффекты"
	)
	Grade.Clear()
	-- код показа берёт те же числа, что метки сцены
	local source = fs.readFile("src/client/Controllers/ThrowController.luau")
	for _, needle in
		{
			"D79.CaptureScene.Rock(",
			"stage.Pull * Show.Scene.PullLead",
			"local fight0 = Capture.Brace",
			"s.clickedAt + stage.After",
			"D79.CaptureScene.Squash(",
			"D79.Grade.LessFlashes()",
			"D79.Grade.ShakeScale()",
			-- «меньше тряски» — на все толчки камеры (и второго акта), сплющивание первого акта доходит в боссе
			"local jolt = shake:Step(Vector3.zero, dt) * calm",
			"kickVec * calm",
			"fovPunch * calm",
			"squashAt = s.squashAt,",
		}
	do
		check(string.find(source, needle, 1, true) ~= nil, "ThrowController: " .. needle)
	end
	check(
		string.find(source, "captureTime", 1, true) == nil,
		"ThrowController: прежнего ускорения rate нет"
	)
end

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
		check(cue.byFloor == nil, tag .. ": звуков по этажу (byFloor) нет — этажи сняты")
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

print("· звук по меткам в сцене (World/CaptureCues, шаг 6)")
do
	local fs = require("@lune/fs")
	local Cues = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureCues")
	-- план: каждая подсказка разрешена; якорь — метка, которую показ отмечает сам, и не позже метки подсказки
	for _, name in ALL do
		local plan = Cues.Plan(name)
		local marks = CaptureScene.Timeline(name)
		check(#plan == #cues[name], ("%s: все %d подсказок в плане"):format(name, #cues[name]))
		for i, cue in plan do
			local tag = ("%s[%d] %s+%g"):format(name, i, cue.at, cue.dt)
			check(
				Cues.Fired[cue.anchor] == true,
				tag .. ": якорь " .. cue.anchor .. " отмечает показ"
			)
			check(
				cue.delay >= 0 and marks[cue.anchor] <= marks[cue.at],
				tag .. ": якорь не позже метки"
			)
			check(
				near(marks[cue.anchor] + cue.delay, cue.time, 1e-9),
				tag .. ": якорь + задержка = метка + dt"
			)
			check(
				not string.find(cue.at, "[@;]") and not string.find(name, "[@;]"),
				tag .. ": журнал синхрона без «@» и «;»"
			)
		end
	end
	-- фанфара на хлопке эпичной — Золотая (по этажу byFloor — сняты с этажами, D101 шаг 4)
	local function snapId(): string?
		for _, cue in Cues.Plan("Epic") do
			if cue.at == "Snap" and cue.dt > 0 then
				return cue.id
			end
		end
		return nil
	end
	check(snapId() == "rbxassetid://100239398047429", "эпичная — StingGold")
	-- отдельные звуки, которые молчат в новой сцене, — ключи Sounds.Capture
	for key in GameConfig.Sounds.SceneMutes do
		check(GameConfig.Sounds.Capture[key] ~= nil, "SceneMutes." .. key .. " — звук Sounds.Capture")
	end
	for _, key in { "Beam", "LandChime", "Yank", "Skid", "Scratch", "Ambience", "Step" } do
		check(
			GameConfig.Sounds.SceneMutes[key] == nil,
			key .. " в новой сцене звучит (подсказок для него нет)"
		)
	end
	local fade = GameConfig.Sounds.SceneFade
	check(
		fade.Switch > 0 and fade.Switch <= 0.5 and fade.End > 0 and fade.End <= 3,
		"SceneFade в разумных пределах"
	)

	-- прогон без Studio: свои часы, задержки и звуки (Hooks)
	local now = 0
	local queue = {}
	local played, stopped, logs = {}, {}, {}
	local hooks = Cues.Hooks
	local saved = { play = hooks.play, stop = hooks.stop, now = hooks.now, delay = hooks.delay, length = hooks.length }
	hooks.now = function()
		return now
	end
	hooks.delay = function(seconds, fn)
		table.insert(queue, { at = now + seconds, fn = fn })
	end
	hooks.play = function(cue, started)
		local handle = { id = cue.id:match("%d+$"), at = now }
		table.insert(played, handle)
		started(now)
		return handle
	end
	hooks.stop = function(handle, fadeTime)
		table.insert(stopped, { id = handle.id, fade = fadeTime })
	end
	Cues.OnLog = function(key, track, pos)
		table.insert(logs, ("%s@%s@%.3f"):format(key, track, pos))
	end
	local function advance(to: number)
		now = to
		table.sort(queue, function(a, b)
			return a.at < b.at
		end)
		while queue[1] and queue[1].at <= now do
			table.remove(queue, 1).fn()
		end
	end
	local function reset()
		table.clear(played)
		table.clear(stopped)
		table.clear(logs)
		table.clear(queue)
		now = 0
	end
	local function ids(): string
		local out = {}
		for _, h in played do
			table.insert(out, h.id)
		end
		return table.concat(out, ",")
	end

	-- редкая: нарастание с бега, обрыв на такте, удар раскрытия сразу, Magic Burst через 0.52 с, джингл через 0.1 с
	reset()
	Cues.Begin("Rare")
	check(Cues.Active() and Cues.Tier() == "Rare", "Begin: сцена с подсказками")
	check(
		Cues.Mutes("Pop") and Cues.Mutes("RevealHit") and Cues.Mutes("Riser"),
		"первый акт: хлопок, удар, нарастание — подсказками"
	)
	check(
		not Cues.Mutes("Beam") and not Cues.Mutes("LandChime"),
		"гул луча и звон удара — как прежде"
	)
	Cues.Mark("Land")
	now = 0.5
	Cues.Mark("RunStart")
	check(ids() == "9125626602", "RunStart — Light Cone Suck (" .. ids() .. ")")
	Cues.Mark("RunStart")
	check(#played == 1, "повтор метки — без повтора звука")
	for _, m in { "ToneStart", "Cut", "Arrive", "Roll" } do
		Cues.Mark(m)
	end
	check(#stopped == 0, "нарастание звучит до такта")
	Cues.Mark("Beat")
	check(
		#stopped == 1 and stopped[1].id == "9125626602" and stopped[1].fade == 0,
		"обрыв нарастания на Beat"
	)
	now = 3
	Cues.Mark("Reveal")
	check(ids() == "9125626602,9116405618", "Reveal — Magic Poof сразу")
	advance(3.05)
	check(#played == 2, "джингл — не раньше 0.1 с")
	advance(3.15)
	check(played[3] and played[3].id == "1848271878", "джингл редкой через 0.1 с")
	advance(3.5)
	check(#played == 3, "Magic Burst — не раньше 0.52 с")
	advance(3.55)
	check(played[4] and played[4].id == "9116384485", "Magic Burst через 0.52 с")
	Cues.Mark("Snap")
	Cues.Mark("Wobble1")
	Cues.Mark("Wobble2")
	Cues.Mark("Wobble3") -- у редкой двух качаний — третьей метки нет
	Cues.Mark("Click")
	check(
		ids()
			== "9125626602,9116405618,1848271878,9116384485,111004450447331,73178639492832,73178639492832,130060304152882",
		"хлопок, 2 качания, щелчок (" .. ids() .. ")"
	)
	-- журнал: «метка+dt@Scene<ступень>@опоздание» — три поля, как у дорожек (autocheck.py: key, track, pos)
	local function entry(i: number): (string?, string?, number?)
		local key, track, pos = string.match(logs[i] or "", "^([^@;]+)@([^@;]+)@([^@;]+)$")
		return key, track, tonumber(pos)
	end
	local k1, t1, p1 = entry(1)
	local k3, _, p3 = entry(3)
	check(
		k1 == "RunStart+0" and t1 == "SceneRare" and p1 ~= nil and math.abs(p1) < 1e-6,
		"журнал синхрона: RunStart+0@SceneRare@0 (" .. tostring(logs[1]) .. ")"
	)
	-- опоздание = (миг, когда звук вступил) − (метка + dt): здесь часы шагают на 0.05 с — 0.05 с
	check(
		k3 == "Reveal+0.1" and p3 ~= nil and near(p3, 0.05, 1e-3),
		"журнал: Reveal+0.1, опоздание 0.05 (" .. tostring(logs[3]) .. ")"
	)
	Cues.Clear()
	check(
		not Cues.Active() and not Cues.Mutes("Pop"),
		"Clear: сцены нет, отдельные звуки снова звучат"
	)
	check(
		#stopped > 1 and stopped[#stopped].fade == GameConfig.Sounds.SceneFade.End,
		"Clear: звучащее затухает за SceneFade.End"
	)

	-- пропуск касанием посреди бега: такт перескочен — нарастание обрывается на раскрытии, отложенное раньше — нет
	reset()
	Cues.Begin("Epic")
	Cues.Mark("Land")
	Cues.Mark("RunStart")
	Cues.Mark("ToneStart")
	check(ids() == "9125626602", "эпичная: нарастание с тона")
	now = 1
	Cues.Mark("Reveal")
	check(
		#stopped == 1 and stopped[1].id == "9125626602",
		"пропуск: нарастание оборвано на раскрытии"
	)
	check(played[2] and played[2].id == "9116405618", "пропуск: удар раскрытия играет")
	Cues.Mark("Beat")
	check(#played == 2, "перескоченная метка не играет позже")
	-- пропуск карточки к концу: отложенные звуки раскрытия отменены
	now = 1.05
	Cues.Mark("End")
	advance(5)
	check(#played == 2, "пропуск к концу: Magic Burst и джингл отменены")
	Cues.Clear()

	-- эпичная целиком: фанфара через 0.15 с после хлопка, 3 качания
	reset()
	Cues.Begin("Epic")
	for _, m in CaptureScene.Order("Epic") do
		Cues.Mark(m)
		advance(now + 1)
	end
	local epicIds = ids()
	check(
		string.find(epicIds, "111004450447331,100239398047429", 1, true) ~= nil,
		"эпичная: хлопок, затем StingGold (" .. epicIds .. ")"
	)
	local wobbles = select(2, epicIds:gsub("73178639492832", ""))
	check(wobbles == 3, "эпичная: 3 качания")
	-- второй акт: прежние звуки затухают за SceneFade.Switch; джингл босса — через 0.5 с после «ПОЙМАН!»
	reset()
	Cues.Begin("Boss")
	check(
		Cues.Tier() == "Boss" and not Cues.Mutes("Pop"),
		"второй акт: отдельные звуки — как прежде (дорожка ShowBoss)"
	)
	Cues.Mark("Start")
	Cues.Mark("Snap") -- метки первого акта во втором — ничего
	Cues.Mark("Click")
	check(#played == 0, "второй акт: чужие метки молчат")
	now = 10
	Cues.Mark("Caught")
	advance(10.4)
	check(#played == 0, "джингл босса — не раньше 0.5 с")
	advance(10.6)
	check(ids() == "9043656149", "джингл босса через 0.5 с после «ПОЙМАН!»")
	Cues.Clear()

	-- D80 (владелец 2026-12-03): джингл босса звучит до конца, карточка держится (Holding), длиннее Jingle.Max —
	-- затухает последние Tail с и смолкает ровно через Max с от вступления
	local J = Show.BossAct.Jingle
	local fakePlay = hooks.play
	local function caught(length: number)
		reset()
		hooks.length = function()
			return length
		end
		Cues.Begin("Boss")
		Cues.Mark("Start")
		now = 1
		Cues.Mark("Caught")
	end
	caught(0) -- длина не известна: Jingle.Length (10 с) > Max
	check(Cues.Holding(), "джингл ещё не вступил — карточка ждёт")
	advance(1.6)
	local start = played[1] and played[1].at or 0
	check(#played == 1 and Cues.Holding(), "джингл звучит — карточка держится")
	advance(start + J.Max - J.Tail - 0.01)
	check(#stopped == 0, "длинный джингл звучит до затухания")
	advance(start + J.Max - J.Tail + 0.01)
	check(
		#stopped == 1 and stopped[1].id == "9043656149" and near(stopped[1].fade, J.Tail, 1e-9),
		"длинный джингл: затухает за Jingle.Tail"
	)
	now = start + J.Max - 0.01
	check(Cues.Holding(), "карточка держится до конца затухания")
	now = start + J.Max + 0.01
	check(not Cues.Holding(), "джингл смолк ровно через Max — карточка уходит")
	Cues.Clear()
	caught(3) -- короткий джингл: целиком, без обрезки
	advance(1.6)
	start = played[1] and played[1].at or 0
	now = start + 2.99
	check(Cues.Holding(), "короткий джингл: держится до его конца")
	advance(start + J.Max + 1)
	check(
		not Cues.Holding() and #stopped == 0,
		"короткий джингл: не обрезается, карточка уходит с ним"
	)
	Cues.Clear()
	-- не загрузился за Wait: держится по Jingle.Length (не дольше Max) от своего мига
	caught(0)
	hooks.play = function(cue)
		local handle = { id = cue.id:match("%d+$"), at = now }
		table.insert(played, handle)
		return handle -- не вступил (не загружен)
	end
	advance(1.6)
	local fired = played[1] and played[1].at or 0
	now = fired + math.min(J.Length, J.Max) - 0.01
	check(Cues.Holding(), "не загрузился: карточка держится по Jingle.Length")
	now = fired + math.min(J.Length, J.Max) + 0.01
	check(not Cues.Holding(), "не загрузился: не дольше Jingle.Max")
	Cues.Clear()
	hooks.play, hooks.length = fakePlay, saved.length
	-- без Begin — ничего
	reset()
	Cues.Mark("Reveal")
	check(#played == 0 and not Cues.Active(), "без сцены метки молчат")
	Cues.OnLog = nil
	hooks.play, hooks.stop, hooks.now, hooks.delay, hooks.length =
		saved.play, saved.stop, saved.now, saved.delay, saved.length

	-- переход ко второму акту гасит звук первого
	do
		local swaps = {}
		hooks.play = function(cue)
			return { id = cue.id }
		end
		hooks.stop = function(_, f)
			table.insert(swaps, f)
		end
		Cues.Begin("Common")
		Cues.Mark("Reveal")
		Cues.Begin("Boss")
		check(
			#swaps == 1 and swaps[1] == GameConfig.Sounds.SceneFade.Switch,
			"второй акт: звук первого затухает за Switch"
		)
		Cues.Clear()
		hooks.play, hooks.stop = saved.play, saved.stop
	end

	-- код показа: все метки, которые отмечает показ, — в ThrowController; дорожки v5 первого акта в новой сцене нет
	local source = fs.readFile("src/client/Controllers/ThrowController.luau")
	for mark in Cues.Fired do
		local needle = if mark:match("^Wobble%d$")
			then 'D79.Cues.Mark("Wobble" .. n)'
			else ('D79.Cues.Mark("%s")'):format(mark)
		check(string.find(source, needle, 1, true) ~= nil, "ThrowController отмечает " .. mark)
	end
	for _, needle in
		{
			"if D79.Cues.Mutes(key) then",
			"or D79.Cues.Mutes(key) then",
			"D79.Cues.Begin(scene.tier)",
			"D79.Cues.Begin(D79.CaptureScene.BossTier)",
			"D79.Cues.Clear()",
			"D79.Cues.Holding()", -- D80: карточка босса ждёт джингл
			"D79.Cues.Preload()",
			"D79.Cues.OnLog = syncMark",
			'playTrack("ShowBoss")',
			'playTrack("ShowBossDog")', -- D139: бой с псом
			"D79.BossFight.Clear,",
			"pcall(D79.BossFight.Clear)",
			"D79.clearFight()",
			"BossDuration(result.bossFight)",
			"if result and not Show.Scene.Pov then",
		}
	do
		check(string.find(source, needle, 1, true) ~= nil, "ThrowController: " .. needle)
	end
	check(
		string.find(source, "playTrack(s.track", 1, true) == nil,
		"новая сцена: дорожек v5 первого акта нет"
	)
end

print("· джингл босса и линия взгляда камеры (D80)")
do
	local J = Show.BossAct.Jingle
	check(
		type(J) == "table"
			and J.Max >= 4
			and J.Max <= 5
			and J.Tail > 0
			and J.Tail < J.Max
			and J.Length > 0
			and J.Wait > 0
			and J.Wait <= 1,
		"BossAct.Jingle: обрезка ~4–5 с, короткие затухания"
	)
	local holds = 0
	for _, list in GameConfig.Sounds.Scene do
		for _, cue in list do
			if cue.hold then
				holds += 1
				check(cue.at == "Caught", "hold — только у джингла после «ПОЙМАН!»")
			end
		end
	end
	check(holds == 1, "джингл босса — подсказка hold (карточка ждёт)")

	local SI = Scene.Sight
	check(type(SI) == "table", "Show.Scene.Sight есть")
	for _, key in { "Radius", "Opaque", "Skips", "RaiseStep", "RaiseMax", "Margin", "MinArm", "FovMax" } do
		check(type(SI[key]) == "number" and SI[key] == SI[key], "Sight." .. key .. " — число")
	end
	check(SI.Radius >= 0 and SI.Radius <= 1, "Sight.Radius — маленький шар (0…1 стад)")
	check(SI.Opaque > 0 and SI.Opaque <= 1, "Sight.Opaque — доля прозрачности")
	check(SI.Skips >= 1 and SI.RaiseStep > 0 and SI.RaiseMax >= SI.RaiseStep, "Sight: шаги подъёма")
	check(
		SI.Margin > 0 and SI.MinArm > SI.Margin,
		"Sight: зазор до помехи и наименьшее расстояние"
	)
	check(
		SI.FovMax > Scene.Eyes.Arrive.Fov and SI.FovMax <= 90,
		"Sight.FovMax шире кадра сбоку, не рыбий глаз"
	)

	-- выбор стороны и высоты на своём мире (коробки-стены по осям), без Studio
	local Vector3 = require("@lune/roblox").Vector3
	local Sight = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureSight")
	local walls = {}
	local function cast(from, to)
		local d = to - from
		local best = nil
		for _, w in walls do
			local t0, t1 = 0, 1
			local inside = true
			for _, axis in { "X", "Y", "Z" } do
				local o, v, lo, hi = from[axis], d[axis], w.lo[axis], w.hi[axis]
				inside = inside and o >= lo and o <= hi
				if math.abs(v) < 1e-9 then
					if o < lo or o > hi then
						t0 = 2
					end
				else
					local a, b = (lo - o) / v, (hi - o) / v
					if a > b then
						a, b = b, a
					end
					t0, t1 = math.max(t0, a), math.min(t1, b)
				end
			end
			-- как в Roblox: изнутри стены луч её не видит
			if not inside and t0 <= t1 and t0 <= 1 then
				local dist = t0 * d.Magnitude
				best = if best then math.min(best, dist) else dist
			end
		end
		return best
	end
	local savedCast = Sight.Hooks.cast
	Sight.Hooks.cast = cast
	local look = Vector3.new(0, 1, 0)
	local targets = { Vector3.new(-1, 1, 0), Vector3.new(1.5, 1, 0) }
	local function build(sign, raise)
		return {
			{
				eye = look + Vector3.new(0, (0.2 + raise) * 10, sign * 10),
				look = look,
				fov = 50,
				targets = targets,
			},
		}
	end
	local function box(x0, y0, z0, x1, y1, z1)
		return { lo = Vector3.new(x0, y0, z0), hi = Vector3.new(x1, y1, z1) }
	end
	local sign, raise, views = Sight.Choose(build, 1, {})
	check(
		sign == 1 and raise == 0 and views[1].reach == nil,
		"пусто — своя сторона, без подъёма"
	)
	sign = Sight.Choose(build, -1, {})
	check(sign == -1, "начинать можно с другой стороны (сторона вида сбоку)")
	walls = { box(-50, -10, 5, 50, 30, 6) } -- высокая стена со своей стороны
	sign, raise = Sight.Choose(build, 1, {})
	check(sign == -1 and raise == 0, "стена со своей стороны — другая сторона")
	walls = { box(-50, -10, 5, 50, 3.5, 6), box(-50, -10, -6, 50, 3.5, -5) } -- низкие стены с обеих сторон
	sign, raise, views = Sight.Choose(build, 1, {})
	check(
		sign == 1 and raise > 0 and raise <= Scene.Sight.RaiseMax and Sight.Blocked(views[1], {}) == 0,
		("низкие стены с обеих сторон — выше (подъём %.2f)"):format(raise)
	)
	-- с одной стороны закрыт один луч, с другой — оба: выше — на менее закрытой
	walls = { box(-50, -10, 5, 50, 100, 6), box(-3, -10, -6, 0, 100, -5) }
	sign, raise, views = Sight.Choose(build, 1, {})
	check(sign == -1, "обе стороны закрыты — менее закрытая")
	local v = views[1]
	local arm = (v.eye - v.look).Magnitude
	check(
		v.reach ~= nil and near(arm, v.reach, 1e-6) and v.reach >= Scene.Sight.MinArm and v.reach <= 5,
		("крайний случай — ближе перед помехой (%.2f стад)"):format(arm)
	)
	check(v.fov > 50 and v.fov <= Scene.Sight.FovMax, ("кадр шире FOV (%.1f°)"):format(v.fov))
	walls = { box(-50, -10, 5, 50, 100, 6), box(-50, -10, -6, 50, 100, -5) }
	sign, raise, views = Sight.Choose(build, 1, {})
	check(sign == 1 and views[1].reach ~= nil, "закрыто поровну — своя сторона, ближе")
	-- глаз внутри стены: луч от цели упирается в её грань
	walls = { box(-50, -10, 8, 50, 100, 30) }
	check(Sight.Blocked(build(1, 0)[1], {}) == 2, "глаз внутри стены — закрыт")
	-- отражение и FOV
	local m = Sight.Mirror(Vector3.new(1, 2, 3), Vector3.new(0, 0, 1))
	check(near(m.X, 1, 1e-9) and near(m.Y, 2, 1e-9) and near(m.Z, -3, 1e-9), "Mirror: другая сторона")
	local e2, f2 = Sight.Fit(Vector3.new(0, 0, 10), Vector3.zero, 50, 8)
	check(
		near(e2.Z, 8, 1e-9) and near(f2, math.deg(2 * math.atan(math.tan(math.rad(25)) * 10 / 8)), 1e-6),
		"Fit: ближе и шире настолько, чтобы кадр остался"
	)
	local e3, f3 = Sight.Fit(Vector3.new(0, 0, 10), Vector3.zero, 50, 20)
	check(near(e3.Z, 10, 1e-9) and f3 == 50, "Fit: предел дальше глаза — без изменений")
	local _, f4 = Sight.Fit(Vector3.new(0, 0, 10), Vector3.zero, 50, 2)
	check(f4 == Scene.Sight.FovMax, "Fit: не шире FovMax")
	Sight.Hooks.cast = savedCast

	-- ThrowController: проверка перед кадром сбоку и один раз перед кадрами раскрытия; пропуск босса гасит джингл
	local fs = require("@lune/fs")
	local source = fs.readFile("src/client/Controllers/ThrowController.luau")
	for _, needle in
		{
			"D79.Sight.Choose(build, 1, D79.sightExclude())",
			"D79.Sight.Choose(build, D79.arriveSign, D79.sightExclude())",
			"D79.decideSight(s.rest, stop :: Vector3, full)",
			'D79.fit("Near"',
			'D79.fit("Mid"',
			'D79.fit("Capture"',
			'if near then "Short" else "Card"',
			"mix(s.fovFrom, s.fovTo, k)",
		}
	do
		check(string.find(source, needle, 1, true) ~= nil, "ThrowController: " .. needle)
	end
end

print("· длительности")
local d = {}
for _, name in ALL do
	d[name] = CaptureScene.Duration(name)
	print(("  %s: %.2f с"):format(name, d[name]))
end
-- обычная сцена — не дольше ~4.0 с (владелец 2026-12-02, вопрос 12: короче только обычная ступень)
check(d.Common <= 4.0, ("обычная сцена ≤ 4.0 с (%.2f)"):format(d.Common))
check(d.Common < d.Rare and d.Rare < d.Epic, "длина растёт со ступенью")
local longest = Show.FlightMax + d.Epic + d.Boss + 4 * Show.Dip + Throw.Cannon.Show.HomeWait -- выстрел — сразу
check(
	Show.RevealAfter > longest,
	("RevealAfter %d > самый долгий показ %.1f с"):format(Show.RevealAfter, longest)
)

-- бой с псом (D139) длиннее прежнего второго акта: таймер раскрытия на сервере отодвинут на разницу
check(
	CaptureScene.BossDuration(nil) == d.Boss and CaptureScene.BossDuration(false) == d.Boss,
	"без боя второй акт — прежней длины"
)
local fight = CaptureScene.BossDuration(true)
local fightAfter = Show.RevealAfter + fight - d.Boss
local fightLongest = longest - d.Boss + fight
check(
	fightAfter > fightLongest,
	("бой: таймер %.2f > самый долгий показ %.2f"):format(fightAfter, fightLongest)
)
local fightWatch = Show.FlightMax + Show.Slide + Show.StuckSpare + d.Epic + fight
check(
	fightWatch > fightLongest and fightWatch < fightAfter,
	("бой: сторож клиента %.2f"):format(fightWatch)
)
print(
	("  бой: показ до %.2f с, сторож %.2f, таймер %.2f"):format(
		fightLongest,
		fightWatch,
		fightAfter
	)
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
check(CaptureScene.Locomotion(CreatureRigs.Z2CactusHippo) == "legs", "Кактусовый бегемот — ноги")
check(CaptureScene.Locomotion({ Parts = { A = { role = "wheel" } } }) == "wheels", "колёса")
check(CaptureScene.Locomotion({ Parts = { A = { role = "float" } } }) == "float", "парит")
check(CaptureScene.Locomotion(nil) == "glide", "без рига — плавно")
check(
	CaptureScene.Locomotion({ Parts = { A = { role = "leg", hidden = true } } }) == "glide",
	"скрытые части не в счёт"
)

print("· пропуска нет (D128), время показа держит сервер")
do
	local fs = require("@lune/fs")
	local client = fs.readFile("src/client/Controllers/ThrowController.luau")
	check(
		string.find(client, "ThrowController.Skip", 1, true) == nil,
		"ThrowController: касание пропускает показ"
	)
	check(CaptureScene.SkipAllowed == nil, "CaptureScene.SkipAllowed остался")
	for _, name in ALL do
		check(Scene.Tiers[name].SkipAfter == nil, name .. ".SkipAfter остался")
	end
	check(Show.BossAct.Skip == nil and Show.BossAct.Jingle.Skip == nil, "пропуск босса остался")
	check(
		Show.ShownShare > 0.5 and Show.ShownShare < 1,
		"ShownShare — доля показа, с запасом на сеть"
	)
	-- самый долгий показ кончается раньше запасного таймера и у сервера; редкость сама — не ступень
	local held = Show.FlightMax + Show.ShownShare * (d.Epic + d.Boss)
	check(
		held < Show.RevealAfter,
		("сервер держит показ %.1f с — дольше RevealAfter"):format(held)
	)
	local heldFight = Show.FlightMax + Show.ShownShare * (d.Epic + fight)
	check(
		heldFight < fightAfter,
		("бой: сервер держит показ %.1f с — дольше таймера"):format(heldFight)
	)
	check(
		CaptureScene.Duration(CaptureScene.Tier({ rarity = "Legendary" })) > CaptureScene.Duration("Legendary"),
		"ступень Легендарного не длиннее обычной"
	)
end

print("· такт перед раскрытием: голова и жест (владелец 2026-12-02)")
local G = Scene.Gesture
check(G ~= nil, "Show.Scene.Gesture есть")
check(G.Turn > 0 and G.Turn <= 1, "Turn — доля такта, в нём (0…1]")
check(G.MaxYaw > 0 and G.MaxYaw <= 90, "голова — не дальше 90° от корпуса")
check(G.Body >= 0 and G.Body <= 1, "доворот корпуса — доля")
check(G.Hop > 0 and G.Hop <= 0.25, "подскок — не выше четверти роста")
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
local KINDS = { Cap = true, Water = true, Candy = true, Moves = true }
local SHAPES = { Hold = true, Wave = true, Hops = true, Spin = true, Turn = true }
-- жест частями (Moves) доигрывает на карточке и кончается до втягивания самой короткой ступени (Common): такт и
-- карточка обычной ступени не растут (D82 п. 8: такт 0.15–0.3 с, обычная сцена ≤ 4.0 с)
local window = math.huge
for _, name in TIERS do
	window = math.min(window, Scene.Tiers[name].Beat + Scene.Tiers[name].Hold)
end
-- поворот сустава в клипе: ось × знак угла (единичный вектор; нулевой — сустав в клипе не двигается)
local function turnOf(cf): any
	local axis, angle = cf:ToAxisAngle()
	if math.abs(angle) < 1e-4 then
		return Env.roblox.Vector3.zero
	end
	return axis.Unit * (if angle < 0 then -1 else 1)
end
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
	check(KINDS[g.Kind] == true, itemId .. ": вид жеста известен")
	if g.Kind ~= "Moves" then
		check(math.abs(g.Angle) <= 150, itemId .. ": угол жеста ≤ 150°")
	else
		check(
			type(g.Time) == "number" and g.Time > 0 and g.Time <= window,
			("%s: жест частями %.2f с — в такте и карточке обычной ступени (≤ %.2f с)"):format(
				itemId,
				g.Time or -1,
				window
			)
		)
		check(type(g.Moves) == "table" and #g.Moves > 0, itemId .. ": есть движения")
		for n, m in g.Moves or {} do
			local tag = ("%s: движение %d (%s)"):format(itemId, n, tostring(m.Motor))
			check(rig ~= nil and rig.Parts[m.Motor] ~= nil, tag .. " — сустав есть")
			check(SHAPES[m.Shape] == true, tag .. " — вид движения известен")
			check(
				m.Axis ~= nil or m.Shift ~= nil or m.Grow ~= nil,
				tag .. " — есть поворот, сдвиг или рост"
			)
			if m.Grow then
				check(
					m.Grow > 1 and m.Grow <= 1.5,
					tag .. " — раздувается не больше чем в 1.5 раза"
				)
			end
			check(
				m.At >= 0 and m.Len > 0 and m.At + m.Len <= g.Time + 1e-6,
				tag .. " — внутри времени жеста"
			)
			check(
				(m.In or 0) + (m.Out or 0) <= m.Len + 1e-6,
				tag .. " — нарастание и спад внутри движения"
			)
			if m.Shape == "Spin" then
				-- ровное вращение, а не рывок: за кадр 1/30 с — не больше 60° (как ключ и диск в клипах)
				check(m.Angle > 0 and m.Angle / 30 <= 60, tag .. " — раскрутка ≤ 60° за кадр")
			elseif m.Shape == "Turn" then
				-- целый оборот; самый быстрый шаг плавного хода — 1.5 среднего, за кадр 1/30 с — не больше 60°
				check(math.abs(m.Angle) == 360, tag .. " — ровно один оборот")
				check(360 / m.Len * 1.5 / 30 <= 60, tag .. " — оборот ≤ 60° за кадр")
			elseif m.Axis then
				check(
					math.abs(m.Angle) <= (if m.Shape == "Hops" then 60 else 150),
					tag .. " — угол в пределе"
				)
			end
			if m.Shape == "Wave" then
				-- мелкая дрожь (до 6°, носорог «Сам замёрз») — вдвое чаще: пять кадров на колебание при 60 к/с
				local most = if math.abs(m.Angle) <= 6 then 12 else 6
				check(
					m.Rate and m.Rate > 0 and m.Rate <= most,
					tag .. (" — качание 0…%d раз в секунду"):format(most)
				)
			elseif m.Shape == "Hops" then
				check(m.Count and m.Count >= 1 and m.Count <= 4, tag .. " — 1–4 толчка")
			end
			if m.Shift then
				check(m.Shift.Magnitude <= 1, tag .. " — сдвиг ≤ 1 стада скелета")
			end
			-- сторона — как в клипе (Like): челюсть открывается, уши взлетают, ключ и диск крутятся туда же, куда в клипе
			if m.Like and rig and rig.Clips and m.Axis then
				local clip = BossClips.Get(rig, m.Like)
				local want = m.Axis.Unit * (if m.Angle < 0 then -1 else 1)
				local got = Env.roblox.Vector3.zero
				if m.Shape == "Spin" then -- шаг вращения от кадра к кадру
					got = turnOf(clip.frames[1][m.Motor]:Inverse() * clip.frames[2][m.Motor])
				else -- самое большое отклонение сустава в клипе
					local best = -1
					for f = 1, clip.count do
						local _, ang = clip.frames[f][m.Motor]:ToAxisAngle()
						if math.abs(ang) > best then
							best = math.abs(ang)
							got = turnOf(clip.frames[f][m.Motor])
						end
					end
				end
				check(
					want:Dot(got) > 0.5,
					("%s — в ту же сторону, что в клипе %s (%.2f)"):format(
						tag,
						m.Like,
						want:Dot(got)
					)
				)
			end
		end
		for n, b in g.Lights or {} do
			check(
				rig ~= nil and rig.Parts[b.From] ~= nil and b.At >= 0 and b.At < g.Time and g.LightColor ~= nil,
				("%s: вспышка %d из части %s — в жесте"):format(itemId, n, tostring(b.From))
			)
		end
		for _, glow in if g.Glow and g.Glow.Parts then { g.Glow } else g.Glow or {} do
			check(
				glow.At >= 0 and glow.At + glow.Len <= g.Time + 1e-6 and glow.To >= 0 and glow.To <= 4,
				itemId
					.. ": свечение разгорается или гаснет (Dim) внутри жеста, не ярче 4"
			)
			for _, name in glow.Parts do
				check(
					rig ~= nil and rig.Parts[name] ~= nil,
					("%s: светится часть %s"):format(itemId, name)
				)
			end
		end
		for n, p in g.Puffs or {} do
			check(
				rig ~= nil and rig.Parts[p.From] ~= nil,
				("%s: пар %d из части %s"):format(itemId, n, tostring(p.From))
			)
			check(
				p.At >= 0 and p.At < g.Time and p.Life <= 1.5,
				("%s: пар %d — в жесте, живёт ≤ 1.5 с"):format(itemId, n)
			)
		end
	end
	if g.Life then
		check(g.Life <= 1.5, itemId .. ": выброс живёт ≤ 1.5 с")
	end
end
for itemId in Items do
	check(gags[itemId] ~= nil, itemId .. ": свой жест")
end

print(
	"· правило жеста (D82 п. 8): жест — у кого придуман, подскок — у кого нет; от редкости не зависит"
)
check(CaptureScene.GestureOf(nil) == "Hop", "босс (без существа) — подскок")
check(
	CaptureScene.GestureOf("NoSuchMonster") == "Hop",
	"существо без жеста в концепте — подскок"
)
check(CaptureScene.GestureOf(5 :: any) == "Hop", "мусор — подскок")
for itemId in CreatureRigs do
	local kind, gag = CaptureScene.GestureOf(itemId)
	check(kind == "Moves" and gag == gags[itemId], itemId .. ": жест из концепта — " .. kind)
end
do
	local fs = require("@lune/fs")
	local source = fs.readFile("src/client/World/CaptureGesture.luau")
	check(
		string.find(source, "CaptureScene.GestureOf(itemId)", 1, true) ~= nil,
		"CaptureGesture берёт жест по правилу CaptureScene.GestureOf"
	)
	check(
		string.find(source, "Rare", 1, true) == nil and string.find(source, "rarity", 1, true) == nil,
		"CaptureGesture не смотрит на редкость"
	)
end
for itemId, g in gags do
	if g.View then
		check(
			g.View.Sign == nil or math.abs(g.View.Sign) == 1,
			itemId .. ": сторона камеры жеста — ±1"
		)
		check(
			g.View.Yaw > 0 and g.View.Yaw <= 45,
			itemId .. ": камера такта сбоку — не больше 45°"
		)
		check(
			g.View.Back > 0 and g.View.Back <= 1,
			itemId .. ": камера возвращается не дольше 1 с"
		)
		check(
			g.Flower ~= nil or g.View.Sign ~= nil,
			itemId .. ": есть деталь, к которой поворачивается камера"
		)
	end
end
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
		{ "плашка заголовка", HH.At, HH.PillText + KK.PillPad.Y * 2, 1.5 },
		{ "имя босса", HH.At, HH.Boss, 1.6 },
		{ "заголовок", HH.At, HH.Size, 1.6 },
	}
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
		local headerBottom = math.round(HH.At * unit) + shift + math.max(HH.Size, HH.Boss) * unit / 2
		local oneInTop = math.round(RR.OneInAt * unit) + shift - RR.OneIn * unit / 2
		check(oneInTop >= headerBottom - 2, ("%d px: «1 из N» под заголовком"):format(height))
		check(
			math.round(RR.OneInAt * unit) + shift + RR.OneIn * (1 + RR.Grow) * unit / 2 < math.round(KK.SubAt * unit),
			("%d px: «1 из N» выше плашек карточки"):format(height)
		)
	end
	-- второй акт всех боссов (D142 п. 17): столбец сбоку — левее морды крупного плана (замер в Studio 2026-12-30, 16:9:
	-- рамка головы Барахольщика — от 0.33 ширины, глаза боссов 3, 4, 5, 10 — ещё правее), строки друг на друга не заходят
	local B = TT.BossSide
	for name, half in { ["имя"] = B.HeaderWide / 2, ["строка под шансом"] = B.X * B.Wide / 2 } do
		check(
			B.X - half >= 0.03 and B.X + half <= 0.33,
			"столбец босса: " .. name .. " не заходит на морду"
		)
	end
	-- подложка столбца (D142 п. 19): растворяющийся край кончается у морды, а внутрь её рамки заходит не дальше своей
	-- прозрачной половины (там темнее меньше чем на пятую часть подложки)
	for _, ratio in { 16 / 9, 1669 / 673, 667 / 375 } do
		local width = TT.Design * ratio
		local right = B.X + B.HeaderWide / 2 + B.Shade.Side / width
		check(
			(right - 0.33) * width <= B.Shade.Edge / 2,
			("подложка столбца босса заходит на морду: %.3f ширины"):format(
				right
			)
		)
	end
	check(
		B.Shade.Edge < B.Shade.Up + HH.Kicker / 2 + B.OneIn - B.Kicker,
		"подложка столбца босса: края не смыкаются"
	)
	for _, height in { 1080, 673, 540, 390, 375, 320 } do
		local unit = math.max(TT.MinUnit, height / TT.Design)
		local shift = math.max(0, math.round(bar + (TT.TopMargin - TT.TopEdge) * unit))
		check(
			math.round(B.Kicker * unit) + shift - HH.Kicker * unit / 2 >= bar + 2,
			("%d px: столбец босса ниже кнопок Roblox"):format(height)
		)
	end
	check(
		B.Kicker + HH.Kicker / 2 <= B.Header - B.HeaderSize / 2,
		"столбец босса: «БОСС ЗОНЫ» над именем"
	)
	check(
		B.Header + B.HeaderSize / 2 <= B.OneIn - RR.OneIn / 2 + 2,
		"столбец босса: имя над «1 из N»"
	)
	check(
		B.OneIn + RR.OneIn / 2 <= B.Income + KK.Income / 2,
		"столбец босса: «1 из N» над строкой о крыше"
	)
	check(
		B.BannerAt >= TT.Design * 2 / 3,
		"«ЧТО-ТО ЕЩЁ…» — в нижней трети: падающий босс открыт"
	)
end

print(
	"· новая сцена босса «Гроза босса» (D138): метки, планы, камера, путь пса, угол на морду, вспышки"
)
do
	local Motion = Env.Require("ReplicatedStorage.Shared.BossSceneMotion")
	local Boss = Env.Require("ReplicatedStorage.Shared.Config.BossScene")
	local Rig = Env.Require("ReplicatedStorage.Shared.Config.Boss1DogRig")
	local Grade = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureGrade")
	local Vector3, CFrame = Env.roblox.Vector3, Env.roblox.CFrame

	-- включена только в Studio и только у пса, пока владелец не принял
	check(Show.BossScene.Live == false, "сцена D138 до приёмки — только в Studio")
	for boss in Show.BossScene.Bosses do
		check(boss == 1, ("сцена D138 — только Junkyard Dog, а не босс %s"):format(tostring(boss)))
	end

	-- метки и длина — те же, что у прежней сцены: на них стоят удары дорожки ShowBoss
	local WANT = {
		Fall = 2.30,
		Thud = 3.00,
		Fight = 4.30,
		Try2 = 6.70,
		Try3 = 9.30,
		Hold = 10.65,
		Yank = 11.16,
		Caught = 11.76,
		Card = 12.76,
		End = 16.76,
	}
	for name, at in WANT do
		check(near(Motion.Marks[name] or -1, at, 0.005), ("метка %s — %.2f с"):format(name, at))
	end
	check(
		near(Boss.Break[1], 5.79, 0.005) and near(Boss.Break[2], 8.39, 0.005),
		"луч лопается на 5.79 и 8.39"
	)

	-- планы: склейки по порядку, каждый план — не короче 0.55 с настоящего времени
	local tier = Scene.Tiers.Boss
	local function real(t: number): number
		return Motion.Real(t, CaptureVfx.Grade.BossStorm.SlowScale, tier.Slow.Time, tier.HitStop or 0)
	end
	local last = 0
	local ends = table.clone(Boss.Cuts)
	table.insert(ends, Motion.Marks.End)
	for i, cut in ends do
		check(real(cut) - real(last) >= 0.55, ("план %d: %.2f с ≥ 0.55"):format(i, real(cut) - real(last)))
		last = cut
	end

	-- камера и пёс при обычном и самом большом аватаре
	local target = Vector3.new(0, 4.5, -2.4)
	for _, k in { Boss.Body.Min, Boss.Body.Max } do
		Motion.Fit(k)
		local eyeMax, eyeLow, dogMax, dogAt = 0, math.huge, 0, 0
		local jumpMax, jumpAt, before, beforeAt = 0, "", nil, 0
		for i = 0, math.floor(Motion.Marks.End * 60) do
			local t = i / 60
			local eye = Motion.Camera(t)
			eyeMax = math.max(eyeMax, math.abs(eye.X) * k + Throw.Scatter.BossSide)
			eyeLow = math.min(eyeLow, eye.Y * k)
			if t < Boss.Dog.Drawn.At then
				local dog = Motion.Dog(t, target)
				local joints = Motion.Joints(dog)
				for _, name in Rig.Order do
					local info = Rig.Parts[name]
					local cf = joints[name] * CFrame.new(info.center * Motion.Scale)
					local h = info.size * Motion.Scale / 2
					local x = math.abs(cf.X)
						+ math.abs(cf.RightVector.X) * h.X
						+ math.abs(cf.UpVector.X) * h.Y
						+ math.abs(cf.LookVector.X) * h.Z
					if x * k + Throw.Scatter.BossSide > dogMax then
						dogMax, dogAt = x * k + Throw.Scatter.BossSide, t
					end
				end
				-- сустав за кадр — не больше 40° (на склейке 7.05 поза меняется целиком)
				if before and not (beforeAt < Boss.Cuts[3] and t >= Boss.Cuts[3]) then
					for name, cf in dog.joints do
						local _, turn = (before[name]:Inverse() * cf):ToAxisAngle()
						if math.deg(math.abs(turn)) > jumpMax then
							jumpMax, jumpAt = math.deg(math.abs(turn)), ("%s на %.2f"):format(name, t)
						end
					end
				end
				before, beforeAt = dog.joints, t
			end
		end
		check(
			eyeMax <= Boss.Room.Camera,
			("k %.1f: камера %.1f ≤ %d от оси"):format(k, eyeMax, Boss.Room.Camera)
		)
		check(eyeLow >= 1, ("k %.1f: камера не ниже 1 стада (%.1f)"):format(k, eyeLow))
		check(
			dogMax <= Boss.Room.Free,
			("k %.1f: пёс %.1f ≤ %.1f от оси (кусты) — на %.2f с"):format(
				k,
				dogMax,
				Boss.Room.Free,
				dogAt
			)
		)
		check(jumpMax <= 40, ("k %.1f: сустав за 1/60 с — %.0f° ≤ 40 (%s)"):format(k, jumpMax, jumpAt))

		-- морда, а не подбородок: угол снизу по кадрам 1/60 с; за предел — только коротким рывком
		local Face = Boss.Dog.Face
		for _, span in Face.Spans do
			local over, slip, slipAt, worst = 0, 0, span[1], 0
			for i = math.ceil(span[1] * 60 - 1e-6), math.floor(span[2] * 60 + 1e-6) do
				local angle = Motion.FaceAngle(i / 60, target)
				over = if angle > Face.Max then over + 1 else 0
				worst = math.max(worst, angle)
				if over > slip then
					slip, slipAt = over, i / 60
				end
			end
			check(
				slip / 60 <= Face.Slip,
				("k %.1f: морда снизу на %.2f–%.2f — выше %d° подряд %.2f с ≤ %.2f (до %.2f с, наибольший %.0f°)"):format(
					k,
					span[1],
					span[2],
					Face.Max,
					slip / 60,
					Face.Slip,
					slipAt,
					worst
				)
			)
		end
		for _, point in Face.Points do
			local angle = Motion.FaceAngle(point[1], target)
			check(
				angle <= point[2],
				("k %.1f: морда снизу на %.2f — %.0f° ≤ %d"):format(k, point[1], angle, point[2])
			)
		end
	end
	Motion.Fit(1)

	-- вспышки: молнии и рисованный удар проходят бюджет целиком, как полноэкранные
	local log = Grade.NewLog()
	local times = { Boss.Dog.Drawn.At }
	for _, strike in Boss.Fx.Lightning.Strikes do
		table.insert(times, strike.At)
	end
	table.sort(times)
	check(#times == 4, ("больших вспышек — 4 (%d)"):format(#times))
	for i, t in times do
		check(
			Grade.Admit(log, real(t), true) == "full",
			("вспышка на %.2f проходит бюджет"):format(t)
		)
		check(
			i == 1 or real(t) - real(times[i - 1]) >= 1,
			("вспышка на %.2f — через секунду и больше"):format(t)
		)
	end
	check(#CaptureVfx.Grade.BossStorm.Flashes == 0, "цветных накладок в новой сцене нет")
	check(
		Grade.Admit(Grade.NewLog(), 0, true, true) == "pulse",
		"«меньше вспышек» — ни одной большой"
	)

	-- плиты и обломки: лёгкая версия легче, частей не больше записанного в плане
	local Fx = Boss.Fx
	check(Fx.Slabs.Count[1] == 80 and Fx.Slabs.Count[2] == 36, "плит 80, в лёгкой 36")
	check(Fx.Cubes.Count[1] == 40 and Fx.Cubes.Count[2] == 18, "кубиков 40, в лёгкой 18")
	check(Fx.Drawn.Rays[1] <= 40 and Fx.Drawn.Rays[2] >= 24, "лучей рисованного удара 24–40")
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
