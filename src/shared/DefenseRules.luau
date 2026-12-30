--!strict
-- Правила защиты музея и взлома (D37, D46) без Instance: цены, когда покупать и ставить, сколько устройств, где
-- можно ставить, годится ли устройство взлома. Читают сервер (DefenseService — проверка) и клиент (окно «Защита» —
-- образец зелёный или красный); проверяет scripts/lune/check_defense.luau. Координаты — в осях участка.
-- D126 п. 6: продаётся всегда, кроме Судной ночи (ForSale), ставится — только в подготовку; место занимают и стоящие
-- устройства, и запас этого уровня (Taken).
-- D56: купленное устройство привязано к уровню музея на момент покупки и ставится только на музей этого уровня; запас
-- прежних уровней продаётся по полной цене (SellOther, D126 п. 7).
-- Запас в профиле — owned = { вид → { "L<уровень покупки>" → количество } }, установленное — installed = { вид →
-- { cycle, level } }; прежний формат (вид → количество, вид → круг) переводит Normalize: устройствам назначается
-- сохранённый уровень музея игрока, ничего не удаляется.
-- D127 п. 7: отмычка стоит как дверь того же уровня (LockpickPrice); чьи музеи она откроет — LockpickFits.
-- Ширина ловушки и капкана — под радиус срабатывания (ModelScale): модель и образец расстановки берут её отсюда.
-- D143: Bubble Trap и Disco Trap — купленные за Robux (Paid): основа — капкан; запас — в записи магазина (store.traps, вид →
-- штук), годится музею любого уровня, не продаётся и мест не занимает, пока не стоит. Никого не поймала — вернулась
-- (SettlePaid), поймала — потрачена (installed[вид].used).
-- Расстановка пальцем: какое касание короткое (TouchDown / TouchMove / TouchUp) и точка пола под ним (FloorSpot).
-- Причины отказа — английский текст или Loc.Msg (D105). Зависит от переданного конфига (GameConfig.Defense) и Loc.

local Loc = require(script.Parent.Loc)

local DefenseRules = {}

-- Порядок — как в окне «Защита»: стальная дверь первой (D119).
DefenseRules.Types = { "Door", "Trap", "Laser", "Robot", "Snare", "Bubble", "Disco" }

-- Ловушки за Robux (D143): цены в монетах у них нет.
DefenseRules.Paid = { "Bubble", "Disco" }

function DefenseRules.IsPaid(kind: any): boolean
	return table.find(DefenseRules.Paid, kind) ~= nil
end

DefenseRules.Names = {
	Trap = "Trap",
	Laser = "Laser",
	Door = "Steel Door",
	Robot = "Robo-Guard",
	Snare = "Snap Trap",
	Bubble = "Bubble Trap",
	Disco = "Disco Trap",
}

-- Что делает — строка в окне «Защита» (D126 п. 6): устройства и отмычка (Lockpick). Числа — как в GameConfig.Defense.
DefenseRules.About = {
	Door = "Locks the gate. 12 s to break",
	Trap = "Hurts a thief, slows him for 3 s",
	Laser = "Hurts a thief, sounds an alarm",
	Robot = "Hits thieves. Breaks after 8 hits",
	Lockpick = "Opens a door quietly in 5 s",
	Bubble = "A thief floats in a bubble for 5 s",
	Disco = "A thief has to dance for 5 s",
}

-- Как ставится (D46): свободно на полу или на фиксированное место.
DefenseRules.Placement = {
	Trap = "Free",
	Robot = "Free",
	Snare = "Free",
	Bubble = "Free",
	Disco = "Free",
	Door = "Fixed",
	Laser = "Fixed",
}

function DefenseRules.IsType(value: any): boolean
	return type(value) == "string" and DefenseRules.Names[value] ~= nil
end

-- Радиус срабатывания, под который нарисованы модель (World/Models/Defense) и образец (UITokens.Defense.Ghost).
local DRAWN: { [string]: number } = { Trap = 2, Snare = 1.6, Bubble = 1.6, Disco = 1.6 }

-- Во сколько раз устройство шире нарисованного (по x и z; высота прежняя): ловушка и капкан — по радиусу
-- срабатывания, остальные — как нарисованы.
function DefenseRules.ModelScale(cfg: any, kind: string): number
	local drawn = DRAWN[kind]
	return if drawn then cfg[kind].Radius / drawn else 1
end

local function levelOf(level: any): number
	return if type(level) == "number" then math.clamp(math.floor(level), 1, 10) else 1
end

-- Цена взлома музея уровня level (D37, D122): сама не платится, от неё считаются цены устройств и отмычек.
function DefenseRules.HackPrice(cfg: any, level: number): number
	return cfg.HackPrices[levelOf(level)]
end

-- Цена отмычки для музея уровня level (D127 п. 7).
function DefenseRules.LockpickPrice(cfg: any, level: number): number
	return DefenseRules.HackPrice(cfg, level) * cfg.LockpickShare
end

-- Кому из соседей подходит отмычка (D127 п. 7): уровень музея → ники через запятую. Больше shown ников — « +N».
function DefenseRules.LockpickFits(neighbors: { { name: string, level: number } }, shown: number): { [number]: string }
	local byLevel: { [number]: { string } } = {}
	for _, neighbor in neighbors do
		local names = byLevel[neighbor.level] or {}
		byLevel[neighbor.level] = names
		table.insert(names, neighbor.name)
	end
	local out: { [number]: string } = {}
	for level, names in byLevel do
		local more = #names - shown
		out[level] = table.concat(names, ", ", 1, math.min(#names, shown)) .. (if more > 0 then " +" .. more else "")
	end
	return out
end

-- Цена устройства защиты для музея уровня level: доля цены взлома того же уровня. nil — не продаётся (цена не
-- утверждена: капкан).
function DefenseRules.Price(cfg: any, kind: string, level: number): number?
	local share = cfg.Share[kind]
	if not share then
		return nil
	end
	return DefenseRules.HackPrice(cfg, level) * share
end

-- Цена устройств, стоявших этой ночью (D126 п. 9): installed = { вид → { level — уровень покупки } }; без цены — 0.
function DefenseRules.NightPrice(cfg: any, installed: { [string]: any }): number
	local total = 0
	for kind, device in installed do
		total += DefenseRules.Price(cfg, kind, device.level) or 0
	end
	return total
end

-- Виды для окна «Защита» в его порядке: без цены (капкан) вид не продаётся — в окне его нет.
function DefenseRules.Sold(cfg: any): { string }
	local list = {}
	for _, kind in DefenseRules.Types do
		if DefenseRules.Price(cfg, kind, 1) then
			table.insert(list, kind)
		end
	end
	return list
end

-- Устройств в музее уровня level: min(уровень, MaxDevices) (D37).
function DefenseRules.MaxDevices(cfg: any, level: number): number
	return math.min(levelOf(level), cfg.MaxDevices)
end

-- Есть ли куда поставить ещё одно устройство (строка цели, D125 п. 2и): мест хватает, и есть вид, который ещё не стоит, —
-- в продаже или в запасе owned. С уровня 5 мест больше, чем видов в продаже: каждого вида ставится одно.
function DefenseRules.Room(cfg: any, level: number, installed: { [string]: any }, owned: { [string]: number }): boolean
	local count, left = 0, false
	for _, kind in DefenseRules.Types do
		if installed[kind] then
			count += 1
		elseif DefenseRules.Price(cfg, kind, level) or (owned[kind] or 0) > 0 then
			left = true
		end
	end
	return left and count < DefenseRules.MaxDevices(cfg, level)
end

-- Продаются ли сейчас защита и отмычки: всегда, кроме Судной ночи (D126 п. 6).
DefenseRules.NotForSale = "You can't buy this during Raid Night"

function DefenseRules.ForSale(phase: string): boolean
	return phase ~= "DoomNight"
end

-- Сколько мест музея занято (D126 п. 6): устройства, которые стоят (installed: вид → …), и запас этого уровня (stock:
-- вид → количество, StockAt). except — без этого вида.
function DefenseRules.Taken(installed: { [string]: any }, stock: { [string]: number }, except: string?): number
	local taken = 0
	for kind in installed do
		taken += if kind == except then 0 else 1
	end
	for kind, count in stock do
		taken += if kind == except then 0 else count
	end
	return taken
end

-- Можно ли купить устройство защиты. nil — можно. taken — сколько мест занято (Taken; мест нет — не продаётся:
-- поставить его было бы некуда); have — такое уже стоит или лежит в запасе этого уровня (второе не продаётся: каждого
-- вида ставится одно).
function DefenseRules.CanBuyDefense(
	cfg: any,
	kind: string,
	phase: string,
	coins: number,
	level: number,
	taken: number?,
	have: boolean?
): Loc.Text?
	if not DefenseRules.IsType(kind) then
		return "No such device"
	end
	local price = DefenseRules.Price(cfg, kind, level)
	if not price then
		return "Price not set yet"
	end
	if not DefenseRules.ForSale(phase) then
		return DefenseRules.NotForSale
	end
	if have then
		return "You already have this device"
	end
	local max = DefenseRules.MaxDevices(cfg, level)
	if taken and taken >= max then
		return Loc.Msg("Defense.NoRoom", taken, max)
	end
	if coins < price then
		return "Not enough coins"
	end
	return nil
end

-- Можно ли купить отмычку для музея уровня level. nil — можно.
function DefenseRules.CanBuyHack(cfg: any, level: any, phase: string, coins: number): string?
	if type(level) ~= "number" or level ~= math.floor(level) or level < 1 or level > #cfg.HackPrices then
		return "No such level"
	end
	if not DefenseRules.ForSale(phase) then
		return DefenseRules.NotForSale
	end
	if coins < DefenseRules.LockpickPrice(cfg, level) then
		return "Not enough coins"
	end
	return nil
end

-- ── Запас по уровням музея (D56) ──────────────────────────────────────────────────────────────────────────

-- Количество в порядке: целое ≥ 0 (не число, NaN, отрицательное — 0).
local function whole(value: any): number
	if type(value) ~= "number" or value ~= value or value < 1 then
		return 0
	end
	return math.floor(math.min(value, 1e9))
end

-- Ключ запаса устройств, купленных для музея уровня level.
function DefenseRules.LevelKey(level: any): string
	return "L" .. levelOf(level)
end

-- Уровень из ключа запаса ("L3" → 3); nil — это не ключ уровня.
function DefenseRules.KeyLevel(key: any): number?
	if type(key) ~= "string" then
		return nil
	end
	local level = tonumber(string.match(key, "^L(%d+)$"))
	if level and level >= 1 and level <= 10 then
		return level
	end
	return nil
end

-- Запись защиты профиля в порядке (при каждой загрузке и перед каждым изменением). Прежний формат (schema ≤ 4):
-- owned[вид] = количество и installed[вид] = круг — без уровня; таким устройствам назначается museumLevel —
-- сохранённый уровень музея игрока. Ничего не удаляется: количества сохраняются, неизвестные виды тоже. Убирается
-- только то, что устройством не является: нулевые и нечисловые количества, ключи не вида "L<1…10>". Повторный вызов
-- ничего не меняет. Возвращает, сколько устройств переведено из прежнего формата.
function DefenseRules.Normalize(defense: any, museumLevel: any): number
	local key = DefenseRules.LevelKey(museumLevel)
	local migrated = 0
	if type(defense.owned) ~= "table" then
		defense.owned = {}
	end
	if type(defense.hacks) ~= "table" then
		defense.hacks = {}
	end
	if type(defense.installed) ~= "table" then
		defense.installed = {}
	end
	for kind, value in defense.owned do
		if type(value) == "table" then
			for levelKey, count in value do
				local n = if DefenseRules.KeyLevel(levelKey) then whole(count) else 0
				value[levelKey] = if n > 0 then n else nil
			end
		else
			local n = whole(value)
			defense.owned[kind] = if n > 0 then { [key] = n } else {}
			migrated += n
		end
	end
	for kind, entry in defense.installed do
		if type(entry) == "number" then
			defense.installed[kind] = { cycle = entry, level = levelOf(museumLevel) }
			migrated += 1
		elseif type(entry) == "table" and type(entry.cycle) == "number" then
			entry.level = levelOf(if entry.level == nil then museumLevel else entry.level)
		else
			defense.installed[kind] = nil -- не запись об установке: устройства за ней нет
		end
	end
	return migrated
end

-- Сколько устройств kind куплено для музея уровня level.
function DefenseRules.Stock(owned: any, kind: string, level: any): number
	local byLevel = type(owned) == "table" and owned[kind]
	if type(byLevel) ~= "table" then
		return 0
	end
	return whole(byLevel[DefenseRules.LevelKey(level)])
end

-- Сколько устройств kind куплено для музеев других уровней (на музей уровня level они не ставятся).
function DefenseRules.OtherStock(owned: any, kind: string, level: any): number
	local byLevel = type(owned) == "table" and owned[kind]
	if type(byLevel) ~= "table" then
		return 0
	end
	local own = DefenseRules.LevelKey(level)
	local total = 0
	for key, count in byLevel do
		if key ~= own and DefenseRules.KeyLevel(key) then
			total += whole(count)
		end
	end
	return total
end

-- Запас для музея уровня level: вид → количество (только виды, которых больше нуля).
function DefenseRules.StockAt(owned: any, level: any): { [string]: number }
	local out = {}
	if type(owned) == "table" then
		for kind in owned do
			local n = DefenseRules.Stock(owned, kind, level)
			if n > 0 then
				out[kind] = n
			end
		end
	end
	return out
end

-- Продать запас всех уровней музея, кроме level (D126 п. 7): музей улучшен — старые устройства уже не поставить. Цена —
-- полная, по уровню покупки; вид без цены (капкан) — 0. Из запаса они убираются. Возвращает деньги и сколько устройств
-- убрано; монеты начисляет вызывающий в том же кадре.
function DefenseRules.SellOther(cfg: any, owned: any, level: any): (number, number)
	local own = DefenseRules.LevelKey(level)
	local money, removed = 0, 0
	for kind, byLevel in owned do
		for key, count in byLevel do
			local other = DefenseRules.KeyLevel(key)
			if other and key ~= own then
				money += whole(count) * (DefenseRules.Price(cfg, kind, other) or 0)
				removed += whole(count)
				byLevel[key] = nil
			end
		end
	end
	return money, removed
end

-- Положить в запас count устройств kind, купленных для музея уровня level.
function DefenseRules.Add(owned: any, kind: string, level: any, count: number?)
	local byLevel = owned[kind]
	if type(byLevel) ~= "table" then
		-- прежний формат, не прошедший Normalize: количество не теряется — закрепляется за этим же уровнем
		local old = whole(byLevel)
		byLevel = if old > 0 then { [DefenseRules.LevelKey(level)] = old } else {}
		owned[kind] = byLevel
	end
	local key = DefenseRules.LevelKey(level)
	byLevel[key] = whole(byLevel[key]) + whole(count or 1)
end

-- Взять из запаса одно устройство kind уровня level. false — такого нет (ничего не меняется).
function DefenseRules.Take(owned: any, kind: string, level: any): boolean
	local have = DefenseRules.Stock(owned, kind, level)
	if have < 1 then
		return false
	end
	local key = DefenseRules.LevelKey(level)
	owned[kind][key] = if have > 1 then have - 1 else nil
	return true
end

-- Можно ли поставить устройство kind. installed — уже стоящие в музее (вид → true), owned — сколько куплено для
-- музея этого уровня, other — сколько куплено для музеев других уровней (D56: они не ставятся).
function DefenseRules.CanInstall(
	cfg: any,
	kind: string,
	phase: string,
	level: number,
	installed: { [string]: any },
	owned: number,
	other: number?
): Loc.Text?
	if not DefenseRules.IsType(kind) then
		return "No such device"
	end
	if phase ~= "Preparation" then
		return "You can place defenses only during Prep Time"
	end
	if installed[kind] then
		return "You already have this device — one of each kind"
	end
	local count = 0
	for _ in installed do
		count += 1
	end
	if count >= DefenseRules.MaxDevices(cfg, level) then
		return Loc.Msg("Defense.NoRoom", count, DefenseRules.MaxDevices(cfg, level))
	end
	if owned < 1 then
		if (other or 0) > 0 then
			return Loc.Msg("Defense.WrongLevel", levelOf(level))
		end
		return "Buy this device first"
	end
	return nil
end

local function inRect(at: Vector3, r: { number }, strict: boolean): boolean
	if strict then
		return at.X > r[1] and at.X < r[2] and at.Z > r[3] and at.Z < r[4]
	end
	return at.X >= r[1] and at.X <= r[2] and at.Z >= r[3] and at.Z <= r[4]
end

-- Свободное место на полу двора для ловушки, робота или капкана (D46, зоны музея Б D101): только в разрешённых
-- прямоугольниках (у главного пьедестала, за ним, у пандусов) и не в запрещённых (ковёр, ступень, скамейки, кадки,
-- дверь хранилища). showcases и others — точки (оси участка). nil — можно.
function DefenseRules.CheckFreeSpot(
	cfg: any,
	at: Vector3,
	showcases: { Vector3 },
	chest: Vector3,
	others: { Vector3 }
): string?
	local hall = cfg.Hall
	if at.X ~= at.X or at.Z ~= at.Z then
		return "Wrong spot"
	end
	if at.X < hall.MinX or at.X > hall.MaxX or at.Z < hall.MinZ or at.Z > hall.MaxZ then
		return "Only on your own museum's floor"
	end
	for _, showcase in showcases do
		if math.abs(at.X - showcase.X) < hall.ShowcaseClear and math.abs(at.Z - showcase.Z) < hall.ShowcaseClear then
			return "Don't block the pedestals"
		end
	end
	local forbidden = hall.Forbidden or {}
	for _, r in forbidden do
		if inRect(at, r, true) then
			return "Don't block the carpet, main pedestal, benches or vault door"
		end
	end
	local allowed = false
	for _, r in hall.Allowed or {} do
		allowed = allowed or inRect(at, r, false)
	end
	if hall.Allowed and not allowed then
		return "Put it in the yard by the main pedestal, behind it or by the ramps"
	end
	if math.abs(at.X - chest.X) < hall.ChestClear and math.abs(at.Z - chest.Z) < hall.ChestClear then
		return "Don't block the chest"
	end
	for _, other in others do
		if Vector3.new(at.X - other.X, 0, at.Z - other.Z).Magnitude < hall.DeviceGap then
			return "Too close to another device"
		end
	end
	return nil
end

-- ── Расстановка пальцем (окно «Защита» на телефоне) ───────────────────────────────────────────────────────

-- Точка пола под точкой мира at, в осях участка (origin — середина фасада на полу): её показывает образец и получает
-- сервер.
function DefenseRules.FloorSpot(origin: CFrame, at: Vector3): Vector3
	local spot = origin:PointToObjectSpace(at)
	return Vector3.new(spot.X, 0, spot.Z)
end

-- Точка экрана внутри прямоугольника (левый верхний угол и размер): рамка джойстика.
function DefenseRules.InFrame(at: Vector2, corner: Vector2, size: Vector2): boolean
	return at.X >= corner.X and at.Y >= corner.Y and at.X <= corner.X + size.X and at.Y <= corner.Y + size.Y
end

-- Пальцы на экране: где начал, насколько далеко отходил от начала (px), был ли всё время один.
export type Touches = { [any]: { from: Vector2, shift: number, alone: boolean } }

-- Палец коснулся экрана. Второй палец рядом с первым — это щипок камеры: ни один из них уже не короткое касание.
function DefenseRules.TouchDown(touches: Touches, finger: any, at: Vector2)
	local alone = next(touches) == nil
	for _, other in touches do
		other.alone = false
	end
	touches[finger] = { from = at, shift = 0, alone = alone }
end

function DefenseRules.TouchMove(touches: Touches, finger: any, at: Vector2)
	local touch = touches[finger]
	if touch then
		touch.shift = math.max(touch.shift, (at - touch.from).Magnitude)
	end
end

-- Палец поднят. true — короткое касание: за всё время не отошёл от начала на limit px (дальше — это поворот камеры).
function DefenseRules.TouchUp(touches: Touches, finger: any, at: Vector2, limit: number): boolean
	DefenseRules.TouchMove(touches, finger, at)
	local touch = touches[finger]
	touches[finger] = nil
	return touch ~= nil and touch.alone and touch.shift < limit
end

-- Фиксированные места: дверь — «Entrance», лазер — имена из cfg.Lasers. nil — у вида нет фиксированных мест.
function DefenseRules.FixedSpots(cfg: any, kind: string): { string }?
	if kind == "Door" then
		return { "Entrance" }
	elseif kind == "Laser" then
		local names = {}
		for name in cfg.Lasers do
			table.insert(names, name)
		end
		table.sort(names)
		return names
	end
	return nil
end

-- Годится ли устройство взлома уровня deviceLevel для двери музея уровня museumLevel.
function DefenseRules.HackFits(deviceLevel: number, museumLevel: number): boolean
	return deviceLevel >= museumLevel
end

-- Вор в луче лазера: в полосе шириной Width поперёк прохода, под высотой луча.
function DefenseRules.InLaser(cfg: any, laser: any, at: Vector3): boolean
	return math.abs(at.Z - laser.z) <= cfg.Laser.Width / 2 and at.X >= laser.x0 and at.X <= laser.x1
end

-- Путь вора за такт проверки (from → to, оси участка) прошёл через луч. Такт сервера длиннее, чем бегущий вор
-- пересекает полосу луча, поэтому проверяется весь отрезок, а не только точка to. from = nil — только точка to
-- (первый такт, перенос).
function DefenseRules.CrossedLaser(cfg: any, laser: any, from: Vector3?, to: Vector3, top: number?): boolean
	local limit = top or math.huge -- top: выше этого (над полом) луч не задевает — перепрыгнул (D52)
	if DefenseRules.InLaser(cfg, laser, to) and to.Y < limit then
		return true
	end
	if not from then
		return false
	end
	local half = cfg.Laser.Width / 2
	local dz = to.Z - from.Z
	local t0, t1 = 0, 1
	if math.abs(dz) < 1e-6 then
		if math.abs(from.Z - laser.z) > half then
			return false
		end
	else
		local a = (laser.z - half - from.Z) / dz
		local b = (laser.z + half - from.Z) / dz
		t0, t1 = math.max(0, math.min(a, b)), math.min(1, math.max(a, b))
		if t0 > t1 then
			return false
		end
	end
	local xa = from.X + (to.X - from.X) * t0
	local xb = from.X + (to.X - from.X) * t1
	local ya = from.Y + (to.Y - from.Y) * t0
	local yb = from.Y + (to.Y - from.Y) * t1
	return math.max(xa, xb) >= laser.x0 and math.min(xa, xb) <= laser.x1 and math.min(ya, yb) < limit
end

-- Путь вора за такт (from → to, оси участка; Y — высота над полом зала) прошёл через зону срабатывания устройства:
-- круг radius вокруг center по полу при высоте меньше height (D52). Высота между проверками — по прямой: прыжок над
-- ловушкой, пойманный в воздухе хоть одной проверкой над зоной, — не касание; бег или телепорт по полу через неё —
-- касание (прямая не выше настоящей дуги прыжка, поэтому перелёт засчитывается только явный). from = nil — точка to.
function DefenseRules.ZoneHit(center: Vector3, radius: number, height: number, from: Vector3?, to: Vector3): boolean
	local cx, cz = center.X, center.Z
	if not from then
		return math.abs(to.Y) < height and (to.X - cx) ^ 2 + (to.Z - cz) ^ 2 <= radius * radius
	end
	local dx, dz = to.X - from.X, to.Z - from.Z
	local fx, fz = from.X - cx, from.Z - cz
	local a = dx * dx + dz * dz
	local c = fx * fx + fz * fz - radius * radius
	local t0, t1 = 0, 1
	if a < 1e-9 then
		if c > 0 then
			return false
		end
	else
		-- доля пути t, на которой расстояние по полу до центра не больше radius: a t² + b t + c ≤ 0
		local b = 2 * (fx * dx + fz * dz)
		local disc = b * b - 4 * a * c
		if disc < 0 then
			return false
		end
		local root = math.sqrt(disc)
		t0, t1 = math.max(0, (-b - root) / (2 * a)), math.min(1, (-b + root) / (2 * a))
		if t0 > t1 then
			return false
		end
	end
	local y0 = from.Y + (to.Y - from.Y) * t0
	local y1 = from.Y + (to.Y - from.Y) * t1
	return y0 * y1 <= 0 or math.min(math.abs(y0), math.abs(y1)) < height
end

-- Робот достаёт вора: по полу не дальше Radius, корень — ниже Top над полом первого этажа (выше — лестница на крышу).
function DefenseRules.InRobot(cfg: any, robot: Vector3, at: Vector3): boolean
	return Vector3.new(at.X - robot.X, 0, at.Z - robot.Z).Magnitude <= cfg.Robot.Radius and at.Y < cfg.Robot.Top
end

-- Ближайшее расстояние по полу от устройства center до пути вора за такт (from → to); from = nil — до точки to.
-- Ловушка и капкан ловят того, кто пробежал через них между проверками.
function DefenseRules.PathDistance(center: Vector3, from: Vector3?, to: Vector3): number
	local cx, cz = center.X, center.Z
	if not from then
		return math.sqrt((to.X - cx) ^ 2 + (to.Z - cz) ^ 2)
	end
	local ax, az = from.X, from.Z
	local dx, dz = to.X - ax, to.Z - az
	local len2 = dx * dx + dz * dz
	local t = if len2 > 1e-9 then math.clamp(((cx - ax) * dx + (cz - az) * dz) / len2, 0, 1) else 0
	return math.sqrt((ax + dx * t - cx) ^ 2 + (az + dz * t - cz) ^ 2)
end

-- Ловушки за Robux из installed — обратно в запас traps, кроме сработавших (used). Не зависит от времени: утром, при выходе
-- хозяина и при входе после падения сервера. Возвращает, сколько вернулось.
function DefenseRules.SettlePaid(installed: any, traps: { [string]: number }): number
	local returned = 0
	if type(installed) ~= "table" then
		return 0
	end
	for _, kind in DefenseRules.Paid do
		local entry = installed[kind]
		if entry then
			if not entry.used then
				traps[kind] = (traps[kind] or 0) + 1
				returned += 1
			end
			installed[kind] = nil
		end
	end
	return returned
end

-- Установленное устройство списано при установке и привязано к Судной ночи круга cycle (data.defense.installed).
-- При загрузке и выходе: эта ночь ещё не началась (игрок вышел или сервер упал до неё) — вернуть в запас; началась —
-- устройство отработало (выход посреди ночи и вход обратно запас не возвращают). nightStart(cycle) — начало Судной
-- ночи круга. D56: устройство возвращается в запас своего уровня покупки (installed[вид].level); museumLevel —
-- сохранённый уровень музея для записей прежнего формата (без уровня).
function DefenseRules.Settle(defense: any, now: number, nightStart: (number) -> number, museumLevel: any?): number
	local returned = 0
	DefenseRules.Normalize(defense, museumLevel)
	for kind, entry in defense.installed do
		if now < nightStart(entry.cycle) then
			DefenseRules.Add(defense.owned, kind, entry.level, 1)
			returned += 1
		end
	end
	defense.installed = {}
	return returned
end

return DefenseRules
