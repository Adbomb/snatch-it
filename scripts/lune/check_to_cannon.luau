--!nocheck
-- Проверка кнопки «To Cannon» (D116 п. 3) без Roblox Studio: правила отказа Shared/ToCannonRules (каждое условие
-- отдельно и порядок сообщений; закрыто только в Судную ночь, D124 п. 5), пауза после освобождения рук (двойной щелчок
-- по «Drop»), расстояние до полосы броска, пороги клиента и сервера, места пяти участков — на земле за полосой (пушка
-- сама не сажает), вне лавок, между собой ≥ 14; занятое место — сдвиг вбок: порядок, границы, «всё занято»; брошенный
-- монстр, который не твёрдый (музей ×3), — место занято по его габариту, и под углом; тексты есть в таблице перевода с
-- русским (D105).
-- Запуск: lune run scripts/lune/check_to_cannon.luau [Old | X3] — набор музея (пусто — набор игры).

local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")

local Env = require("./env")

local CFrame, Vector3 = (roblox :: any).CFrame, (roblox :: any).Vector3

Env.UseArgSet()

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GuideRules = Env.Require("ReplicatedStorage.Shared.GuideRules")
local Rules = Env.Require("ReplicatedStorage.Shared.ToCannonRules")
local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

local cfg = Throw.ToCannon
local strip = MapLayout.ThrowEdge
local NAN = 0 / 0

-- Всё можно: день, обучение пройдено, далеко; change — что поменять (NONE — убрать поле).
local NONE = {}
local function refusal(change: { [string]: any }?, far: number?): string?
	local s = {
		phase = "Day",
		guide = GuideRules.Done,
		alive = true,
		seated = false,
		flying = false,
		showing = false,
		carrying = false,
		stuck = false,
		distance = 100,
		wait = 0,
	}
	for key, value in change or {} do
		s[key] = if value == NONE then nil else value
	end
	return Rules.Refusal(s, far or cfg.Far)
end

print("Правила отказа")
check(refusal() == nil, "день, руки пустые, далеко — можно")
check(refusal({ phase = "Preparation" }) == nil, "подготовка к Судной ночи — можно")
check(refusal({ phase = "Night" }) == nil, "обычная ночь — можно: пушка работает")
check(refusal({ phase = "DoomNight" }) == "Night", "Судная ночь — нет")
check(refusal({ phase = NONE }) == "Loading", "фаза ещё не известна — нет")
check(refusal({ guide = NONE }) == "Loading", "профиль не загружен — нет")
check(refusal({ alive = false }) == "Dead", "погибший — нет")
check(refusal({ seated = true }) == "Seated", "в пушке — нет")
check(refusal({ flying = true }) == "Flying", "в полёте — нет")
check(refusal({ showing = true }) == "Showing", "показ поимки — нет")
check(refusal({ carrying = true }) == "Hands", "в руках предмет — нет")
check(refusal({ stuck = true }) == "Stuck", "капкан или нокаут — нет")
for step, name in GuideRules.Steps do
	local want = if step <= 5 then "Guide" else nil
	check(
		refusal({ guide = step }) == want,
		("обучение, шаг %d «%s» — %s"):format(step, name, if want then "нет" else "можно")
	)
end
check(GuideRules.Name(6) == "Train", "кнопка появляется на шаге «Train»")
check(Rules.Texts.Guide == nil, "у отказа обучения строки нет")
check(cfg.Pause == 10, "пауза между переносами — 10 с (D116)")
check(
	refusal({ wait = 0.1 }) == "Wait" and refusal({ wait = -5 }) == nil,
	"пауза идёт — нет, прошла — можно"
)
check(refusal({ distance = NAN }) == "Near", "расстояние не число — нет")
check(
	refusal({ showing = true, carrying = true, phase = "DoomNight" }) == "Showing"
		and refusal({ phase = "DoomNight", carrying = true }) == "Night"
		and refusal({ phase = "Night", carrying = true }) == "Hands",
	"порядок сообщений: показ, Судная ночь, руки"
)

print("Пауза после освобождения рук")
local hands = cfg.HandsPause
check(hands == 1, "пауза — 1 с (владелец)")
check(
	Rules.HandsWait(nil, 50, hands) == 0 and refusal({ handsWait = 0 }) == nil,
	"руки не занимали (вход, возрождение) — ждать нечего"
)
check(
	Rules.HandsWait(50, 50, hands) == 1 and Rules.HandsWait(50, 50.25, hands) == 0.75,
	"бросил — ждать 1 с, через 0.25 с — 0.75"
)
check(
	Rules.HandsWait(50, 51, hands) == 0 and Rules.HandsWait(50, 90, hands) == 0,
	"через 1 с и позже — 0"
)
check(refusal({ handsWait = 0.01 }) == "Wait", "пауза идёт — кнопки нет")
check(
	refusal({ handsWait = 1, carrying = true }) == "Hands",
	"в руках предмет — причина «руки»"
)
local shownAt = nil
for i = 0, 40 do -- проверки кнопки каждые 0.05 с после броска
	local t = i * 0.05
	if refusal({ handsWait = Rules.HandsWait(0, t, hands) }) == nil then
		shownAt = t
		break
	end
end
check(
	shownAt ~= nil and shownAt >= 1 and shownAt < 1.1,
	"кнопка появляется через " .. tostring(shownAt) .. " с"
)

print("Расстояние и пороги")
local function distance(x: number, z: number): number
	return Rules.Distance(Vector3.new(x, 3, z), strip)
end
check(distance(0, 4) == 0 and distance(-strip.halfX, strip.z1) == 0, "на полосе — 0")
check(distance(0, strip.z1 + 60) == 60, "за полосой — по z")
check(distance(strip.halfX + 30, 0) == 30, "сбоку — по x")
check(math.abs(distance(strip.halfX + 30, strip.z1 + 40) - 50) < 1e-4, "наискосок — по прямой")
check(distance(0, strip.z0 - 200) == 200, "в каньоне — по z")
check(refusal({ distance = 60 }) == "Near" and refusal({ distance = 60.1 }) == nil, "клиент: дальше 60")
local serverFar = cfg.Far - cfg.Slack
check(
	cfg.Far == 60 and cfg.Slack > 0 and refusal({ distance = serverFar + 0.1 }, serverFar) == nil,
	("сервер мягче: дальше %g"):format(serverFar)
)
check(
	distance(0, MapLayout.Spawn.position.Z) <= cfg.Far,
	"у точки появления кнопки нет: полоса рядом"
)
for i = 1, GameConfig.World.PlotCount do
	local gate = MapLayout.PlotCFrame(i).Position + Throw.Cannon.Home
	check(
		distance(gate.X, gate.Z) > cfg.Far,
		("у ворот музея %d кнопка видна: %.0f"):format(i, distance(gate.X, gate.Z))
	)
end

print("Места за полосой")
local count, gap = MapLayout.Cannons.count, MapLayout.Cannons.gap
local want = { 28, 14, 0, -14, -28 }
check(count == #want and gap == 14, "пять мест, шаг пушек 14")
check(
	math.abs(cfg.Z - (MapLayout.Cannons.z + Throw.Cannon.Exit.Z)) < 1e-6,
	"z — как выход из пушки: " .. cfg.Z
)
local LEG = 2 -- полуширина персонажа, стадов
local HALF = 18 -- лавка с вихрем — до 34 в поперечнике (MapLayout.Shops), с запасом 1
for i = 1, count do
	local x = Rules.SpotX(i, count, gap)
	local spot = Vector3.new(x, MapLayout.Heights.Ground + 3, cfg.Z)
	check(x == want[i], ("участок %d — x %g"):format(i, x))
	check(
		not MapLayout.OnThrowStrip(spot) and cfg.Z - LEG > strip.z1,
		("  место %d не на полосе (край %g)"):format(i, strip.z1)
	)
	check(math.abs(x) <= MapLayout.Cannons.max, ("  место %d — напротив полосы"):format(i))
	for _, shop in MapLayout.Shops do
		local dx, dz = math.abs(x - shop.position.X), math.abs(cfg.Z - shop.position.Z)
		check(
			math.max(dx, dz) >= HALF + LEG,
			("  место %d вне лавки %s: %.1f"):format(i, shop.kind, math.max(dx, dz))
		)
	end
	for j = 1, i - 1 do
		check(
			math.abs(x - Rules.SpotX(j, count, gap)) >= 14,
			("  места %d и %d — не ближе 14"):format(j, i)
		)
	end
end
check(
	Rules.SpotX(nil, count, gap) == 0 and Rules.SpotX(0, count, gap) == 0 and Rules.SpotX(6, count, gap) == 0,
	"нет участка — x 0"
)

print("Место занято — вбок")
local step, limit = cfg.SideStep, cfg.SideMax
-- Место у base, когда заняты места, для которых taken(x); второе — все спрошенные места по порядку.
local function pick(base: number, taken: (x: number) -> boolean): (number, boolean, { number })
	local asked = {}
	local x, found = Rules.FreeX(base, step, limit, function(p)
		table.insert(asked, p)
		return not taken(p)
	end)
	return x, found, asked
end
local function near(points: { number }): (x: number) -> boolean -- рядом стоят игроки (та же z)
	return function(x)
		for _, p in points do
			if math.abs(p - x) < cfg.Apart then
				return true
			end
		end
		return false
	end
end
check(limit == 32 and limit <= MapLayout.Cannons.max, "не дальше ±32 — напротив полосы")
check(step > 0 and cfg.Apart >= 4, ("шаг %g, до соседа не меньше %g"):format(step, cfg.Apart))
check(
	cfg.Z - cfg.Body.Z / 2 >= 17.1 and cfg.Z + cfg.Body.Z / 2 <= 24,
	("объём персонажа — z %g…%g: за плитой пушки (17.1), до 24"):format(
		cfg.Z - cfg.Body.Z / 2,
		cfg.Z + cfg.Body.Z / 2
	)
)
check(cfg.Lift > 0 and cfg.Lift < 1, "объём — над землёй: она не помеха")
for i = 1, count do
	local base = Rules.SpotX(i, count, gap)
	local x, found, asked = pick(base, function()
		return false
	end)
	check(
		x == base and found and #asked == 1,
		("участок %d: свободно — своё место %g"):format(i, base)
	)

	x, found, asked = pick(base, near({ base }))
	check(
		found and math.abs(x) <= limit and math.abs(x - base) >= cfg.Apart and math.abs(x - base) < cfg.Apart + step,
		("  сосед на месте — рядом, x %g"):format(x)
	)
	check(math.abs(x) < math.abs(base) or base == 0, "  сдвиг — к середине")

	x, found, asked = pick(base, function()
		return true
	end)
	check(x == base and not found, "  всё занято — своё место, перенос будет")
	local seen, ordered, inside, away = {}, true, true, true
	for k, p in asked do
		ordered = ordered and not seen[p] and (k == 1 or math.abs(p - base) >= math.abs(asked[k - 1] - base))
		seen[p] = true
		inside = inside and math.abs(p) <= limit and not MapLayout.OnThrowStrip(Vector3.new(p, 3, cfg.Z))
		for _, shop in MapLayout.Shops do
			away = away and math.abs(p - shop.position.X) >= HALF + LEG
		end
	end
	check(ordered, ("  мест %d: от ближнего к дальнему, без повторов"):format(#asked))
	check(inside and away, "  все места в ±32, не на полосе, вне лавок")
	check(seen[base - step] and seen[base + step], "  обе стороны")

	-- четверо соседей (на сервере до 5 игроков) всех мест не займут, как бы ни встали: каждый закрывает отрезок < 2·Apart
	local each = math.ceil(2 * cfg.Apart / step)
	check(#asked > (GameConfig.World.PlotCount - 1) * each, "  соседи всех мест не займут")
end
do
	local x = pick(0, near({ 0, 6 }))
	check(x == -6, "середина: справа тоже занято — влево, " .. x)
	x = pick(28, near({ 28, 22, 16 }))
	check(x == 10, "край: дальше ±32 не ищет, " .. x)
	x = pick(28, function(p)
		return p > -32
	end)
	check(x == -32, "свободно только у другого края — туда, " .. x)
end

print("Брошенный монстр")
do
	local body, z = cfg.Body, cfg.Z
	check(
		body.X == 5 and body.Z == 4 and z == 20.6,
		"игрок занимает 5 по x и 4 по z, место — z 20.6 (владелец)"
	)
	local ground = MapLayout.Heights.Ground
	local size = Vector3.new(8, 13.5, GameConfig.MonsterSize.HandWidth) -- самый длинный в руках, лицом вдоль z
	local function lying(x: number, atZ: number, turn: number, of: Vector3?): any
		local s = of or size
		return Rules.Lying(CFrame.new(x, ground + s.Y / 2, atZ) * CFrame.Angles(0, math.rad(turn), 0), s)
	end
	local function covered(x: number, item: any): boolean
		return Rules.Covered(x, z, body, item)
	end
	local function boxed(item: any, width: number, length: number): boolean
		return math.abs(item.width - width) < 1e-3 and math.abs(item.length - length) < 1e-3
	end
	local L = size.Z
	check(boxed(lying(0, z, 0), 8, L) and boxed(lying(0, z, 180), 8, L), "прямо: ширина 8, длина " .. L)
	check(boxed(lying(0, z, 90), L, 8), "поперёк: ширина и длина меняются местами")
	local slant = (8 + L) / math.sqrt(2)
	check(boxed(lying(0, z, 45), slant, slant), ("под 45°: %.1f × %.1f"):format(slant, slant))
	-- на пандусе он над наклоном, но лежит ровно; наклонённый — тоже по осям мира: высота добавляет длину
	local tilted = Rules.Lying(CFrame.Angles(math.rad(90), 0, 0), size)
	check(boxed(tilted, 8, size.Y), "на боку: длина — его высота")

	local item = lying(14, z, 0)
	check(covered(14, item), "на месте — занято")
	check(
		covered(14 + 6.49, item) and covered(14 - 6.49, item),
		"ближе (8 + 5) / 2 = 6.5 вбок — занято"
	)
	check(not covered(14 + 6.51, item) and not covered(14 - 6.51, item), "дальше 6.5 — свободно")
	local reach = (L + body.Z) / 2
	check(
		covered(14, lying(14, z + reach - 0.01, 0)) and covered(14, lying(14, z - reach + 0.01, 0)),
		("по z ближе (%g + 4) / 2 = %g — занято"):format(L, reach)
	)
	check(
		not covered(14, lying(14, z + reach + 0.01, 0)) and not covered(14, lying(14, z - reach - 0.01, 0)),
		"по z дальше — свободно"
	)
	for i = 1, count do
		local base = Rules.SpotX(i, count, gap)
		for _, turn in { 0, 45, 90 } do
			local on = lying(base, z, turn)
			local x, found = pick(base, function(p)
				return covered(p, on)
			end)
			local need = (on.width + body.X) / 2
			local away = math.abs(x - base)
			check(
				found and math.abs(x) <= limit and away >= need and away < need + step,
				("участок %d, монстр под %d° — рядом с ним, x %g (до середины %.1f)"):format(
					i,
					turn,
					x,
					away
				)
			)
		end
	end
end

print("Перевод (D105)")
local csv = fs.readFile("src/localization/Game.csv")
local function translated(text: string): boolean
	local at = csv:find("\n," .. text .. ",,,", 1, true)
	local ru = at and csv:sub(at + #text + 5):match("^[^\n]+")
	return ru ~= nil and ru:find("[\208\209]") ~= nil
end
check(
	translated("To Cannon") and csv:find("\n,To Cannon,,,К пушке", 1, true) ~= nil,
	"кнопка — «К пушке»"
)
for code, text in Rules.Texts do
	check(translated(text), ("отказ %s — «%s»"):format(code, text))
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
