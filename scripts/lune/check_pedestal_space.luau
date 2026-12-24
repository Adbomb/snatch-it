--!nocheck
-- Проверка вывода игрока из постамента (D119 п. 1б, Shared/PedestalSpace) без Roblox Studio (Lune), в обоих наборах музея:
-- 20 мест, монстры трёх редкостей. Кто стоял вплотную к пустому месту — внутри новой тумбы; точки выхода — снаружи неё,
-- перед табличкой, лицом к монстру, на расстоянии из решения; кто стоит на тумбе или дальше — не внутри; кто этажом ниже
-- (хранилище под местами 2–11, первый этаж под балконом 12–20) — тоже не внутри, где бы под местом ни стоял. Загоны (кого
-- выводить, когда на месте поля вырастает тумба) — check_pens.
-- Запуск: lune run scripts/lune/check_pedestal_space.luau [Old|X3]; без имени — оба. Ошибка — код 1.

local process = require("@lune/process")

local only = process.args[1]
if not only then
	local failed = false
	for _, set in { "Old", "X3" } do
		local r = process.exec("lune", { "run", "scripts/lune/check_pedestal_space.luau", set })
		print(r.stdout)
		if not r.ok then
			print(r.stderr)
			failed = true
		end
	end
	process.exit(if failed then 1 else 0)
end

local Env = require("./env")
local Vector3, CFrame = Env.roblox.Vector3, Env.roblox.CFrame
Env.UseSet(only)
local Shared = "ReplicatedStorage.Shared."
local GameConfig = Env.Require(Shared .. "Config.GameConfig")
local MuseumSet = Env.Require(Shared .. "Config.MuseumSet")
local PedestalSpace = Env.Require(Shared .. "PedestalSpace")
local PenRules = Env.Require(Shared .. "PenRules")
local L = MuseumSet.Layout

local passed, failed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

local WANT = { Old = { Rare = 5.5, Epic = 7.75 }, X3 = { Rare = 15, Epic = 21.75 } } -- от центра места (D119)
local BODIES = { 3, 4.8 } -- корень над полом: обычный и крупный персонаж
local VAULT = L.Plot.Vault.Floor -- пол хранилища и первого этажа (0) — от пола первого этажа
local count, below = 0, 0
for slot, place in L.Places do
	count += 1
	local empty = PenRules.Form(place).size
	local up = place.center.Y - L.Size.Floor -- пол места над полом первого этажа
	local under = if slot == 1 then nil elseif slot <= 11 then VAULT - up else -up
	check(slot <= 11 or up > 10, ("%s место %d: не на балконе"):format(only, slot))
	for _, rarity in { "Common", "Rare", "Epic" } do
		local form = PenRules.Form(place, nil, rarity) -- тумба: вид не назван
		local size = form.size
		local name = ("%s место %d %s"):format(only, slot, rarity)
		local plaque = form.plaque.Position
		local exits = PedestalSpace.Exits(size, plaque)
		check(#exits == 3, name .. ": точек выхода не три")
		for i, at in exits do
			local root = at.Position
			for _, legs in BODIES do
				check(
					not PedestalSpace.Inside(size, root + Vector3.new(0, legs, 0), legs, size.Y),
					("%s: точка %d внутри тумбы"):format(name, i)
				)
			end
			check(root.Z < plaque.Z, ("%s: точка %d не перед табличкой"):format(name, i))
			check(at.LookVector.Z > 0.99, ("%s: точка %d спиной к монстру"):format(name, i))
			check(math.abs(root.X) <= size.X / 2, ("%s: точка %d сбоку от места"):format(name, i))
		end
		if place.zone ~= "Center" and WANT[only][rarity] then
			check(
				math.abs(exits[1].Position.Z + WANT[only][rarity]) < 0.01,
				("%s: выход в %.2f от центра"):format(name, -exits[1].Position.Z)
			)
		end
		-- вплотную к пустой тумбе (полуширина + 0.5) с трёх сторон: шире стала — внутри; кто стоял на ней или дальше — нет
		local edge = empty.X / 2 + 0.5
		for _, legs in BODIES do
			local function inside(x: number, y: number, z: number, top: number): boolean
				return PedestalSpace.Inside(size, Vector3.new(x, y + legs, z), legs, top)
			end
			if size.X > empty.X then
				for _, side in { { 0, -edge }, { 0, edge }, { edge, 0 } } do
					check(
						inside(side[1], 0, side[2], empty.Y),
						name .. ": стоящий у пустого места не найден"
					)
				end
				check(not inside(0, empty.Y, 0, empty.Y), name .. ": стоявший на тумбе — внутри")
			end
			check(
				not inside(size.X / 2 + 1.01, 0, 0, size.Y),
				name .. ": дальше ширина/2 + 1 — внутри"
			)
			check(
				not inside(0, size.Y, 0, size.Y),
				name .. ": стоящий на новой тумбе — внутри"
			)
		end
		if under then
			for _, legs in { 2.2, 3, 4.8, 6 } do
				for _, x in { -0.5, 0, 0.5 } do
					for _, z in { -0.5, 0, 0.5 } do
						below += 1
						local root = Vector3.new(x * size.X, under + legs, z * size.Z)
						check(
							not PedestalSpace.Inside(size, root, legs, empty.Y)
								and not PedestalSpace.Inside(size, root, legs, size.Y),
							name .. ": этажом ниже — внутри"
						)
					end
				end
			end
		end
		check(
			PedestalSpace.Top(size).Position.Y == size.Y,
			name .. ": запасная точка не на верху тумбы"
		)
	end
end
check(count == GameConfig.Museum.MaxSlots, "мест " .. count)
check(below == 19 * 3 * 4 * 9, "точек этажом ниже " .. below)
print(("%s: мест %d, проверок %d, ошибок %d"):format(only, count, passed + failed, failed))
process.exit(if failed > 0 then 1 else 0)
