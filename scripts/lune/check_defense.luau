--!nocheck
-- Проверка защиты музея и взлома без Roblox Studio (D37, D46, Shared/DefenseRules): цены по уровню (взлом — D122,
-- устройство — доля цены взлома, отмычка — как дверь, D127), чьи музеи откроет отмычка, капкан без цены не продаётся, когда покупать и ставить, описания в окне, лимит
-- min(уровень, 5) вместе с запасом и по одному виду, места на полу зала (постаменты, вход, сундук, стены, расстояние
-- между устройствами) — на настоящих координатах постаментов и сундука (Util/PartBuilder), фиксированные места, годность
-- взлома, возврат установленного до ночи (Settle), продажа запаса прежних уровней (SellOther), подсказка двери достаёт до взломщика, размеры моделей и образцов, луч и робот — решённые числа своего
-- набора; расстановка пальцем — короткое касание, рамка джойстика, точка пола одна у образца и у сервера.
-- Запуск из корня репозитория: lune run scripts/lune/check_defense.luau [Old | X3].

local process = require("@lune/process")

local Env = require("./env")

local CFrame = Env.roblox.CFrame
local Vector2 = Env.roblox.Vector2
local Vector3 = Env.roblox.Vector3
local SET = Env.UseArgSet() -- набор музея: Old или X3 (D117)
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local Layout = Env.Require("ReplicatedStorage.Shared.Config.MuseumSet").Layout
local DefenseRules = Env.Require("ReplicatedStorage.Shared.DefenseRules")
local DefenseModels = Env.Require("ServerScriptService.Server.World.Models.Defense")
local FaceCheck = Env.Require("ServerScriptService.Server.World.FaceCheck")
local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

local cfg = GameConfig.Defense

print("Цены (взлом — D122, доли — D37):")
do
	local hackOk = true
	for level, price in { 1e3, 5e3, 20e3, 100e3, 500e3, 2e6, 8e6, 15e6, 40e6, 60e6 } do
		hackOk = hackOk and DefenseRules.HackPrice(cfg, level) == price
	end
	check(hackOk, "взлом: 1K, 5K, 20K, 100K, 500K, 2M, 8M, 15M, 40M, 60M")
	check(DefenseRules.Price(cfg, "Trap", 1) == 100, "ловушка ур. 1 — 10 % от 1K")
	check(DefenseRules.Price(cfg, "Laser", 2) == 750, "лазер ур. 2 — 15 % от 5K")
	check(DefenseRules.Price(cfg, "Door", 3) == 4000, "дверь ур. 3 — 20 % от 20K")
	check(DefenseRules.Price(cfg, "Robot", 10) == 18e6, "робот ур. 10 — 30 % от 60M")
	local lockpicks = 0
	for level = 1, 10 do
		local price = DefenseRules.LockpickPrice(cfg, level)
		lockpicks += if price == DefenseRules.Price(cfg, "Door", level) and price % 1 == 0 then 1 else 0
	end
	check(lockpicks == 10, "отмычка = дверь того же уровня на всех 10 уровнях (D127)")
	check(
		DefenseRules.LockpickPrice(cfg, 1) == 200 and DefenseRules.LockpickPrice(cfg, 10) == 12e6,
		"отмычка ур. 1 — 200, ур. 10 — 12M"
	)
	local night = { Trap = { level = 1 }, Door = { level = 3 }, Snare = { level = 5 } }
	check(DefenseRules.NightPrice(cfg, night) == 4100, "устройства ночи: ловушка 100 + дверь 4000, капкан — 0")
	check(DefenseRules.NightPrice(cfg, {}) == 0, "устройств нет — 0")
	check(
		DefenseRules.Price(cfg, "Snare", 1) == nil,
		"капкан без утверждённой цены не продаётся"
	)
	check(
		DefenseRules.CanBuyDefense(cfg, "Snare", "Preparation", 1e15, 1) ~= nil,
		"капкан купить нельзя"
	)
	check(
		table.concat(DefenseRules.Sold(cfg), " ") == "Door Trap Laser Robot",
		"в окне — виды с ценой, дверь первой; капкана нет"
	)
end

print("Когда покупать и ставить:")
do
	check(
		DefenseRules.CanBuyDefense(cfg, "Trap", "Preparation", 100, 1) == nil,
		"ловушка в подготовку — можно"
	)
	check(
		DefenseRules.CanBuyDefense(cfg, "Trap", "Day", 100, 1) == nil
			and DefenseRules.CanBuyDefense(cfg, "Trap", "Night", 100, 1) == nil,
		"ловушка днём и обычной ночью — можно (D126)"
	)
	check(
		DefenseRules.CanBuyDefense(cfg, "Trap", "DoomNight", 1e9, 1) == "You can't buy this during Raid Night",
		"ловушка в Судную ночь — нельзя"
	)
	check(DefenseRules.CanBuyDefense(cfg, "Trap", "Preparation", 99, 1) ~= nil, "не хватает монет")
	check(
		DefenseRules.CanBuyDefense(cfg, "Trap", "Preparation", 1e9, 5, 1, true) == "You already have this device",
		"вторая такая же ловушка не продаётся"
	)
	check(
		DefenseRules.CanBuyDefense(cfg, "Trap", "Preparation", 1e9, 5, 1, false) == nil,
		"другой вид при свободном месте — продаётся"
	)
	check(
		DefenseRules.CanBuyDefense(cfg, "Bomb", "Preparation", 1e9, 1) ~= nil,
		"неизвестное устройство"
	)
	check(
		DefenseRules.CanBuyHack(cfg, 3, "Day", 4000) == nil and DefenseRules.CanBuyHack(cfg, 3, "Day", 3999) ~= nil,
		"отмычка днём — можно, ровно за цену"
	)
	check(
		DefenseRules.CanBuyHack(cfg, 3, "Preparation", 4000) == nil
			and DefenseRules.CanBuyHack(cfg, 3, "Night", 4000) == nil
			and DefenseRules.CanBuyHack(cfg, 3, "DoomNight", 1e9) == "You can't buy this during Raid Night",
		"отмычка в подготовку и обычной ночью — можно, в Судную ночь — нельзя (D126)"
	)
	check(
		DefenseRules.CanInstall(cfg, "Trap", "Day", 1, {}, 1) == "You can place defenses only during Prep Time",
		"днём купленное не ставят"
	)
	check(
		DefenseRules.CanBuyHack(cfg, 11, "Day", 1e15) ~= nil and DefenseRules.CanBuyHack(cfg, 1.5, "Day", 1e15) ~= nil,
		"уровни только 1…10"
	)
	check(
		DefenseRules.CanInstall(cfg, "Trap", "Preparation", 1, {}, 1) == nil,
		"поставить в подготовку"
	)
	check(
		DefenseRules.CanInstall(cfg, "Trap", "DoomNight", 1, {}, 1) ~= nil,
		"в Судную ночь не ставят"
	)
	check(
		DefenseRules.CanInstall(cfg, "Trap", "Preparation", 1, {}, 0) ~= nil,
		"не купил — не поставить"
	)
	check(
		DefenseRules.CanInstall(cfg, "Trap", "Preparation", 5, { Trap = true }, 2) ~= nil,
		"второй ловушки нет"
	)
end

print("Чьи музеи откроет отмычка (D127 п. 7):")
do
	local T = UITokens.Defense
	local function fits(...): any
		local neighbors = {}
		for i, level in { ... } do
			neighbors[i] = { name = "N" .. i, level = level }
		end
		return DefenseRules.LockpickFits(neighbors, T.LockpickNames)
	end
	check(next(fits()) == nil, "соседей нет — подписи нет ни у одной")
	local mixed = fits(3, 1, 3)
	check(
		mixed[3] == "N1, N3" and mixed[1] == "N2" and mixed[2] == nil,
		"по уровню музея: два соседа через запятую, один — один"
	)
	check(fits(2, 2, 2)[2] == "N1, N2 +1" and fits(2, 2, 2, 2)[2] == "N1, N2 +2", "больше двух — « +N»")
	-- кнопка «Buy» отмычки: середина — 95 px от правого края строки, колонка текста начинается с 18
	check(
		18 + T.LockpickWidth <= T.Row.X - 95 - T.Button.X / 2,
		"колонка текста вкладки «Break-in» не заходит на кнопку"
	)
end

print("Сколько устройств (min(уровень, 5)):")
do
	for level = 1, 10 do
		check(
			DefenseRules.MaxDevices(cfg, level) == math.min(level, 5),
			("уровень %d — %d"):format(level, math.min(level, 5))
		)
	end
	check(
		DefenseRules.CanInstall(cfg, "Laser", "Preparation", 1, { Trap = true }, 1) ~= nil,
		"музей ур. 1: второе устройство нельзя"
	)
	local five = { Trap = true, Laser = true, Door = true, Robot = true }
	check(DefenseRules.CanInstall(cfg, "Snare", "Preparation", 7, five, 1) == nil, "ур. 7: пятое — можно")
	five.Snare = true
	check(
		DefenseRules.CanInstall(cfg, "Trap", "Preparation", 10, five, 1) ~= nil,
		"шестого нет даже на ур. 10"
	)
end

print("Есть ли куда поставить ещё одно (строка цели, D125 п. 2и):")
do
	local sold = { Trap = true, Laser = true, Door = true, Robot = true }
	check(DefenseRules.Room(cfg, 1, {}, {}), "ничего не стоит — есть")
	check(not DefenseRules.Room(cfg, 1, { Door = true }, {}), "ур. 1, дверь стоит — мест нет")
	check(DefenseRules.Room(cfg, 2, { Door = true }, {}), "ур. 2, стоит одна дверь — есть")
	check(
		not DefenseRules.Room(cfg, 5, sold, {}) and not DefenseRules.Room(cfg, 10, sold, {}),
		"ур. 5 и 10, стоят все четыре вида из продажи — ставить нечего, хотя мест пять"
	)
	check(DefenseRules.Room(cfg, 5, sold, { Snare = 1 }), "а капкан из запаса ещё встанет")
end

print("Место занимает и запас этого уровня (D126 п. 6):")
do
	-- купить kind на музее уровня level, когда стоят installed и лежат owned (запас профиля)
	local function buy(kind: string, level: number, installed: any, owned: any): any
		local stock = DefenseRules.StockAt(owned, level)
		local have = installed[kind] ~= nil or stock[kind] ~= nil
		local taken = DefenseRules.Taken(installed, stock)
		return DefenseRules.CanBuyDefense(cfg, kind, "Day", 1e9, level, taken, have)
	end
	local trap = { Trap = { L1 = 1 } }
	local full = buy("Door", 1, {}, trap)
	check(
		type(full) == "table" and full.key == "Defense.NoRoom" and full.args[1] == 1 and full.args[2] == 1,
		"уровень 1, ловушка в запасе — дверь не продаётся: мест 1 из 1"
	)
	check(
		buy("Door", 2, {}, { Trap = { L2 = 1 } }) == nil,
		"уровень 2, одно в запасе — второе продаётся"
	)
	check(
		type(buy("Door", 2, { Robot = true }, { Trap = { L2 = 1 } })) == "table",
		"уровень 2, одно стоит и одно в запасе — третье нет"
	)
	check(
		type(buy("Door", 1, { Robot = true }, {})) == "table",
		"уровень 1, одно стоит — второе не продаётся"
	)
	check(
		buy("Trap", 5, {}, { Trap = { L5 = 1 } }) == "You already have this device",
		"такое уже в запасе"
	)
	check(
		buy("Trap", 5, { Trap = true }, {}) == "You already have this device",
		"такое уже стоит — отказ прежний"
	)
	check(
		DefenseRules.Taken({}, { Door = 1 }, "Door") == 0
			and DefenseRules.Taken({ Laser = true }, { Trap = 1 }, "Door") == 2,
		"место для двери: её саму не считать, чужой запас — считать"
	)
end

print("Описания в окне (D126 п. 6):")
do
	local told = true
	for _, kind in DefenseRules.Sold(cfg) do
		told = told and type(DefenseRules.About[kind]) == "string"
	end
	check(
		told and type(DefenseRules.About.Lockpick) == "string",
		"есть у каждого вида окна и у отмычки"
	)
	-- число в тексте — из GameConfig (12 с взлома без отмычки — п. 5)
	local function says(key: string, text: string): boolean
		return DefenseRules.About[key]:find(text, 1, true) ~= nil
	end
	check(
		says("Trap", ("%d s"):format(cfg.Trap.SlowSeconds))
			and cfg.Trap.Effect == "Slow"
			and says("Robot", ("%d hits"):format(cfg.Robot.Hits))
			and says("Lockpick", ("%d s"):format(cfg.HackSeconds)),
		"секунды ловушки, удары робота и секунды отмычки — как в GameConfig"
	)
	local T = UITokens.Defense
	check(
		#DefenseRules.Sold(cfg) * (T.Row.Y + T.RowGap) - T.RowGap + 13 <= T.Window.Y - 80 - 80,
		"все устройства помещаются в окно ПК без прокрутки" -- 13 — поля списка, 80 — шапка, 80 — верх тела
	)
end

print("Где ставить (оси участка, постаменты и сундук — Config/MuseumSet):")
do
	local showcases = {}
	for _, place in Layout.Places do
		if place.unlock <= 1 then
			table.insert(showcases, place.center)
		end
	end
	local chest = Layout.Plot.Chest.Center
	local k = if SET == "X3" then 3 else 1 -- здание втрое больше — те же места втрое дальше от оси
	local function spot(x, z, others)
		return DefenseRules.CheckFreeSpot(cfg, Vector3.new(x * k, 0, z * k), showcases, chest, others or {})
	end
	check(
		spot(-14, 16) == nil and spot(14, 30) == nil,
		"двор у главного пьедестала — можно"
	)
	check(spot(0, 40) == nil, "за пьедесталом — можно")
	check(spot(-22, 43) == nil, "у левого пандуса — можно")
	check(
		spot(0, 5) ~= nil and spot(0, 20) ~= nil,
		"на ковре и на ступени пьедестала — нельзя"
	)
	check(spot(14, 23) ~= nil and spot(15.5, 40) ~= nil, "у скамейки и кадки — нельзя")
	check(spot(-30, 43) ~= nil, "у двери хранилища — нельзя")
	check(spot(-25, 10) ~= nil, "в боковом проходе у мест — нельзя")
	check(spot(-26.1, 35.4) ~= nil, "на постаменте — нельзя")
	check(spot(-10.5, 8) ~= nil, "у сундука — нельзя")
	check(
		spot(40, 20) ~= nil and spot(0, -5) ~= nil and spot(0, 70) ~= nil,
		"за стенами и снаружи — нельзя"
	)
	check(
		spot(-14, 16, { Vector3.new(-14, 0, 18) * k }) ~= nil,
		"вплотную к другому устройству — нельзя"
	)
	check(spot(0 / 0, 5) ~= nil, "NaN — нельзя")
end

print("Фиксированные места, взлом, списание:")
do
	check(DefenseRules.FixedSpots(cfg, "Door")[1] == "Entrance", "дверь — на входе")
	local lasers = DefenseRules.FixedSpots(cfg, "Laser")
	check(#lasers == 2, "лазер — 2 размеченных места прохода")
	check(DefenseRules.FixedSpots(cfg, "Trap") == nil, "ловушка — свободно")
	local laser = cfg.Lasers.Gallery
	check(DefenseRules.InLaser(cfg, laser, Vector3.new(0, 0, laser.z + 0.3)), "вор в луче")
	check(not DefenseRules.InLaser(cfg, laser, Vector3.new(0, 0, laser.z + 2)), "мимо луча")
	-- путь за такт (0.2 с): бегущий вор перешагивает луч шириной 1.2 между проверками — ловится по отрезку пути
	local before, after = Vector3.new(0, 0, laser.z - 1.5), Vector3.new(0, 0, laser.z + 1.5)
	check(
		not DefenseRules.InLaser(cfg, laser, before)
			and not DefenseRules.InLaser(cfg, laser, after)
			and DefenseRules.CrossedLaser(cfg, laser, before, after),
		"пробежал луч между тактами — лазер сработал"
	)
	check(
		not DefenseRules.CrossedLaser(cfg, laser, nil, after)
			and DefenseRules.CrossedLaser(cfg, laser, nil, Vector3.new(0, 0, laser.z)),
		"первый такт (нет прошлой точки) — только точка"
	)
	local side = laser.x1 + 2
	check(
		not DefenseRules.CrossedLaser(
			cfg,
			laser,
			Vector3.new(side, 0, laser.z - 1.5),
			Vector3.new(side, 0, laser.z + 1.5)
		),
		"прошёл сбоку от луча — не сработал"
	)
	check(
		DefenseRules.CrossedLaser(
			cfg,
			laser,
			Vector3.new(laser.x1 + 1, 0, laser.z - 1.5),
			Vector3.new(laser.x1 - 1, 0, laser.z + 1.5)
		),
		"наискосок через край луча — сработал"
	)
	check(
		not DefenseRules.CrossedLaser(cfg, laser, Vector3.new(-3, 0, laser.z + 1), Vector3.new(3, 0, laser.z + 1)),
		"вдоль луча рядом с ним — не сработал"
	)
	local center = Vector3.new(7, 0, -2)
	check(
		math.abs(DefenseRules.PathDistance(center, Vector3.new(7, 0, -5), Vector3.new(7, 0, 1)) - 0) < 1e-6,
		"пробежал через ловушку между тактами — расстояние 0"
	)
	check(
		math.abs(DefenseRules.PathDistance(center, nil, Vector3.new(10, 0, 2)) - 5) < 1e-6,
		"без прошлой точки — расстояние до точки"
	)
	check(
		math.abs(DefenseRules.PathDistance(center, Vector3.new(7, 0, -9), Vector3.new(7, 0, -6)) - 4) < 1e-6,
		"путь не дошёл до ловушки — до ближнего конца"
	)
	-- D52: зона срабатывания с высотой (радиус 2, высота 4; Y — корень над полом, стоя ≈ 3)
	local zone = function(from: Vector3?, to: Vector3): boolean
		return DefenseRules.ZoneHit(center, 2, 4, from, to)
	end
	check(
		zone(Vector3.new(7, 3, -6), Vector3.new(7, 3, 2)),
		"пробежал по полу через ловушку — касание"
	)
	check(
		zone(nil, Vector3.new(7, 3, -1)) and not zone(nil, Vector3.new(7, 7, -1)),
		"точка: внутри низко — да, высоко — нет"
	)
	check(
		not zone(Vector3.new(7, 3, -6), Vector3.new(7, 9, -2)) and not zone(Vector3.new(7, 9, -2), Vector3.new(7, 3, 2)),
		"прыжок: проверка в воздухе над ловушкой — перелёт, не касание (ни на подъёме, ни на спуске)"
	)
	check(
		not zone(Vector3.new(7, 3, -9), Vector3.new(7, 9, -5)) and zone(Vector3.new(7, 9, -5), Vector3.new(7, 3, -1)),
		"приземлился прямо в ловушку — касание"
	)
	check(
		not zone(Vector3.new(10, 3, -6), Vector3.new(10, 3, 2)),
		"прошёл в 3 ст. сбоку — не касание"
	)
	check(zone(Vector3.new(7, 3, -2), Vector3.new(7, 3, -2)), "стоит в ловушке — касание")
	check(
		not zone(Vector3.new(7, 6, -12), Vector3.new(7, 6, 12)),
		"телепорт высоко над ловушкой — не касание"
	)
	-- лазер: прыжок над лучом (на отрезке пересечения выше y + LaserHeight) — не касание
	local top = laser.y + cfg.LaserHeight
	check(
		DefenseRules.CrossedLaser(cfg, laser, Vector3.new(0, 3, laser.z - 1.5), Vector3.new(0, 3, laser.z + 1.5), 99),
		"лазер: пробежал понизу — касание"
	)
	check(
		not DefenseRules.CrossedLaser(
			cfg,
			laser,
			Vector3.new(0, top + 2, laser.z - 1.5),
			Vector3.new(0, top + 2, laser.z + 1.5),
			top
		),
		"лазер: перелетел выше луча — не касание"
	)
	check(
		not DefenseRules.CrossedLaser(cfg, laser, nil, Vector3.new(0, top + 1, laser.z), top),
		"лазер: стоит над лучом выше — не касание"
	)
	check(
		DefenseRules.HackFits(3, 3) and DefenseRules.HackFits(5, 2) and not DefenseRules.HackFits(2, 3),
		"взлом: уровень устройства ≥ уровня музея"
	)
	-- Списание при установке: вышел или упал сервер до ночи — вернётся; ночь началась — отработало.
	local nightStart = function(cycle)
		return cycle * 100 + 90
	end
	-- D56: запас — по уровням покупки; устройство возвращается в запас своего уровня
	local before = {
		owned = { Robot = { L2 = 1 } },
		installed = { Trap = { cycle = 3, level = 2 }, Laser = { cycle = 3, level = 1 } },
	}
	check(
		DefenseRules.Settle(before, 3 * 100 + 50, nightStart, 2) == 2
			and before.owned.Trap.L2 == 1
			and before.owned.Laser.L1 == 1
			and before.owned.Robot.L2 == 1,
		"до Судной ночи — устройства вернулись в запас своего уровня покупки"
	)
	local during = { owned = {}, installed = { Trap = { cycle = 3, level = 2 } } }
	check(
		DefenseRules.Settle(during, 3 * 100 + 95, nightStart, 2) == 0 and during.owned.Trap == nil,
		"вышел посреди ночи и вернулся — запас не вернулся"
	)
	check(
		next(during.installed) == nil and next(before.installed) == nil,
		"отметки об установке очищены"
	)
	check(cfg.Snare.Seconds == 10 and cfg.HackSeconds == 5, "капкан 10 с, взлом 5 с — D37")
	check(cfg.BreakSeconds == 12 and cfg.BreakNotice == 5, "без отмычки 12 с, строка хозяину раз в 5 с — D126")
	check(cfg.BreakTolerance == 1, "запас времени для «Break» — 1 с — D127")
end

print("Дверь: подсказка взлома:")
do
	local door = cfg.Door
	local panel = DefenseModels.Door(door)[1]
	check(panel.name == "Panel", "первая деталь двери — полотно")
	local offset = DefenseModels.PromptOffset(door)
	-- начало модели двери — на полу, z — Door.At.Z (DefenseService.buildDevice)
	local at = Vector3.new(0, 0, door.At.Z) + panel.cframe.Position + (offset or Vector3.zero)
	check(
		(offset ~= nil) == (SET == "X3"),
		"прежняя дверь — подсказка на самом полотне, у высокой — в точке взлома"
	)
	check(
		(at - door.Hack).Magnitude <= 1,
		("подсказка у точки Door.Hack: высота %.2f"):format(at.Y)
	)
	local far = (at - Vector3.new(0, 3, -4)).Magnitude
	check(
		far <= cfg.HackDistance - 2,
		("от (0, 3, −4) до подсказки %.1f, видна с %g"):format(far, cfg.HackDistance - 2)
	)
	check(
		cfg.HackDistance == (if SET == "X3" then 20 else 13),
		"радиус взлома прежний: " .. cfg.HackDistance
	)
end

print("Модели, образцы, луч и робот (" .. SET .. "):")
do
	local want = if SET == "X3"
		then { trap = 7.8, spike = 2.25, snare = 6, jaw = 2.16, ghostTrap = 7.2, ghostSnare = 5.7, beam = 0.4 }
		else { trap = 2.6, spike = 0.75, snare = 2, jaw = 0.72, ghostTrap = 2.4, ghostSnare = 1.9, beam = 0.16 }
	local function near(a: number, b: number): boolean
		return math.abs(a - b) < 1e-4
	end
	local trap = DefenseModels.Trap(DefenseRules.ModelScale(cfg, "Trap"))
	check(
		near(trap[1].size.X, want.trap) and near(trap[1].size.Z, want.trap) and near(trap[1].size.Y, 0.2),
		("ловушка: плита %.2f × %.2f × %.2f"):format(trap[1].size.X, trap[1].size.Y, trap[1].size.Z)
	)
	local spikes = 0
	for i = 4, #trap do
		local p = trap[i].cframe.Position
		local own = near(math.abs(p.X), want.spike) and near(math.abs(p.Z), want.spike) and near(p.Y, 0.57)
		spikes += if own then 1 else 0
	end
	check(#trap == 7 and spikes == 4, "четыре шипа — по углам, высота прежняя")
	local snare = DefenseModels.Snare(DefenseRules.ModelScale(cfg, "Snare"))
	-- ось цилиндра — X детали, она поставлена вертикально: высота в X, диаметр в Y и Z
	check(
		near(snare[1].size.X, 0.2)
			and near(snare[1].size.Y, want.snare)
			and near(snare[1].size.Z, want.snare)
			and near(math.abs(snare[1].cframe.RightVector.Y), 1),
		("капкан: диаметр %.2f, высота %.2f"):format(snare[1].size.Y, snare[1].size.X)
	)
	check(
		near(snare[3].cframe.Position.Z, -want.jaw)
			and near(snare[4].cframe.Position.Z, want.jaw)
			and near(snare[3].cframe.Position.Y, 0.425)
			and near(snare[3].size.Y, 0.45),
		"челюсти капкана — на своих местах, высота прежняя"
	)
	check(
		DefenseRules.ModelScale(cfg, "Robot") == 1 and DefenseRules.ModelScale(cfg, "Laser") == 1,
		"робот не растёт"
	)
	for kind, width in { Trap = want.ghostTrap, Snare = want.ghostSnare } do
		local size, k = UITokens.Defense.Ghost[kind], DefenseRules.ModelScale(cfg, kind)
		check(
			near(size.X * k, width) and near(size.Z * k, width) and near(size.Y, 0.6),
			("образец %s: %.2f × %.2f"):format(kind, size.X * k, size.Y)
		)
	end
	local lane = cfg.Lasers.Entrance
	local laser = DefenseModels.Laser(lane.x1 - lane.x0, lane.y, cfg.Laser.Beam)
	local beam = laser[#laser]
	check(
		beam.name == "Beam"
			and near(beam.size.Y, want.beam)
			and near(beam.size.Z, want.beam)
			and near(beam.cframe.Position.Y, 2.4),
		("луч толщиной %.2f на высоте %.1f"):format(beam.size.Y, beam.cframe.Position.Y)
	)
	-- робот на полу; вор в 3 стадах сбоку: у музея ×3 не выше 20 (лестница на крышу), у прежнего — без предела
	local post = Vector3.new(0, 0, 40)
	local function hits(y: number, x: number?): boolean
		return DefenseRules.InRobot(cfg, post, Vector3.new(x or 3, y, 40))
	end
	check(
		hits(3) and not hits(3, cfg.Robot.Radius + 0.1),
		"робот бьёт на полу в своём радиусе"
	)
	check(
		hits(19.9) and hits(20) == (SET == "Old") and hits(30) == (SET == "Old"),
		"робот и высота вора: ×3 — ниже 20, прежний — любая"
	)
	local groups = {
		{ name = "Trap", bricks = trap },
		{ name = "Snare", bricks = snare },
		{ name = "Door", bricks = DefenseModels.Door(cfg.Door) },
		{ name = "Laser", bricks = laser },
		{ name = "Robot", bricks = DefenseModels.Robot() },
	}
	for _, group in groups do
		local twins, found = FaceCheck.Scan(Env.FakeRoot({ group }))
		-- у двери — торцы двух полос вровень с торцами полотна: в щели 0.1 у откосов ворот их не видно (так и было)
		check(
			twins == (if group.name == "Door" then 4 else 0),
			("%s: совпадающих граней %d %s"):format(group.name, twins, tostring((next(found)) or ""))
		)
	end
end

print("Защита привязана к уровню музея (D56):")
do
	local owned = {}
	DefenseRules.Add(owned, "Trap", 1, 2)
	DefenseRules.Add(owned, "Trap", 3)
	DefenseRules.Add(owned, "Robot", 3, 1)
	check(
		owned.Trap.L1 == 2 and owned.Trap.L3 == 1 and owned.Robot.L3 == 1,
		"покупка записывается за уровнем музея"
	)
	check(
		DefenseRules.Stock(owned, "Trap", 1) == 2
			and DefenseRules.Stock(owned, "Trap", 3) == 1
			and DefenseRules.Stock(owned, "Trap", 2) == 0
			and DefenseRules.Stock(owned, "Door", 1) == 0,
		"запас считается отдельно по каждому уровню"
	)
	check(
		DefenseRules.OtherStock(owned, "Trap", 3) == 2 and DefenseRules.OtherStock(owned, "Robot", 3) == 0,
		"устройства других уровней считаются отдельно"
	)
	-- установка: только устройством своего уровня
	check(
		DefenseRules.CanInstall(
			cfg,
			"Trap",
			"Preparation",
			3,
			{},
			DefenseRules.Stock(owned, "Trap", 3),
			DefenseRules.OtherStock(owned, "Trap", 3)
		) == nil,
		"устройство уровня 3 на музей уровня 3 — можно"
	)
	local refusal = DefenseRules.CanInstall(
		cfg,
		"Trap",
		"Preparation",
		2,
		{},
		DefenseRules.Stock(owned, "Trap", 2),
		DefenseRules.OtherStock(owned, "Trap", 2)
	)
	check(
		type(refusal) == "table" and refusal.key == "Defense.WrongLevel",
		"на музей уровня 2 устройства уровней 1 и 3 не ставятся (причина — другой уровень)"
	)
	check(
		DefenseRules.CanInstall(cfg, "Door", "Preparation", 2, {}, 0, 0) == "Buy this device first",
		"нет устройства никакого уровня — «сначала купите»"
	)
	check(
		DefenseRules.Take(owned, "Trap", 1) and owned.Trap.L1 == 1 and owned.Trap.L3 == 1,
		"списание — только из запаса своего уровня"
	)
	check(
		not DefenseRules.Take(owned, "Trap", 2) and owned.Trap.L1 == 1 and owned.Trap.L3 == 1,
		"списать устройство другого уровня нельзя"
	)
	check(
		DefenseRules.Take(owned, "Trap", 1) and owned.Trap.L1 == nil,
		"последнее списано — ключ уровня убран"
	)
	-- музей улучшен: запас прежних уровней продан по полной цене (D126 п. 7)
	local price = DefenseRules.Price
	local old = { Trap = { L1 = 2, L4 = 3 }, Door = { L2 = 1 }, Laser = {}, Snare = { L1 = 5, L4 = 1 } }
	local money, removed = DefenseRules.SellOther(cfg, old, 4)
	check(
		money == 2 * price(cfg, "Trap", 1) + price(cfg, "Door", 2) and money == 2 * 100 + 1000,
		("возврат — полная цена, у каждого — по уровню покупки: %d"):format(
			money
		)
	)
	check(
		removed == 8 and old.Trap.L1 == nil and old.Door.L2 == nil and old.Snare.L1 == nil,
		"проданное убрано из запаса; капкан без цены — за 0, но тоже убран"
	)
	check(old.Trap.L4 == 3 and old.Snare.L4 == 1, "запас своего уровня цел")
	local again, none = DefenseRules.SellOther(cfg, old, 4)
	check(again == 0 and none == 0, "второй раз продавать нечего")
	-- второе улучшение подряд: продаётся только то, что осталось от уровня 4
	check(
		DefenseRules.SellOther(cfg, old, 5) == 3 * price(cfg, "Trap", 4),
		"следующий уровень — только его запас"
	)
	local at = DefenseRules.StockAt({ Trap = { L1 = 2, L4 = 3 }, Door = { L4 = 1 }, Robot = { L2 = 1 } }, 4)
	check(
		at.Trap == 3 and at.Door == 1 and at.Robot == nil,
		"запас музея этого уровня: вид → количество"
	)

	-- миграция прежнего формата: сохранённый уровень музея игрока (не обязательно 1), ничего не теряется
	for _, level in { 1, 3, 7, 10 } do
		local old = {
			owned = { Trap = 2, Robot = 1, Snare = 0, Laser = 3.9, Door = -1 },
			hacks = { L2 = 1 },
			installed = { Door = 12 },
		}
		local key = "L" .. level
		local moved = DefenseRules.Normalize(old, level)
		check(
			moved == 7
				and old.owned.Trap[key] == 2
				and old.owned.Robot[key] == 1
				and old.owned.Laser[key] == 3
				and next(old.owned.Snare) == nil
				and next(old.owned.Door) == nil
				and old.hacks.L2 == 1
				and old.installed.Door.cycle == 12
				and old.installed.Door.level == level,
			("прежний формат → музей уровня %d: количества сохранены, взлом не тронут"):format(
				level
			)
		)
		local again = DefenseRules.Normalize(old, if level < 10 then level + 1 else 1)
		check(
			again == 0 and old.owned.Trap[key] == 2 and old.installed.Door.level == level,
			("повторная проверка (уровень музея уже другой) ничего не переносит: уровень %d"):format(
				level
			)
		)
	end
	local mixed = { owned = { Trap = { L2 = 1, L11 = 5, junk = 2, L3 = 0 }, Bomb = 4, Robot = "x" } }
	DefenseRules.Normalize(mixed, 5)
	check(
		mixed.owned.Trap.L2 == 1
			and mixed.owned.Trap.L11 == nil
			and mixed.owned.Trap.junk == nil
			and mixed.owned.Trap.L3 == nil
			and mixed.owned.Bomb.L5 == 4
			and next(mixed.owned.Robot) == nil
			and type(mixed.hacks) == "table"
			and type(mixed.installed) == "table",
		"мусор убран, неизвестный вид с количеством сохранён, недостающие поля созданы"
	)
	local empty = {}
	check(
		DefenseRules.Normalize(empty, nil) == 0 and next(empty.owned) == nil and next(empty.installed) == nil,
		"пустая запись и уровень не числом — без ошибок"
	)
	-- прежняя запись об установке без уровня: при возврате — сохранённый уровень музея
	local nightStart = function(cycle)
		return cycle * 100 + 90
	end
	local legacy = { owned = { Trap = 1 }, installed = { Trap = 3, Laser = 3 } }
	check(
		DefenseRules.Settle(legacy, 3 * 100 + 50, nightStart, 6) == 2
			and legacy.owned.Trap.L6 == 2
			and legacy.owned.Laser.L6 == 1,
		"прежний формат установленного: вернулось на сохранённый уровень музея 6"
	)
	check(
		DefenseRules.LevelKey(4) == "L4" and DefenseRules.KeyLevel("L10") == 10 and DefenseRules.KeyLevel("L0") == nil,
		"ключи уровней L1…L10"
	)
end

print("Расстановка пальцем:")
do
	local limit = UITokens.Defense.TapShift
	-- палец проходит точки path (px); true — короткое касание
	local function tap(path: { { number } }): boolean
		local touches = {}
		local last = Vector2.new(path[1][1], path[1][2])
		DefenseRules.TouchDown(touches, "a", last)
		for i = 2, #path do
			last = Vector2.new(path[i][1], path[i][2])
			DefenseRules.TouchMove(touches, "a", last)
		end
		local short = DefenseRules.TouchUp(touches, "a", last, limit)
		return short and next(touches) == nil
	end
	check(limit == 10, "порог короткого касания — 10 px")
	check(tap({ { 500, 300 } }), "касание на месте ставит образец")
	check(tap({ { 500, 300 }, { 506, 307 } }), "дрожание пальца меньше 10 px — ставит")
	check(
		not tap({ { 500, 300 }, { 510, 300 } }),
		"сдвиг 10 px — поворот камеры, не ставит"
	)
	check(
		not tap({ { 500, 300 }, { 620, 300 }, { 501, 300 } }),
		"увёл палец и вернул — тоже поворот камеры"
	)

	local touches = {}
	DefenseRules.TouchDown(touches, "a", Vector2.new(400, 300))
	DefenseRules.TouchDown(touches, "b", Vector2.new(700, 300))
	local a = DefenseRules.TouchUp(touches, "a", Vector2.new(400, 300), limit)
	local b = DefenseRules.TouchUp(touches, "b", Vector2.new(700, 300), limit)
	check(
		not a and not b and next(touches) == nil,
		"два пальца (щипок камеры) — не ставят"
	)
	check(
		not DefenseRules.TouchUp(touches, "c", Vector2.new(1, 1), limit),
		"палец, который начал на джойстике, панели или кнопке, — не ставит"
	)

	local corner, size = Vector2.new(0, 120), Vector2.new(340, 240)
	check(
		DefenseRules.InFrame(Vector2.new(100, 200), corner, size)
			and DefenseRules.InFrame(corner, corner, size)
			and not DefenseRules.InFrame(Vector2.new(341, 200), corner, size)
			and not DefenseRules.InFrame(Vector2.new(100, 119), corner, size),
		"рамка джойстика: внутри и на краю — да, правее и выше — нет"
	)

	-- участки повёрнуты по-разному: образец (origin × точка) стоит под касанием, сервер ставит туда же
	local same, flat = true, true
	for _, turn in { 0, 90, 180, -90, 37 } do
		local origin = CFrame.new(210, 4.5, -320) * CFrame.Angles(0, math.rad(turn), 0)
		for _, hit in { Vector3.new(214, 4.5, -300), Vector3.new(190.25, 9, -341.5) } do
			local spot = DefenseRules.FloorSpot(origin, hit)
			local shown = origin * spot
			flat = flat and spot.Y == 0 and math.abs(shown.Y - 4.5) < 1e-3
			same = same and Vector3.new(shown.X - hit.X, 0, shown.Z - hit.Z).Magnitude < 1e-3
			-- DefenseService.buildDevice: центр из X и Z присланной точки
			same = same and (origin * Vector3.new(spot.X, 0, spot.Z) - shown).Magnitude == 0
		end
	end
	check(
		same,
		"точка пола под касанием — одна у образца и у сервера при любом повороте участка"
	)
	check(flat, "касание выше пола (стена, тумба) — точка на полу под ним")
end

print(("Проверок: %d, не прошло: %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
print("Все проверки защиты прошли")
