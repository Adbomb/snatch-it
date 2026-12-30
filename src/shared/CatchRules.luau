--!strict
-- Правила магазина Ловибумов (D121: Бум бесплатный и бесконечный везде, продаются Турбо и Мега, уровня нет) и старого
-- цикла поимки «Ловибум» (D55, выключен): шанс захвата, цена и проверка покупки, запас в профиле, круг
-- прицеливания и попадание, автомат мини-игры (броски, поимка, конец), личная пауза у босса. Чистые функции без
-- Instance: их вызывают ShopService, ThrowService, DataService, CatchService, клиент (магазин, пушка) и
-- scripts/lune/check_catch.luau. Числа — Config/Catch.
-- Причины отказа — английский текст или Loc.Msg (D105). Зависит от Config/Catch, Loc.

local Catch = require(script.Parent.Config.Catch)
local Loc = require(script.Parent.Loc)

local CatchRules = {}

CatchRules.Config = Catch

local MAX_SAFE = 9e15 -- больше — дробная часть и целые числа теряют точность

-- Целое число без NaN и бесконечностей.
function CatchRules.IsWhole(n: any): boolean
	return type(n) == "number" and n == n and n == math.floor(n) and math.abs(n) <= MAX_SAFE
end

function CatchRules.IsKind(kind: any): boolean
	return type(kind) == "string" and Catch.Bonus[kind] ~= nil
end

-- Шанс захвата после попадания: база редкости × бонус вида, не больше 1. 0 — неизвестные редкость или вид.
function CatchRules.Chance(rarity: string, kind: string): number
	local base = Catch.BaseChance[rarity]
	local bonus = Catch.Bonus[kind]
	if not base or not bonus then
		return 0
	end
	return math.min(1, base * bonus)
end

-- ── Магазин ──────────────────────────────────────────────────────────────────────────────────────────────────

-- Бум (Catch.Free) — бесплатный и бесконечный: не тратится, не продаётся, предела запаса нет.
function CatchRules.IsFree(kind: any): boolean
	return kind == Catch.Free
end

-- Показывать ли вид игроку: бесплатный и те, что продаются за монеты, — всегда; остальные (Omega, D143) — пока есть в
-- запасе.
function CatchRules.Shown(lovibums: any, kind: string): boolean
	return CatchRules.IsFree(kind) or Catch.KindPrice[kind] ~= nil or CatchRules.Stock(lovibums, kind) > 0
end

-- Цена набора (Catch.PerBuy штук) вида kind для игрока, чья сила достаёт до зоны zone (ThrowRules.ReachZone); дальше
-- последней зоны таблицы — её цена. nil — вид не продаётся (Бум, неизвестный) или zone не число.
function CatchRules.Price(zone: any, kind: any): number?
	local factor = if CatchRules.IsKind(kind) then Catch.KindPrice[kind] else nil
	if not factor or not CatchRules.IsWhole(zone) then
		return nil
	end
	return Catch.ZonePrice[math.clamp(zone, 1, #Catch.ZonePrice)] * factor
end

-- Запас вида kind (lovibums = { Turbo, Mega }): бесплатный — math.huge, испорченное считается нулём.
function CatchRules.Stock(lovibums: any, kind: any): number
	if CatchRules.IsFree(kind) then
		return math.huge
	end
	local n = if type(lovibums) == "table" and CatchRules.IsKind(kind) then lovibums[kind] else nil
	return if CatchRules.IsWhole(n) and n > 0 then n else 0
end

-- Можно ли бросить Ловибум вида kind: бесплатный — всегда, остальные — если есть в запасе.
function CatchRules.Has(lovibums: any, kind: any): boolean
	return CatchRules.Stock(lovibums, kind) >= 1
end

-- Проверка покупки (вид и цена seen, которую видит клиент, — от клиента, им не верим; количество не выбирается).
-- zone — зона, куда достаёт сила (считает сервер). Цена на сервере больше увиденной — «Price changed»: сила выросла,
-- пока окно открыто. Возвращает цену покупки в монетах (списывается один раз) или nil и причину отказа.
function CatchRules.CheckBuy(zone: any, kind: any, seen: any, coins: any, lovibums: any): (number?, Loc.Text?)
	if not CatchRules.IsKind(kind) then
		return nil, "No such Catchaboom"
	end
	if CatchRules.IsFree(kind) then
		return nil, "Boom is free — no need to buy it"
	end
	local price = CatchRules.Price(zone, kind)
	if not price then
		return nil, "Purchase failed"
	end
	if not CatchRules.IsWhole(seen) or price > seen then
		return nil, "Price changed"
	end
	if CatchRules.Stock(lovibums, kind) + Catch.PerBuy > Catch.MaxStock then
		return nil, Loc.Msg("Catch.MaxOfKind", Catch.MaxStock)
	end
	if type(coins) ~= "number" or coins ~= coins or coins < price then
		return nil, "Not enough coins"
	end
	return price, nil
end

-- Запас Ловибумов из профиля в порядке: виды, кроме бесплатного, целые 1…MaxStored (остальное — убрать): купленное за Robux
-- лежит сверх предела покупки за монеты (D143). Меняет таблицу на месте и возвращает её; не таблица — новая пустая.
function CatchRules.Normalize(lovibums: any): { [string]: number }
	local out = if type(lovibums) == "table" then lovibums else {}
	for kind, n in out do
		if CatchRules.IsFree(kind) or not CatchRules.IsKind(kind) or not CatchRules.IsWhole(n) or n <= 0 then
			out[kind] = nil
		elseif n > Catch.MaxStored then
			out[kind] = Catch.MaxStored
		end
	end
	return out
end

-- ── Круг прицеливания и попадание ────────────────────────────────────────────────────────────────────────────

-- Радиус круга в момент t мини-игры, начатой в since (сжимается от Max к Min за Period, потом снова), × масштаб
-- существа (CreatureMotion.ScaleOf) × множитель (обучение — крупнее).
function CatchRules.CircleRadius(t: number, since: number, scale: number, factor: number?): number
	local c = Catch.Game.Circle
	local phase = ((t - since) % c.Period) / c.Period
	return (c.Max - (c.Max - c.Min) * phase) * scale * (factor or 1)
end

-- Попадание: точка прилёта aim внутри круга radius вокруг центра существа center.
function CatchRules.IsHit(aim: Vector3, center: Vector3, radius: number): boolean
	return (aim - center).Magnitude <= radius
end

-- ── Мини-игра ────────────────────────────────────────────────────────────────────────────────────────────────

export type Session = {
	user: number,
	boss: number,
	slot: number,
	uid: string,
	rarity: string,
	since: number, -- начало (общее время сервера)
	throws: number,
	lastThrow: number, -- время отпускания последнего броска
	readyAt: number, -- раньше этого (время отпускания) следующий бросок нельзя: полёт и сеть / побег видны всем
	lastActive: number,
	state: string, -- "Aim" | "Caught" | "Over"
	tutorial: boolean, -- учебная: броски бесплатные, первое попадание — захват, без лимита бросков
	endReason: string?,
}

function CatchRules.NewSession(
	user: number,
	boss: number,
	slot: number,
	uid: string,
	rarity: string,
	now: number,
	tutorial: boolean?
): Session
	return {
		user = user,
		boss = boss,
		slot = slot,
		uid = uid,
		rarity = rarity,
		since = now,
		throws = 0,
		lastThrow = -math.huge,
		readyAt = -math.huge,
		lastActive = now,
		state = "Aim",
		tutorial = tutorial == true,
		endReason = nil,
	}
end

-- Можно ли бросить: причина отказа или nil. releaseTime — когда игрок отпустил (от клиента: не позже времени сервера
-- больше ClockAhead и не раньше ClockSlack; пауза между бросками — по временам отпускания), stock — запас этого вида
-- этого уровня (у учебной не нужен).
function CatchRules.CheckThrow(session: Session, now: number, kind: any, stock: number, releaseTime: any): string?
	local g = Catch.Game
	if session.state ~= "Aim" then
		return "The catch is already over"
	end
	if not session.tutorial and session.throws >= g.MaxThrows then
		return "Out of throws"
	end
	if type(releaseTime) ~= "number" or releaseTime ~= releaseTime then
		return "That throw didn't count"
	end
	if releaseTime > now + g.ClockAhead or releaseTime < now - g.ClockSlack then
		return "That throw didn't count"
	end
	if releaseTime < session.readyAt or now < session.readyAt then
		return "Wait"
	end
	if not session.tutorial then
		if not CatchRules.IsKind(kind) then
			return "No such Catchaboom"
		end
		if stock < 1 then
			return "You're out of Catchabooms of this kind"
		end
	end
	return nil
end

-- Исход броска: промах (без проверки захвата), побег (не повезло с шансом) или поимка. roll — случайное 0…1.
function CatchRules.Outcome(session: Session, hit: boolean, chance: number, roll: number): string
	if not hit then
		return "Miss"
	end
	if session.tutorial or roll < chance then
		return "Caught"
	end
	return "Escape"
end

-- После броска (Ловибум уже списан): счётчик, время, состояние. Поимка — "Caught"; последний бросок без поимки —
-- "Over" (существо убегает, пауза). releaseTime — время отпускания (проверенное CheckThrow): следующий бросок — после
-- прилёта и отдыха (промах) или после сети и побега.
function CatchRules.AfterThrow(session: Session, outcome: string, releaseTime: number)
	local g = Catch.Game
	session.throws += 1
	session.lastThrow = releaseTime
	session.lastActive = releaseTime
	session.readyAt = releaseTime
		+ g.FlightTime
		+ (if outcome == "Miss" then g.MissRest else g.CaptureTime + g.EscapeRest)
	if outcome == "Caught" then
		session.state = "Caught"
	elseif not session.tutorial and session.throws >= Catch.Game.MaxThrows then
		session.state = "Over"
		session.endReason = "Throws"
	end
end

-- Пора ли закончить мини-игру без поимки: причина ("Idle" — бездействие, "Watchdog" — слишком долго, "Empty" — нет
-- Ловибумов этого уровня и бросок не летит) или nil. stockOfLevel — запас уровня босса.
function CatchRules.ShouldEnd(session: Session, now: number, stockOfLevel: number): string?
	if session.state ~= "Aim" then
		return nil
	end
	local g = Catch.Game
	if now - session.since > g.Watchdog then
		return "Watchdog"
	end
	if now - session.lastActive > g.Idle then
		return "Idle"
	end
	if not session.tutorial and stockOfLevel < 1 and now >= session.readyAt then
		return "Empty" -- последний бросок уже долетел и сеть (побег) показана
	end
	return nil
end

-- ── Личная пауза у босса ─────────────────────────────────────────────────────────────────────────────────────

export type Pauses = { [number]: { [number]: number } } -- [UserId][босс] = до какого времени

-- Пауза после любого конца мини-игры без поимки (три неудачи, кончились Ловибумы, выход, прерывание): только у этого
-- игрока и этого босса.
function CatchRules.SetPause(pauses: Pauses, user: number, boss: number, now: number)
	pauses[user] = pauses[user] or {}
	pauses[user][boss] = now + Catch.Game.FailPause
end

-- Сколько секунд паузы осталось (0 — можно).
function CatchRules.PauseLeft(pauses: Pauses, user: number, boss: number, now: number): number
	local byBoss = pauses[user]
	local untilTime = byBoss and byBoss[boss]
	if not untilTime then
		return 0
	end
	local left = untilTime - now
	if left <= 0 then
		byBoss[boss] = nil
		return 0
	end
	return left
end

return CatchRules
