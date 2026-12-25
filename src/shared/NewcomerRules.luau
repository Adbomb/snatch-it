-- Первая настоящая Судная ночь новичка (D119 п. 5): запись профиля data.newcomer = { hint, night, shown } и чистые правила.
--   hint — сколько секунд новичок уже видел подсказку о двери при монстре на постаменте (0…HintSeconds);
--   night — номер Судной ночи (GameTime.DoomEventId), в которую защита уже сработала; shown — разовые подсказки.
-- Защита: пока hint меньше HintSeconds, украсть у новичка нельзя, но не дольше одной Судной ночи: её номер записан, и
-- выход со входом защиту не продлевают. «Skip» запись не трогает. Ночь с пустым музеем не тратится — красть нечего.
-- Записи нет — не новичок (старые профили): заводит её GuideService тем, кому назначено обучение; в шаблоне профиля поля
-- нет намеренно. Проверка — scripts/lune/check_newcomer.luau. Чистые функции без Instance.

local NewcomerRules = {}

export type Record = { hint: number, night: number?, shown: { [string]: boolean } }
export type Hint = "Buy" | "Save" | "Place" | "Closed" | "Hit" | "Snatch"
export type Moment = {
	phase: string,
	monster: boolean, -- на постаменте стоит хотя бы один монстр
	door: boolean, -- усиленная дверь стоит и не взломана
	room: boolean, -- для двери есть место
	guiding: boolean?, -- подсказка о двери уже на экране: до конца подготовки не пропадает
	stock: number?, -- дверей в запасе
	coins: number?,
	price: number?, -- цена двери для этого музея
	victims: boolean?, -- есть у кого украсть
	safe: boolean?, -- этой ночью его грабить нельзя (RaidRules.Block): бить воров не зовём (D127)
}

-- Разовые подсказки (Record.shown); Morning — итог утром.
local ONCE = { Closed = true, Hit = true, Snatch = true, Morning = true }

function NewcomerRules.Start(data: any)
	if data.newcomer == nil then
		data.newcomer = { hint = 0, shown = {} }
	end
end

-- Испорченная запись — не новичок: защита не достаётся по ошибке.
function NewcomerRules.Normalize(data: any, need: number)
	local r = data.newcomer
	if r == nil then
		return
	end
	if type(r) ~= "table" or type(r.hint) ~= "number" or r.hint ~= r.hint then
		data.newcomer = nil
		return
	end
	local shown = {}
	for key in ONCE do
		if type(r.shown) == "table" and r.shown[key] == true then
			shown[key] = true
		end
	end
	local night = if type(r.night) == "number" and r.night == r.night then r.night else nil
	data.newcomer = { hint = math.clamp(r.hint, 0, need), night = night, shown = shown }
end

-- Нельзя ли сейчас красть у хозяина профиля data. event — номер идущей Судной ночи (nil — её нет).
function NewcomerRules.Protected(data: any, event: number?, need: number): boolean
	local r = data and data.newcomer
	if type(r) ~= "table" or event == nil then
		return false
	end
	return r.hint < need and (r.night == nil or r.night == event)
end

-- Подсказка о двери видна ещё dt секунд. true — только что набралось need: защиты больше нет.
function NewcomerRules.See(r: Record, dt: number, need: number): boolean
	if r.hint >= need then
		return false
	end
	r.hint = math.min(need, r.hint + math.max(dt, 0))
	return r.hint >= need
end

-- Идёт Судная ночь event, монстр на постаменте: единственная ночь защиты — эта. true — записано сейчас.
function NewcomerRules.SpendNight(r: Record, event: number, need: number): boolean
	if r.night ~= nil or r.hint >= need then
		return false
	end
	r.night = event
	return true
end

-- Показать разовую подсказку: true — в первый раз (и запомнить).
function NewcomerRules.Once(r: Record, key: string): boolean
	if r.shown[key] then
		return false
	end
	r.shown[key] = true
	return true
end

function NewcomerRules.IsOnce(key: string): boolean
	return ONCE[key] == true
end

-- Какую подсказку показать сейчас (nil — никакой). Пустой музей — никакой.
function NewcomerRules.Pick(r: Record, m: Moment, need: number): Hint?
	if m.phase == "Preparation" then
		if m.door then
			return if r.shown.Closed or not m.monster then nil else "Closed"
		elseif not m.monster or not m.room or (r.hint >= need and not m.guiding) or not m.price then
			return nil
		elseif (m.stock or 0) > 0 then
			return "Place"
		end
		return if (m.coins or 0) >= (m.price :: number) then "Buy" else "Save"
	elseif m.phase == "DoomNight" and m.monster then
		if m.door then
			return if m.victims and not r.shown.Snatch then "Snatch" else nil
		end
		return if r.shown.Hit or m.safe then nil else "Hit"
	end
	return nil
end

return NewcomerRules
