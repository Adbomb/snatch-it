-- Места Легендарных на крыше музея (D112 п. 5–6): в профиле и реестре это обычные места (place = "slot") с номерами
-- Layout.Roof.First … (21–24) — сразу после 20 мест музея. Открыты всегда, в число мест музея не входят. Ставит
-- и проверяет сервер (MuseumService, InventoryService), окно «Инвентарь» показывает номер 1–4.
--   Count — сколько мест; Is(slot) — место крыши; Index(slot) — номер 1–4; Slot(index) — обратно;
--   Frame(slot, floorOrigin, height) — середина модели ростом height на месте: низ на плите, лицом к площади;
--   Allowed(itemId, rarity, slot) — можно ли особи на это место: Легендарный новый вид — только на крышу (D110),
--   остальные — только на постаменты.
-- Зависит от Config/MuseumSet, Shared/MonsterSize.

local MonsterSize = require(script.Parent.MonsterSize)
local Layout = require(script.Parent.Config.MuseumSet).Layout -- раскладка музея по набору (D117)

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

-- floorOrigin — оси участка (середина фасада на полу первого этажа).
function RoofSlots.Frame(slot: number, floorOrigin: CFrame, height: number): CFrame
	local place = R.Places[RoofSlots.Index(slot)]
	local y = R.Top + R.Pad - Layout.Size.Floor + height / 2
	return floorOrigin * CFrame.new(place.X, y, place.Z)
end

function RoofSlots.Allowed(itemId: string, rarity: any, slot: number): boolean
	return MonsterSize.Pedestal(itemId, rarity) ~= RoofSlots.Is(slot)
end

return RoofSlots
