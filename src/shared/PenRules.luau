-- Форма места музея (D123 п. 2): тумба или загон — решает место, вид и редкость особи. Одна функция для всех: размер и
-- опора (Util/PartBuilder, MuseumService), вид (World/Models/MuseumB), подсказки, кнопка «Повернуть», прогулка у клиента
-- (CreatureController) и проверки Lune. Пустое место, Эпические, Легендарные и крупные Редкие — на тумбе; Обычные и те
-- Редкие, кому хватает места, — в загоне. Загоны есть только у раскладки с полем Pen (музей ×3).
--   Form(place, itemId, rarity) — форма места; без вида — пустое;
--   Walks(slot, itemId, rarity) — гуляет ли эта особь на месте с таким номером;
--   Radius(field, itemId, rarity) — насколько середина монстра отходит от середины поля со стороной field;
--   Rims(size)                  — бортики пола размера size в осях его основания (низ — пол места);
--   Reach(showcase, action)     — надбавка к дальности подсказки action у места: «Replace» — от края поля, остальные — от
--                                 ширины тумбы, которая стояла бы здесь без загона (атрибуты ставит PartBuilder.FitShowcase);
--   Drops(rarity)               — падает ли особь на место при постановке (все Обычные и Редкие музея ×3).
-- Зависит от Config/MuseumSet, Shared/MonsterSize.

local MonsterSize = require(script.Parent.MonsterSize)
local MuseumSet = require(script.Parent.Config.MuseumSet)

local L = MuseumSet.Layout -- раскладка музея по набору (D117)
local PEN = (L :: any).Pen

export type Form = {
	pen: boolean,
	size: Vector3, -- тумба или пол загона
	reach: number, -- надбавка к дальности: «Украсть», «Выставить»
	replace: number, -- то же для «Заменить»
	plaque: CFrame, -- середина таблички в осях основания (центр на полу места, лицо в −z)
	plaqueSize: Vector3,
}

local PenRules = {}

function PenRules.Radius(field: number, itemId: string, rarity: string?): number
	local size = MonsterSize.Size(itemId, rarity, "Pedestal")
	return field / 2 - PEN.Gap - Vector2.new(size.X, size.Z).Magnitude / 2
end

-- Сторона поля для этой особи; nil — стоит на тумбе.
local function fieldOf(place: MuseumSet.Place, itemId: string?, rarity: string?): number?
	if not PEN or not itemId or not MonsterSize.Has(itemId) then
		return nil
	end
	local field = PEN.Field[rarity]
	if not field then
		return nil
	end
	if place.zone == "Center" then
		field = PEN.Center
	end
	return if rarity == "Common" or PenRules.Radius(field, itemId, rarity) >= PEN.Radius then field else nil
end

local function reachOf(width: number): number
	return math.max(0, (width - L.ReachBase) / 2)
end

function PenRules.Form(place: MuseumSet.Place, itemId: string?, rarity: string?): Form
	local center = place.zone == "Center"
	local spec = L.Pedestal[rarity or "Common"] or L.Pedestal.Common
	local width, height = spec[1], spec[2]
	if center then
		width, height = L.Central.Width, L.Central.Height
	end
	local field = fieldOf(place, itemId, rarity)
	if field then
		local z = field / 2 + PEN.Rim.Out - PEN.Rim.Width / 2 -- середина переднего бортика
		return {
			pen = true,
			size = Vector3.new(field, PEN.Height, field),
			reach = reachOf(width),
			replace = reachOf(field),
			plaque = CFrame.new(0, PEN.Plaque.Y, -z) * CFrame.Angles(math.rad(PEN.Plaque.Tilt), 0, 0),
			plaqueSize = L.LecternBy.Common.Size,
		}
	end
	local lec = L.Lectern
	local own = L.LecternBy[rarity or "Common"] or lec
	return {
		pen = false,
		size = Vector3.new(width, height, width),
		reach = reachOf(width),
		replace = reachOf(width),
		-- у главного — на лицевой грани поверх золотой рамки, у остальных — на пюпитре перед тумбой
		plaque = if center
			then CFrame.new(0, L.CentralPlaque.Y, -(width / 2 + L.CentralPlaque.Out))
			else CFrame.new(0, own.Top, -(width / 2 + lec.Offset)) * CFrame.Angles(math.rad(lec.Tilt), 0, 0),
		plaqueSize = if center then L.CentralPlaque.Size else own.Size,
	}
end

local places: { [number]: MuseumSet.Place } = {}
for _, place in L.Places do
	places[place.slot] = place
end

function PenRules.Walks(slot: number, itemId: string, rarity: string?): boolean
	local place = places[slot]
	return place ~= nil and fieldOf(place, itemId, rarity) ~= nil
end

function PenRules.Drops(rarity: string?): boolean
	return PEN ~= nil and PEN.Field[rarity] ~= nil
end

-- Передний и задний — во всю ширину, боковые — между ними: встык, без совпадающих граней.
function PenRules.Rims(size: Vector3): { { at: Vector3, size: Vector3 } }
	local rim = PEN.Rim
	local side = size.X + rim.Out * 2
	local far = (side - rim.Width) / 2
	local y = rim.Height / 2
	local long = Vector3.new(side, rim.Height, rim.Width)
	local short = Vector3.new(rim.Width, rim.Height, side - rim.Width * 2)
	return {
		{ at = Vector3.new(0, y, -far), size = long },
		{ at = Vector3.new(0, y, far), size = long },
		{ at = Vector3.new(-far, y, 0), size = short },
		{ at = Vector3.new(far, y, 0), size = short },
	}
end

function PenRules.Reach(showcase: Instance, action: string?): number
	return (action == "Replace" and showcase:GetAttribute("ReplaceReach")) or showcase:GetAttribute("Reach") or 0
end

return PenRules
