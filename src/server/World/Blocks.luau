-- Общие заготовки земли и обрывов карты: брусок по границам и «натёки» травы на грани обрыва. Ими строят карту
-- WorldBuilder (площадь старого музея) и Plaza (площадь музея ×3, D117). Зависит от ModelBuilder, Palette.

local ServerScriptService = game:GetService("ServerScriptService")

local World = ServerScriptService.Server.World
local ModelBuilder = require(World.ModelBuilder)
local Palette = require(World.Palette)

local B = ModelBuilder.Brick

local Blocks = {}

-- Брусок по границам (x0 < x1, z0 < z1).
function Blocks.Box(
	x0: number,
	x1: number,
	y0: number,
	y1: number,
	z0: number,
	z1: number,
	color: Color3,
	extra: { [string]: any }?
): ModelBuilder.Brick
	local size = Vector3.new(x1 - x0, y1 - y0, z1 - z0)
	return B(size, Vector3.new((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color, extra)
end

-- «Натёки» травы на грани обрыва: бруски разной длины свисают с травы. Грань — along ("x" или "z") от a до b
-- на fixed, inward — куда смотрит грань (±1 по другой оси), top — верх земли, maxLen — длиннейший натёк.
-- Натёк выступает из грани на 1.4 (дальше свеса травы на 1), верх уходит в траву.
function Blocks.Drips(
	bricks: { ModelBuilder.Brick },
	random: Random,
	along: string,
	a: number,
	b: number,
	fixed: number,
	inward: number,
	top: number,
	maxLen: number,
	color: Color3?
)
	local t = a + 2 -- от края грани отступ: натёк не совпадает гранью со свесом соседней грани
	while t < b - 2 do
		local w = math.min(random:NextInteger(3, 7), b - 2 - t)
		local len = random:NextInteger(1, maxLen)
		local c = fixed + inward * 0.4
		local center = t + w / 2
		local y = top - len / 2 + 0.5
		if along == "x" then
			table.insert(bricks, B(Vector3.new(w, len + 1, 2), Vector3.new(center, y, c), color or Palette.CliffGrass))
		else
			table.insert(bricks, B(Vector3.new(2, len + 1, w), Vector3.new(c, y, center), color or Palette.CliffGrass))
		end
		t += w + random:NextInteger(1, 4)
	end
end

return Blocks
