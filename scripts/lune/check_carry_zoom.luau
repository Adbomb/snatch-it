-- Проверка камеры с монстром в руках (src/shared/CarryZoom, D116 п. 2, D117 п. 14е) без Studio:
-- lune run scripts/lune/check_carry_zoom.luau
-- Камера Roblox — упрощённая модель: колесо меняет цель, пределы её зажимают, камера догоняет цель той же пружиной, что
-- ZoomController; стена камеру приближает, цель при этом прежняя. Числа — набора X3, решённые; с конфигом сверяются.
local process = require("@lune/process")

local Env = require("./env")
Env.UseSet("X3")
local CarryZoom: any = Env.Require("ReplicatedStorage.Shared.CarryZoom")
local UITokens: any = Env.Require("ReplicatedStorage.Shared.Config.UITokens")
local MuseumSet: any = Env.Require("ReplicatedStorage.Shared.Config.MuseumSet")
local Vector3 = Env.roblox.Vector3
local SPEC = MuseumSet.Camera.Away
local SECONDS, MIN, MAX, FPS = 0.5, 0.5, 400, 60
local NEAR, GALLERY, KNOCK = 16, 24, 8 -- галерея: CarryNear и CarryGalleryZoom; нокаут: KnockCamera.MinZoom
local STIFF = 4.5 * 2 * math.pi -- ZOOM_STIFFNESS камеры Roblox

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

do -- числа набора и пределы, которые берёт контроллер
	local T = UITokens.MuseumCamera
	check(
		SPEC.Per == 1.65 and SPEC.Height == 6.5 and SPEC.Near == 12.5 and SPEC.Far == 24,
		"Camera.Away набора X3"
	)
	check(T.CarryNear == NEAR and T.CarryGalleryZoom == GALLERY, "пределы галереи не 16 и 24")
	check(UITokens.Pvp.KnockCamera.MinZoom == KNOCK, "нокаут не 8")
	for _, case in
		{
			{ "на улице", false, nil, 0, math.huge },
			{ "в галерее", true, nil, 16, 24 },
			{ "в нокауте", false, KNOCK, 8, math.huge },
			{ "в нокауте в галерее", true, KNOCK, 16, 24 },
		} :: { { any } }
	do
		local low, cap = CarryZoom.Limits(case[2], NEAR, GALLERY, case[3])
		check(
			low == case[4] and cap == case[5],
			("пределы %s: %s…%s"):format(case[1], tostring(low), tostring(cap))
		)
	end
	local court = MuseumSet.Layout.Size.CourtX
	for _, case in
		{
			{ "двор", 0, 3, 60, false },
			{ "галерея слева", -75, 3, 60, true },
			{ "балкон справа", 80, 55.2, 60, true },
			{ "хранилище под галереей", -70, -13, 141, false },
			{ "лестница хранилища", -90.8, -5, 145, false },
			{ "хранилище под двором", -40, -13, 141, false },
		} :: { { any } }
	do
		check(
			CarryZoom.InGallery(Vector3.new(case[2], case[3], case[4]), court) == case[5],
			"галерея ли это: " .. case[1]
		)
	end
end

-- Игрок с камерой: goal — выбранное колесом, real — где камера, wall — на каком расстоянии стена, need — сколько нужно
-- монстру (0 — руки пустые), load — какой монстр, если важно, что другой.
local function newWorld(start: number): any
	local w = { t = 0, goal = start, real = start, speed = 0, wall = math.huge, need = 0, low = 0, cap = math.huge }
	w.state = CarryZoom.New(start)
	w.load = 1
	function w.gallery(on: boolean)
		w.low, w.cap = CarryZoom.Limits(on, NEAR, GALLERY)
	end
	function w.run(seconds: number, each: (() -> ())?)
		for _ = 1, math.round(seconds * FPS) do
			w.t += 1 / FPS
			local hands = if w.need > 0 then w.load else nil
			if hands ~= w.hands then
				w.hands = hands
				CarryZoom.HandsChanged(w.state, w.real)
			end
			local at = CarryZoom.Step(w.state, w.t, SECONDS, w.real, w.need, w.low, w.cap, function()
				return w.wall == math.huge or w.free == true
			end)
			local low, high = math.max(MIN, w.low), math.min(MAX, w.cap)
			if at then
				low, high = at, at
			end
			w.goal = math.clamp(w.goal, low, high)
			-- пружина зума Roblox
			local offset, step = w.goal - w.real, STIFF / FPS
			local decay = math.exp(-step)
			w.real = w.goal + (w.speed / FPS - offset * (step + 1)) * decay
			w.speed = ((offset * STIFF - w.speed) * step + w.speed) * decay
			if w.real > math.min(high, w.wall) then
				w.real, w.speed = math.min(high, w.wall), 0
			end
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
	w.gallery(true)
	w.run(1)
	near(w.real, 24, "40 в галерее")
	w.gallery(false)
	w.run(1.5)
	near(w.real, 40, "вышел из галереи")
	w.need = 0
	w.run(1)
	near(w.real, 40, "бросил")
end
do -- отъехал, пока несёт, — бросил и остался там; отъехал и приблизил — держать, бросил — как было до ноши
	local far = newWorld(12.5)
	far.need = 24
	far.run(1.5)
	far.goal = 33
	far.run(1)
	far.need = 0
	far.run(1.5)
	near(far.real, 33, "отъехал сам и бросил")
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
	near(w.real, 10, "приблизил до 10 с монстром 13.5")
	w.need = 0
	w.run(1.5)
	near(w.real, 12.5, "после броска — как до ноши")
end
do -- приблизил с монстром в руках: держится, пока руки не опустеют; взял снова — снова по росту
	for _, own in { 12.5, 8, 40 } do
		for _, pick in { 8, 0.5, 18 } do
			local name = ("было %.1f, с ношей %.1f"):format(own, pick)
			local w = newWorld(own)
			w.need = 24
			w.run(1.5)
			w.goal = pick
			w.run(5)
			near(w.real, pick, name .. ": держится")
			w.goal = pick + 1
			w.run(1)
			near(w.real, pick + 1, name .. ": отъехал на 1")
			w.need = 0
			w.run(1.5)
			near(w.real, own, name .. ": бросил")
			w.need = 24
			w.run(1.5)
			near(w.real, math.max(own, 24), name .. ": взял снова")
			w.goal = pick
			w.run(1)
			w.need = 0
			w.run(1.5)
			near(w.real, own, name .. ": бросил снова")
		end
	end
end
do -- вернулся к обычному расстоянию: выбора больше нет — монстр стал меньше, камера ближе
	local w = newWorld(12.5)
	w.need = 24
	w.run(1.5)
	w.goal = 8
	w.run(1)
	w.goal = 24
	w.run(1)
	w.need = 12.5
	w.run(1.5)
	near(w.real, 12.5, "приблизил, вернул, хранилище")
end
do -- приблизил и бросил, не дождавшись, пока выбор прочтётся; колесо на переходе не действует
	local w = newWorld(12.5)
	w.need = 24
	w.run(1.5)
	w.goal = 5
	w.run(0.1)
	w.need = 0
	w.run(1.5)
	near(w.real, 12.5, "приблизил и сразу бросил")
	w.need = 24
	w.run(0.2)
	w.goal = 6
	w.run(1.5)
	near(w.real, 24, "колесо на переходе")
end
do -- из рук в руки: у другого монстра — своё расстояние, выбор с прежним кончился
	local w = newWorld(12.5)
	w.need = 24
	w.run(1.5)
	w.goal = 8
	w.run(1)
	w.need, w.load = 16.6, 2
	w.run(1.5)
	near(w.real, 16.6, "другой монстр")
	w.need = 0
	w.run(1.5)
	near(w.real, 12.5, "бросил другого")
end
do -- галерея с ношей: 16–24; его расстояние ждёт за дверью
	local w = newWorld(12.5)
	w.need = 24
	w.run(1.5)
	w.goal = 8
	w.run(1)
	w.gallery(true)
	w.run(1)
	near(w.real, 16, "8 в галерее")
	w.goal = 5
	w.run(1)
	near(w.real, 16, "ближе 16 в галерее нельзя")
	w.gallery(false)
	w.run(1.5)
	near(w.real, 8, "8, вышел из галереи")
	w.gallery(true)
	w.run(1)
	w.goal = 20
	w.run(1)
	near(w.real, 20, "в галерее 20")
	w.goal = 60
	w.run(1)
	near(w.real, 24, "дальше 24 в галерее нельзя")
	w.goal = 20
	w.run(1)
	w.gallery(false)
	w.run(1.5)
	near(w.real, 20, "20, вышел из галереи")
	w.need = 0
	w.run(1.5)
	near(w.real, 12.5, "после галереи бросил")
	w.gallery(true)
	w.need = 12.5
	w.run(1.5)
	near(w.real, 16, "Обычный в галерее")
	w.goal = 20
	w.run(1)
	w.goal = 16 -- отъехал и вернулся к обычному для галереи
	w.run(1)
	w.gallery(false)
	w.run(1.5)
	near(w.real, 12.5, "Обычный, вышел из галереи")
	w.need = 24
	w.gallery(true)
	w.run(1.5)
	w.wall, w.free = 6, true -- стена ближе 16, и её не видно (free ошибся): всё равно не выбор
	w.run(1)
	w.wall = math.huge
	w.run(1)
	near(w.real, 24, "стена в галерее")
end
do -- нокаут вора: добыча ушла хозяину, камера не ближе 8; встал — своё расстояние, взял — снова по росту
	for own, lying in { [12.5] = 12.5, [5] = 8, [0.5] = 8 } do
		local w = newWorld(own)
		w.need = 24
		w.run(1.5)
		w.goal = 3
		w.run(1)
		near(w.real, 3, "перед нокаутом")
		w.need, w.low = 0, KNOCK
		w.run(1)
		near(w.real, lying, ("нокаут, было %.1f"):format(own))
		w.goal = 2
		local least = math.huge
		w.run(1, function()
			least = math.min(least, w.real)
		end)
		check(least >= KNOCK - 0.15, ("в нокауте приблизил до %.1f"):format(least))
		w.low = 0
		w.run(1.5)
		near(w.real, math.min(own, KNOCK), ("встал, было %.1f"):format(own)) -- 12.5: в нокауте сам приблизил до 8
		w.need = 24
		w.run(1.5)
		near(w.real, 24, "взял после нокаута")
	end
end
do -- нокаут со своим монстром (остаётся в руках): не ближе 8, встал — снова выбранное с ним
	local w = newWorld(12.5)
	w.need = 24
	w.run(1.5)
	w.goal = 3
	w.run(1)
	w.low = KNOCK
	w.run(1)
	near(w.real, 8, "нокаут с ношей")
	w.low = 0
	w.run(1.5)
	near(w.real, 3, "встал с ношей")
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
	for _, wall in { 10, 3, 18 } do -- с монстром в руках — к стене и от неё
		w.wall = wall
		w.run(2)
		near(w.real, wall, "с ношей у стены")
		w.wall = math.huge
		w.run(1)
		near(w.real, 24, "отошёл от стены с ношей")
	end
	w.need = 0
	w.run(1.5)
	near(w.real, 20, "стена не сбила выбор")
	w.need = 24
	w.run(1.5)
	w.wall = 10
	w.run(1)
	w.goal = 7 -- у стены приблизил сам: прочтётся, когда отойдёт
	w.run(1)
	near(w.real, 7, "у стены приблизил до 7")
	w.wall = math.huge
	w.run(1)
	w.need = 12.5
	w.run(1)
	near(w.real, 7, "отошёл от стены, хранилище")
end
do -- стена прижала камеру ровно туда, куда ей возвращаться: бросил, отошёл — камера у своего расстояния, а не у 24
	for _, own in { 0.5, 8, 12.5 } do
		local w = newWorld(own)
		w.need = 24
		w.run(1.5)
		w.wall = own
		w.run(1)
		w.need = 0
		w.run(0.7)
		w.wall = math.huge
		w.run(1.5)
		near(w.real, own, ("бросил у стены на %.1f"):format(own))
	end
	local w = newWorld(12.5) -- то же, когда в руках стал другой монстр
	w.need = 24
	w.run(1.5)
	w.wall = 16.6
	w.run(1)
	w.need, w.load = 16.6, 2
	w.run(0.7)
	w.wall = math.huge
	w.run(1.5)
	near(w.real, 16.6, "другой монстр у стены на 16.6")
end
do -- взял, едва отойдя от стены: камера ещё пружинит назад — это не выбор
	for _, wait in { 0.03, 0.06, 0.1 } do
		local w = newWorld(12.5)
		w.wall = 2
		w.run(1)
		w.wall = math.huge
		w.run(wait)
		w.need = 24
		w.run(1.5)
		w.need = 0
		w.run(1.5)
		near(w.real, 12.5, ("взял через %.2f с после стены"):format(wait))
	end
end
do -- у стены приблизил (не прочтено) и взял Обычного: камера всё равно встаёт по его росту
	local w = newWorld(12.5)
	w.wall = 8
	w.run(1)
	w.goal = 6
	w.run(1)
	w.need = 12.5
	w.run(1.5)
	w.wall = math.huge
	w.run(1)
	near(w.real, 12.5, "Обычный у стены")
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
	for _, pick in { 8, 18 } do -- выбор держится и в хранилище, и на выходе
		w.need = 24
		w.run(1.5)
		w.goal = pick
		w.run(1)
		w.need = 12.5
		w.run(1.5)
		near(w.real, pick, "в хранилище со своим расстоянием")
		w.need = 24
		w.run(1.5)
		near(w.real, pick, "из хранилища со своим расстоянием")
		w.need = 0
		w.run(1.5)
		near(w.real, 12.5, "бросил после хранилища")
	end
end

print(("Камера с ношей: проверок %d, ошибок %d"):format(checks, bad))
if bad > 0 then
	process.exit(1)
end
