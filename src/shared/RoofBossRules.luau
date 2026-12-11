-- Босс на крыше музея Б (D101 шаг 6): масштаб, место и подиум по Config/MuseumLayoutB.Boss — чистые правила без мира
-- (сервер — Services/RoofBossService, проверка — scripts/lune/check_roof_boss.luau). Оси музея: начало — середина
-- фасада на земле, x поперёк, y вверх, вход в −z. Модель босса смотрит в +Z своих осей (BossService), на крыше — в −z.
-- Зависит от Config/MuseumLayoutB.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local MuseumLayoutB = require(ReplicatedStorage.Shared.Config.MuseumLayoutB)

local B = MuseumLayoutB.Boss
local ROOF = MuseumLayoutB.Size.Roof

local RoofBossRules = {}

local function positive(v: any): boolean
	return type(v) == "number" and v == v and v > 0 and v < math.huge
end

-- Масштаб целиком для модели с габаритом size в масштабе 1 (x — ширина, y — рост, z — спереди назад): рост Height,
-- но не шире MaxWidth и не глубже MaxDepth. Мусор — 0 (не ставить).
function RoofBossRules.Scale(size: Vector3): number
	if typeof(size) ~= "Vector3" or not (positive(size.X) and positive(size.Y) and positive(size.Z)) then
		return 0
	end
	return math.min(B.Height / size.Y, B.MaxWidth / size.X, B.MaxDepth / size.Z)
end

-- Где стоит габарит уже уменьшенного босса (size): центр и поворот в осях музея — по x середина, низ на подиуме,
-- перед у Front, лицом к площади (поворот на 180° вокруг вертикали).
function RoofBossRules.BoxFrame(size: Vector3): CFrame
	return CFrame.new(0, ROOF + B.Podium + size.Y / 2, B.Front + size.Z / 2) * CFrame.Angles(0, math.pi, 0)
end

-- Подиум под лапами (углы lo, hi в осях музея): на крыше, высотой Podium, шире следа на Margin с боков и сзади,
-- спереди — по Front, сзади не дальше Back.
function RoofBossRules.Podium(size: Vector3): (Vector3, Vector3)
	local half = size.X / 2 + B.Margin
	local back = math.min(B.Front + size.Z + B.Margin, B.Back)
	return Vector3.new(-half, ROOF, B.Front), Vector3.new(half, ROOF + B.Podium, back)
end

return RoofBossRules
