-- Робо-музей (D136): когда на сервере некого грабить, свободный участок занимает музей робота. Чистые правила: чей это
-- музей (Is), нужен ли он (Needed), может ли прийти (MayCome), пора ли войти или уйти (Step), для кого он (Weakest), каких
-- монстров ставит (Pick) и чем защищён (Guard). Числа — GameConfig.Neighbor (передаются); делает всё Services/NeighborService,
-- проверка — scripts/lune/check_neighbor.luau.
-- Признак на клиенте — атрибут участка Neighbor (PlotService): по нему Thieves отличает настоящих соседей.
-- Зависит от Shared/QuietRules, Shared/GameTime (типы).

local GameTime = require(script.Parent.GameTime)
local QuietRules = require(script.Parent.QuietRules)

local NeighborRules = {}

NeighborRules.Name = "Robo Museum" -- имя хозяина на вывеске, в окне «Защита»; перевод — Game.csv

export type Config = {
	Enabled: boolean,
	FreePlots: number,
	IdleSeconds: number,
	LevelMin: number,
	LevelMax: number,
	TrapLevel: number,
}
export type Facts = {
	phase: GameTime.Phase,
	needed: boolean, -- Needed
	free: number, -- свободных участков
	busy: boolean, -- окно доставки или у робота сейчас крадут
}
export type Pooled = { id: string, weight: number } -- вид зоны и его доля (ThrowRules.Pool)

-- Хозяин музея — робот. У настоящего игрока (Instance) поля IsNeighbor нет, читать его нельзя.
function NeighborRules.Is(owner: any): boolean
	return type(owner) == "table" and owner.IsNeighbor == true
end

-- Есть ли среди участков чужой с настоящим хозяином — тот, кто может прийти красть. owner — OwnerUserId (0 — свободен).
function NeighborRules.Thieves(plots: { { owner: number, neighbor: boolean } }, me: number): boolean
	for _, plot in plots do
		if plot.owner ~= 0 and plot.owner ~= me and not plot.neighbor then
			return true
		end
	end
	return false
end

-- Нужен ли робот: среди настоящих хозяев museums есть кому красть, а грабить некого.
function NeighborRules.Needed(museums: { QuietRules.Museum }): boolean
	for _, museum in museums do
		if museum.thief then
			return QuietRules.Quiet(museums)
		end
	end
	return false
end

-- Может ли робот прийти к ближайшей Судной ночи: есть хоть один настоящий игрок (ученик успеет доучиться) и место.
function NeighborRules.MayCome(cfg: Config, players: number, present: boolean, free: number): boolean
	return cfg.Enabled and players > 0 and (present or free >= cfg.FreePlots)
end

-- Очередная проверка. idle — сколько секунд подряд робот не нужен, dt — секунд с прошлой. Возвращает, что сделать, и
-- новое idle. Входит в любую фазу, кроме Судной ночи; уходит днём и обычной ночью, когда у него не крадут.
function NeighborRules.Step(
	cfg: Config,
	present: boolean,
	idle: number,
	dt: number,
	f: Facts
): (("Enter" | "Leave")?, number)
	if not present then
		local enter = cfg.Enabled and f.needed and f.phase ~= "DoomNight" and f.free >= cfg.FreePlots
		return if enter then "Enter" else nil, 0
	elseif cfg.Enabled and f.needed then
		return nil, 0
	end
	idle += dt
	local calm = (f.phase == "Day" or f.phase == "Night") and not f.busy
	return if calm and idle >= cfg.IdleSeconds then "Leave" else nil, idle
end

-- Для кого робот: самый слабый из тех, кто может красть. nil — красть некому.
function NeighborRules.Weakest<T>(list: { { player: T, strength: number, thief: boolean } }): T?
	local best = nil
	for _, one in list do
		if one.thief and (not best or one.strength < best.strength) then
			best = one
		end
	end
	return if best then best.player else nil
end

-- Уровень музея робота — уровень музея этого игрока, но не ниже и не выше своих пределов.
function NeighborRules.Level(cfg: Config, level: number): number
	return math.clamp(level, cfg.LevelMin, cfg.LevelMax)
end

-- Защита на ночь: пока игрок ни разу не украл — никакой, потом — дверь, с уровня TrapLevel — ещё ловушка.
function NeighborRules.Guard(cfg: Config, level: number, thefts: any): { "Door" | "Trap" }
	if type(thefts) ~= "number" or thefts <= 0 then
		return {}
	end
	return if level >= cfg.TrapLevel then { "Door", "Trap" } else { "Door" }
end

-- Вид из pool по долям, кроме уже стоящих (taken); стоят все — любой. roll — случайное число 0…1. nil — pool пуст.
function NeighborRules.Pick(pool: { Pooled }, taken: { [string]: boolean }, roll: number): string?
	local list: { Pooled } = {}
	for _, item in pool do
		if not taken[item.id] then
			table.insert(list, item)
		end
	end
	if #list == 0 then
		list = pool
	end
	local total = 0
	for _, item in list do
		total += item.weight
	end
	local at = roll * total
	for _, item in list do
		at -= item.weight
		if at < 0 then
			return item.id
		end
	end
	return if #list > 0 then list[#list].id else nil
end

return NeighborRules
