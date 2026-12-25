-- Расчёты раскладки HUD (ТЗ владельца 2026-11-17) без обращения к экрану и сервисам: масштаб по размеру экрана,
-- телефон ли это, зона кнопки прыжка Roblox, место столбика меню слева (на телефоне — сразу под кнопками Roblox), блока ноши и кнопки «To Cannon» у нижнего края. Ими пользуются
-- Client/UI/HudLayout, UI/MenuHud, Controllers/CarryController и ToCannonController; те же функции проверяет Lune
-- (scripts/lune/check_hud.luau) на размерах телефонов, планшета и мониторов — в том числе тех, что в окне Studio не
-- показать. Числа — Config/UITokens (Hud, MenuHud, StatsHud, CarryHud, ToCannon). Зависит только от Config/UITokens.

local UITokens = require(script.Parent.Config.UITokens)

local T = UITokens.Hud
local HudMath = {}

-- Масштаб HUD на экране view: по опорному экрану Reference в пределах MinScale…MaxScale (нижний — как у окон,
-- верхний выше: на больших мониторах HUD растёт дальше окон); на касании — не мельче TouchScale.
function HudMath.Scale(view: Vector2, touch: boolean): number
	if view.X <= 0 or view.Y <= 0 then
		return 1
	end
	local scale = math.clamp(math.min(view.X / T.Reference.X, view.Y / T.Reference.Y), T.MinScale, T.MaxScale)
	return if touch then math.max(scale, T.TouchScale) else scale
end

-- Масштаб надписей HUD без нажатия (монеты, сила): на касании — не мельче InfoTouchScale (мельче кнопок).
function HudMath.InfoScale(view: Vector2, touch: boolean): number
	if view.X <= 0 or view.Y <= 0 then
		return 1
	end
	local scale = math.clamp(math.min(view.X / T.Reference.X, view.Y / T.Reference.Y), T.MinScale, T.MaxScale)
	return if touch then math.max(scale, T.InfoTouchScale) else scale
end

-- Масштаб таймера: как у надписей, но на касании крупнее — UITokens.TimeHud.TouchScale (D119).
function HudMath.TimerScale(view: Vector2, touch: boolean): number
	local scale = HudMath.InfoScale(view, touch)
	return if touch then math.max(scale, UITokens.TimeHud.TouchScale) else scale
end

-- Телефон (D119 п. 2): касание и меньшая сторона экрана не больше SmallSide. ПК и планшет — нет.
function HudMath.Phone(view: Vector2, touch: boolean): boolean
	return touch and math.min(view.X, view.Y) <= T.SmallSide
end

-- Зона кнопки прыжка на касании: Left — от правого края экрана до её левого края, Top — от низа экрана до её верха
-- (px, с запасом). nil — кнопки нет (ПК).
function HudMath.Jump(view: Vector2, touch: boolean): { Left: number, Top: number }?
	if not touch then
		return nil
	end
	return if HudMath.Phone(view, touch) then T.JumpSmall else T.Jump
end

-- Отступ таймера от правого края: в углу; на касании с маленьким экраном кнопка прыжка у самого низа — левее неё.
function HudMath.TimerRight(view: Vector2, touch: boolean): number
	local jump = HudMath.Jump(view, touch)
	if jump and jump.Top < T.JumpLow then
		return jump.Left + 4
	end
	return UITokens.TimeHud.Margin.X
end

-- Высота столбика меню из count кнопок, px при масштабе 1.
function HudMath.MenuHeight(count: number): number
	local M = UITokens.MenuHud
	return count * M.Button.Y + math.max(count - 1, 0) * M.Gap
end

-- Высота строк силы и монет слева внизу вместе с отступом от низа экрана, px при масштабе 1.
function HudMath.StatsHeight(): number
	local S = UITokens.StatsHud
	return S.Rows.Strength.icon + S.Rows.Coins.icon + S.Gap + S.Margin.Y
end

-- Столбик меню из count кнопок на экране высотой viewHeight при масштабе HUD scale: верх (px от верха экрана) и
-- масштаб столбика. Стоит по центру экрана, но в полосе между topLimit (низ кнопок Roblox или панели обучения) и
-- монетами (их масштаб — infoScale); если полоса короче столбика (очень низкий экран) — столбик мельче.
function HudMath.Menu(
	count: number,
	viewHeight: number,
	scale: number,
	topLimit: number,
	infoScale: number
): (number, number)
	local gap = UITokens.MenuHud.EdgeGap
	local high = topLimit + gap
	local low = viewHeight - HudMath.StatsHeight() * infoScale - gap
	local full = math.max(HudMath.MenuHeight(count), 1)
	local s = math.min(scale, math.max(low - high, 1) / full)
	local height = full * s
	local top = math.clamp(viewHeight / 2 - height / 2, high, math.max(low - height, high))
	return math.floor(top), s
end

-- Столбик меню на телефоне (D119 п. 2): сразу под topLimit (низ кнопок Roblox), кнопки в полный размер. count — кнопок
-- в столбике, line — какая по счёту «…» (0 — её нет): ряд, который она открывает, кончается выше rowLow (верх
-- кнопки «To Cannon»). Мельче — только если экран совсем низкий. Верх (px от верха экрана) и масштаб.
function HudMath.PhoneMenu(
	count: number,
	line: number,
	viewHeight: number,
	topLimit: number,
	infoScale: number,
	rowLow: number
): (number, number)
	local gap = UITokens.MenuHud.EdgeGap
	local high = topLimit + gap
	local low = viewHeight - HudMath.StatsHeight() * infoScale - gap
	local s = math.min(1, math.max(low - high, 1) / math.max(HudMath.MenuHeight(count), 1))
	if line > 0 then
		s = math.min(s, math.max(rowLow - gap - high, 1) / HudMath.MenuHeight(line))
	end
	return math.floor(high), s
end

-- Правый край столбика меню, px от левого края слоя (правее него встаёт панель владельца).
function HudMath.MenuRight(view: Vector2, touch: boolean): number
	local M = UITokens.MenuHud
	return M.Margin + M.Button.X * (if HudMath.Phone(view, touch) then 1 else HudMath.Scale(view, touch))
end

-- Панель обучения сверху по центру (D119 п. 3) на слое шириной layer: середина (px от левого края), масштаб и набор
-- размеров (UITokens.Tutorial.Phone или Big). cannon — игрок в пушке: панель кончается левее шкалы выстрела.
function HudMath.GuidePanel(view: Vector2, touch: boolean, layer: number, cannon: boolean): (number, number, any)
	local G, gauge = UITokens.Tutorial, UITokens.Throw.Scale
	local phone = HudMath.Phone(view, touch)
	local design = if phone then G.Phone else G.Big
	local wish = if phone then 1 else math.max(HudMath.Scale(view, touch), G.MinBig)
	local k = math.min(wish, (layer - 2 * design.Pad) / design.Size.X)
	local half = design.Size.X * k / 2
	local center = layer / 2
	if cannon then
		local unit = math.max(UITokens.Throw.MinUnit, view.Y / UITokens.Throw.Design)
		local edge = layer * gauge.At.X - gauge.Marker.X / 2 * unit - G.ScaleGap
		center = math.max(math.min(center, edge - half), half + design.Pad)
	end
	return center, k, design
end

-- Ширина плашки строки цели, px при масштабе 1 (UITokens.Goal): по тексту шириной text px экрана с полями Fit.Pad, не уже
-- Fit.Min и не шире строки width; k — масштаб строки.
function HudMath.GoalWidth(text: number, k: number, width: number): number
	local fit = UITokens.Goal.Fit
	return math.clamp(math.ceil(text / k) + 2 * fit.Pad, math.min(fit.Min, width), width)
end

-- Масштаб карточки Судной ночи размером size: телефон — 1, ПК — масштаб HUD; мельче, если не помещается под
-- кнопками Roblox.
function HudMath.Card(view: Vector2, touch: boolean, layer: number, size: Vector2): number
	local margin = UITokens.RaidCard.Margin
	local room = view.Y - T.TopBar - UITokens.Tutorial.Top - margin
	local k = if HudMath.Phone(view, touch) then 1 else HudMath.Scale(view, touch)
	return math.min(k, room / size.Y, (layer - 2 * margin) / size.X)
end

-- Верх кнопки «To Cannon», px от верха слоя высотой height (числа — HudMath.ToCannon).
function HudMath.CannonTop(view: Vector2, touch: boolean, height: number, left: number, right: number): number
	local _, scale, bottom = HudMath.ToCannon(view, touch, view.X, left, right)
	return height - bottom - UITokens.ToCannon.Button.Y * scale
end

-- Строка шириной width (px при масштабе 1) в свободной полосе нижнего края экрана шириной screen: середина (px от
-- левого края) и масштаб. По центру экрана, если помещается между left и right (занято слева и справа, px от
-- краёв), иначе — как можно ближе к центру; не помещается и так — мельче.
function HudMath.Fit(width: number, screen: number, left: number, right: number, scale: number): (number, number)
	local gap = UITokens.CarryHud.BandGap
	local low, high = left + gap, screen - right - gap
	local room = math.max(high - low, 1)
	local s = math.min(scale, room / width)
	local half = width * s / 2
	local center = math.clamp(screen / 2, low + half, math.max(high - half, low + half))
	return center, s
end

-- Сколько px от низа экрана остаётся таймеру, если блок поднят над ним (касание; To Cannon и ноша). nil — над таймером не
-- встать: он выше этой полосы или кнопки прыжка нет.
local function overTimer(view: Vector2, touch: boolean): (number?, number?)
	local clock, bottom = UITokens.TimeHud, UITokens.ToCannon.TouchBottom
	local jump = HudMath.Jump(view, touch)
	local lines = clock.PhaseSize + clock.InfoSize + clock.LineGap + 4 -- высота строк таймера (TimeController)
	if jump and clock.Margin.Y + math.max(clock.Icon, lines) * HudMath.TimerScale(view, touch) <= bottom then
		return bottom, jump.Left
	end
	return nil, nil
end

-- Ширина колонки ноши (название и две кнопки), px при масштабе 1.
function HudMath.CarrySide(): number
	local C = UITokens.CarryHud
	return C.Sell + C.ButtonGap + C.Button.X
end

-- Ноша у нижнего края между left и right (как в Fit): середина, масштаб, отступ от низа и ширина (px при масштабе 1). На
-- касании кнопки — не ниже MinTouch px. Со слотом не помещается — слот убирается: ширина — одна колонка. На узком
-- телефоне, где рядом с таймером тесно, встаёт над ним — на высоте «To Cannon» (вместе их не бывает).
function HudMath.Carry(
	view: Vector2,
	touch: boolean,
	screen: number,
	left: number,
	right: number
): (number, number, number, number)
	local C = UITokens.CarryHud
	local scale = HudMath.Scale(view, touch)
	if touch then
		scale = math.max(scale, C.MinTouch / C.Button.Y)
	end
	local function fit(width: number): (number, number, number)
		local center, s = HudMath.Fit(width, screen, left, right, scale)
		if s < scale then
			local bottom, jump = overTimer(view, touch)
			if bottom and jump then
				local high, big = HudMath.Fit(width, screen, left, jump, scale)
				return high, big, bottom
			end
		end
		return center, s, C.Bottom
	end
	local side = HudMath.CarrySide()
	local width = C.Slot + C.Gap + side
	local center, s, bottom = fit(width)
	if s < scale * (if touch then 1 else C.MinFull) then
		width = side
		center, s, bottom = fit(width)
	end
	return center, s, bottom, width
end

-- Кнопка «To Cannon» (D116) на экране view (screen — ширина слоя, left и right — занято у нижнего края, как в Fit):
-- середина (px от левого края), масштаб и отступ от нижнего края. На ПК — на месте ноши; на касании — не ниже MinTouch
-- px и выше на TouchBottom: таймер остаётся под ней, справа мешает только кнопка прыжка.
function HudMath.ToCannon(
	view: Vector2,
	touch: boolean,
	screen: number,
	left: number,
	right: number
): (number, number, number)
	local B = UITokens.ToCannon
	local scale, bottom = HudMath.Scale(view, touch), B.Bottom
	if touch then
		scale = math.max(scale, B.MinTouch / B.Button.Y)
		bottom = B.TouchBottom
		local _, jump = overTimer(view, touch)
		right = jump or right
	end
	local center, s = HudMath.Fit(B.Button.X, screen, left, right, scale)
	return center, s, bottom
end

return HudMath
