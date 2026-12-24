-- Табличка «Улучшение» во дворе (D34): SurfaceGui на табло участка (9 × 5 стадов).
-- Раздел UITokens.GymSign (файл свой, чтобы окно правилось отдельно). Ни от чего не зависит.

return {
	PixelsPerStud = 50,
	MaxDistance = 90, -- дальше табличку не рисуем
	Level = Color3.fromHex("5BEA72"), -- строка «Уровень N > N+1» (верх градиента Go)
	Bonus = Color3.fromHex("FFE15A"), -- строка «Museum bonus +N %»: цвет прибавки силы (UITokens.GymGain)
	TitleSize = 46,
	LineSize = 34,
	BonusSize = 28,
	ButtonSize = 30,
	Width = 0.94, -- ширина строк и кнопки, доли табло
	ButtonWidth = 0.52,
	-- строки сверху вниз: верх и высота, доли табло
	Rows = {
		Title = { 0.02, 0.27 },
		Line = { 0.29, 0.19 },
		Bonus = { 0.48, 0.16 },
		Button = { 0.66, 0.3 },
	},
}
