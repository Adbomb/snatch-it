-- Проверка камеры с монстром в руках (src/shared/CarryZoom, D116 п. 2) без Studio: lune run scripts/lune/check_carry_zoom.luau
-- Камера Roblox — упрощённая модель: каждый кадр догоняет расстояние, зажатое пределами; стена её приближает.
local luau = require("@lune/luau")
local fs = require("@lune/fs")
local process = require("@lune/process")

local CarryZoom: any = luau.load(fs.readFile("src/shared/CarryZoom.luau"), { debugName = "CarryZoom" })()
local SPEC = { Per = 1.65, Height = 6.5, Near = 12.5, Far = 24 }
local SECONDS, MAX, FPS = 0.5, 400, 60

local checks, bad = 0, 0
local function check(ok: boolean, what: string)
	checks += 1
	if not ok then
		bad += 1
		print("ОШИБКА: " .. what)
	end
end
local function near(a: number, b: number, what: string, gap: number?)
	check(math.abs(a - b) <= (gap or 0.15), ("%s: %.2f вместо %.2f"):format(what, a, b))
end

for height, want in { [4.5] = 12.5, [6.5] = 12.5, [9] = 16.625, [11.5] = 20.75, [13.5] = 24, [30] = 24 } do
	near(CarryZoom.Distance(SPEC, height), want, "расстояние для роста " .. height, 1e-6)
end

-- Игрок с камерой: goal — выбранное колесом, real — где камера, wall — ближе какого расстояния стена.
local function newWorld(start: number): any
	local w = { t = 0, goal = start, real = start, wall = math.huge, need = 0, cap = math.huge }
	w.state = CarryZoom.New(start)
	function w.run(seconds: number, each: (() -> ())?)
		for _ = 1, math.round(seconds * FPS) do
			w.t += 1 / FPS
			local seen = math.min(w.real, w.wall)
			local at = CarryZoom.Step(w.state, w.t, SECONDS, seen, w.need, w.cap, function()
				return w.wall == math.huge or w.free == true
			end)
			local low, high = math.max(0.5, math.min(w.need, w.cap)), math.min(MAX, w.cap)
			if at then
				low, high = at, at
			end
			w.goal = math.clamp(w.goal, low, high)
			w.real += (w.goal - w.real) * 0.35 -- пружина зума Roblox
			if each then
				each()
			end
		end
	end
	return w
end

do -- обычное: взял 13.5 — отошла за 0.5 с, положил — вернулась
	local w = newWorld(12.5)
	w.run(1)
	near(w.real, 12.5, "пустые руки")
	w.need = 24
	local last, back, jump = w.real, 0, 0
	w.run(0.6, function()
		back = math.max(back, last - w.real)
		jump = math.max(jump, w.real - last)
		last = w.real
	end)
	near(w.real, 24, "с 13.5 через 0.6 с", 0.3)
	check(back < 1e-6, "по дороге дёрнулась назад")
	check(jump < 1.2, ("скачок %.2f за кадр"):format(jump))
	w.run(2)
	near(w.real, 24, "с 13.5")
	w.need = 0
	w.run(1.5)
	near(w.real, 12.5, "после броска")
	for _ = 1, 20 do -- выбор игрока не уползает
		w.need = 24
		w.run(1)
		w.need = 0
		w.run(1)
	end
	near(w.real, 12.5, "после двадцати раз")
end
do -- близко и от первого лица
	for _, own in { 0.5, 8 } do
		local w = newWorld(own)
		w.need = 12.5
		w.run(2)
		near(w.real, 12.5, "было " .. own .. ", Обычный в руках")
		w.need = 0
		w.run(2)
		near(w.real, own, "вернулась к " .. own)
	end
end
do -- игрок сам отъехал дальше: не трогать; в галерее — 24, на выходе снова его расстояние
	local w = newWorld(40)
	w.need = 24
	w.run(1)
	near(w.real, 40, "было 40, с ношей")
	w.cap = 24
	w.run(1)
	near(w.real, 24, "40 в галерее")
	w.cap = math.huge
	w.run(1.5)
	near(w.real, 40, "вышел из галереи")
	w.need = 0
	w.run(1)
	near(w.real, 40, "бросил")
end
do -- отъехал, пока несёт; потом приблизил — но не ближе, чем нужно монстру
	local w = newWorld(12.5)
	w.need = 24
	w.run(1.5)
	w.goal = 33
	w.run(1)
	near(w.real, 33, "отъехал сам")
	w.goal = 28
	w.run(1)
	near(w.real, 28, "приблизил до 28")
	w.goal = 10
	w.run(1)
	near(w.real, 24, "ближе 24 нельзя")
	w.need = 0
	w.run(1.5)
	check(w.real >= 24 and w.real <= 28.2, ("после броска %.1f"):format(w.real))
end
do -- стена позади прижала камеру: это не выбор игрока
	local w = newWorld(20)
	w.wall = 6
	w.run(2)
	w.need = 24
	w.run(1.5)
	w.wall = math.huge
	w.run(1)
	near(w.real, 24, "стена пропала, с ношей")
	w.need = 0
	w.run(1.5)
	near(w.real, 20, "стена не сбила выбор")
end
do -- взял, едва отойдя от стены: камера ещё пружинит назад — это не выбор
	for _, wait in { 0.03, 0.06, 0.1 } do
		local w = newWorld(12.5)
		w.wall = 2
		w.real = 2
		w.run(1)
		w.wall = math.huge
		w.real = 2
		w.run(wait)
		w.need = 24
		w.run(1.5)
		w.need = 0
		w.run(1.5)
		near(w.real, 12.5, ("взял через %.2f с после стены"):format(wait))
	end
end
do -- приблизил сам и сразу взял через полсекунды: вернуться к его расстоянию; позади прозрачная стена — тоже его выбор
	local w = newWorld(12.5)
	w.goal = 6
	w.run(0.8)
	w.need = 12.5
	w.run(1.5)
	w.need = 0
	w.run(1.5)
	near(w.real, 6, "приблизил до 6")
end
do -- бросил посреди перехода; монстр в хранилище стал меньше
	local w = newWorld(12.5)
	w.need = 24
	w.run(0.25)
	w.need = 0
	w.run(1.5)
	near(w.real, 12.5, "бросил на полпути")
	w.need = 24
	w.run(1.5)
	w.need = 12.5
	w.run(1.5)
	near(w.real, 12.5, "хранилище")
end

print(("Камера с ношей: проверок %d, ошибок %d"):format(checks, bad))
if bad > 0 then
	process.exit(1)
end
