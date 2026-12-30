-- Проверка раскладки HUD (вид — по референсу владельца 2026-11-17) без Studio: расчёты Shared/HudMath на размерах
-- телефонов, планшета и мониторов — в том числе тех, что в окне Studio не показать (1920 × 1080). Для каждого экрана:
-- масштаб в пределах, столбик меню (ПК и планшет — 5 кнопок и 6 с «Тест» владельца; телефон — 2, 3 или 4 по
-- Shared/MenuRules, D119 п. 2) стоит между кнопками Roblox и монетами, кнопки телефона — 48 px, а на самом низком экране
-- не мельче MIN_BUTTON_TINY; ряд «…» не заходит на «To Cannon», прыжок и правый край; таймер не заходит на кнопку прыжка,
-- ноша (слот, название, «Бросить» и «Sell») помещается между монетами и таймером или над ним (на касании — и без слота),
-- «Удар» над прыжком не выходит за экран; «To Cannon» (D116) не заходит на монеты, таймер, прыжок и меню, на касании —
-- не ниже 52 px и на 52 px выше края; открытая панель действий владельца (UITokens.OwnerTest, набор Test) правее меню,
-- помещается между кнопками Roblox и «To Cannon», не заходит на таймер, прыжок и «Удар», её кнопки на касании — не
-- мельче MIN_BUTTON px; заряженный вид под шкалой пушки (D125) не задевает строку силы и прыжок. Размеры блоков с
-- текстом (монеты, таймер) — с запасом (NOMINAL). Запуск:
--   lune run scripts/lune/check_hud.luau

local process = require("@lune/process")
local roblox = require("@lune/roblox")

local Env = require("./env")

local Vector2 = (roblox :: any).Vector2

local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")
local HudMath = Env.Require("ReplicatedStorage.Shared.HudMath")
local MenuRules = Env.Require("ReplicatedStorage.Shared.MenuRules")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if not ok then
		print("  ОШИБКА " .. message)
		failed += 1
	else
		passed += 1
	end
end

local TOPBAR = UITokens.Hud.TopBar
-- px: сторона кнопки на касании: у меню телефона — PHONE_BUTTON, на экране ниже TINY — не меньше MIN_BUTTON_TINY; у
-- планшета и панели владельца — MIN_BUTTON
local PHONE_BUTTON = 48
local MIN_BUTTON = 40
local MIN_BUTTON_TINY, TINY = 33, 340
-- кнопки, которые добавляют контроллеры (OwnerTest — только у владельца), и «…»
local BUTTONS = { "Shop", "Inventaire", "Museum", "Defense", "Settings" }
local MIN_DROP = 48 -- px: высота «Бросить» и «Sell» на касании
-- ширина блоков с текстом при масштабе 1 с запасом: «$999.9K» и «Судная ночь через 28 мин» (207 px в Studio + значок)
-- Stats: 180 — «$999.9K» (замер), ещё 38 — «+» за числом (D143: UITokens.Store.Plus, просвет 8 и кружок 30)
local NOMINAL = { Stats = 218, Timer = 250 }
-- самые длинные строки таймера: ширина в долях кегля (Montserrat Black, сверено с теми же 207 px) и кегль
local TIMER_LINES = {
	{ "Судная ночь через 28 мин", 12.94, "InfoSize" },
	{ "Сегодня грабить некого", 12, "InfoSize" }, -- D127; «No one to raid tonight» — 10.5
	{ "Лунная ночь 0:58", 8.5, "PhaseSize" }, -- D127; «Moon Night 0:58» — 7.8
}
local KIND_WIDTH = 118 -- «Turbo 9» и «Турбо 9» на шкале, px кадра 540 с запасом (Montserrat Black, кегль 26 — до 113)
local GUIDE, CARD = UITokens.Tutorial, UITokens.RaidCard
local TWO_LINES = 41 -- px: в столько на телефоне входят две строки по MinText (кадр Play 844 × 390)

-- название, экран (px), касание, вырез: по бокам и снизу (безопасная зона уже экрана на Side с каждой стороны)
local SCREENS = {
	{ "iPhone SE (1-го поколения)", 568, 320, true },
	{ "iPhone SE", 667, 375, true },
	{ "Android 740 × 360", 740, 360, true },
	{ "iPhone 14", 844, 390, true },
	{ "iPhone 14 Pro Max", 932, 430, true },
	{ "Android 800 × 360, вырез", 800, 360, true, { Side = 32, Bottom = 0 } },
	{ "iPhone 14, вырез", 844, 390, true, { Side = 47, Bottom = 21 } },
	{ "iPhone 14 Pro Max, вырез", 932, 430, true, { Side = 59, Bottom = 21 } },
	{ "iPad", 1024, 768, true },
	{ "iPad Pro 12.9", 1366, 1024, true },
	{ "окно ПК 844 × 390", 844, 390, false },
	{ "окно ПК 800 × 500", 800, 500, false },
	{ "окно ПК 1024 × 576", 1024, 576, false },
	{ "ПК 1280 × 720", 1280, 720, false },
	{ "ПК 1366 × 768", 1366, 768, false },
	{ "ПК 1920 × 1080", 1920, 1080, false },
	{ "ПК 2560 × 1440", 2560, 1440, false },
}

-- Что стоит на телефоне: столбик, ряд и какая по счёту «…». goal — кнопка, которую зовёт нажать строка цели.
local function phoneMenu(guide: number?, phase: string, owner: boolean, goal: string?): ({ string }, { string }, number)
	local names = table.clone(BUTTONS)
	if owner then
		table.insert(names, "OwnerTest")
	end
	table.insert(names, MenuRules.More)
	local order = UITokens.MenuHud.Order
	table.sort(names, function(x, y)
		return order[x] < order[y]
	end)
	local columnNames, rowNames = {}, {}
	for _, name in names do
		local place = MenuRules.Phone(name, guide, phase, goal)
		if place == "Column" then
			table.insert(columnNames, name)
		elseif place == "Row" then
			table.insert(rowNames, name)
		end
	end
	return columnNames, rowNames, table.find(columnNames, MenuRules.More) or 0
end

print("Меню телефона (D119 п. 2):")
for _, case in
	{
		{ nil, "Day", true, "Shop Inventaire", "" },
		{ 1, "Day", true, "Shop Inventaire", "" },
		{ 3, "Preparation", true, "Shop Inventaire", "" },
		{ 4, "Day", true, "Shop Inventaire Defense", "" },
		{ 5, "Preparation", false, "Shop Inventaire Defense", "" },
		{ 0, "Day", false, "Shop Inventaire More", "Museum Defense Settings" },
		{ 0, "DoomNight", true, "Shop Inventaire More", "Museum Defense Settings OwnerTest" },
		{ 0, "Preparation", true, "Shop Inventaire More Defense", "Museum Settings OwnerTest" },
		-- цель — музей (D125 п. 2и): он в столбике; в подготовку важнее «Защита»; в обучении цели нет
		{ 0, "Day", true, "Shop Inventaire More Museum", "Defense Settings OwnerTest", "Museum" },
		{ 0, "Night", false, "Shop Inventaire More Museum", "Defense Settings", "Museum" },
		{ 0, "Preparation", true, "Shop Inventaire More Defense", "Museum Settings OwnerTest", "Museum" },
		{ 3, "Day", true, "Shop Inventaire", "", "Museum" },
	} :: { any }
do
	local columnNames, rowNames = phoneMenu(case[1], case[2], case[3], case[6])
	local got = table.concat(columnNames, " ") .. " | " .. table.concat(rowNames, " ")
	check(
		got == case[4] .. " | " .. case[5],
		("шаг %s, %s: %s, а нужно %s | %s"):format(tostring(case[1]), case[2], got, case[4], case[5])
	)
end

for _, line in TIMER_LINES do
	local clock = UITokens.TimeHud
	local width = clock.Icon + clock.Gap + line[2] * clock[line[3]]
	check(
		width <= NOMINAL.Timer,
		("строка таймера «%s» — %.0f px, шире %d"):format(line[1], width, NOMINAL.Timer)
	)
end

print("Раскладка HUD по экранам:")
for _, screen in SCREENS do
	local name, w, h, touch = screen[1], screen[2], screen[3], screen[4]
	local view = Vector2.new(w, h)
	local cut = screen[5]
	if cut then
		w -= 2 * cut.Side -- дальше w и h — слой в безопасной зоне: от его краёв всё и стоит
		h -= cut.Bottom
	end
	local phone = HudMath.Phone(view, touch)
	local scale = HudMath.Scale(view, touch)
	local info = HudMath.InfoScale(view, touch)
	local clockScale = HudMath.TimerScale(view, touch)
	local notes = {}
	check(
		scale >= UITokens.Hud.MinScale and scale <= UITokens.Hud.MaxScale,
		("%s: масштаб %.2f вне пределов"):format(name, scale)
	)
	check(
		not touch or scale >= UITokens.Hud.TouchScale,
		("%s: на касании масштаб %.2f мал"):format(name, scale)
	)

	-- столбик меню
	local statsTop = h - HudMath.StatsHeight() * info
	local function column(label: string, limit: number, count: number, top: number, s: number, least: number)
		local bottom = top + HudMath.MenuHeight(count) * s
		check(top >= limit, ("%s: %s выше границы (%d < %d)"):format(name, label, top, limit))
		check(
			bottom <= statsTop + 0.5,
			("%s: %s заходит на монеты (%d > %d)"):format(name, label, bottom, statsTop)
		)
		local button = UITokens.MenuHud.Button.Y * s
		check(
			button >= least - 1e-6,
			("%s: %s — кнопка %.1f px, меньше %d"):format(name, label, button, least)
		)
		table.insert(notes, ("%s %d–%d, %.0f px"):format(label, top, bottom, button))
	end
	if not phone then
		for _, case in { { 5, "меню" }, { 6, "у владельца" } } do
			local top, s = HudMath.Menu(case[1], h, scale, TOPBAR, info)
			column(case[2], TOPBAR, case[1], top, s, if touch then MIN_BUTTON else 0)
		end
	end

	-- панель обучения сверху по центру (D119 п. 3): на экране, вне столбика меню телефона, в пушке — левее шкалы;
	-- карточка Судной ночи — под кнопками Roblox и на экране
	for _, cannon in { false, true } do
		local mid, k, design = HudMath.GuidePanel(view, touch, w, cannon)
		local g0, g1 = mid - design.Size.X * k / 2, mid + design.Size.X * k / 2
		local label = if cannon then "панель в пушке" else "панель обучения"
		check(g0 >= 0 and g1 <= w, ("%s: %s за экраном (%.0f–%.0f)"):format(name, label, g0, g1))
		check(
			not phone or design.Skip.Y * k >= 44 - 1e-6,
			("%s: %s — «Skip» %.0f px"):format(name, label, design.Skip.Y * k)
		)
		-- две строки самым мелким текстом: высота панели без точек и полей (GuidePanel.layout)
		local room = (design.Size.Y - 2 * design.Dot - 7) * k
		check(
			room >= TWO_LINES,
			("%s: %s — две строки не помещаются (%.0f px)"):format(name, label, room)
		)
		if phone and not cannon then
			check(
				g0 >= HudMath.MenuRight(view, touch),
				("%s: %s на столбике меню (%.0f)"):format(name, label, g0)
			)
		end
		if cannon then
			local gauge = UITokens.Throw.Scale
			local unit = math.max(UITokens.Throw.MinUnit, h / UITokens.Throw.Design)
			local edge = w * gauge.At.X - gauge.Marker.X / 2 * unit
			check(g1 <= edge, ("%s: %s закрывает шкалу (%.0f > %.0f)"):format(name, label, g1, edge))
		end
		table.insert(notes, ("%s %.0f–%.0f"):format(label, g0, g1))
	end
	local cardSize = Vector2.new(
		3 * CARD.Tile.X + 2 * CARD.Gap + 2 * CARD.Pad,
		2 * CARD.Pad + CARD.Head + CARD.Gap + CARD.Tile.Y + CARD.Gap + CARD.Button.Y
	)
	local ck = HudMath.Card(view, touch, w, cardSize)
	check(
		TOPBAR + GUIDE.Top + cardSize.Y * ck <= h and cardSize.X * ck <= w,
		("%s: карточка %.0f × %.0f не помещается"):format(name, cardSize.X * ck, cardSize.Y * ck)
	)
	table.insert(notes, ("карточка %.0f × %.0f"):format(cardSize.X * ck, cardSize.Y * ck))

	-- таймер и прыжок
	local jump = HudMath.Jump(view, touch)
	local timerRight = HudMath.TimerRight(view, touch)
	local lines = UITokens.TimeHud.PhaseSize + UITokens.TimeHud.InfoSize + UITokens.TimeHud.LineGap + 4
	local timerHeight = math.max(UITokens.TimeHud.Icon, lines) * clockScale + UITokens.TimeHud.Margin.Y
	check(
		not touch or (UITokens.TimeHud.InfoSize * clockScale >= 14 and UITokens.TimeHud.PhaseSize * clockScale >= 16),
		("%s: таймер мелкий (%.1f и %.1f px)"):format(
			name,
			UITokens.TimeHud.InfoSize * clockScale,
			UITokens.TimeHud.PhaseSize * clockScale
		)
	)
	if jump then
		-- таймер либо левее кнопки прыжка, либо целиком под ней (кнопка высоко — планшет)
		local buttonBottom = jump.Top - (if jump == UITokens.Hud.JumpSmall then 70 else 120)
		check(
			timerRight >= jump.Left or timerHeight <= buttonBottom,
			("%s: таймер заходит на кнопку прыжка (высота %.0f, под кнопкой %.0f)"):format(
				name,
				timerHeight,
				buttonBottom
			)
		)
		-- «Удар» над прыжком
		local pvp = UITokens.Pvp
		local pvpScale = math.max(scale, pvp.MinTouch / pvp.Button.Y)
		local pvpTop = h - (jump.Top + pvp.JumpGap) - pvp.Button.Y * pvpScale
		check(pvpTop >= TOPBAR, ("%s: «Удар» выше кнопок Roblox (%d)"):format(name, pvpTop))
		check(pvp.Right + pvp.Button.X * pvpScale <= w, ("%s: «Удар» шире экрана"):format(name))
	end
	check(not jump or timerRight >= UITokens.TimeHud.Margin.X, name .. ": таймер за правым краем")

	-- заряженный вид под шкалой пушки (D125): ниже подписи, выше строки силы, кнопку прыжка не задевает
	do
		local gauge, panel = UITokens.Throw.Scale, UITokens.Throw.Panel
		local unit = math.max(UITokens.Throw.MinUnit, view.Y / UITokens.Throw.Design)
		local mid = h * gauge.At.Y + (gauge.Size.Y / 2 + gauge.KindGap) * unit
		local low, kindRight = mid + gauge.Kind / 2 * unit, w * gauge.At.X + KIND_WIDTH / 2 * unit
		local infoTop = h - panel.AimBottom * unit - math.max(panel.Info * unit, if touch then panel.TouchInfo else 0)
		check(
			gauge.KindGap - gauge.CaptionGap >= (gauge.Kind + gauge.Caption) / 2,
			"вид заходит на подпись шкалы"
		)
		check(
			low <= infoTop,
			("%s: вид заходит на строку силы (%.0f > %.0f)"):format(name, low, infoTop)
		)
		check(
			not jump or kindRight <= w - jump.Left or low <= h - jump.Top,
			("%s: вид заходит на прыжок (%.0f × %.0f)"):format(name, kindRight, low)
		)
		table.insert(notes, ("вид на шкале до %.0f × %.0f"):format(kindRight, low))
	end

	-- ноша (слот, название, «Бросить» и «Sell») между монетами и таймером
	local C = UITokens.CarryHud
	local left = UITokens.StatsHud.Margin.X + NOMINAL.Stats * info
	local right = timerRight + NOMINAL.Timer * clockScale
	local center, s, carryLow, width = HudMath.Carry(view, touch, w, left, right)
	local mode = "слот"
	if width == HudMath.CarrySide() then
		mode = "кнопки" -- слот убран: остаются название и кнопки
		check(touch, ("%s: ноша не поместилась на экране без касания"):format(name))
	end
	check(
		not touch or C.Button.Y * s >= MIN_DROP - 1e-6,
		("%s: кнопки ноши %.0f px, меньше %d"):format(name, C.Button.Y * s, MIN_DROP)
	)
	local x0, x1 = center - width * s / 2, center + width * s / 2
	-- джойстик Roblox — как в scripts/studio/hud_phone_sim.luau: 30 px от края, 90 px на маленьком экране, 120 на большом
	local stick = 30 + (if math.min(w, h) <= 500 then 90 else 120)
	check(
		not touch or x0 >= stick,
		("%s: ноша заходит на джойстик (%.0f < %d)"):format(name, x0, stick)
	)
	check(
		x0 >= left + C.BandGap - 0.5,
		("%s: ноша заходит на монеты (%.0f < %.0f)"):format(name, x0, left)
	)
	if carryLow > C.Bottom then
		check(
			timerHeight <= carryLow and jump ~= nil and x1 <= w - jump.Left + 0.5,
			("%s: поднятая ноша заходит на таймер или прыжок (%.0f, низ %.0f)"):format(
				name,
				x1,
				carryLow
			)
		)
		mode ..= " над таймером"
	else
		check(
			x1 <= w - right - C.BandGap + 0.5,
			("%s: ноша заходит на таймер (%.0f > %.0f)"):format(name, x1, w - right)
		)
	end
	table.insert(notes, ("ноша %s %.0f–%.0f ×%.2f"):format(mode, x0, x1, s))

	-- «To Cannon» (D116): прямоугольник кнопки не пересекает соседей (y — от низа экрана)
	local B = UITokens.ToCannon
	local clock = UITokens.TimeHud
	local at, bs, low = HudMath.ToCannon(view, touch, w, left, right)
	local b0, b1, high = at - B.Button.X * bs / 2, at + B.Button.X * bs / 2, low + B.Button.Y * bs
	local clockTop = clock.Margin.Y
		+ math.max(clock.Icon, clock.PhaseSize + clock.InfoSize + clock.LineGap + 4) * clockScale
	local cannonTop = HudMath.CannonTop(view, touch, h, left, right)
	local menuRight = HudMath.MenuRight(view, touch)
	local menuLow = math.huge -- низ столбика (px от низа экрана), самый нижний из случаев
	if phone then
		local least = if h < TINY then MIN_BUTTON_TINY else PHONE_BUTTON
		for _, case in
			{
				{ 2, "Day", "шаги 1–3" },
				{ 5, "Day", "обучение" },
				{ 0, "Day", "день" },
				{ 0, "Preparation", "подготовка" },
				{ 0, "Day", "цель — музей", "Museum" },
			}
		do
			local columnNames, rowNames, line = phoneMenu(case[1], case[2], true, case[4])
			local count = #columnNames
			local top, s = HudMath.PhoneMenu(count, line, h, TOPBAR, info, cannonTop)
			column(case[3], TOPBAR, count, top, s, least)
			check(
				top <= TOPBAR + UITokens.MenuHud.EdgeGap,
				name .. ": столбик не сразу под кнопками Roblox"
			)
			menuLow = math.min(menuLow, h - top - HudMath.MenuHeight(count) * s)
			if line > 0 then
				-- ряд «…»: правее столбика, на высоте самой «…»
				local M = UITokens.MenuHud
				local step = (M.Button.X + M.Gap) * s
				local r1 = M.Margin + step + HudMath.MenuHeight(#rowNames) * s
				local rowBottom = top + (line - 1) * step + M.Button.Y * s
				check(
					rowBottom <= cannonTop,
					("%s: ряд «…» заходит на «To Cannon» (%.0f > %.0f)"):format(
						name,
						rowBottom,
						cannonTop
					)
				)
				check(
					r1 <= w - (jump and jump.Left or 0),
					("%s: ряд «…» заходит на прыжок (%.0f)"):format(name, r1)
				)
			end
		end
	else
		local menuTop, menuScale = HudMath.Menu(6, h, scale, TOPBAR, info)
		menuLow = h - menuTop - HudMath.MenuHeight(6) * menuScale
	end
	check(b0 >= left, ("%s: «To Cannon» заходит на монеты (%.0f < %.0f)"):format(name, b0, left))
	check(
		b1 <= w - right or low >= clockTop,
		("%s: «To Cannon» заходит на таймер (%.0f > %.0f, низ %.0f < %.0f)"):format(
			name,
			b1,
			w - right,
			low,
			clockTop
		)
	)
	check(
		not jump or b1 <= w - jump.Left,
		("%s: «To Cannon» заходит на прыжок (%.0f)"):format(name, b1)
	)
	check(b0 >= menuRight or high <= menuLow, ("%s: «To Cannon» заходит на меню"):format(name))
	check(
		not touch or (low >= 52 and B.Button.Y * bs >= math.max(52, C.Button.Y * scale) - 1e-6),
		("%s: «To Cannon» на касании — низ %.0f px, высота %.0f px"):format(
			name,
			low,
			B.Button.Y * bs
		)
	)
	table.insert(notes, ("к пушке %.0f–%.0f, %.0f px от низа, ×%.2f"):format(b0, b1, low, bs))

	-- панель действий владельца: ставит её Controllers/OwnerTestController — по центру, но в полосе между кнопками
	-- Roblox и «To Cannon» (y — от верха экрана)
	local O = UITokens.OwnerTest
	local actions = #O.Actions.Test
	local columns = math.min(O.Columns, actions)
	local rows = math.ceil(actions / columns)
	local panelWidth = (columns * O.Button.X + (columns - 1) * O.Gap + 2 * O.Pad) * scale
	local panelHeight = (rows * O.Button.Y + (rows - 1) * O.Gap + 2 * O.Pad) * scale
	local p0 = menuRight + O.Left
	local p1 = p0 + panelWidth
	local panelTop = math.max(math.min(h / 2 - panelHeight / 2, h - high - panelHeight), TOPBAR)
	local panelLow = panelTop + panelHeight
	check(
		p0 >= menuRight and p1 <= w,
		("%s: панель владельца по ширине %.0f–%.0f"):format(name, p0, p1)
	)
	check(
		panelLow <= h - high + 0.5,
		("%s: панель владельца заходит на «To Cannon» (%.0f > %.0f)"):format(
			name,
			panelLow,
			h - high
		)
	)
	check(
		p1 <= w - right or panelLow <= h - clockTop,
		("%s: панель владельца заходит на таймер (%.0f > %.0f)"):format(
			name,
			panelLow,
			h - clockTop
		)
	)
	check(
		not touch or O.Button.Y * scale >= MIN_BUTTON,
		("%s: кнопка панели владельца %.0f px"):format(name, O.Button.Y * scale)
	)
	if jump then
		check(
			p1 <= w - jump.Left or panelLow <= h - jump.Top,
			("%s: панель владельца заходит на прыжок (%.0f, низ %.0f)"):format(
				name,
				p1,
				panelLow
			)
		)
		-- «Удар» (только Судная ночь); на экране ниже TINY рядом с ним панель не помещается — её закрывает «Тест»
		local P = UITokens.Pvp
		local ps = math.max(scale, P.MinTouch / P.Button.Y)
		local hitLeft, hitTop = w - P.Right - P.Button.X * ps, h - jump.Top - P.JumpGap - P.Button.Y * ps
		check(
			h < TINY or p1 <= hitLeft or panelLow <= hitTop,
			("%s: панель владельца заходит на «Удар» (%.0f > %.0f)"):format(
				name,
				p1,
				hitLeft
			)
		)
	end
	table.insert(notes, ("владелец %.0f–%.0f × %.0f–%.0f"):format(p0, p1, panelTop, panelLow))
	print(("  %-28s %4d × %-4d масштаб %.2f · %s"):format(name, w, h, scale, table.concat(notes, " · ")))
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
