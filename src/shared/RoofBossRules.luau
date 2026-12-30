-- Босс на крыше музея Б (D101 шаг 6, D112 п. 5–6): масштаб и место по Config/MuseumSet.Boss — чистые правила без мира
-- (сервер — Services/RoofBossService, проверка — scripts/lune/check_roof_boss.luau). Оси музея: начало — середина
-- фасада на земле, x поперёк, y вверх, вход в −z. Модель босса смотрит в +Z своих осей (BossService), на крыше — в −z.
-- Зависит от Config/MuseumSet.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Layout = require(ReplicatedStorage.Shared.Config.MuseumSet).Layout -- раскладка музея по набору (D117)

local B = Layout.Boss
local PAD = Layout.Roof.Top + Layout.Roof.Pad -- верх плиты места от земли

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

-- Масштаб босса, которому на крыше нужно место room на все позы (скелет.Room, D142): рост — по стойке (rest), вверх место не
-- ограничено; ширина и глубина — по всем позам, чтобы лапы не свисали. Без room — по стойке.
-- crown (скелет.Crown, D142 п. 15) — рост по макушке у того, у кого над головой ещё рюкзак или корона: Height меряется по ней,
-- а остальное — выше. Без crown — по габариту стойки, как всегда. top (скелет.Top, D142 п. 18) — верх того, что выше макушки
-- (посох Крысиного короля): и он не выше Height, рост по макушке выходит меньше. Мусор — 0 (не ставить).
function RoofBossRules.Fit(rest: Vector3, room: Vector3?, crown: number?, top: number?): number
	local own = room or rest
	local k = RoofBossRules.Scale(Vector3.new(own.X, crown or rest.Y, own.Z))
	return if top then math.min(k, RoofBossRules.Scale(Vector3.new(own.X, top, own.Z))) else k
end

-- Где стоит габарит уже уменьшенного босса (size): центр и поворот в осях музея — по x середина, низ на плите,
-- перед у Front, лицом к площади (поворот на 180° вокруг вертикали).
function RoofBossRules.BoxFrame(size: Vector3): CFrame
	return CFrame.new(0, PAD + size.Y / 2, B.Front + size.Z / 2) * CFrame.Angles(0, math.pi, 0)
end

return RoofBossRules
