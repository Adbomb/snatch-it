--!nocheck
-- Крылатый босс на крыше музея ×3 (решение владельца 2026-12-30, D142 п. 17) без Roblox Studio (Lune): рост считается по телу,
-- лапам и хвосту (скелет.Room), поэтому раскрытые крылья могут выходить за край места, но в соседних Легендарных входить не
-- должны. На всех четырёх местах по очереди стоят все виды, что бывают на крыше, в росте крыши и в разных мигах покоя; босс
-- проигрывает всё, что делает на крыше: сон, пробуждение, стойку, засыпание, дела и рык победы — только у кого есть бой D139. Крыло — его выпуклая оболочка из
-- assets/models/<босс>.rig.json (у мягкой кожи — куски меша из solid.json, по долям суставов), часть соседа — повёрнутая коробка: обе не меньше настоящих, поэтому «не касается» — с запасом.
-- Зазор — по лучшей разделяющей оси из набора направлений: настоящий не меньше. Печатает самый малый зазор каждого клипа.
-- Новый босс — строка в WINGED: крылья или что ещё у него ходит в стороны (у Йети — руки, голова с рогами и ноги). Масштаб и место — как у Services/RoofBossService.
-- Источники — Shared/RoofBossRules, Shared/RoofSlots, Shared/BossClips, скелеты боссов и монстров, Config/MuseumSet, rig.json.
-- Запуск из корня репозитория: lune run scripts/lune/check_roof_wings.luau. Ошибка — код 1.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Env = require("./env")
Env.UseSet("X3")
local Shared = "ReplicatedStorage.Shared."
local Vector3, CFrame = Env.roblox.Vector3, Env.roblox.CFrame
local RoofSlots = Env.Require(Shared .. "RoofSlots")
local RoofBossRules = Env.Require(Shared .. "RoofBossRules")
local MonsterSize = Env.Require(Shared .. "MonsterSize")
local CreatureAnim = Env.Require(Shared .. "CreatureAnim")
local CreatureRigs = Env.Require(Shared .. "Config.CreatureRigs")
local BossClips = Env.Require(Shared .. "BossClips")
local Items = Env.Require(Shared .. "Config.Items")
local ItemFactory = Env.Require("ServerScriptService.Server.Util.ItemFactory")
local L = Env.Require(Shared .. "Config.MuseumSet").Layout
local F = L.Size.Floor
local FIGHTS = Env.Require(Shared .. "Config.GameConfig").Throw.Show.BossFight.Bosses

local WINGED = {
	{
		zone = 3, -- не крылатый, но с посохом, плащом и хвостом: соседей не задевает ничем (решение владельца 2026-12-30, D142 п. 18)
		rig = "Boss3RatKing2Rig",
		model = "Boss3RatKing2",
		wings = { "Scepter", "Tassels", "HandL", "ArmLowerL", "ArmLowerR", "Cape2", "CapeL", "CapeR", "Tail2", "Tail3" },
	},
	{
		zone = 10, -- кожа мягкая: перепонка держится за пальцы, плечо и корпус (Boss10Dragon2.solid.json) — считаются сами вершины кусками
		rig = "Boss10Dragon2Rig",
		model = "Boss10Dragon2",
		soft = true,
		wings = {
			"WingArmL",
			"WingForeL",
			"Finger1L",
			"Finger2L",
			"WingArmR",
			"WingForeR",
			"Finger1R",
			"Finger2R",
			"Tail3",
			"Tail4",
			"Club",
		},
	},
	{ zone = 4, rig = "Boss4Sphinx2Rig", model = "Boss4Sphinx2", wings = { "WingL", "WingR", "WingTipL", "WingTipR" } },
	{
		zone = 5,
		rig = "Boss5Yeti2Rig",
		model = "Boss5Yeti2",
		wings = {
			"Head",
			"ArmUpperL",
			"ArmUpperR",
			"ArmLowerL",
			"ArmLowerR",
			"HandL",
			"HandR",
			"FingersL",
			"FingersR",
			"ThumbL",
			"ThumbR",
			"FootL",
			"FootR",
			"TailB",
		},
	},
}
local STEP = 0.1 -- кадры босса, секунд
local MOMENTS = { 0, 1.7, 3.9 } -- миги покоя соседа

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

-- Коробка: середина, три оси, полуразмеры и радиус.
local function boxOf(cf, size): any
	return {
		at = cf.Position,
		axes = { cf.XVector, cf.YVector, cf.ZVector },
		half = { size.X / 2, size.Y / 2, size.Z / 2 },
		radius = size.Magnitude / 2,
	}
end

-- Направления для поиска разделяющей оси: полусфера, 180 штук, поровну.
local AXES = {}
for i = 0, 179 do
	local y = (i + 0.5) / 180
	local r, a = math.sqrt(1 - y * y), i * 2.399963
	table.insert(AXES, Vector3.new(r * math.cos(a), y, r * math.sin(a)))
end

-- Зазор оболочки (точки points в мире, середина at, радиус radius) и коробки b вдоль лучшей оси; минус — оси, которая их
-- разделяет, нет. Осей много, но не все: зазор занижен, «не касается» — всегда правда.
local function gap(hull, b): number
	local d = b.at - hull.at
	local best = d.Magnitude - hull.radius - b.radius
	if hull.soft and best > 12 then
		return best -- у мягкой кожи кусков много: далёкие — по шарам, зазор только занижен
	end
	local function along(n)
		local low, high = math.huge, -math.huge
		for _, p in hull.points do
			local s = p:Dot(n)
			low, high = math.min(low, s), math.max(high, s)
		end
		local c, h = b.at:Dot(n), 0
		for i = 1, 3 do
			h += b.half[i] * math.abs(b.axes[i]:Dot(n))
		end
		best = math.max(best, c - h - high, low - c - h)
	end
	for i = 1, 3 do
		along(b.axes[i])
	end
	if best < 6 then
		for _, n in AXES do
			along(n)
		end
	end
	return best
end

-- Части монстра вида id в росте крыши, его корень — на месте at.
local function monster(id: string, at, moment: number): { any }
	local root = ItemFactory.Create(id, "Legendary", "Roof")
	local rig, k = CreatureRigs[id], root:GetAttribute("RigScale") or 1
	local pose = CreatureAnim.Transforms(rig, 777, moment, "Calm", false, {})
	local frames, motors, parts = { [root] = at }, {}, {}
	for _, d in root:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("Weld") then
			table.insert(motors, d)
		end
	end
	local left = #motors
	while left > 0 do
		local before = left
		for i, m in motors do
			if m and frames[m.Part0] then
				local move = pose[m.Name] or CFrame.identity
				move = CFrame.new(move.Position * k) * (move - move.Position)
				frames[m.Part1] = frames[m.Part0] * m.C0 * move * m.C1:Inverse()
				local box = boxOf(frames[m.Part1], m.Part1.Size)
				box.name = m.Part1.Name
				table.insert(parts, box)
				motors[i] = false
				left -= 1
			end
		end
		assert(left < before, id .. ": сустав без родителя")
	end
	return parts
end

-- Где на крыше стоит босс и во сколько раз он больше скелета.
local function place(rig): (any, number)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, info in rig.Parts do
		lo = lo:Min(info.pivot + info.center - info.size / 2)
		hi = hi:Max(info.pivot + info.center + info.size / 2)
	end
	local from, to = rig.Room.Min, rig.Room.Max
	local k = RoofBossRules.Fit(hi - lo, to - from, rig.Crown, rig.Top)
	return CFrame.new(0, -F, 0) * RoofBossRules.BoxFrame((to - from) * k) * CFrame.new(-(from + to) / 2 * k), k
end

local ids = {}
for id in Items do
	if MonsterSize.Has(id) then
		table.insert(ids, id)
	end
end
table.sort(ids)
check(#ids > 20, ("видов для крыши всего %d"):format(#ids))
local neighbors, count = {}, 0
for _, id in ids do
	local tall = ItemFactory.Create(id, "Legendary", "Roof").Size.Y
	for index = 1, RoofSlots.Count do
		for _, moment in MOMENTS do
			local at = RoofSlots.Frame(RoofSlots.Slot(index), CFrame.identity, tall, 1)
			local parts = monster(id, at, moment)
			table.insert(neighbors, { id = id, index = index, parts = parts })
			count += #parts
		end
	end
end
print(
	("соседей: видов %d, мест %d, мигов %d, частей %d"):format(
		#ids,
		RoofSlots.Count,
		#MOMENTS,
		count
	)
)

for _, spec in WINGED do
	local rig = Env.Require(Shared .. "Config." .. spec.rig)
	local home, k = place(rig)
	print(
		("%s: масштаб %.3f, рост по макушке %.1f, по телу в ширину %.1f"):format(
			spec.rig,
			k,
			rig.Crown * k,
			(rig.Room.Max.X - rig.Room.Min.X) * k
		)
	)
	local parts = serde.decode("json", fs.readFile(("assets/models/%s.rig.json"):format(spec.model))).parts
	local wing = {}
	local solid = if spec.soft
		then serde.decode("json", fs.readFile(("assets/models/%s.solid.json"):format(spec.model))).parts
		else nil
	for _, name in spec.wings do
		check(rig.Parts[name] ~= nil and parts[name] ~= nil, spec.rig .. ": нет части " .. name)
		wing[name] = {}
		if solid then
			continue
		end
		for _, p in parts[name].hull do
			table.insert(wing[name], Vector3.new(p[1], p[2], p[3]) * k)
		end
	end
	-- на крыше у скелета с RoofClips клипы состояний свои
	local function own(name: string): string
		return rig.RoofClips and rig.RoofClips[name] or name
	end
	local clips = { "sleep_idle", own("wake"), own("combat_idle"), own("fall_asleep") }
	if FIGHTS[spec.zone] then
		table.insert(clips, own("victory")) -- рычит на крыше только после боя (Services/RoofBossService)
	end
	for _, deed in rig.Roof do
		table.insert(clips, deed[1])
	end
	-- Оболочка жёсткого крыла в мире.
	local function shell(part: string, joint: any): any
		local points, at, radius = {}, (joint * CFrame.new(rig.Parts[part].center * k)).Position, 0
		for n, p in wing[part] do
			points[n] = joint * p
			radius = math.max(radius, (points[n] - at).Magnitude)
		end
		return { points = points, at = at, radius = radius }
	end
	-- Куски мягкой части в мире: каждая вершина — по долям своих суставов, как у меша с костями.
	local function lumps(mesh: any, joints: any, part: string): { any }
		local out, here = {}, rig.Parts[part].pivot
		for _, piece in mesh.pieces do
			local points, sum = {}, Vector3.zero
			for n, id in piece[2] do
				local v = mesh.v[id + 1]
				local rest, p = here + Vector3.new(v[1], v[2], v[3]), Vector3.zero
				for _, hold in mesh.hold[id + 1] do
					p += (joints[hold[1]] * ((rest - rig.Parts[hold[1]].pivot) * k)) * hold[2]
				end
				points[n] = p
				sum += p
			end
			local at, radius = sum / #points, 0
			for _, p in points do
				radius = math.max(radius, (p - at).Magnitude)
			end
			table.insert(out, { points = points, at = at, radius = radius, soft = true })
		end
		return out
	end
	for _, name in clips do
		local clip = BossClips.Get(rig, name)
		local best, where, reach = math.huge, "", 0
		for i = 0, math.ceil(clip.duration / STEP) do
			local t = math.min(i * STEP, clip.duration)
			local pose = BossClips.At(rig, clip, t)
			local joints = {}
			for _, part in rig.Order do
				local info = rig.Parts[part]
				local up = if info.parent
					then joints[info.parent] * CFrame.new((info.pivot - rig.Parts[info.parent].pivot) * k)
					else home * CFrame.new(info.pivot * k)
				local move = pose[part]
				joints[part] = up * CFrame.new(move.Position * k) * (move - move.Position)
			end
			for part in wing do
				local hulls = if solid then lumps(solid[part], joints, part) else { shell(part, joints[part]) }
				-- кто из соседей вообще близко к части: кусков у мягкой кожи много
				local middle, wide = Vector3.zero, 0
				for _, hull in hulls do
					middle += hull.at / #hulls
				end
				for _, hull in hulls do
					wide = math.max(wide, (hull.at - middle).Magnitude + hull.radius)
				end
				local close = {}
				for _, near in neighbors do
					for _, other in near.parts do
						if (other.at - middle).Magnitude - other.radius - wide < best then
							table.insert(close, { near, other })
						end
					end
				end
				for _, hull in hulls do
					local at, radius = hull.at, hull.radius
					for _, p in hull.points do
						reach = math.max(reach, math.abs(p.X))
					end
					for _, pair in close do
						local near, other = pair[1], pair[2]
						if (other.at - at).Magnitude - other.radius - radius < best then
							local g = gap(hull, other)
							if g < best then
								best = g
								where = ("%s, %.1f с — %s, место %d, %s"):format(
									part,
									t,
									near.id,
									near.index,
									other.name
								)
							end
						end
					end
				end
			end
		end
		print(
			("  %-13s крылья до %.1f от середины, зазор до соседей %.1f (%s)"):format(
				name,
				reach,
				best,
				where
			)
		)
		check(
			best > 0,
			("%s, %s: крыло входит в соседа на %.1f — %s"):format(spec.rig, name, -best, where)
		)
	end
end

print(("Крылья на крыше: проверок %d, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
