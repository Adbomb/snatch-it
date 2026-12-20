--!nocheck
-- Проверка живых существ без Roblox Studio (D55, этап D): Config/CreatureRigs против индекса D54 (30 существ, части и
-- родители, правила подставки, yaw), роли частей знает Shared/CreatureAnim, Part-версия — не больше 40 блоков, коллекция
-- босса 3 в Config/Items (12 / 10 / 8, доход, размер = габариты живого существа); сборка Util/ItemFactory: каждый
-- Motor6D и Weld сходятся с местом своего блока (Transform = покой), низ существа — на низе корня, лицо — вперёд (−Z),
-- скрытой подставки нет; анимации по ролям в любой момент — конечные повороты без смещений больше пробных.
-- Свалка (босс 1, D78, D81): монстры assets/models/monsters/junk/<id> из Config/Items — те же проверки скелета и сборки
-- (роли, блоков 8–40, родители раньше детей, клипы), в коллекции босса 1 (kind Creature, доход > 0, вес по правилу
-- D58, размер = габариты), у босса 1 появляются только они, 12/9/6/3 (D94; 20 чудес света убраны, D81).
-- D99 (assets/models/monsters/d99): монстры в Items — те же проверки, в коллекции своего босса вместо существа
-- индекса (ClockGolem → D99tCrystalTurtle, голем — legacy).
-- Запуск из корня репозитория: lune run scripts/lune/check_creatures.luau.

local fs = require("@lune/fs")
local serde = require("@lune/serde")
local process = require("@lune/process")

local Env = require("./env")

local CreatureAnim = Env.Require("ReplicatedStorage.Shared.CreatureAnim")
local CreatureRigs = Env.Require("ReplicatedStorage.Shared.Config.CreatureRigs")
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local ItemFactory = Env.Require("ServerScriptService.Server.Util.ItemFactory")
local CFrame = Env.roblox.CFrame

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if not ok then
		print("  ОШИБКА " .. message)
		failed += 1
	else
		passed += 1
	end
end

-- боссы 3 (D54), 4 (D57, D58) и 5 (D64): общие проверки — для всех индексов
local index3 = serde.decode("json", fs.readFile("assets/models/art/Boss3Creatures.index.json"))
local index4 = serde.decode("json", fs.readFile("assets/models/art/boss4/Boss4Creatures.index.json"))
local index5 = serde.decode("json", fs.readFile("assets/models/art/boss5/Boss5Creatures.index.json"))
check(
	#index3.items == 30 and #index4.items == 30 and #index5.items == 30,
	"в индексах по 30 существ (боссы 3, 4 и 5)"
)
local index = { items = {} }
for boss, src in { [3] = index3, [4] = index4, [5] = index5 } do
	for _, item in src.items do
		item.boss = boss
		table.insert(index.items, item)
	end
end
-- Монстры D78 (Свалка — босс 1) и D99 (встают на место существа своего биома): индекса D54 нет — запись из rig.json
-- монстра (без подставки, yaw 0), босс — из строки Items; модель без строки Items — ещё не в игре
local function addMonsters(set: string, wantBoss: number?): number
	local folder = "assets/models/monsters/" .. set
	local ids = {}
	for _, name in fs.readDir(folder) do
		local id = name:match("^(.+)%.rig%.json$")
		if id then
			table.insert(ids, id)
		end
	end
	table.sort(ids)
	local count = 0
	for _, id in ids do
		if Items[id] == nil then
			print(
				("  —    %s: модель «%s» ещё без строки Items (не в игре)"):format(id, set)
			)
			continue
		end
		local model = serde.decode("json", fs.readFile(("%s/%s.rig.json"):format(folder, id)))
		count += 1
		table.insert(index.items, {
			id = id,
			boss = wantBoss or Items[id].boss,
			set = set,
			rarity = model.rarity,
			rig = ("%s/%s.rig.json"):format(folder, id),
			stand_policy = "none",
			parts = {},
		})
	end
	return count
end
local junkCount = addMonsters("junk", 1)
check(junkCount > 0, ("Свалка: монстров в игре %d"):format(junkCount))
local d99Count = addMonsters("d99")
check(d99Count > 0, ("D99: монстров в игре %d"):format(d99Count))
-- Существа индекса, заменённые монстрами D99: в Items — legacy (старые сохранения), в коллекции — замена той же редкости
local REPLACED = { ClockGolem = "D99tCrystalTurtle" }

print("· скелеты и коллекция")
local byRarity = {}
for _, item in index.items do
	local id = item.id
	local rig = CreatureRigs[id]
	check(rig ~= nil, id .. ": есть в CreatureRigs")
	if not rig then
		continue
	end
	local file = serde.decode("json", fs.readFile(item.rig or ("assets/models/art/%s.rig.json"):format(id)))
	-- монстр D78 (пилот П0, Свалка): скелет из его клипов (assets/models/monsters/<набор>/<id>.anim.json), без подставки
	local pilotPath = ("assets/models/monsters/%s/%s.anim.json"):format(item.set or "pilot", id)
	local pilot = rig.Clips ~= nil and fs.isFile(pilotPath)
	if pilot then
		local anim = serde.decode("json", fs.readFile(pilotPath))
		file = { order = anim.order, parts = {} }
		for _, n in anim.order do
			file.parts[n] = { parent = anim.parents[n] }
		end
	end
	check(not rig.Clips or pilot, id .. ": у скелета с клипами есть клипы пилота D78")
	check(
		item.boss ~= 1 or pilot,
		id .. ": у монстра Свалки скелет с клипами (CreatureRigs.Clips)"
	)
	check(#rig.Order == #file.order, id .. ": части = rig.json")
	local blocks = 0
	for _, name in rig.Order do
		local spec = rig.Parts[name]
		local src = file.parts[name]
		check(
			src ~= nil and spec.parent == (if src.parent == nil then nil else src.parent),
			id .. "." .. name .. ": родитель"
		)
		check(CreatureAnim.Roles[spec.role] ~= nil, id .. "." .. name .. ": роль " .. tostring(spec.role))
		-- у боссов 1, 4, 5 части упорядочены «родитель раньше детей» (у босса 3 ноги раньше туловища — крепятся к корню,
		-- как утверждено; не менялось; монстры D99 босса 3 — по общему правилу)
		check(
			(item.boss == 3 and not item.set)
				or spec.parent == nil
				or table.find(rig.Order, spec.parent) < table.find(rig.Order, name),
			id .. "." .. name .. ": родитель раньше в Order (ItemFactory.buildCreature)"
		)
		blocks += #spec.blocks
		if spec.hidden then
			check(#spec.blocks == 0, id .. "." .. name .. ": скрытая часть без блоков")
		end
	end
	check(blocks >= 8 and blocks <= 40, ("%s: блоков %d (8–40)"):format(id, blocks))
	local standHidden = rig.Parts.Stand and rig.Parts.Stand.hidden == true
	check(
		pilot and rig.Parts.Stand == nil or standHidden == (item.stand_policy ~= "keep"),
		id
			.. ": подставка по правилу D54 ("
			.. item.stand_policy
			.. ")"
			.. (if pilot then " — у D78 её нет" else "")
	)
	for _, extra in if pilot then {} else item.hide_with_stand or {} do
		check(
			rig.Parts[extra] and rig.Parts[extra].hidden == true,
			id .. ": скрыта вместе с подставкой " .. extra
		)
	end
	check(rig.Yaw == (item.yaw_deg or 0), id .. ": yaw")
	local def = Items[id]
	local replacement = REPLACED[id]
	if replacement then
		local new = Items[replacement]
		check(
			def ~= nil
				and def.legacy == true
				and new ~= nil
				and not new.legacy
				and new.boss == item.boss
				and new.rarity == item.rarity,
			("%s: legacy, в коллекции босса %d заменён на %s (D99)"):format(
				id,
				item.boss,
				replacement
			)
		)
	else
		check(
			def ~= nil and def.boss == item.boss and not def.legacy and def.kind == "Creature",
			id .. ": в коллекции босса " .. item.boss
		)
	end
	if def then
		check(def.rarity == item.rarity, id .. ": редкость")
		check(def.income > 0, id .. ": доход")
		if item.boss >= 4 then
			check(def.income == item.income, id .. ": доход = каталог (D57, D64)")
			check(def.weight == item.weight, id .. ": вес = каталог (D58)")
		elseif item.boss == 1 then -- Свалка: вес по правилу D58 — наибольший габарит (D81 п.3)
			local big = math.max(rig.Size.X, rig.Size.Y, rig.Size.Z)
			local want = if big > 3.2 then "Heavy" elseif big > 2.2 then "Medium" else "Light"
			check(def.weight == want, ("%s: вес %s по правилу D58 (%s)"):format(id, def.weight, want))
			check(def.source == "Junkyard creature", id .. ": существо Свалки")
		end
		-- прозрачные части (желе, купол — босс 5): прозрачность из индекса дошла до скелета
		for _, part in if pilot then {} else item.parts do -- у D78 части свои, прозрачных нет
			check(
				rig.Parts[part.name].transparency == part.transparency,
				id .. "." .. part.name .. ": прозрачность = индекс"
			)
		end
		check(
			(def.size - rig.Size).Magnitude < 1e-3,
			id .. ": размер = габариты живого существа"
		)
		if not replacement then
			byRarity[item.boss] = byRarity[item.boss] or {}
			byRarity[item.boss][def.rarity] = (byRarity[item.boss][def.rarity] or 0) + 1
		end
	end
end
local b1, b3, b4, b5 = byRarity[1] or {}, byRarity[3] or {}, byRarity[4] or {}, byRarity[5] or {}
check(
	junkCount == 30 and b1.Common == 12 and b1.Rare == 9 and b1.Epic == 6 and b1.Legendary == 3,
	("Свалка: %d монстров — 12 Common, 9 Rare, 6 Epic, 3 Legendary (D94)"):format(junkCount)
)
local active1 = 0
for _, def in Items do
	if def.boss == 1 and not def.legacy and not def.noDrop then -- noDrop: проба D107 ещё не в игре (D110)
		active1 += 1
	end
end
check(
	active1 == junkCount,
	("у босса 1 появляются только монстры Свалки (%d из %d)"):format(
		junkCount,
		active1
	)
)
for _, id in { "Moai", "Sunflowers", "StarryNight", "TRexSkeleton", "TutMask", "GreatWave" } do
	check(Items[id] == nil, id .. ": чудо света убрано из игры (D81)")
end
for _, id in { "FolkWhistle", "PaintedTray", "NestingDoll", "RockingHorse" } do
	check(
		Items[id] and Items[id].legacy == true,
		id .. ": промыслы D38 — только для старых сохранений"
	)
end
check(b3.Common == 12 and b3.Rare == 10 and b3.Epic == 8, "босс 3: 12 Common, 10 Rare, 8 Epic")
check(
	b4.Common == 12 and b4.Rare == 9 and b4.Epic == 6 and b4.Legendary == 3,
	"босс 4: 12 Common, 9 Rare, 6 Epic, 3 Legendary (D57)"
)
check(
	b5.Common == 12 and b5.Rare == 9 and b5.Epic == 6 and b5.Legendary == 3,
	"босс 5: 12 Common, 9 Rare, 6 Epic, 3 Legendary (D64)"
)
for _, id in { "VikingFigure", "RuneStone", "Longship", "IceSwan", "NinthWave" } do
	check(
		Items[id].legacy == true,
		id
			.. ": черновик «Полярного медведя» — только для старых сохранений"
	)
end
for _, id in { "CanopicJar", "ScarabAmulet", "BastetCat", "GoldenAnkh", "Nefertiti" } do
	check(
		Items[id].legacy == true,
		id .. ": черновик «Египта» — только для старых сохранений"
	)
end
for _, id in { "CratedVase", "PlasterBust", "KnightArmor", "BronzeHorse" } do
	check(
		Items[id].legacy == true,
		id .. ": черновик «Склада» — только для старых сохранений"
	)
end
local active = 0
for _, def in Items do
	if def.boss == 3 and not def.legacy and not def.noDrop then -- noDrop: новые виды D107 ещё не в игре (D110)
		active += 1
	end
end
check(active == 30, "у босса 3 появляются только 30 существ")
local active4 = 0
for _, def in Items do
	if def.boss == 4 and not def.legacy then
		active4 += 1
	end
end
check(active4 == 30, "у босса 4 появляются только 30 существ")
local active5 = 0
for _, def in Items do
	if def.boss == 5 and not def.legacy then
		active5 += 1
	end
end
check(active5 == 30, "у босса 5 появляются только 30 существ")

print("· сборка ItemFactory")
local function close(a, b, eps)
	return (a.Position - b.Position).Magnitude < eps
end
for _, item in index.items do
	local id = item.id
	local root = ItemFactory.Create(id)
	root.CFrame = CFrame.new(10, 5, -20) * CFrame.Angles(0, 0.7, 0)
	-- корень переставили: дети в Lune за ним не едут — пересобрать
	root = ItemFactory.Create(id)
	local parts, motors, minY, front = 0, 0, math.huge, 0
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			parts += 1
			local lowest = d.CFrame.Position.Y - d.Size.Y / 2
			minY = math.min(minY, lowest)
		elseif d:IsA("Motor6D") then
			motors += 1
			local want = d.Part0.CFrame * d.C0 * d.C1:Inverse()
			check(
				close(d.Part1.CFrame, want, 1e-3),
				id .. "." .. d.Name .. ": сустав сходится с блоком"
			)
		elseif d:IsA("Weld") then
			local want = d.Part0.CFrame * d.C0 * d.C1:Inverse()
			check(close(d.Part1.CFrame, want, 1e-3), id .. ": сварка сходится с блоком")
		end
	end
	check(parts >= 8 and parts <= 40, ("%s: деталей %d"):format(id, parts))
	check(motors >= 1, id .. ": суставы есть")
	check(
		math.abs(minY - (root.CFrame.Position.Y - root.Size.Y / 2)) < 0.02,
		("%s: низ на земле (%.3f)"):format(id, minY - (root.CFrame.Position.Y - root.Size.Y / 2))
	)
	-- лицо вперёд: у головы, клюва или туловища центр масс блоков смещён к −Z корня
	local face = root:FindFirstChild("Head") or root:FindFirstChild("Beak") or root:FindFirstChild("Face")
	if face then
		-- у монстра D78 — центр меша головы, а не точка вращения: голова-крышка Кастрюли-жабы на петле сзади
		local spec = CreatureRigs[id].Parts[face.Name]
		local at = if CreatureRigs[id].Clips
				and spec
				and spec.center
			then face.CFrame:PointToWorldSpace(spec.center)
			else face.CFrame.Position
		front = (root.CFrame:PointToObjectSpace(at)).Z
		check(front <= 0.25, ("%s: голова не сзади (z %.2f)"):format(id, front))
	end
end

print("· анимации по ролям")
for _, item in index.items do
	local rig = CreatureRigs[item.id]
	local out = {}
	for _, mode in { "Wander", "Catch", "Calm", "Held" } do
		for k = 0, 40 do
			local t = 1700000000 + k * 0.137
			CreatureAnim.Transforms(rig, 12345, t, mode, k % 2 == 0, (k % 5 - 2) / 2, out)
			for name, cf in out do
				local x, y, z = cf:ToEulerAnglesXYZ()
				check(x == x and y == y and z == z, item.id .. "." .. name .. ": поворот конечный")
				check(cf.Position.Magnitude < 0.5, item.id .. "." .. name .. ": смещение небольшое")
			end
		end
	end
	local calm = {}
	CreatureAnim.Transforms(rig, 1, 1700000000.5, "Calm", false, 0, calm)
	for name, spec in if rig.Clips then {} else rig.Parts do -- у D78 на постаменте — клип покоя (дышит)
		if spec.role == "leg" then
			check(
				calm[name] == CFrame.identity or calm[name].Position.Magnitude < 1e-6,
				item.id .. "." .. name .. ": на постаменте ноги стоят"
			)
		end
	end
end

print("· существа особого внимания (D54)")
local Vector3 = Env.roblox.Vector3
-- ось вращения части: из скелета (axis), иначе — пробной позы
local function spinAxis(spec)
	return spec.axis or (spec.demo and spec.demo.Magnitude > 0 and spec.demo.Unit) or nil
end
for _, item in index.items do
	local rig = CreatureRigs[item.id]
	local axes = {}
	for name, spec in rig.Parts do
		if spec.role == "wheel" or spec.role == "bogie" then
			local a = spinAxis(spec)
			check(a ~= nil, item.id .. "." .. name .. ": у колеса есть ось")
			table.insert(axes, a)
		end
	end
	for i = 2, #axes do
		check(
			math.abs(axes[i]:Dot(axes[1])) > 0.999,
			item.id .. ": колёса крутятся вокруг одной оси"
		)
	end
end
local rat = CreatureRigs.ThreeHeadedRat
check(
	rat.Parts.HeadL.role == "head_angry"
		and rat.Parts.HeadC.role == "head_sleepy"
		and rat.Parts.HeadR.role == "head_silly",
	"трёхголовая крыса: три головы — три характера"
)
local prop = spinAxis(rat.Parts.Propeller)
check(
	math.abs(math.deg(math.acos(prop:Dot(Vector3.yAxis))) - 26) < 0.5,
	"пропеллер: ось наклонена на 26°"
)
local train = CreatureRigs.MonsterTrain
if train.Parts.WheelF then
	check(
		train.Parts.WheelF.role == "bogie" and train.Parts.WheelB.role == "bogie",
		"поезд-монстр: тележки качаются"
	)
	check(
		train.Parts.Jaw.role == "jaw_wide",
		"поезд-монстр: пасть открывается вниз и кусает"
	)
else
	-- 1ae89aa: на месте поезда-монстра — Рельсовая сороконожка на ногах (тележек и пасти-кабины больше нет)
	check(
		train.Parts.LegFL and train.Parts.LegFL.role == "leg" and train.Parts.LegFR.role == "leg",
		"рельсовая сороконожка (вместо поезда-монстра): ноги шагают"
	)
end
local vault = CreatureRigs.CheeseVaultHeart
local emperor = CreatureRigs.ThreeTailEmperor
check(
	emperor.Parts.Crown.role == "crown" and emperor.Parts.Crown.parent == "Head",
	"император: корона за головой"
)
local out, maxDoor, closed = {}, 0, false
local heads = { HeadL = {}, HeadC = {}, HeadR = {} }
for _, mode in { "Wander", "Catch", "Calm", "Held", "Flee" } do
	for k = 0, 400 do
		local t = 1700000000 + k * 0.071
		CreatureAnim.Transforms(rat, 777, t, mode, false, 0, out)
		-- пропеллер крутится вокруг своей оси: ось на месте
		check(
			(out.Propeller:VectorToWorldSpace(prop) - prop).Magnitude < 1e-3,
			"пропеллер вращается вокруг своей оси"
		)
		if mode == "Wander" then
			for name, list in heads do
				local x, y, z = out[name]:ToEulerAnglesXYZ()
				table.insert(list, Vector3.new(x, y, z))
			end
		end
		CreatureAnim.Transforms(vault, 4242, t, mode, false, 0, out)
		local l, r = out.DoorL, out.DoorR
		check(
			l.UpVector.Y > 0.9999 and r.UpVector.Y > 0.9999,
			"створки — только вокруг вертикальных петель"
		)
		local al = math.deg(math.atan2(l.LookVector.X, l.LookVector.Z) + math.pi) % 360
		local ar = math.deg(math.atan2(r.LookVector.X, r.LookVector.Z) + math.pi) % 360
		al = if al > 180 then al - 360 else al
		ar = if ar > 180 then ar - 360 else ar
		check(
			math.abs(al + ar) < 1e-3,
			"створки — навстречу друг другу, одновременно"
		)
		maxDoor = math.max(maxDoor, math.abs(al))
		closed = closed or math.abs(al) > 90
	end
end
check(maxDoor <= 96.01, ("створки не заходят друг за друга (до %.1f°)"):format(maxDoor))
check(closed, "створки хоть раз захлопываются")
-- характеры голов: злая — резкие короткие кивки (кивок за 0.1 с), сонная — медленная (самый большой размах), глупая —
-- болтается по нескольким осям
local function span(list, axis)
	local lo, hi = math.huge, -math.huge
	for _, v in list do
		local c = if axis == "X" then v.X elseif axis == "Y" then v.Y else v.Z
		lo, hi = math.min(lo, c), math.max(hi, c)
	end
	return math.deg(hi - lo)
end
local function fastest(list)
	local best = 0
	for i = 2, #list do
		best = math.max(best, math.deg(math.abs(list[i].X - list[i - 1].X)))
	end
	return best
end
check(fastest(heads.HeadL) > 2 * fastest(heads.HeadC), "злая голова кивает резче сонной")
check(
	span(heads.HeadC, "X") > span(heads.HeadL, "X"),
	"сонная голова клюёт носом ниже злой"
)
check(
	span(heads.HeadR, "Y") > 3 and span(heads.HeadR, "Z") > 3,
	"глупая голова болтается в разные стороны"
)
-- стражи сейфа поворачиваются к зрителю (справа — направо), не дальше 35°; без зрителя — оглядываются сами
CreatureAnim.Transforms(vault, 4242, 1700000000.3, "Wander", false, 0, out, Vector3.new(5, 0, 5))
local gl = math.deg(math.atan2(out.GuardL.LookVector.X, out.GuardL.LookVector.Z) + math.pi) % 360
check(gl > 25 and gl < 50, ("страж поворачивается к игроку справа (%.1f°)"):format(gl))
CreatureAnim.Transforms(vault, 4242, 1700000000.3, "Wander", false, 0, out, Vector3.new(-5, 0, -1))
gl = math.deg(math.atan2(out.GuardL.LookVector.X, out.GuardL.LookVector.Z) + math.pi) % 360
check(gl > 360 - 40 and gl < 360 - 30, ("страж не дальше 35° (%.1f°)"):format(gl))
print(
	"· все 30: живые (суставы двигаются в каждом режиме) и ловятся (точный бросок попадает)"
)
do
	local CreatureMotion = Env.Require("ReplicatedStorage.Shared.CreatureMotion")
	local CatchThrow = Env.Require("ReplicatedStorage.Shared.CatchThrow")
	local CatchRules = Env.Require("ReplicatedStorage.Shared.CatchRules")
	local Catch = Env.Require("ReplicatedStorage.Shared.Config.Catch")
	local G = Catch.Game
	local T0 = 1700000000
	local summary = {}
	for _, item in index.items do
		local rig = CreatureRigs[item.id]
		local def = Items[item.id]
		-- сколько суставов двигается за 6 с (у босса стоя и на ходу, на постаменте, в руках): поворот больше 3° или
		-- сдвиг больше 0.05 стада (моргание веками Lids и брови в клипах D78 — сдвиг, а не поворот; D81, Кастрюля-жаба:
		-- голова-крышка на петле только приоткрывается, зато жаба моргает)
		local moving = {}
		for _, case in { { "Wander", false }, { "Wander", true }, { "Calm", false }, { "Held", false } } do
			local first, swing, shift = {}, {}, {}
			local out = {}
			for k = 0, 90 do
				CreatureAnim.Transforms(rig, 777, T0 + k / 15, case[1], case[2], 0, out, Vector3.new(0, 0, 5))
				for name, cf in out do
					first[name] = first[name] or cf
					local rel = first[name]:Inverse() * cf
					local _, angle = rel:ToAxisAngle()
					swing[name] = math.max(swing[name] or 0, math.deg(math.abs(angle)))
					shift[name] = math.max(shift[name] or 0, rel.Position.Magnitude)
				end
			end
			local n = 0
			for name, a in swing do
				if a > 3 or shift[name] > 0.05 then
					n += 1
				end
			end
			table.insert(moving, n)
		end
		-- каждая вращающаяся часть (пропеллер, лампы, колёса, часы) у босса действительно вращается
		local spinOut, spinFirst, spinMax = {}, {}, {}
		for k = 0, 60 do
			CreatureAnim.Transforms(rig, 777, T0 + k / 20, "Wander", true, 0, spinOut)
			for name, spec in rig.Parts do
				local role = CreatureAnim.Roles[spec.role]
				if role and role.kind == "spin" and not spec.hidden then
					local cf = spinOut[name]
					spinFirst[name] = spinFirst[name] or cf
					local _, angle = (spinFirst[name]:Inverse() * cf):ToAxisAngle()
					spinMax[name] = math.max(spinMax[name] or 0, math.deg(math.abs(angle)))
				end
			end
		end
		for name, a in spinMax do
			check(a > 20, ("%s.%s: вращается (%.1f° за 3 с)"):format(item.id, name, a))
		end
		local joints = #rig.Order - 1
		check(
			moving[1] >= math.min(3, joints) and moving[2] >= math.min(3, joints) and moving[3] >= 2 and moving[4] >= 2,
			("%s: живое — двигаются у босса %d/%d, на ходу %d, на постаменте %d, в руках %d"):format(
				item.id,
				moving[1],
				joints,
				moving[2],
				moving[3],
				moving[4]
			)
		)
		table.insert(summary, ("%s %d/%d"):format(item.id, moving[1], joints))
		-- бросок: камера поимки как у сервера (CatchService: место, размер, масштаб), жест точно в центр существа в
		-- момент прилёта — попадание; центр существа в кадре камеры
		local home = CFrame.new(0, 2, 0)
		local params = {
			seed = CreatureMotion.SeedOf("каждое-" .. item.id),
			radius = CreatureMotion.WanderRadius(3),
			scale = CreatureMotion.ScaleOf(def.size),
			mode = "Catch",
			since = T0,
			face = 0.4,
			drop = 2,
		}
		local cam, stage = CatchThrow.Frame(home, params, def.size.Y)
		local hits = 0
		for _, release in { T0 + 1.2, T0 + 2.9, T0 + 4.4 } do
			local arrival = release + G.FlightTime
			local center = CreatureMotion.Center(home, CreatureMotion.Pose(params, arrival), def.size.Y)
			local g = CatchThrow.GestureFor(cam, center)
			local parsed = g and CatchThrow.Parse(g)
			local aim = parsed and CatchThrow.Aim(cam, stage, parsed)
			local radius = CatchRules.CircleRadius(arrival, params.since, params.scale)
			if aim and CatchRules.IsHit(aim, center, radius) then
				hits += 1
			end
		end
		check(hits == 3, ("%s: точный бросок попадает %d/3"):format(item.id, hits))
		local top = stage + Vector3.new(0, def.size.Y / 2, 0)
		local look = (top - cam.Position).Unit:Dot(cam.LookVector)
		check(
			look > math.cos(math.rad(30)),
			("%s: верх существа в кадре поимки (%.2f)"):format(item.id, look)
		)
	end
	print("  суставы в движении у босса: " .. table.concat(summary, ", "))
end

print("· Крысиный король: Part-версия по модели D54")
do
	local KingRig = Env.Require("ReplicatedStorage.Shared.Config.Boss3RatKingRig")
	local KingParts = Env.Require("ReplicatedStorage.Shared.Config.Boss3RatKingParts")
	local total = 0
	for _, name in KingRig.Order do
		local list = KingParts[name]
		check(list ~= nil and #list > 0, "король." .. name .. ": есть детали")
		-- габарит деталей части = габарит меша D54 (с выступами накладок ≤ 0.45): размер детали по её осям, а не по
		-- осям Blender (ревью: высота и глубина были перепутаны)
		local lo = Vector3.new(math.huge, math.huge, math.huge)
		local hi = -lo
		for _, spec in list or {} do
			local half = spec[2] / 2
			local r = spec[4]
			local ext = if r
				then Vector3.new(
					math.abs(r[1]) * half.X + math.abs(r[2]) * half.Y + math.abs(r[3]) * half.Z,
					math.abs(r[4]) * half.X + math.abs(r[5]) * half.Y + math.abs(r[6]) * half.Z,
					math.abs(r[7]) * half.X + math.abs(r[8]) * half.Y + math.abs(r[9]) * half.Z
				)
				else half
			lo = lo:Min(spec[1] - ext)
			hi = hi:Max(spec[1] + ext)
		end
		local size = KingRig.Parts[name].size
		local diff = (hi - lo) - size
		check(
			math.max(math.abs(diff.X), math.abs(diff.Y), math.abs(diff.Z)) <= 0.45,
			("король.%s: габарит деталей = габарит части (%.2f)"):format(
				name,
				math.max(math.abs(diff.X), math.abs(diff.Y), math.abs(diff.Z))
			)
		)
		for _, spec in list or {} do
			total += 1
			local s = spec[2]
			check(s.X > 0.01 and s.Y > 0.01 and s.Z > 0.01, "король." .. name .. ": размер детали")
			-- деталь не дальше габарита части (с запасом): нет «улетевших» блоков
			local info = KingRig.Parts[name]
			local d = (spec[1] - info.center).Magnitude
			check(
				d <= info.size.Magnitude / 2 + 1.5,
				("король.%s: деталь в габарите части (%.2f)"):format(name, d)
			)
			local r = spec[4]
			if r then
				local x = Vector3.new(r[1], r[4], r[7])
				local y = Vector3.new(r[2], r[5], r[8])
				local z = Vector3.new(r[3], r[6], r[9])
				check(
					math.abs(x.Magnitude - 1) < 1e-3 and math.abs(y.Magnitude - 1) < 1e-3 and math.abs(x:Dot(y)) < 1e-3,
					"король." .. name .. ": поворот без масштаба"
				)
				check(
					x:Cross(y):Dot(z) > 0.999,
					"король." .. name .. ": поворот без отражения"
				)
			end
		end
	end
	check(total >= 150 and total <= 450, ("король: деталей %d (150–450)"):format(total))
end
print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
