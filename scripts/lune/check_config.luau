--!nocheck
-- Проверка данных игры без Roblox Studio (Lune): виды зон (D113), скелеты боссов (у каждой позы — все части, позы для
-- Shared/BossAnim, карты частей есть в BossModels, Shared/BossAnim считает все состояния боя без ошибок), бой босса 2
-- (сила из Progression), имена боссов совпадают; экономика D122 — числа конфигов против таблиц плана (зоны, гантель,
-- музей, взлом, схема профиля).
-- Запуск из корня репозитория: lune run scripts/lune/check_config.luau. Ошибка — код возврата 1.

local process = require("@lune/process")

local Env = require("./env")

local Vector3, CFrame = Env.roblox.Vector3, Env.roblox.CFrame

local Battle = Env.Require("ReplicatedStorage.Shared.Config.Battle")
local BossAnim = Env.Require("ReplicatedStorage.Shared.BossAnim")
local Boss1DogRig = Env.Require("ReplicatedStorage.Shared.Config.Boss1DogRig")
local Boss2TraderRig = Env.Require("ReplicatedStorage.Shared.Config.Boss2TraderRig")
local BossModels = Env.Require("ReplicatedStorage.Shared.Config.BossModels")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local Progression = Env.Require("ReplicatedStorage.Shared.Config.Progression")

local RIGS = { [1] = Boss1DogRig, [2] = Boss2TraderRig }
-- Позы, которые берёт Shared/BossAnim.
local POSES = {
	"sleep",
	"alert",
	"stand",
	"combat",
	"combat2",
	"walkA",
	"walkB",
	"bite",
	"swipe",
	"hit",
	"bark",
	"bark2",
	"dizzy",
}
local failed = 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if not ok then
		failed += 1
	end
end

print("Виды зон:")
for id, def in Items do
	check(
		def.id == id and def.boss >= 1 and def.boss <= 10 and def.stage >= 1 and def.stage <= 4,
		("%s: биом %d, ступень %d"):format(id, def.boss, def.stage)
	)
end

print("Боссы:")
for zone, rig in RIGS do
	local model = BossModels[zone]
	check(
		model ~= nil and model.name == GameConfig.Biomes[zone].boss,
		("босс %d: имя «%s»"):format(zone, model and model.name or "?")
	)
	local missing = {}
	for _, part in rig.Order do
		local info = rig.Parts[part]
		if not info then
			table.insert(missing, "часть " .. part)
		elseif not (model and model.maps[info.map]) then
			table.insert(missing, ("карты %s у %s"):format(tostring(info.map), part))
		end
	end
	for _, pose in POSES do
		local data = rig.Poses[pose]
		if not data then
			table.insert(missing, "поза " .. pose)
		else
			for _, part in rig.Order do
				if not data[part] or #data[part] ~= 12 then
					table.insert(missing, ("%s.%s"):format(pose, part))
				end
			end
		end
	end
	check(
		#missing == 0,
		("босс %d: %d частей, все позы и карты%s"):format(
			zone,
			#rig.Order,
			if #missing > 0 then " (нет: " .. table.concat(missing, ", ", 1, math.min(#missing, 6)) .. ")" else ""
		)
	)
	local fight = Battle.Bosses[zone]
	check(
		fight ~= nil and fight.Strength == Progression.Bosses[zone],
		("босс %d: сила боя %s = Progression.Bosses[%d] (%s)"):format(
			zone,
			tostring(fight and fight.Strength),
			zone,
			tostring(Progression.Bosses[zone])
		)
	)
end

print("Дальность боя (D52):")
-- игрок достаёт босса не дальше, чем босс начинает выпад (BattleService: одна дальность AttackRange + Reach); начатый
-- выпад попадает (отскок не спасает)
check(
	Battle.Player.Reach <= 1,
	("игрок не бьёт издалека: Reach = %s (было 3 — удары без ответа с 10.5…12.5 ст.)"):format(
		tostring(Battle.Player.Reach)
	)
)

print("Анимации:")
local STATES = { "Sleep", "Wake", "StandUp", "ToCombat", "Combat", "Victory", "Defeat", "Return", "FallAsleep" }
for zone, rig in RIGS do
	local problems = {}
	for _, state in STATES do
		for _, t in { 0, 0.1, 0.3, 0.7, 1.5, 2.5 } do
			for _, extra in
				{
					{ moving = false },
					{ moving = true },
					{ attackKind = "bite", attackT = 0.1 },
					{ attackKind = "swipe", attackT = 0.3 },
					{ hitT = 0.05 },
				}
			do
				local input = { state = state, t = t, clock = t, moving = extra.moving == true }
				input.attackKind, input.attackT, input.hitT = extra.attackKind, extra.attackT, extra.hitT
				local ok, pose = pcall(BossAnim.Sample, rig, input)
				if not ok then
					table.insert(problems, ("%s t=%.1f: %s"):format(state, t, tostring(pose)))
				else
					for _, part in rig.Order do
						if typeof(pose[part]) ~= "CFrame" then
							table.insert(problems, ("%s t=%.1f: нет %s"):format(state, t, part))
						end
					end
				end
			end
		end
	end
	check(
		#problems == 0,
		("босс %d: все состояния считаются%s"):format(
			zone,
			if #problems > 0 then " (" .. table.concat(problems, "; ", 1, math.min(#problems, 3)) .. ")" else ""
		)
	)
end

-- Подписи над предметами (D45): раскладка Shared/LabelLayout — ближняя на месте, дальняя над ней, предел подъёма;
-- и сцена «Свалки»: камеры на подходе к псу, 4 предмета с самыми длинными названиями на постаментах, экраны ПК и
-- телефона — доля кадров, где подписи перекрываются, у прежних подписей (200 × 36 px, без раскладки) и у новых.
print("Подписи предметов:")
local LabelLayout = Env.Require("ReplicatedStorage.Shared.LabelLayout")
local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
do
	local pair = {
		{ x = 100, y = 100, w = 200, h = 46, depth = 20 },
		{ x = 130, y = 112, w = 180, h = 46, depth = 35 },
	}
	local lifts = LabelLayout.Place(pair, 4, 1000)
	local bottom = pair[2].y + pair[2].h / 2 - lifts[2]
	check(
		lifts[1] == 0 and math.abs(bottom - (pair[1].y - pair[1].h / 2 - 4)) < 1e-6,
		"дальняя подпись поднята ровно над ближней, ближняя на месте"
	)
	local apart =
		{ { x = 100, y = 100, w = 200, h = 46, depth = 20 }, { x = 400, y = 100, w = 200, h = 46, depth = 30 } }
	local still = LabelLayout.Place(apart, 4, 1000)
	check(
		still[1] == 0 and still[2] == 0,
		"подписи далеко друг от друга не двигаются"
	)
	local stack = {}
	for i = 1, 4 do
		table.insert(stack, { x = 200 + i * 10, y = 300, w = 220, h = 46, depth = 10 * i })
	end
	local stacked = LabelLayout.Place(stack, 4, 1000)
	check(
		LabelLayout.Overlaps(stack, stacked) == 0,
		"четыре подписи друг за другом встают ступеньками без наложений"
	)
	-- метка «THIEF» над ношей (D112): выше названия и «+X/сек» на любом расстоянии, при любом росте и экране
	local touching, jump = 0, 0
	for _, screen in { 1080, 720, 390 } do
		local scale =
			math.clamp(screen / UITokens.ItemLabel.ScreenHeight, UITokens.ItemLabel.Scale.X, UITokens.ItemLabel.Scale.Y)
		for _, height in { 1.5, 6.5 } do
			local labels = {
				{ lift = height / 2 + UITokens.ItemLabel.Gap, h = UITokens.ItemLabel.Height * scale },
				{ lift = height / 2 + 2.6, h = 34 * scale }, -- IncomeService: LABEL_GAP и высота надписи
			}
			local before: number? = nil
			for depth = 5, 60, 0.5 do
				local perPixel = 2 * math.tan(math.rad(70) / 2) / screen * depth
				local lift, up = LabelLayout.Over(labels, perPixel, UITokens.ThiefMarker.Gap)
				local bottom = lift / perPixel + up
				for _, label in labels do
					touching += if bottom
							>= label.lift / perPixel + label.h / 2 + UITokens.ThiefMarker.Gap - 1e-6
						then 0
						else 1
				end
				if before and bottom > before + 1e-6 then
					jump += 1 -- дальше от камеры метка только опускается к ноше, без скачков вверх
				end
				before = bottom
			end
		end
	end
	check(
		touching == 0 and jump == 0,
		"метка над вором выше подписей ноши с 5 до 60 стадов"
	)
	local capped = LabelLayout.Place(stack, 4, 60)
	check(math.max(table.unpack(capped)) <= 60, "подъём не больше предела")
	-- визуальный QA босса 3: фигура босса перед подписью — подпись над ней или прячется; позади подписи — не мешает;
	-- «Z z z» (глубина −1) ставится первым и не двигается; таймер вверху — запретная зона
	local label = { x = 300, y = 300, w = 180, h = 46, depth = 40 }
	local king = { x0 = 250, x1 = 380, y0 = 220, y1 = 500, depth = 25 }
	local lift, hidden = LabelLayout.Clear(label, 0, { king }, 6, 400)
	check(
		not hidden and math.abs((label.y + label.h / 2 - lift) - (king.y0 - 6)) < 1e-6,
		"подпись поднята над королём"
	)
	local _, tooHigh = LabelLayout.Clear(label, 0, { king }, 6, 50)
	check(
		tooHigh,
		"слишком высоко над королём — подпись прячется, а не висит на нём"
	)
	local behind = { x0 = 250, x1 = 380, y0 = 220, y1 = 500, depth = 60 }
	local same, notHidden = LabelLayout.Clear(label, 0, { behind }, 6, 50)
	check(same == 0 and not notHidden, "король позади подписи ей не мешает")
	local zzz = { x = 300, y = 300, w = 90, h = 60, depth = -1 }
	local near = { x = 310, y = 305, w = 180, h = 46, depth = 20 }
	local zl = LabelLayout.Place({ zzz, near }, 4, 1000)
	check(
		zl[1] == 0 and zl[2] > 0 and LabelLayout.Overlaps({ zzz, near }, zl) == 0,
		"подпись над «Z z z», он на месте"
	)
	local timer = { x0 = 800, x1 = 1100, y0 = 40, y1 = 160, depth = 0 }
	check(
		LabelLayout.InZone({ x = 950, y = 150, w = 160, h = 40, depth = 30 }, 0, { timer }),
		"подпись под таймером"
	)
	check(
		not LabelLayout.InZone({ x = 950, y = 260, w = 160, h = 40, depth = 30 }, 0, { timer }),
		"ниже таймера — свободно"
	)
	-- D101 шаг 12: подпись, задевшая объявление, встаёт сразу под ним (сдвиг 30 px ≤ 40), дальше — гаснет (nil)
	local toast = { x0 = 800, x1 = 1100, y0 = 60, y1 = 128, depth = 0 }
	local under = { x = 950, y = 118, w = 160, h = 40, depth = 30 }
	local lower = LabelLayout.BelowZones(under, 0, { toast }, 40)
	check(
		lower ~= nil and math.abs(lower + 30) < 0.01 and not LabelLayout.InZone(under, lower, { toast }),
		"под объявление: сдвиг вниз на 30 px"
	)
	check(
		LabelLayout.BelowZones(under, 0, { toast }, 20) == nil,
		"под объявление: дальше предела — гаснет"
	)
	check(
		LabelLayout.BelowZones(under, 0, { toast, { x0 = 800, x1 = 1100, y0 = 130, y1 = 300, depth = 0 } }, 40) == nil,
		"под объявлением другая зона — гаснет"
	)
	-- Arrange: без препятствий — как Place; две подписи за королём поднимаются над ним и не налезают друг на друга
	-- (кадр со входа в «Подземку»); слишком высоко — прячется и места не занимает
	local plain =
		{ { x = 100, y = 100, w = 160, h = 40, depth = 10 }, { x = 120, y = 110, w = 160, h = 40, depth = 20 } }
	local placeLifts = LabelLayout.Place(plain, 4, 200)
	local arrangeLifts = LabelLayout.Arrange(plain, 4, 200, {}, 6, 400)
	check(
		placeLifts[1] == arrangeLifts[1] and placeLifts[2] == arrangeLifts[2],
		"Arrange без препятствий = Place"
	)
	local pair =
		{ { x = 280, y = 320, w = 180, h = 46, depth = 40 }, { x = 330, y = 330, w = 180, h = 46, depth = 45 } }
	local pl, ph = LabelLayout.Arrange(pair, 4, 200, { king }, 6, 400)
	check(
		not ph[1]
			and not ph[2]
			and LabelLayout.Overlaps(pair, pl) == 0
			and pair[1].y + pair[1].h / 2 - pl[1] <= king.y0 - 6 + 1e-6
			and pair[2].y + pair[2].h / 2 - pl[2] <= king.y0 - 6 + 1e-6,
		"две подписи над королём — без наложения"
	)
	-- подпись, которую ближняя высокая подпись перекинула через узкую фигуру выше предела, опускается на предел —
	-- там фигура: прячется (а не рисуется поверх неё)
	local thin = { x0 = 250, x1 = 380, y0 = 400, y1 = 450, depth = 25 }
	local stackOver = {
		{ x = 315, y = 500, w = 180, h = 300, depth = 10 },
		{ x = 315, y = 600, w = 180, h = 46, depth = 50 },
	}
	local sl, sh = LabelLayout.Arrange(stackOver, 4, 150, { thin }, 6, 400)
	check(
		sh[2] and not sh[1] and sl[1] == 0,
		"подпись на пределе подъёма над фигурой — спрятана"
	)
	local free = LabelLayout.Arrange(stackOver, 4, 150, {}, 6, 400)
	check(free[2] == 150, "без фигуры — на пределе подъёма (как Place)")
	local zz = { { x = 300, y = 100, w = 90, h = 60, depth = -1 }, { x = 310, y = 110, w = 90, h = 60, depth = -1 } }
	local zzl, zzh = LabelLayout.Arrange(zz, 4, 200, { king }, 6, 400)
	check(
		zzl[1] == 0 and zzl[2] == 0 and not zzh[1] and not zzh[2],
		"два «Z z z» — на месте, не прячутся"
	)
	local hl, hh = LabelLayout.Arrange(pair, 4, 200, { king }, 6, 50)
	check(
		hh[1] and hh[2] and hl[1] == 0,
		"слишком высоко над королём — обе спрятаны"
	)
end

do
	local cfg = UITokens.ItemLabel
	local frame = MapLayout.ZoneCFrame(1)
	local longest = {}
	for id, def in Items do
		if type(def) == "table" and def.boss == 1 and not def.legacy then
			table.insert(longest, def)
		end
	end
	table.sort(longest, function(a, b)
		return utf8.len(a.displayName) > utf8.len(b.displayName)
	end)
	local anchors = {}
	for _, point in MapLayout.ArtSlotPoints() do
		if point.zone == 1 then
			local def = longest[point.slot]
			local lift = def.size.Y + cfg.Gap
			local width =
				math.clamp(utf8.len(def.displayName) * cfg.CharWidth + cfg.Padding, cfg.MinWidth, cfg.MaxWidth)
			table.insert(anchors, { at = point.cframe.Position + Vector3.new(0, lift, 0), width = width })
		end
	end
	-- Проекция точки камерой eye → target (поле зрения 70° по вертикали, как Camera.FieldOfView).
	local function project(eye, target, p, w, h)
		local view = CFrame.lookAt(eye, target):PointToObjectSpace(p)
		local depth = -view.Z
		local t = math.tan(math.rad(35))
		return (view.X / (depth * t * w / h) + 1) / 2 * w, (1 - view.Y / (depth * t)) / 2 * h, depth
	end
	for _, screen in { { "ПК", 1366, 768 }, { "телефон", 844, 390 } } do
		local w, h = screen[2], screen[3]
		local scale = math.clamp(h / cfg.ScreenHeight, cfg.Scale.X, cfg.Scale.Y)
		local frames, before, after = 0, 0, 0
		for x = -30, 30, 6 do
			for z = -47, -20, 3 do
				for y = 7, 16, 3 do
					local eye = (frame * CFrame.new(x, y, z)).Position
					local target = (frame * CFrame.new(0, 4, -5)).Position
					local old, new = {}, {}
					for _, a in anchors do
						local sx, sy, depth = project(eye, target, a.at, w, h)
						if depth > 0 and depth < cfg.MaxDistance and sx > 0 and sx < w and sy > 0 and sy < h then
							table.insert(old, { x = sx, y = sy, w = 200, h = 36, depth = depth })
							table.insert(
								new,
								{ x = sx, y = sy, w = a.width * scale, h = cfg.Height * scale, depth = depth }
							)
						end
					end
					if #old >= 2 then
						frames += 1
						if LabelLayout.Overlaps(old) > 0 then
							before += 1
						end
						local lifts = LabelLayout.Place(new, cfg.StackGap * scale, cfg.MaxStack * cfg.Height * scale)
						if LabelLayout.Overlaps(new, lifts) > 0 then
							after += 1
						end
					end
				end
			end
		end
		check(
			after == 0,
			("«Свалка», %s: подписи перекрываются в %d из %d кадров (было %d)"):format(
				screen[1],
				after,
				frames,
				before
			)
		)
	end
end

-- Токены интерфейса во всём src (кроме самого UITokens): `local x = UITokens.Раздел[.Подраздел]` и дальше `x.Имя`,
-- а также прямые `UITokens.Раздел.Имя` — раздел есть, и каждое имя в нём есть (визуальный QA босса 3: пропавший
-- ItemLabel.Update ронял раскладку подписей каждый кадр, LovibumRow читались не из того раздела). Псевдоним,
-- объявленный в файле больше одного раза, не проверяется (неоднозначно).
do
	local fs = require("@lune/fs")
	local missing, used = {}, 0
	local function resolve(path: string): any
		local node: any = UITokens
		for key in string.gmatch(path, "[^%.]+") do
			if type(node) ~= "table" then
				return nil
			end
			node = node[key]
		end
		return node
	end
	local function scan(dir: string)
		for _, name in fs.readDir(dir) do
			local path = dir .. "/" .. name
			if fs.isDir(path) then
				scan(path)
			elseif string.match(name, "%.luau$") and name ~= "UITokens.luau" then
				local source = fs.readFile(path)
				-- псевдонимы: сколько раз объявлен вообще и к каким разделам UITokens (раздел, а не элемент: не «[…]»)
				local declared: { [string]: number } = {}
				for alias in string.gmatch(source, "local%s+([%a_][%w_]*)%s*=") do
					declared[alias] = (declared[alias] or 0) + 1
				end
				local aliases: { [string]: { [string]: number } } = {}
				for alias, section, after in
					string.gmatch(source, "local%s+([%a_][%w_]*)%s*=%s*UITokens%.([%a_][%w_%.]*)([^%w_%.]?)")
				do
					if after ~= "[" and after ~= "(" and after ~= ":" then
						section = string.gsub(section, "%.$", "")
						aliases[alias] = aliases[alias] or {}
						aliases[alias][section] = (aliases[alias][section] or 0) + 1
					end
				end
				for alias, sections in aliases do
					local section, count = next(sections)
					-- одно и то же объявление (в разных функциях) — проверяем; иначе неоднозначно
					if next(sections, section) ~= nil or count ~= declared[alias] then
						continue
					end
					local tokens = resolve(section)
					if tokens == nil then
						used += 1
						table.insert(
							missing,
							("%s: %s = UITokens.%s (нет раздела)"):format(path, alias, section)
						)
					elseif type(tokens) == "table" then
						for field in string.gmatch(source, "%f[%w_]" .. alias .. "%.([%a_][%w_]*)") do
							used += 1
							if tokens[field] == nil then
								table.insert(missing, ("%s: %s.%s (UITokens.%s)"):format(path, alias, field, section))
							end
						end
					end
				end
				for section, field in string.gmatch(source, "%f[%w_]UITokens%.([%a_][%w_]*)%.([%a_][%w_]*)") do
					used += 1
					local tokens = UITokens[section]
					if tokens == nil then
						table.insert(missing, ("%s: UITokens.%s (нет раздела)"):format(path, section))
					elseif type(tokens) == "table" and tokens[field] == nil then
						table.insert(missing, ("%s: UITokens.%s.%s"):format(path, section, field))
					end
				end
			end
		end
	end
	scan("src")
	check(
		#missing == 0,
		("токены интерфейса в src: %d обращений, нет в UITokens: %s"):format(
			used,
			if #missing == 0 then "—" else table.concat(missing, ", ")
		)
	)
end

-- Экономика D122 (docs/LOGIC_PLAN.md 3б, «да» владельца 2026-12-24): числа ниже — из таблиц плана, конфиги сверяются с
-- ними. Не менялись: сила боссов старого цикла, мощность гантелей, доли цен защиты, формула бонуса музея.
print("Экономика D122:")
do
	local ProfileTemplate = Env.Require("ReplicatedStorage.Shared.Config.ProfileTemplate")
	local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")
	local function same(got: { number }, want: { number }): boolean
		if type(got) ~= "table" or #got ~= #want then
			return false
		end
		for i, value in want do
			if got[i] ~= value then
				return false
			end
		end
		return true
	end
	local function rising(list: { number }): boolean
		for i = 2, #list do
			if list[i] <= list[i - 1] then
				return false
			end
		end
		return true
	end

	-- Зоны карты: порог силы, доход Обычного, имя (порядок пейзажей D109)
	local ZONES = {
		{ 0, 10, "Green Forest" },
		{ 80, 15, "Desert" },
		{ 500, 22, "Sakura" },
		{ 2e3, 33, "Mushroom Night" },
		{ 5e3, 66, "Candy Canyon" },
		{ 25e3, 100, "Beach" },
		{ 65e3, 150, "Sunflowers" },
		{ 150e3, 225, "Crystal Night" },
		{ 450e3, 450, "Autumn" },
		{ 1.3e6, 675, "Dark Moss" },
		{ 3.5e6, 1000, "Coral Reef" },
		{ 9e6, 1500, "Crystal Deep" },
	}
	local END = 25e6 -- конец карты
	local strength, income = Progression.ZoneStrength, Progression.ZoneIncome
	check(
		#GameConfig.Zones == #ZONES and #GameConfig.ZoneNames == #ZONES,
		"на карте 12 зон, у каждой своё имя"
	)
	local colors = {}
	for zone, row in ZONES do
		local own = GameConfig.Zones[zone]
		check(
			strength[zone] == row[1] and income[zone] == row[2],
			("зона %d: порог %s, доход Обычного %s"):format(
				zone,
				tostring(row[1]),
				tostring(row[2])
			)
		)
		check(
			own.name == row[3] and string.match(own.color, "^%x%x%x%x%x%x$") ~= nil and not colors[own.color],
			("зона %d: «%s», свой цвет %s"):format(zone, row[3], tostring(own.color))
		)
		colors[own.color] = true
	end
	check(
		strength[#ZONES + 1] == END and #strength == 41 and #income == 40 and rising(strength) and rising(income),
		"конец карты — 25M; до зоны 40 пороги и доход только растут"
	)
	-- зоны 13–40 — заглушка: сила ×1.53 за зону, доход ×1.5 за ступень и ×2 за новый биом (3 значащие цифры)
	local worst, power, coins = 0, END, ZONES[#ZONES][2]
	for zone = #ZONES + 1, 40 do
		coins *= if (zone - 1) % GameConfig.StagesPerBiome == 0 then 2 else 1.5
		power *= 1.53
		worst = math.max(worst, math.abs(income[zone] / coins - 1), math.abs(strength[zone + 1] / power - 1))
	end
	check(
		worst < 0.01,
		("зоны 13–40 — заглушка по правилу (расхождение ≤ %.2f %%)"):format(
			worst * 100
		)
	)
	-- решение, ради которого таблица: монстр дальней зоны дороже ближнего. Целые монеты, как в игре
	local species = GameConfig.Catch.Tutorial.Item -- вид не важен: доход — по зоне и редкости
	for zone = 1, #ZONES - 3 do
		local far = ThrowRules.ItemIncome(species, "Common", zone + 3)
		local near = ThrowRules.ItemIncome(species, "Rare", zone)
		check(
			far >= near,
			("Обычный зоны %d (%d/с) не дешевле Редкого зоны %d (%d/с)"):format(
				zone + 3,
				far,
				zone,
				near
			)
		)
	end

	check(
		same(Progression.Bosses, { 0, 140, 1100, 150e3, 2.9e6, 33e6, 300e6, 5.3e9, 82e9, 560e9 }),
		"сила боссов 1–10 (старый цикл) не тронута"
	)

	local bell = Progression.Dumbbell
	check(
		same(bell.Power, { 1, 6, 36, 210, 1200, 7700, 46000, 270000, 1600000, 10000000 }) and #bell.Names == 10,
		"мощность гантелей не менялась, уровни 8–10 не удалены"
	)
	check(
		same(bell.Prices, { 20e3, 700e3, 10e6, 80e6, 400e6, 3e9 }) and rising(bell.Prices),
		"цены гантелей 2–7: 20K, 700K, 10M, 80M, 400M, 3B"
	)
	check(
		bell.MaxLevel == 7 and #bell.Prices == bell.MaxLevel - 1,
		"последняя гантель — 7, цена есть у каждой покупки"
	)

	local museum = Progression.Museum
	check(
		same(museum.Prices, { 40e3, 300e3, 1.5e6, 8e6, 30e6, 100e6, 250e6, 600e6, 1.5e9 }) and rising(museum.Prices),
		"цены уровней музея 2–10: 40K, 300K, 1.5M, 8M, 30M, 100M, 250M, 600M, 1.5B"
	)
	check(
		same(museum.Slots, { 6, 7, 8, 9, 10, 12, 14, 16, 18, 20 })
			and same(GameConfig.Museum.SlotsByLevel, museum.Slots)
			and GameConfig.Museum.MaxSlots == 20,
		"мест в музее: 6, 7, 8, 9, 10, 12, 14, 16, 18, 20"
	)
	check(rising(museum.Slots), "каждый уровень музея добавляет места")

	local defense = GameConfig.Defense
	check(
		same(defense.HackPrices, { 1e3, 5e3, 20e3, 100e3, 500e3, 2e6, 8e6, 15e6, 40e6, 60e6 })
			and rising(defense.HackPrices),
		"цены взлома 1–10: 1K, 5K, 20K, 100K, 500K, 2M, 8M, 15M, 40M, 60M"
	)
	local share = defense.Share
	check(
		share.Trap == 0.10 and share.Laser == 0.15 and share.Door == 0.20 and share.Robot == 0.30 and share.Snare == nil,
		"доли цен защиты не менялись (10 / 15 / 20 / 30 %, капкан не продаётся)"
	)
	local bonus = Progression.MuseumPower
	check(
		bonus.cap == 3
			and bonus.Rarity.Common == 0.01
			and bonus.Rarity.Rare == 0.05
			and bonus.Rarity.Epic == 0.08
			and bonus.Rarity.Legendary == 0.12
			and bonus.Rarity.Secret == 0.3,
		"формула бонуса музея не менялась (потолок +300 %)"
	)

	-- сохранения начаты с нуля: старые профили под прежними именами не читаются
	local data = GameConfig.Data
	check(
		ProfileTemplate.schema == 7 and data.StoreName ~= "PlayerData" and data.TransferStoreName ~= "Transfers",
		("профиль — схема 7, новые хранилища «%s» и «%s»"):format(
			data.StoreName,
			data.TransferStoreName
		)
	)
end

if failed > 0 then
	print(("Проверок не прошло: %d"):format(failed))
	process.exit(1)
end
print("Все проверки данных прошли")
