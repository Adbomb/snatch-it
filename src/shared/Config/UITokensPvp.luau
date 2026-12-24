-- Удары в Судную ночь (D46): кнопка, всплывающий урон, звёзды нокаута.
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
	Flash = 0.15, -- вспышка цели, секунд
	Swing = 0.22, -- замах руки, секунд
	SwingAngle = 110, -- градусов
	Shake = 0.35, -- тряска камеры у того, по кому попали (стадов)
	ShakeTime = 0.18, -- секунд
	-- камера лежащего в нокауте: смотрит на точку над телом (стадов над корнем), не ближе MinZoom
	KnockCamera = { Height = 3, MinZoom = 8 },
}
