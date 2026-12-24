-- Места Легендарных на крыше музея (D112 п. 5–6): в профиле и реестре это обычные места (place = "slot") с номерами
-- Layout.Roof.First … (21–24) — сразу после 20 мест музея. Открыты всегда, в число мест музея не входят. Ставит
-- и проверяет сервер (MuseumService, InventoryService), окно «Инвентарь» показывает номер 1–4.
--   Count — сколько мест; Is(slot) — место крыши; Index(slot) — номер 1–4; Slot(index) — обратно;
--   Side(side) — сторона тумбы участка (plot.side, Config/MuseumSet Map.Plots): -1 или 1; 0 (тумбы нет) — 1;
--   Frame(slot, floorOrigin, height, side) — середина модели ростом height на месте: низ на плите, лицом к площади; при
--   side -1 места отражены по x — место 21 всегда со стороны тумбы (D117 п. 3);
--   PlinthX(plot) — x середины тумбы у входа участка с этим номером, в осях музея;
--   Plinth(floorOrigin, height, plot) — то же, что Frame, на тумбе у входа (D117 п. 2); nil — у раскладки тумбы нет;
--   PlinthBox(floorOrigin, plot) — середина этой тумбы (камень Layout.Plinth.Size); nil — тумбы нет;
--   Edge(box, size, point) — ближайшая к point точка коробки size с серединой box: от неё — «Display» у тумбы;
--   AtPlinth(slot, locked) — стоит ли место на тумбе: только 21, только у раскладки с тумбой и без замка экспонатов
--   (locked — GameTime.ExhibitLock: подготовка, Судная ночь и 10 с доставки);
--   Place(slot, floorOrigin, height, side, plot, locked) — где монстр этого места стоит сейчас (D118): тумба или крыша;
--   Allowed(itemId, rarity, slot) — можно ли особи на это место: Легендарный новый вид — только на крышу (D110),
--   остальные — только на постаменты.
-- Зависит от Config/MuseumSet, Shared/MonsterSize.

local MonsterSize = require(script.Parent.MonsterSize)
local MuseumSet = require(script.Parent.Config.MuseumSet)
local Layout = MuseumSet.Layout -- раскладка музея по набору (D117)

local R = Layout.Roof

local RoofSlots = {}

RoofSlots.Count = #R.Places

function RoofSlots.Is(slot: any): boolean
	return type(slot) == "number" and slot == math.floor(slot) and slot >= R.First and slot < R.First + RoofSlots.Count
end

function RoofSlots.Index(slot: number): number
	return slot - R.First + 1
end

function RoofSlots.Slot(index: number): number
	return R.First + index - 1
end

function RoofSlots.Side(side: number): number
	return if side < 0 then -1 else 1
end

-- floorOrigin — оси участка (середина фасада на полу первого этажа).
function RoofSlots.Frame(slot: number, floorOrigin: CFrame, height: number, side: number): CFrame
	local place = R.Places[RoofSlots.Index(slot)]
	local y = R.Top + R.Pad - Layout.Size.Floor + height / 2
	return floorOrigin * CFrame.new(place.X * RoofSlots.Side(side), y, place.Z)
end

function RoofSlots.PlinthX(plot: number): number
	local spec = MuseumSet.Map.Plots[plot]
	return spec.plinth * RoofSlots.Side(spec.side)
end

function RoofSlots.Plinth(floorOrigin: CFrame, height: number, plot: number): CFrame?
	local plinth = Layout.Plinth
	if not plinth then
		return nil
	end
	local y = plinth.Size.Y - Layout.Size.Floor + height / 2
	return floorOrigin * CFrame.new(RoofSlots.PlinthX(plot), y, plinth.Stand)
end

function RoofSlots.PlinthBox(floorOrigin: CFrame, plot: number): CFrame?
	local plinth = Layout.Plinth
	if not plinth then
		return nil
	end
	return floorOrigin * CFrame.new(RoofSlots.PlinthX(plot), plinth.Size.Y / 2 - Layout.Size.Floor, plinth.Z)
end

function RoofSlots.Edge(box: CFrame, size: Vector3, point: Vector3): Vector3
	local at, half = box:PointToObjectSpace(point), size / 2
	return box:PointToWorldSpace(
		Vector3.new(
			math.clamp(at.X, -half.X, half.X),
			math.clamp(at.Y, -half.Y, half.Y),
			math.clamp(at.Z, -half.Z, half.Z)
		)
	)
end

function RoofSlots.AtPlinth(slot: number, locked: boolean): boolean
	return Layout.Plinth ~= nil and not locked and slot == R.First
end

function RoofSlots.Place(
	slot: number,
	floorOrigin: CFrame,
	height: number,
	side: number,
	plot: number,
	locked: boolean
): CFrame
	local plinth = if RoofSlots.AtPlinth(slot, locked) then RoofSlots.Plinth(floorOrigin, height, plot) else nil
	return plinth or RoofSlots.Frame(slot, floorOrigin, height, side)
end

function RoofSlots.Allowed(itemId: string, rarity: any, slot: number): boolean
	return MonsterSize.Pedestal(itemId, rarity) ~= RoofSlots.Is(slot)
end

return RoofSlots
