--!nocheck
-- Проверка раскладки музея Б (D101) без Roblox Studio (Lune): 20 мест, уровень каждого места и число открытых по
-- уровням (D122) = SlotsByLevel, постаменты (Легендарный 11 × 11, главный — ступень 20 × 20) не налезают друг на друга
-- и стоят внутри музея, зоны защиты — на внутреннем полу, не на постаментах и не на линиях лазеров, в каждой есть место
-- вне запретных, между столбом ворот и лучом «Вход» не пройти. Источник — Config/MuseumSet.
-- Запуск из корня репозитория: lune run scripts/lune/check_museum_layout.luau [Old | X3]. Ошибка — код 1.

local process = require("@lune/process")

local Env = require("./env")

local SET = Env.UseArgSet() -- набор музея: Old или X3 (D117)
local L = Env.Require("ReplicatedStorage.Shared.Config.MuseumSet").Layout
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")

local failed = 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if not ok then
		failed += 1
	end
end

local places = L.Places
local S = L.Size
local WALL = S.HalfWidth - S.InnerX -- толщина стены
print("Набор " .. SET)
print("Места:")
check(#places == 20, ("мест: %d из 20"):format(#places))
local slotsOk = true
for i, place in places do
	slotsOk = slotsOk and place.slot == i
end
check(slotsOk, "номера мест 1…20 по порядку")

local levelsOk = true
for level = 1, 10 do
	local open = 0
	for _, place in places do
		if place.unlock <= level then
			open += 1
		end
	end
	levelsOk = levelsOk and open == GameConfig.Museum.SlotsByLevel[level]
end
check(levelsOk, "открытых мест на уровнях 1…10 = GameConfig.Museum.SlotsByLevel")
-- D122: места 7, 8 и 9 открываются на уровнях 2, 3 и 4, остальные — как были
local unlockOk = true
for slot, level in { 1, 1, 1, 1, 1, 1, 2, 3, 4, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10 } do
	unlockOk = unlockOk and places[slot].unlock == level
end
check(unlockOk, "место 7 — с уровня 2, 8 — с 3, 9 — с 4; остальные прежние")

-- Полуширина занятого места: главный — ступень, остальные — постамент Легендарного.
local function half(place): number
	return if place.zone == "Center" then L.Central.Step / 2 else L.Pedestal.Legendary[1] / 2
end
local closest = math.huge
for i = 1, #places do
	for j = i + 1, #places do
		local a, b = places[i], places[j]
		if math.abs(a.center.Y - b.center.Y) < 2 then
			local gap = math.max(math.abs(a.center.X - b.center.X), math.abs(a.center.Z - b.center.Z))
				- half(a)
				- half(b)
			closest = math.min(closest, gap)
		end
	end
end
check(
	closest >= 0.5,
	("зазор между постаментами одного этажа ≥ 0.5 (наименьший %.2f)"):format(
		closest
	)
)

local insideOk = true
for _, place in places do
	local c, h = place.center, half(place)
	insideOk = insideOk
		and math.abs(c.X) + h <= S.InnerX + 0.01
		and c.Z - h >= WALL
		and c.Z + h <= S.Depth - WALL + 0.01
end
check(insideOk, "каждый постамент внутри музея")

-- D112 п. 4: мимо мест 4 и 5 до подножия пандуса проходит персонаж (ширина 2) — и мимо постамента 11, и мимо монстра
-- наибольшей ширины (экспонат сталкивается). Вертикальный проём у двери хранилища — по росту ноши там.
local corridor = math.huge
for _, slot in { 4, 5 } do
	local wide = math.max(L.Pedestal.Epic[1], L.Pedestal.Legendary[1], GameConfig.MonsterSize.MaxWidth) / 2
	corridor = math.min(corridor, L.Ramp.X0 - 0.05 - math.abs(places[slot].center.X) - wide)
end
check(
	corridor >= 2.7,
	("проход к пандусу мимо мест 4 и 5 ≥ 2.7 (сейчас %.2f)"):format(corridor)
)
check(
	GameConfig.Museum.Vault.BarrierHeight == L.Ramp.Door.Height,
	"барьер хранилища — на весь проём двери"
)

print("Зоны защиты:")
local P = L.Plot
local function overlap(a, b): boolean
	return a[1] < b[2] and b[1] < a[2] and a[3] < b[4] and b[3] < a[4]
end
local hits = 0
for _, rect in P.Allowed do
	for _, place in places do
		local c, h = place.center, half(place)
		if c.Y < S.Floor + 2 and overlap(rect, { c.X - h, c.X + h, c.Z - h, c.Z + h }) then
			hits += 1
		end
	end
end
check(
	hits == 0,
	"разрешённые зоны не заходят на постаменты первого этажа"
)
local laserHits = 0
for _, rect in P.Allowed do
	for _, laser in P.Lasers do
		if overlap(rect, { -laser.length / 2, laser.length / 2, laser.z - 0.6, laser.z + 0.6 }) then
			laserHits += 1
		end
	end
end
check(laserHits == 0, "разрешённые зоны не на линиях лазеров")
-- от задней грани столбов ворот (толщина фасада) до полосы луча: персонаж шириной 2 не протиснется
local behind = P.Lasers.Entrance.z - GameConfig.Defense.Laser.Width / 2 - WALL
check(
	behind > 0 and behind < 2,
	("лазер «Вход» не обойти за столбом ворот: щель %.2f"):format(behind)
)
-- запретные зоны вырезают места внутри разрешённых (скамейки, кадки): в каждой разрешённой — есть свободная точка
local freeOk = true
for _, rect in P.Allowed do
	local free = false
	for x = rect[1] + 0.5, rect[2] - 0.5, 0.5 do
		for z = rect[3] + 0.5, rect[4] - 0.5, 0.5 do
			local blocked = false
			for _, bad in P.Forbidden do
				blocked = blocked or (x >= bad[1] and x <= bad[2] and z >= bad[3] and z <= bad[4])
			end
			free = free or not blocked
		end
	end
	freeOk = freeOk and free
end
check(freeOk, "в каждой разрешённой зоне есть место вне запретных")
local inOk = true
for _, rect in P.Allowed do
	local I = P.Inside
	inOk = inOk and rect[1] >= I.MinX and rect[2] <= I.MaxX and rect[3] >= I.MinZ and rect[4] <= I.MaxZ
end
check(inOk, "разрешённые зоны — на внутреннем полу музея")

print(if failed == 0 then "ИТОГ: ок" else ("ИТОГ: ошибок %d"):format(failed))
if failed > 0 then
	process.exit(1)
end
