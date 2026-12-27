-- Игровое время (D37): фаза, день и границы фазы — чистая функция общего времени, поэтому они одинаковы на всех
-- серверах (новый сервер не начинает цикл заново) и у клиентов. Общее время — workspace:GetServerTimeNow():
-- Unix-время сервера, клиент получает его синхронно со своим сервером.
-- Круг: дни с обычной (лунной, D126) ночью, последний день — с подготовкой в конце — и Судная ночь; числа —
-- GameConfig.Time. Plan — расписание; At — то же с тихим кругом (D126 п. 12): его номер — атрибут RaidQuiet на
-- ReplicatedStorage (ставит QuietNightService), подмена — только здесь, остальные функции берут её из At.
-- Ускорение в Studio: атрибуты TimeScale, TimeAnchorReal, TimeAnchorGame на ReplicatedStorage (ставит TimeService
-- через DevTools) — их читают и сервер, и клиент. Зависит от Config/GameConfig.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(script.Parent.Config.GameConfig)

export type Phase = "Day" | "Preparation" | "Night" | "DoomNight"
export type Caption = "DoomNight" | "Preparation" | "Quiet" | "Luck" | "Nobody" | "Clock" | "Minutes"

export type State = {
	phase: Phase,
	day: number, -- день в круге: 1 … DoomEvery
	cycle: number, -- номер круга от Epoch
	startsAt: number, -- начало фазы (общее время, с)
	endsAt: number, -- конец фазы
}

local cfg = GameConfig.Time
local NORMAL = cfg.DayLength + cfg.NightLength -- обычный день с ночью

local GameTime = {}

GameTime.Names = {
	Day = "Day",
	Preparation = "Prep Time",
	Night = "Moon Night",
	DoomNight = "Raid Night",
}

-- Длина круга из DoomEvery дней и ночей.
function GameTime.CycleLength(): number
	return (cfg.DoomEvery - 1) * NORMAL + cfg.DayLength + cfg.DoomNightLength
end

-- Номер тихого круга: Судной ночи в нём нет. nil — такого не было.
function GameTime.Quiet(): number?
	return ReplicatedStorage:GetAttribute("RaidQuiet")
end

-- Грабить сейчас некого (D137): атрибут RaidNobody на ReplicatedStorage (ставит QuietNightService). Обещать Судную ночь
-- тогда нельзя: круг станет тихим, если до подготовки никто не появится.
function GameTime.Nobody(): boolean
	return ReplicatedStorage:GetAttribute("RaidNobody") == true
end

-- Фаза в момент t (общее время, с) по расписанию: тихий круг не учтён.
function GameTime.Plan(t: number): State
	local length = GameTime.CycleLength()
	local cycle = math.floor((t - cfg.Epoch) / length)
	local base = cfg.Epoch + cycle * length
	local x = t - base
	local normalDays = cfg.DoomEvery - 1
	if x < normalDays * NORMAL then
		local index = math.floor(x / NORMAL)
		local dayStart = base + index * NORMAL
		local nightStart = dayStart + cfg.DayLength
		if t < nightStart then
			return { phase = "Day", day = index + 1, cycle = cycle, startsAt = dayStart, endsAt = nightStart }
		end
		return { phase = "Night", day = index + 1, cycle = cycle, startsAt = nightStart, endsAt = dayStart + NORMAL }
	end
	local dayStart = base + normalDays * NORMAL
	local nightStart = dayStart + cfg.DayLength
	local preparationStart = nightStart - cfg.PreparationLength
	local day = cfg.DoomEvery
	if t < preparationStart then
		return { phase = "Day", day = day, cycle = cycle, startsAt = dayStart, endsAt = preparationStart }
	elseif t < nightStart then
		return { phase = "Preparation", day = day, cycle = cycle, startsAt = preparationStart, endsAt = nightStart }
	end
	return {
		phase = "DoomNight",
		day = day,
		cycle = cycle,
		startsAt = nightStart,
		endsAt = nightStart + cfg.DoomNightLength,
	}
end

-- Фаза в момент t. В тихом круге вместо подготовки продолжается день, вместо Судной ночи — обычная на то же время.
function GameTime.At(t: number): State
	local state = GameTime.Plan(t)
	if state.day ~= cfg.DoomEvery or state.cycle ~= GameTime.Quiet() then
		return state
	elseif state.phase == "DoomNight" then
		state.phase = "Night"
	else
		local nightStart = if state.phase == "Preparation" then state.endsAt else state.endsAt + cfg.PreparationLength
		state.phase, state.startsAt, state.endsAt = "Day", nightStart - cfg.DayLength, nightStart
	end
	return state
end

-- Ночь ли это (обычная или Судная): коридор уровней закрыт.
function GameTime.IsNight(phase: Phase): boolean
	return phase == "Night" or phase == "DoomNight"
end

-- Трасса и пушка закрыты только в Судную ночь (D124 п. 5): обычной ночью игра не останавливается.
function GameTime.TrackClosed(phase: Phase?): boolean
	return phase == "DoomNight"
end

-- Общее время ближайшей Судной ночи (D119): в саму Судную ночь — следующей; тихий круг пропускается.
function GameTime.NextDoomAt(t: number): number
	local length = GameTime.CycleLength()
	local cycle = GameTime.Plan(t + cfg.DoomNightLength).cycle -- круг, чья Судная ночь ещё не началась
	if cycle == GameTime.Quiet() then
		cycle += 1
	end
	return cfg.Epoch + (cycle + 1) * length - cfg.DoomNightLength
end

-- Общее время ближайшей подготовки (D119 п. 6): когда она идёт или идёт Судная ночь — следующей.
function GameTime.NextPrepAt(t: number): number
	return GameTime.NextDoomAt(t + cfg.PreparationLength) - cfg.PreparationLength
end

-- Минут до ближайшей Судной ночи, вверх до целой (меньше 1 не бывает): «Raid Night in 23 min».
function GameTime.MinutesToDoom(t: number): number
	return math.max(1, math.ceil((GameTime.NextDoomAt(t) - t) / 60))
end

-- Последний день тихого круга (D127): ночь впереди — лунная, грабить некого.
function GameTime.QuietDay(state: State): boolean
	return state.phase == "Day" and state.day == cfg.DoomEvery and state.cycle == GameTime.Quiet()
end

-- О чём подпись таймера в момент t (D127, D137) — первое, что подошло: Судная ночь, подготовка, последний день тихого
-- круга, обычная ночь, грабить пока некого, до Судной ночи не больше clock секунд; иначе — минуты.
function GameTime.Caption(state: State, t: number, clock: number): Caption
	if state.phase == "DoomNight" or state.phase == "Preparation" then
		return state.phase
	elseif GameTime.QuietDay(state) then
		return "Quiet"
	elseif state.phase == "Night" then
		return "Luck"
	elseif GameTime.Nobody() then
		return "Nobody"
	elseif GameTime.NextDoomAt(t) - t <= clock then
		return "Clock"
	end
	return "Minutes"
end

-- Часы «4:59» из секунд (вверх до целой, не меньше нуля).
function GameTime.Clock(seconds: number): string
	local s = math.max(0, math.ceil(seconds))
	return ("%d:%02d"):format(s // 60, s % 60)
end

-- Окно доставки (D37, D46): первые DeliveryGrace секунд после Судной ночи — вор с добычей ещё может её донести,
-- новые кражи не начинаются. После тихой ночи окна нет. Возвращает конец окна или nil, если t не в нём.
function GameTime.DeliveryWindowEnd(t: number): number?
	local state = GameTime.At(t)
	local closes = state.startsAt + cfg.DeliveryGrace
	if state.phase == "Day" and state.day == 1 and t < closes and state.cycle - 1 ~= GameTime.Quiet() then
		return closes
	end
	return nil
end

-- Сколько целых секунд осталось вору донести добычу (D141): DeliveryGrace…1; nil — t не в окне доставки.
function GameTime.DeliveryLeft(t: number): number?
	local closes = GameTime.DeliveryWindowEnd(t)
	return if closes then math.clamp(math.ceil(closes - t), 1, cfg.DeliveryGrace) else nil
end

-- Можно ли менять экспонаты (выставить, снять, заменить, переставить) в момент t (D46): днём и обычной ночью —
-- да; в подготовку, Судную ночь и окно доставки — нет. nil — можно, иначе причина для игрока.
function GameTime.ExhibitLock(t: number): string?
	local phase = GameTime.At(t).phase
	if phase == "Preparation" then
		return "Prep Time: exhibits are locked"
	elseif phase == "DoomNight" then
		return "Raid Night: exhibits are locked"
	elseif GameTime.DeliveryWindowEnd(t) then
		return "Thieves are delivering loot — exhibits are locked for a few seconds"
	end
	return nil
end

-- Когда постаменты снова откроются (общее время); nil — не заперты. Конец тот же, что у запрета уровней (UpgradeLock).
function GameTime.ExhibitOpensAt(t: number): number?
	local _, opens = GameTime.UpgradeLock(t)
	return opens
end

-- Можно ли покупать уровень музея в момент t (D56): в подготовку к Судной ночи, в Судную ночь и ещё DeliveryGrace
-- секунд после неё — нельзя. nil — можно; иначе причина для игрока и общее время, когда запрет кончится (окно
-- «Улучшение музея» показывает отсчёт; решает сервер — MuseumUpgradeService).
function GameTime.UpgradeLock(t: number): (string?, number?)
	local state = GameTime.At(t)
	if state.phase == "Preparation" then
		return "Prep Time: museum upgrades are closed", state.endsAt + cfg.DoomNightLength + cfg.DeliveryGrace
	elseif state.phase == "DoomNight" then
		return "Raid Night: museum upgrades are closed", state.endsAt + cfg.DeliveryGrace
	end
	local windowEnd = GameTime.DeliveryWindowEnd(t)
	if windowEnd then
		return "Raid Night just ended — upgrades open in a few seconds", windowEnd
	end
	return nil, nil
end

-- Идёт ли кража (D37): Судная ночь — можно начинать; окно доставки — только донести начатое.
function GameTime.TheftPhase(t: number): "Open" | "Delivery" | nil
	if GameTime.At(t).phase == "DoomNight" then
		return "Open"
	elseif GameTime.DeliveryWindowEnd(t) then
		return "Delivery"
	end
	return nil
end

-- Номер Судной ночи для лимитов краж (D37): во время неё и в окно доставки после неё — номер её круга; иначе nil.
function GameTime.DoomEventId(t: number): number?
	local phase = GameTime.TheftPhase(t)
	if phase == "Open" then
		return GameTime.At(t).cycle
	elseif phase == "Delivery" then
		return GameTime.At(t).cycle - 1
	end
	return nil
end

-- Общее время сейчас (с ускорением Studio, если оно включено).
function GameTime.Now(): number
	local real = workspace:GetServerTimeNow()
	local scale = ReplicatedStorage:GetAttribute("TimeScale")
	if type(scale) ~= "number" then
		return real
	end
	local anchorReal = ReplicatedStorage:GetAttribute("TimeAnchorReal")
	local anchorGame = ReplicatedStorage:GetAttribute("TimeAnchorGame")
	if type(anchorReal) ~= "number" or type(anchorGame) ~= "number" then
		return real
	end
	return anchorGame + (real - anchorReal) * scale
end

function GameTime.Current(): State
	return GameTime.At(GameTime.Now())
end

return GameTime
