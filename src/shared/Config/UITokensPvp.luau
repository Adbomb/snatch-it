-- Удары в Судную ночь (D46, D124): кнопка, всплывающий урон, полоски HP, звёзды нокаута.
-- Раздел UITokens.Pvp (файл свой, чтобы окно правилось отдельно). Ни от чего не зависит.

return {
	Button = Vector2.new(150, 72), -- кнопка «Удар» (px опорного экрана, масштаб — StudMotion)
	MinTouch = 52, -- px: на телефоне кнопка не ниже (D32) — масштаб не меньше MinTouch / Button.Y
	-- HUD v3: у правого края над кнопкой прыжка (UI/HudLayout.Jump); только телефон и только в Судную ночь
	Right = 22, -- px от правого края
	JumpGap = 8, -- px между верхом зоны прыжка и кнопкой
	Stars = Vector2.new(4, 1.4), -- звёзды над головой оглушённого, стадов
	StarsLift = 2.6,
	StarColor = Color3.fromHex("FFD23F"),
	StarSpin = 120, -- градусов в секунду
	Damage = Vector2.new(4, 1.6), -- всплывающее «-12», стадов
	DamageColor = Color3.fromHex("FF7A7A"),
	KnockColor = Color3.fromHex("FFD23F"),
	DamageRise = 2.5,
	DamageTime = 0.7,
	-- полоска HP над бойцом (UI/HpBars): размер = Size стадов + Extra px (издалека и на телефоне не тоньше Extra), низ — в
	-- Lift стадах над серединой головы, выше звёзд нокаута; Edge — px, тёмный край; Slide — секунд, полоска едет к новому HP
	Bar = {
		Size = Vector2.new(3.4, 0.5),
		Extra = Vector2.new(16, 5),
		Lift = 3.4,
		Edge = 2,
		Slide = 0.15,
		Time = 5, -- секунд после последнего удара (D124)
		-- цвет сверху и снизу: своя полоска и соперник (в чужой драке — два бойца, Shared/PvpRules.Sides)
		Ours = { Color3.fromHex("7CD6FF"), Color3.fromHex("1A70EE") },
		Theirs = { Color3.fromHex("FF8A8A"), Color3.fromHex("E01020") },
	},
	Flash = 0.15, -- вспышка цели, секунд
	Swing = 0.22, -- замах руки, секунд
	SwingAngle = 110, -- градусов
	Shake = 0.35, -- тряска камеры у того, по кому попали (стадов)
	ShakeTime = 0.18, -- секунд
	-- камера лежащего в нокауте: смотрит на точку над телом (стадов над корнем), не ближе MinZoom
	KnockCamera = { Height = 3, MinZoom = 8 },
}
