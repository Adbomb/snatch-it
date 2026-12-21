--!nocheck
-- Проверка монстров зон D107 без Roblox Studio (D113): в каталоге Config/Items — только они; скелет Config/CreatureRigs
-- совпадает с assets/models/monsters/d107/<id>.anim.json (части, родители), размер строки каталога = габариты, у вида есть
-- меши обоих лиц (Config/ItemModels) и шаблоны карт Server/Looks (обычный, суровый, золотой); сборка
-- Util/ItemFactory: каждый Motor6D и Weld сходятся с местом своего блока, низ — на низе корня, лицо — вперёд (−Z);
-- клипы двигают суставы в каждом режиме, точный бросок мини-игры попадает. Отдельно — Part-версия Крысиного короля (D54).
-- Запуск из корня репозитория: lune run scripts/lune/check_creatures.luau.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Env = require("./env")

local CreatureAnim = Env.Require("ReplicatedStorage.Shared.CreatureAnim")
local CreatureRigs = Env.Require("ReplicatedStorage.Shared.Config.CreatureRigs")
local DevMonsters = Env.Require("ReplicatedStorage.Shared.Config.DevMonsters")
local ItemFactory = Env.Require("ServerScriptService.Server.Util.ItemFactory")
local ItemModels = Env.Require("ReplicatedStorage.Shared.Config.ItemModels")
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local CFrame, Vector3 = Env.roblox.CFrame, Env.roblox.Vector3

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if not ok then
		print("  ОШИБКА " .. message)
		failed += 1
	else
		passed += 1
	end
end

print("· каталог и скелеты")
local ids = {}
for id in Items do
	table.insert(ids, id)
end
table.sort(ids)
check(#ids == 20, ("в каталоге 20 видов D107 (%d)"):format(#ids))
for id in CreatureRigs do
	check(Items[id] ~= nil, id .. ": скелет без строки каталога")
end
for id in ItemModels.Creatures do
	check(Items[(id:gsub("Stern$", ""))] ~= nil, id .. ": меши без строки каталога")
end
for _, name in fs.readDir("src/shared/Config/MonsterClips") do
	check(Items[name] ~= nil, name .. ": клипы без строки каталога")
end
-- Загружены, но ещё не в каталоге: только проверочная площадка DevMonsters (зоны 5 и 8, 2026-12-21, ждут «ок» на жесты).
-- Вид получил строку Items — убрать отсюда: за этим следит проверка.
local PENDING = { Z5PeppermintBoar = true, Z8FrosthornRhino = true }
for id in PENDING do
	check(DevMonsters.Rigs[id] ~= nil, id .. ": ждёт каталога, но нет в DevMonsters")
	check(Items[id] == nil, id .. ": уже в каталоге — убрать из PENDING")
end
for _, name in fs.readDir("src/server/Looks") do
	local id = name:gsub("%.model%.json$", ""):gsub("_gold$", ""):gsub("_Gold$", ""):gsub("Stern$", "")
	check(
		id:match("^Boss%d") ~= nil or Items[id] ~= nil or PENDING[id] == true,
		name .. ": карты без строки каталога"
	)
end
for _, id in ids do
	local def, rig = Items[id], CreatureRigs[id]
	check(
		def.kind == "Creature" and def.stage ~= nil and def.income > 0,
		id .. ": вид зоны, приносит доход"
	)
	check(not def.noDrop, id .. ": выпадает в своей зоне (noDrop снят)")
	check(rig ~= nil and rig.Clips ~= nil, id .. ": есть скелет с клипами")
	if not rig then
		continue
	end
	local anim = serde.decode("json", fs.readFile(("assets/models/monsters/d107/%s.anim.json"):format(id)))
	check(#rig.Order == #anim.order, id .. ": части = anim.json")
	for i, name in rig.Order do
		local spec = rig.Parts[name]
		check(anim.order[i] == name and spec.parent == anim.parents[name], id .. "." .. name .. ": родитель")
		check(
			spec.parent == nil or table.find(rig.Order, spec.parent) < i,
			id .. "." .. name .. ": родитель раньше в Order (ItemFactory)"
		)
		for _, face in { id, id .. "Stern" } do
			check(
				ItemModels.Creatures[face] ~= nil and ItemModels.Creatures[face][name] ~= nil,
				face .. "." .. name .. ": меш есть"
			)
		end
	end
	check((def.size - rig.Size).Magnitude < 1e-3, id .. ": размер = габариты")
end

print("· сборка ItemFactory")
for _, id in ids do
	local root = ItemFactory.Create(id)
	local parts, motors, minY = 0, 0, math.huge
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			parts += 1
			minY = math.min(minY, d.CFrame.Position.Y - d.Size.Y / 2)
		elseif d:IsA("Motor6D") or d:IsA("Weld") then
			motors += if d:IsA("Motor6D") then 1 else 0
			local want = d.Part0.CFrame * d.C0 * d.C1:Inverse()
			check(
				(d.Part1.CFrame.Position - want.Position).Magnitude < 1e-3,
				id .. "." .. d.Name .. ": сустав сходится с блоком"
			)
		end
	end
	check(parts >= 6 and parts <= 40, ("%s: деталей %d (6–40)"):format(id, parts))
	check(motors == #CreatureRigs[id].Order, ("%s: суставов %d"):format(id, motors))
	local low = minY - (root.CFrame.Position.Y - root.Size.Y / 2)
	check(math.abs(low) < 0.05, ("%s: низ на земле (%.3f)"):format(id, low))
	local face = root:FindFirstChild("Head")
	if face then
		local at = face.CFrame:PointToWorldSpace(CreatureRigs[id].Parts.Head.center)
		local front = root.CFrame:PointToObjectSpace(at).Z
		check(front <= 0.25, ("%s: голова не сзади (z %.2f)"):format(id, front))
	end
end

print(
	"· живые: суставы двигаются в каждом режиме; точный бросок попадает"
)
do
	local CreatureMotion = Env.Require("ReplicatedStorage.Shared.CreatureMotion")
	local CatchThrow = Env.Require("ReplicatedStorage.Shared.CatchThrow")
	local CatchRules = Env.Require("ReplicatedStorage.Shared.CatchRules")
	local G = Env.Require("ReplicatedStorage.Shared.Config.Catch").Game
	local T0 = 1700000000
	local summary = {}
	for _, id in ids do
		local rig = CreatureRigs[id]
		local def = Items[id]
		-- сколько суставов двигается за 6 с (у босса стоя и на ходу, на постаменте, в руках): поворот больше 3° или
		-- сдвиг больше 0.05 стада (моргание и брови в клипах — сдвиг)
		local moving = {}
		for _, case in { { "Wander", false }, { "Wander", true }, { "Calm", false }, { "Held", false } } do
			local first, swing, shift = {}, {}, {}
			local out = {}
			for k = 0, 90 do
				CreatureAnim.Transforms(rig, 777, T0 + k / 15, case[1], case[2], out)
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
		local joints = #rig.Order - 1
		check(
			moving[1] >= 1 and moving[2] >= math.min(3, joints) and moving[3] >= 1 and moving[4] >= 2,
			("%s: живое — двигаются у босса %d/%d, на ходу %d, на постаменте %d, в руках %d"):format(
				id,
				moving[1],
				joints,
				moving[2],
				moving[3],
				moving[4]
			)
		)
		table.insert(summary, ("%s %d/%d"):format(id, moving[1], joints))
		-- бросок: камера поимки как у сервера (CatchService: место, размер, масштаб), жест точно в центр существа в
		-- момент прилёта — попадание; центр существа в кадре камеры
		local home = CFrame.new(0, 2, 0)
		local params = {
			seed = CreatureMotion.SeedOf("каждое-" .. id),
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
		check(hits == 3, ("%s: точный бросок попадает %d/3"):format(id, hits))
		local top = stage + Vector3.new(0, def.size.Y / 2, 0)
		local look = (top - cam.Position).Unit:Dot(cam.LookVector)
		check(
			look > math.cos(math.rad(30)),
			("%s: верх существа в кадре поимки (%.2f)"):format(id, look)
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
