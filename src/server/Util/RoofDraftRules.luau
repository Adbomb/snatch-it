-- Болванка крыши музея (D112 п. 5): площадки, места и рост — чистые числа без мира (ставит Util/DevRoofDraft, считает
-- таблицу scripts/lune/roof_heights.luau). Оси музея: начало — середина фасада на земле, x поперёк, y вверх, вход в −z.
-- Площадка каждого крыла: x Inner…Outer, z Front…Back, по два места вдоль; между площадками над задним корпусом —
-- площадка босса. Выступ наружу 4.5 — от крыши соседа остаётся ровно 12 (шаг музеев 90). Опор на земле нет.
-- Зависит от Config/MuseumLayoutB.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local MuseumLayoutB = require(ReplicatedStorage.Shared.Config.MuseumLayoutB)

export type Place = { x: number, z: number, width: number, depth: number }
export type Box = { lo: Vector3, hi: Vector3 }

local ROOF = MuseumLayoutB.Size.Roof
local WALL = MuseumLayoutB.Size.HalfWidth
local INNER, OUTER = 16.3, 39 -- край площадки крыла: над двором и над проходом
local FRONT, BACK = -3, 64
local BOSS_FRONT = 36.5
local SLAB = 1.2
local EDGE = 0.1 -- отступ места от края площадки
local V = Vector3.new

local Rules = {}

Rules.Top = ROOF + SLAB
Rules.Gap = 90 - 2 * OUTER -- до крыши соседа
Rules.Size = { Inner = INNER, Outer = OUTER, Front = FRONT, Back = BACK, BossFront = BOSS_FRONT }

local width = OUTER - INNER - 2 * EDGE
local depth = (BACK - FRONT) / 2 - 2 * EDGE
local cx = (INNER + OUTER) / 2
local front, back = FRONT + (BACK - FRONT) / 4, FRONT + (BACK - FRONT) * 3 / 4
Rules.Places = {
	{ x = -cx, z = front, width = width, depth = depth },
	{ x = cx, z = front, width = width, depth = depth },
	{ x = -cx, z = back, width = width, depth = depth },
	{ x = cx, z = back, width = width, depth = depth },
} :: { Place }
Rules.Boss = {
	x = 0,
	z = (BOSS_FRONT + BACK) / 2,
	width = 2 * INNER - 2 * EDGE,
	depth = BACK - BOSS_FRONT - 2 * EDGE,
} :: Place

-- Масштаб модели габарита size для места: рост height, но не шире и не глубже места (целиком).
function Rules.Scale(size: Vector3, place: Place, height: number): number
	return math.min(height / size.Y, place.width / size.X, place.depth / size.Z)
end

-- Плиты площадок: верх Top, низ — на крыше.
function Rules.Slabs(): { Box }
	return {
		{ lo = V(-OUTER, ROOF, FRONT), hi = V(-INNER, Rules.Top, BACK) },
		{ lo = V(INNER, ROOF, FRONT), hi = V(OUTER, Rules.Top, BACK) },
		{ lo = V(-INNER, ROOF, BOSS_FRONT), hi = V(INNER, Rules.Top, BACK) },
	}
end

-- Кронштейны под выступом над проходом: две ступени от стены (без опор на земле).
function Rules.Brackets(): { Box }
	local list = {}
	for _, s in { -1, 1 } do
		for z = 3, 58, 11 do
			for i, reach in { 3.6, 1.8 } do
				local x0, x1 = s * WALL, s * (WALL + reach)
				local top = ROOF - (i - 1) * 1.8
				table.insert(list, {
					lo = V(math.min(x0, x1), top - 1.8, z - 1),
					hi = V(math.max(x0, x1), top, z + 1),
				})
			end
		end
	end
	return list
end

return Rules
