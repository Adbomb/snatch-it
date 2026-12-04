--!nocheck
-- Проверка неба каньонов зон 1–4 (DESIGN D82 п.1, п.5; Config/ZoneAtmosphere) без Roblox Studio (Lune):
--   1) у профилей 1–4 скайбокс — таблица ZoneAtmosphere.SkyIds[зона], в ней ровно шесть граней Sky; id — пустая
--      строка или «rbxassetid://<цифры>»; у зоны вписаны или все шесть id, или ни одного (половина неба не ставится);
--   2) файлы граней для загрузки есть: assets/textures/sky/zone<N>/z<N>_<грань>.png, PNG 1024 × 1024
--      (scripts/sky/zone_skyboxes.py);
--   3) Sky.celestial — только свойства Sky (CelestialBodiesShown, StarCount, SunAngularSize, MoonAngularSize);
--      paintedClouds — только у зоны со скайбоксом;
--   4) острова: 1–2 на зону (D82 п.5), угол над горизонтом 5–60°, dist не ближе кромки каньона — остров двигается
--      вместе с камерой, ближе (верх стен − глаз) / sin(pitch) он рисовался бы поверх стен.
-- Запуск из корня репозитория: lune run scripts/lune/check_zone_atmosphere.luau. Ошибка — код возврата 1.
-- Зависит от env, Config/ZoneAtmosphere.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Env = require("./env")

local ZoneAtmosphere = Env.Require("ReplicatedStorage.Shared.Config.ZoneAtmosphere")

local FACES = { "SkyboxBk", "SkyboxDn", "SkyboxFt", "SkyboxLf", "SkyboxRt", "SkyboxUp" }
local CELESTIAL =
	{ CelestialBodiesShown = "boolean", StarCount = "number", SunAngularSize = "number", MoonAngularSize = "number" }
-- верх стен над полом (с кронами и дальними ступенями, docs/LEVELS_VIDEO_SPEC.md §1.2, §2.2, §3.2, §4.2) и самый низкий
-- глаз камеры над полом
local WALL_TOP = { [1] = 75.7, [2] = 108, [3] = 137, [4] = 133 }
local EYE = 3

local errors = 0
local function fail(msg: string)
	errors += 1
	print("ОШИБКА: " .. msg)
end

-- Ширина и высота PNG из заголовка IHDR (байты 17–24, big-endian).
local function pngSize(path: string): (number?, number?)
	local data = fs.readFile(path)
	if string.sub(data, 2, 4) ~= "PNG" then
		return nil, nil
	end
	return string.unpack(">I4I4", data, 17)
end

for zone = 1, 4 do
	local profile = ZoneAtmosphere.Profiles[zone]
	local sky = profile and profile.Sky
	if not sky then
		fail(`зона {zone}: нет Sky`)
		continue
	end
	local ids = ZoneAtmosphere.SkyIds[zone]
	if not ids or sky.skybox ~= ids then
		fail(`зона {zone}: Sky.skybox — не ZoneAtmosphere.SkyIds[{zone}]`)
	end
	local filled = 0
	for key in ids or {} do
		if not table.find(FACES, key) then
			fail(`зона {zone}: лишняя грань {key}`)
		end
	end
	for _, face in FACES do
		local id = ids and ids[face]
		if type(id) ~= "string" then
			fail(`зона {zone}: грань {face} — не строка`)
		elseif id ~= "" then
			filled += 1
			if not string.match(id, "^rbxassetid://%d+$") then
				fail(`зона {zone}: {face} = «{id}» — нужен rbxassetid://<id>`)
			end
		end
		local path = `assets/textures/sky/zone{zone}/z{zone}_{face}.png`
		if not fs.isFile(path) then
			fail(`нет файла {path} (scripts/sky/zone_skyboxes.py)`)
		else
			local w, h = pngSize(path)
			if w ~= 1024 or h ~= 1024 then
				fail(`{path}: {w} × {h}, нужно 1024 × 1024`)
			end
		end
	end
	if filled ~= 0 and filled ~= #FACES then
		fail(`зона {zone}: вписано {filled} id из 6 — небо зоны не встанет`)
	end
	for key, value in sky.celestial or {} do
		if CELESTIAL[key] ~= type(value) then
			fail(`зона {zone}: celestial.{key} — не свойство Sky ({type(value)})`)
		end
	end
	if sky.paintedClouds and not sky.skybox then
		fail(`зона {zone}: paintedClouds без скайбокса`)
	end
	local islands = profile.Islands or {}
	if #islands < 1 or #islands > 2 then
		fail(`зона {zone}: островов {#islands}, по D82 п.5 — 1–2`)
	end
	for i, isl in islands do
		if isl.pitch < 5 or isl.pitch > 60 then
			fail(`зона {zone}, остров {i}: pitch {isl.pitch}° вне 5–60°`)
		end
		local need = (WALL_TOP[zone] - EYE) / math.sin(math.rad(isl.pitch))
		if isl.dist < need then
			fail(
				`зона {zone}, остров {i}: dist {isl.dist} < {math.ceil(need)} — рисовался бы поверх стен`
			)
		end
	end
	local celestial = if sky.celestial then "есть" else "нет"
	print(`зона {zone}: id {filled}/6, островов {#islands}, celestial {celestial}`)
end

if errors > 0 then
	print(`проверка неба зон 1–4: ошибок {errors}`)
	process.exit(1)
end
print("проверка неба зон 1–4: всё в порядке")
