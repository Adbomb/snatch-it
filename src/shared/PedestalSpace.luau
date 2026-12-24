-- Место у постамента (D119 п. 1б): монстр крупнее прежнего — тумба становится шире, и тот, кто стоял рядом, оказался бы
-- внутри неё; так же — кто стоял в загоне, а на его месте выросла тумба (D123). Здесь — кто внутри и куда его поставить;
-- двигает Server/Util/PedestalRoom. Оси — основание постамента: центр на полу места, лицо (табличка) в −z.
--   Due(before, size)   — размер места сменился с before на size: нужно ли выводить людей. nil — нет (на низкий пол заходят;
--                         не стало ни выше, ни шире), иначе top для Inside: верх, на котором человек мог стоять. На полу
--                         загона он стоит, но тумба вырастает сквозь него — такого выводят;
--   Inside(size, at, legs, top) — корень персонажа at (в этих осях) внутри тумбы размером size: не ниже пола места (этажом
--                         ниже — хранилище или первый этаж под балконом — чужое место), по x и z ближе
--                         ширина/2 + Pad, и по высоте — корень ниже верха + Pad или ступни ниже top (верх тумбы, на которой
--                         он мог стоять) больше чем на Step. Одного корня мало: у крупного персонажа он выше 4.5, у
--                         обычного — 3, а Редкая тумба старого музея — 1.8. Кто стоит на тумбе, внутри не считается.
--                         legs — от ступней до корня;
--   Exits(size, plaque) — точки на полу перед табличкой (plaque — её середина в этих осях) лицом к монстру: прямо, потом
--                         со сдвигом на ± четверть ширины; y = 0 — пол;
--   Top(size)           — запасная точка: верх тумбы, если перед табличкой всё занято.
-- Чистые функции (проверка — scripts/lune/check_pedestal_space.luau). Зависит от Config/GameConfig.

local GameConfig = require(script.Parent.Config.GameConfig)

local CFG = GameConfig.Museum.PedestalRoom
local PedestalSpace = {}

function PedestalSpace.Due(before: Vector3, size: Vector3): number?
	if size.Y <= CFG.Step or (size.X <= before.X and size.Y <= before.Y) then
		return nil
	end
	return if before.Y <= CFG.Step then size.Y else before.Y
end

function PedestalSpace.Inside(size: Vector3, at: Vector3, legs: number, top: number): boolean
	if at.Y < 0 then
		return false
	end
	if math.abs(at.X) >= size.X / 2 + CFG.Pad or math.abs(at.Z) >= size.Z / 2 + CFG.Pad then
		return false
	end
	return at.Y < size.Y + CFG.Pad or at.Y - legs < top - CFG.Step
end

function PedestalSpace.Exits(size: Vector3, plaque: Vector3): { CFrame }
	local z = plaque.Z - CFG.Ahead
	local out = {}
	for _, x in { 0, size.X / 4, -size.X / 4 } do
		-- лицом к монстру: взгляд персонажа (−z) — в сторону +z постамента
		table.insert(out, CFrame.new(x, 0, z) * CFrame.Angles(0, math.pi, 0))
	end
	return out
end

function PedestalSpace.Top(size: Vector3): CFrame
	return CFrame.new(0, size.Y, 0) * CFrame.Angles(0, math.pi, 0)
end

return PedestalSpace
