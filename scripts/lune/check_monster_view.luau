--!nocheck
-- Проверка кадра «вот твой монстр» без Roblox Studio (D119, шаг 4 обучения, Shared/MonsterView): на каждом экране, с любой
-- стороны и при любых пропорциях монстр виден целиком, стоит ниже панели и не мельче четверти высоты экрана; показ
-- укладывается в шаг; мелкого монстра в Old не закрывает табличка. Стены и колонны проверяет Play. Запуск: lune run scripts/lune/check_monster_view.luau.

local process = require("@lune/process")

local Env = require("./env")
local Vector2, Vector3, CFrame = Env.roblox.Vector2, Env.roblox.Vector3, Env.roblox.CFrame

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local HudMath = Env.Require("ReplicatedStorage.Shared.HudMath")
local MonsterView = Env.Require("ReplicatedStorage.Shared.MonsterView")
local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")

local cfg = GameConfig.Guide.Show
local TOPBAR = UITokens.Hud.TopBar -- низ кнопок Roblox, px
local FOV = 70
local SMALL = 0.25 -- владелец: не меньше четверти высоты экрана
local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

local SCREENS = {
	{ "iPhone SE", 667, 375, true },
	{ "iPhone 14", 844, 390, true },
	{ "iPhone 14 Pro Max", 932, 430, true },
	{ "iPad", 1024, 768, true },
	{ "ПК 1280 × 720", 1280, 720, false },
	{ "ПК 1920 × 1080", 1920, 1080, false },
}
-- ширина и длина в долях роста: столбик, зверь, широкий, длинный
local SHAPES = { { 0.6, 0.6 }, { 1, 1.6 }, { 2, 1.2 }, { 0.6, 2.4 } }

for _, screen in SCREENS do
	local name, w, h, touch = screen[1], screen[2], screen[3], screen[4]
	local view = Vector2.new(w, h)
	local _, k, design = HudMath.GuidePanel(view, touch, w, false)
	local top = (TOPBAR + UITokens.Tutorial.Top + design.Size.Y * k) / h
	local lens = { fov = FOV, aspect = w / h, top = top }
	local least, most = math.huge, 0
	for _, height in { 1.5, 4.5, 10.5, 22 } do
		for _, shape in SHAPES do
			local size = Vector3.new(shape[1] * height, height, shape[2] * height)
			for turn = 0, 90, 90 do
				local box = CFrame.new(20, 7, -30) * CFrame.Angles(0, math.rad(turn), 0)
				for _, yaw in cfg.Yaws do
					local camera = MonsterView.Frame(box, size, Vector3.new(0, 0, -1), yaw, lens, cfg)
					local rect, near = MonsterView.Rect(camera, box, size, lens)
					local tall = MonsterView.Tall(camera, box, size, lens)
					least, most = math.min(least, tall), math.max(most, tall)
					local what = string.format(
						"%s: рост %.1f, %.1f × %.1f, сторона %d°",
						name,
						height,
						size.X,
						size.Z,
						yaw
					)
					check(
						near >= cfg.Near - 1e-3 and rect.x0 >= 0 and rect.x1 <= 1 and rect.y1 <= 1,
						what .. " — не целиком на экране"
					)
					check(rect.y0 >= top + cfg.Gap / 2, what .. " — под панелью")
					check(
						tall >= SMALL,
						string.format("%s — мелкий, %.0f %% высоты экрана", what, tall * 100)
					)
					local from = camera.Position - box.Position
					check(
						from.Z < 1e-3 and from.Y > 0,
						what .. " — камера не со стороны таблички"
					)
				end
			end
		end
	end
	-- Old, обычный монстр 1.5 на тумбе 5 × 5: табличка 4.4 × 1.4 стоит на её переднем крае вровень с ним (замер Play)
	local small, body = CFrame.new(0, 0.75, 0), Vector3.new(2.32, 1.5, 2.86)
	local plate, face = CFrame.new(0, 0.77, -3.25), Vector3.new(4.4, 1.4, 0.12)
	local clear = 0
	for _, yaw in cfg.Yaws do
		local camera = MonsterView.Frame(small, body, Vector3.new(0, 0, -1), yaw, lens, cfg)
		local seen = true
		for _, at in MonsterView.Points(small, body, cfg.Seen) do
			seen = seen and not MonsterView.Crosses(camera.Position, at, plate, face)
		end
		clear += if seen then 1 else 0
	end
	check(
		clear > 0,
		name .. ": мелкого монстра в Old табличка закрывает со всех сторон"
	)
	print(
		string.format(
			"  %-18s панель до %.0f %% высоты, монстр %.0f–%.0f %%",
			name,
			top * 100,
			least * 100,
			most * 100
		)
	)
end
local plate = CFrame.new(0, 0, 0)
check(
	MonsterView.Crosses(Vector3.new(0, 0, -5), Vector3.new(0, 0, 5), plate, Vector3.new(4, 2, 0.1)),
	"отрезок сквозь табличку не замечен"
)
check(
	not MonsterView.Crosses(Vector3.new(0, 0, -5), Vector3.new(0, 0, -1), plate, Vector3.new(4, 2, 0.1)),
	"отрезок перед табличкой принят за помеху"
)
check(
	not MonsterView.Crosses(Vector3.new(3, 0, -5), Vector3.new(3, 0, 5), plate, Vector3.new(4, 2, 0.1)),
	"отрезок мимо таблички принят за помеху"
)
check(
	cfg.Wait + cfg.In + cfg.Hold + cfg.Out < GameConfig.Guide.EarnHold,
	"показ не укладывается в шаг 4"
)
check(
	cfg.In == 0.6 and cfg.Hold == 2 and cfg.Out == 0.6,
	"время показа — не как решил владелец"
)

print(string.format("Итог: %d проверок, ошибок %d", passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
