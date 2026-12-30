--!nocheck
-- Проверка камеры на крыше музея ×3 (Shared/RoofCamera, D118 п. 9) без Roblox Studio (Lune). На крыше стоят все виды
-- Config/Items (по четыре за раз, в росте крыши, в позе покоя) и по очереди все боссы, у которых есть скелет (поза сна);
-- игрок — в узлах сетки по всей крыше, камера — 12.5 и 24, поворот через 45°, наклон −10, 10 и 25° (плюс — снизу вверх).
-- Камера Roblox — упрощённо: упирается в твёрдую плиту крыши (Platform). Должно быть: игрока не закрывает ни одна
-- непогашенная деталь (своя проверка, не та, что в модуле), камера не под плитой мест, веки гаснут вместе с головой; у
-- набора Old не гаснет ничего. То же у тумбы днём. Плоскость — там же, где MuseumSpace.OnRoofLocal. Внизу, в зале (D125
-- п. 3б): монстр, к которому подошли и смотрят на него, не гаснет, и сбоку тоже (D127 п. 8); зашёл глубже четверти его
-- размера вдоль взгляда, смотрит вдоль бока, спиной, другой этаж — гаснет, как прежде.
-- Масштаб и место босса — как у Services/RoofBossService: Fit по стойке, месту на все позы (Room) и макушке (Crown).
-- Запуск из корня репозитория: lune run scripts/lune/check_roof_camera.luau [k/n]. Без слова — всё сразу (около полутора
-- минут); «1/2» и «2/2» — половины: боссы и виды делятся поровну через одного, вместе половины проверяют ровно то же,
-- что запуск целиком. Ошибка — код 1.

local process = require("@lune/process")

local Env = require("./env")
Env.UseSet("X3")
local Shared = "ReplicatedStorage.Shared."
local Vector3, CFrame = Env.roblox.Vector3, Env.roblox.CFrame
local RoofCamera = Env.Require(Shared .. "RoofCamera")
local MuseumSet = Env.Require(Shared .. "Config.MuseumSet")
local MuseumSpace = Env.Require(Shared .. "MuseumSpace")
local RoofSlots = Env.Require(Shared .. "RoofSlots")
local RoofBossRules = Env.Require(Shared .. "RoofBossRules")
local CreatureAnim = Env.Require(Shared .. "CreatureAnim")
local CreatureRigs = Env.Require(Shared .. "Config.CreatureRigs")
local BossAnim = Env.Require(Shared .. "BossAnim")
local Items = Env.Require(Shared .. "Config.Items")
local T = Env.Require(Shared .. "Config.UITokens").MuseumCamera
local Old = Env.Require(Shared .. "Config.MuseumSets.Old")
local ItemFactory = Env.Require("ServerScriptService.Server.Util.ItemFactory")
local L = MuseumSet.Layout
local R, F = L.Roof, L.Size.Floor
local PAD = R.Top + R.Pad - F
local BOSSES = {
	{ 1, "Boss1DogRig" },
	{ 2, "Boss2TraderRig" },
	{ 3, "Boss3RatKingRig" },
	{ 4, "Boss4SphinxRig" },
	{ 5, "Boss5YetiRig" },
	{ 10, "Boss10DragonRig" },
	{ 101, "Boss1Dog2Rig" }, -- новые модели D142: на крыше им нужно место на все позы (Room)
	{ 102, "Boss2Brute2Rig" }, -- и рост — по макушке (Crown)
	{ 103, "Boss3RatKing2Rig" }, -- а посох — не выше предела (Top)
	{ 104, "Boss4Sphinx2Rig" },
	{ 105, "Boss5Yeti2Rig" }, -- Crown — рога в самом высоком движении
	{ 110, "Boss10Dragon2Rig" },
}
local PART, PARTS = 1, 1 -- какая часть проверки: k из n
if process.args[1] then
	local k, n = string.match(process.args[1], "^(%d+)/(%d+)$")
	PART, PARTS = tonumber(k) or 0, tonumber(n) or 0
	assert(
		PART >= 1 and PART <= PARTS,
		"часть проверки — k/n, например 1/2, а не " .. process.args[1]
	)
end
local function mine(index: number): boolean
	return (index - 1) % PARTS + 1 == PART
end
local ZOOMS, TILTS = { 12.5, 24 }, { -10, 10, 25 }
local STEP = 13 -- сетка мест игрока, стадов
local STAND, HEAD = 3, 4.5 -- корень и фокус камеры над полом

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

check(T.RoofNear == 4 and T.RoofFloor == 0.5 and T.Fade == 0.75 and T.Probe == 0.6, "числа набора X3")
check(Old.Camera.RoofNear == 0, "у набора Old гашение на крыше включено")

-- Точка на отрезке внутри коробки (pad — запас со всех сторон) — своими силами: отрезок обрезается гранями по очереди.
local function covered(part, a, b, pad: number?): boolean
	local cf, h = part.CFrame, part.Size / 2 + Vector3.one * (pad or 0)
	local p, q = cf:PointToObjectSpace(a), cf:PointToObjectSpace(b)
	local from, to = 0, 1
	for _, axis in { "X", "Y", "Z" } do
		local u, w, s = p[axis], q[axis] - p[axis], h[axis]
		for _, side in { 1, -1 } do
			-- side × (u + w t) ≤ s
			local k, free = side * w, s - side * u
			if math.abs(k) < 1e-9 then
				if free < 0 then
					return false
				end
			elseif k > 0 then
				to = math.min(to, free / k)
			else
				from = math.max(from, free / k)
			end
		end
	end
	return from <= to
end

-- Проходит ли отрезок через шар вида: все углы его деталей — внутри шара (проверено в thing), мимо шара — мимо деталей.
local function through(t, a, b): boolean
	local ab, to = b - a, t.center - a
	local len2 = ab:Dot(ab)
	local at = if len2 > 1e-9 then math.clamp(to:Dot(ab) / len2, 0, 1) else 0
	return (to - ab * at).Magnitude <= t.radius
end

local function thing(name: string, parts, center, size)
	local by = {}
	for _, p in parts do
		by[p.key] = p
	end
	local groups = RoofCamera.Groups(parts, function(p)
		return p.up
	end)
	local far, radius = 0, RoofCamera.Radius(size)
	for _, p in parts do
		for i = 0, 7 do
			local corner = Vector3.new(i % 2 - 0.5, i // 2 % 2 - 0.5, i // 4 - 0.5) * p.Size
			far = math.max(far, (p.CFrame:PointToWorldSpace(corner) - center).Magnitude)
		end
	end
	check(
		far <= radius,
		("%s: поза выходит за шар габарита (%.1f из %.1f)"):format(name, far, radius)
	)
	return { center = center, radius = radius, groups = groups, parts = parts, by = by }
end

-- Монстр вида id на месте at в позе покоя; веки закрыты.
local function monster(id: string, at, moment: number)
	local root = ItemFactory.Create(id, "Legendary", "Roof")
	local rig, k = CreatureRigs[id], root:GetAttribute("RigScale") or 1
	local pose = CreatureAnim.Transforms(rig, 777, moment, "Calm", false, {})
	local frames, motors, made = { [root] = at }, {}, {}
	for _, d in root:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("Weld") then
			table.insert(motors, d)
		end
	end
	local parts, left = {}, #motors
	while left > 0 do
		local before = left
		for i, m in motors do
			if m and frames[m.Part0] then
				local move = pose[m.Name] or CFrame.identity
				move = CFrame.new(move.Position * k) * (move - move.Position)
				frames[m.Part1] = frames[m.Part0] * m.C0 * move * m.C1:Inverse()
				local lid = rig.Lids and rig.Lids[m.Name]
				made[m.Part1] = {
					key = m.Name,
					head = lid and lid.part, -- голова века — по скелету вида
					Name = m.Part1.Name,
					up = made[m.Part0],
					CFrame = frames[m.Part1],
					Size = m.Part1.Size,
					Transparency = 0,
				}
				table.insert(parts, made[m.Part1])
				motors[i] = false
				left -= 1
			end
		end
		assert(left < before, id .. ": сустав без родителя")
	end
	table.sort(parts, function(a, b)
		return (a.head == nil and b.head ~= nil) or ((a.head == nil) == (b.head == nil) and a.key < b.key)
	end)
	return thing(id, parts, at.Position, root.Size)
end

local function boss(zone: number, name: string, moment: number)
	local rig = Env.Require(Shared .. "Config." .. name)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	local function grow(at, size)
		lo, hi = lo:Min(at - size / 2), hi:Max(at + size / 2)
	end
	for _, info in rig.Parts do
		grow(info.pivot + info.center, info.size)
	end
	if rig.MembraneMesh then
		grow(rig.MembraneMesh.center, rig.MembraneMesh.size)
	end
	local room = rig.Room
	local k = RoofBossRules.Fit(hi - lo, room and room.Max - room.Min, rig.Crown, rig.Top)
	local size = (hi - lo) * k
	-- у кого есть место на все позы, тот и стоит серединой этого места, а не габарита в покое
	local from, to = if room then room.Min else lo, if room then room.Max else hi
	local home = CFrame.new(0, -F, 0) * RoofBossRules.BoxFrame((to - from) * k) * CFrame.new(-(from + to) / 2 * k)
	local pose = BossAnim.Sample(rig, { state = "Sleep", t = moment, clock = moment, moving = false })
	local joints, parts, made = {}, {}, {}
	local function add(part, joint, center, box, head)
		made[part] = {
			key = part,
			Name = part,
			head = head,
			up = head and made[head],
			CFrame = joint * CFrame.new(center * k),
			Size = box * k,
			Transparency = 0,
		}
		table.insert(parts, made[part])
	end
	for _, part in rig.Order do
		local info = rig.Parts[part]
		local up = if info.parent
			then joints[info.parent] * CFrame.new((info.pivot - rig.Parts[info.parent].pivot) * k)
			else home * CFrame.new(info.pivot * k)
		local move = pose[part] or CFrame.identity
		joints[part] = up * CFrame.new(move.Position * k) * (move - move.Position)
		-- веки и глаза (Lids, EyelidL, EyeL…) — по имени, как в Shared/RoofCamera.Groups
		local lid = string.find(part, "^Eye") or string.find(part, "^Lid")
		add(part, joints[part], info.center, info.size, if lid then info.parent else nil)
	end
	for part, extra in rig.Extras or {} do
		add(part, joints[extra.joint], extra.center, extra.size, if extra.eye then extra.joint else nil)
	end
	if rig.MembraneMesh then
		add("WingMembranes", home, rig.MembraneMesh.center, rig.MembraneMesh.size)
	end
	return thing(name, parts, (home * CFrame.new((lo + hi) / 2 * k)).Position, size)
end

-- Плиты крыши (Platform): камера Roblox об них останавливается.
local slabs = {}
for _, box in L.Shell do
	if box.role == "Platform" then
		table.insert(slabs, { center = (box.lo + box.hi) / 2 - Vector3.new(0, F, 0), half = (box.hi - box.lo) / 2 })
	end
end
check(#slabs == 3, "плит крыши не три")
local function overRoof(at): boolean
	local x = math.abs(at.X)
	return (x > R.Inner and x < R.Outer and at.Z > R.Front and at.Z < R.Back)
		or (x <= R.Inner and at.Z > R.BossFront and at.Z < R.BossBack)
end

local count = {
	views = 0,
	before = 0,
	covered = 0,
	under = 0,
	underBefore = 0,
	faded = 0,
	most = 0,
	old = 0,
	lids = 0,
	plane = 0,
	extra = 0,
}
local function look(things, feet, zoom: number, yaw: number, tilt: number)
	local root, focus = feet + Vector3.new(0, STAND, 0), feet + Vector3.new(0, HEAD, 0)
	local dir = (CFrame.Angles(0, math.rad(yaw), 0) * CFrame.Angles(math.rad(tilt), 0, 0)).LookVector
	local want = focus - dir * zoom
	local near = 1
	for _, s in slabs do
		local on, at = RoofCamera.Crosses(focus - s.center, want - focus, s.half, 0)
		if on then
			near = math.min(near, math.max(at - 0.01, 0))
		end
	end
	local eye = focus + (want - focus) * near
	local hit, plane = RoofCamera.FloorHit(focus, eye, T.RoofFloor), PAD + T.RoofFloor
	if focus.Y > plane and overRoof(eye) and eye.Y < PAD then
		count.underBefore += 1
	end
	-- правило заказчика дословно: точка пересечения с плоскостью над крышей — камера в ней
	if focus.Y > plane and eye.Y < plane then
		local at = (focus.Y - plane) / (focus.Y - eye.Y)
		if MuseumSpace.OnRoofLocal(focus + (eye - focus) * at) then
			count.plane += if hit and math.abs(hit - at) < 1e-3 then 0 else 1
		end
	end
	if hit then
		eye = focus + (eye - focus) * hit
	end
	if focus.Y > plane and overRoof(eye) and eye.Y < PAD then
		count.under += 1
	end
	count.views += 1
	local out, off = {}, {}
	local view = { eye = eye, focus = focus, root = root, pad = T.Probe, near = T.RoofNear }
	for _, t in things do
		RoofCamera.FadeInto(view, t, out)
	end
	view.near = Old.Camera.RoofNear
	for _, t in things do
		RoofCamera.FadeInto(view, t, off)
	end
	count.old += if next(off) then 1 else 0
	local before, after, n = false, false, 0
	local some = next(out) ~= nil
	for _, t in things do
		local on = through(t, eye, focus) or through(t, eye, root)
		if on or some then
			for _, part in t.parts do
				if on and (covered(part, eye, focus) or covered(part, eye, root)) then
					before = true
					after = after or not out[part]
				end
				n += if out[part] then 1 else 0
				if part.head and out[t.by[part.head]] ~= out[part] then
					count.lids += 1
				end
			end
		end
	end
	-- погашено только то, что закрывает (с запасом) или вплотную к камере, — само или в группе с головой
	for _, t in things do
		for _, group in t.groups do
			if out[group[1]] then
				local why = false
				for _, part in group do
					local l, h = part.CFrame:PointToObjectSpace(eye), part.Size / 2
					local gap = (l - l:Max(-h):Min(h)).Magnitude
					why = why
						or gap < T.RoofNear
						or covered(part, eye, focus, T.Probe)
						or covered(part, eye, root, T.Probe)
				end
				count.extra += if why then 0 else 1
			end
		end
	end
	count.before += if before then 1 else 0
	count.covered += if after then 1 else 0
	count.faded += n
	count.most = math.max(count.most, n)
end

local function around(things, feet)
	for _, zoom in ZOOMS do
		for yaw = 0, 315, 45 do
			for _, tilt in TILTS do
				look(things, feet, zoom, yaw, tilt)
			end
		end
	end
end

local ids = {}
for id in Items do
	table.insert(ids, id)
end
table.sort(ids)
local places = {}
for x = -R.Outer + 3, R.Outer - 3, STEP do
	for z = R.Front + 3, R.BossBack - 3, STEP do
		local at = Vector3.new(x, PAD, z)
		if overRoof(at) then
			table.insert(places, at)
		end
	end
end
-- кругов — сколько нужно, чтобы на крыше побывали все виды и все боссы
local rounds = math.max(math.ceil(#ids / RoofSlots.Count), #BOSSES)
local onRoof = {}
for round = 1, rounds do
	if not mine(round) then
		continue
	end
	local first = (round - 1) * RoofSlots.Count + 1
	local moment = round * 1.7
	local spec = BOSSES[(round - 1) % #BOSSES + 1]
	local things = { boss(spec[1], spec[2], moment) }
	table.insert(onRoof, spec[2])
	for i = 1, RoofSlots.Count do
		local id = ids[(first + i - 2) % #ids + 1]
		local tall = ItemFactory.Create(id, "Legendary", "Roof").Size.Y
		table.insert(things, monster(id, RoofSlots.Frame(RoofSlots.Slot(i), CFrame.identity, tall, 1), moment))
	end
	for _, at in places do
		around(things, at)
	end
end
check(#onRoof == (rounds - PART) // PARTS + 1 and rounds >= #BOSSES, "на крыше были не все боссы")
local roof = table.clone(count)

-- у тумбы днём: музей 3, все виды по очереди, игрок — вокруг на земле
local X = RoofSlots.PlinthX(3)
for i, id in ids do
	if not mine(i) then
		continue
	end
	local tall = ItemFactory.Create(id, "Legendary", "Roof").Size.Y
	local things = { monster(id, RoofSlots.Plinth(CFrame.identity, tall, 3), i * 1.3) }
	for _, off in { { 40, 0 }, { -40, 0 }, { 0, 50 }, { 0, -50 }, { 36, -47 }, { -36, -47 } } do
		around(things, Vector3.new(X + off[1], -F, L.Plinth.Stand + off[2]))
	end
end

if PARTS > 1 then
	print(("часть %d из %d: %s"):format(PART, PARTS, table.concat(onRoof, ", ")))
end
print(
	("крыша: видов %d, мест игрока %d; закрыт до гашения — %d, после — %d; камера под плитой: было %d, стало %d; погашено в среднем %.1f, не больше %d"):format(
		roof.views,
		#places,
		roof.before,
		roof.covered,
		roof.underBefore,
		roof.under,
		roof.faded / roof.views,
		roof.most
	)
)
print(
	("тумба: видов %d; закрыт до — %d, после — %d"):format(
		count.views - roof.views,
		count.before - roof.before,
		count.covered - roof.covered
	)
)
check(roof.before > 0 and roof.underBefore > 0, "проверка ничего не ловит")
check(count.covered == 0, ("игрок закрыт непогашенной деталью: %d"):format(count.covered))
check(count.under == 0, ("камера под плитой: %d"):format(count.under))
check(count.plane == 0, ("плоскость не там, где OnRoofLocal: %d"):format(count.plane))
check(count.old == 0, ("у Old что-то погашено: %d"):format(count.old))
check(count.lids == 0, ("веко отдельно от головы: %d"):format(count.lids))

check(count.extra == 0, ("погашено лишнее: %d"):format(count.extra))

-- числа правила: ближе 4 к камере — гаснет и в стороне от взгляда; запас отрезка — 0.6; дальше — нет
do
	local eye, focus = Vector3.zero, Vector3.new(0, 0, -20)
	local function fades(at): boolean
		local part = { Name = "Body", CFrame = CFrame.new(at), Size = Vector3.one * 2, Transparency = 0 }
		local out = {}
		local view =
			{ eye = eye, focus = focus, root = focus - Vector3.new(0, 1.5, 0), pad = T.Probe, near = T.RoofNear }
		RoofCamera.FadeInto(view, { center = at, radius = RoofCamera.Radius(part.Size), groups = { { part } } }, out)
		return out[part] == true
	end
	check(fades(Vector3.new(0, 1 + 3.8, 0)), "деталь в 3.8 от камеры не погашена")
	check(not fades(Vector3.new(0, 1 + 4.2, 0)), "деталь в 4.2 от камеры погашена")
	check(fades(Vector3.new(0, 1 + 0.5, -12)), "деталь в 0.5 от отрезка не погашена")
	check(not fades(Vector3.new(0, 1 + 0.7, -12)), "деталь в 0.7 от отрезка погашена")
	-- «камера → корень»: деталь под взглядом, у самых ног
	check(
		fades(Vector3.new(0, -1 - 1.3 - 0.5, -18)),
		"деталь на отрезке к корню не погашена"
	)
end

-- над двором и за краем крыши правила нет
local over = Vector3.new(R.Inner + 1, PAD + HEAD, 40)
check(
	RoofCamera.FloorHit(over, over + Vector3.new(-30, -20, 0), 0.5) == nil,
	"над двором камеру держит"
)
local edge = Vector3.new(R.Outer - 2, PAD + HEAD, 40)
check(
	RoofCamera.FloorHit(edge, edge + Vector3.new(20, -15, 0), 0.5) == nil,
	"за краем крыши камеру держит"
)
check(
	RoofCamera.FloorHit(Vector3.new(80, 3, 40), Vector3.new(80, 1, 60), 0.5) == nil,
	"внизу, в зале, правило действует"
)

-- монстр в зале, к которому подошли: коробка 8 × 13.5 × 20, лицом к +z и повёрнутая на 90°; игрок и взгляд — в её осях
for _, turn in { 0, 90 } do
	local frame = CFrame.new(40, 7, 60) * CFrame.Angles(0, math.rad(turn), 0)
	local half = Vector3.new(4, 6.75, 10)
	for _, case in
		{
			{ "у края, лицом к монстру", { 0, 9.9 }, { 0, -1 }, true },
			{ "взгляд вниз", { 0, 9.9 }, { 0, -1 }, true, -4 },
			{ "в запасе отрезка", { 0, 10.5 }, { 0, -1 }, true },
			{ "вне коробки", { 0, 10.7 }, { 0, -1 }, false },
			{ "чуть дальше четверти длины", { 0, 5.1 }, { 0, -1 }, true },
			{ "глубже четверти", { 0, 4.9 }, { 0, -1 }, false },
			{ "спиной к монстру", { 0, 9.9 }, { 0, 1 }, false },
			{ "вдоль бока", { 3.9, 0 }, { 0, -1 }, false },
			{ "сбоку: до середины 4 из 5", { 4, 0 }, { -1, 0 }, true },
			{ "сбоку: 2.5 из 4", { 2.5, 0 }, { -1, 0 }, true },
			{ "сбоку: 1.9 из 4", { 1.9, 0 }, { -1, 0 }, false },
			{ "наискосок у угла", { 3.9, 9 }, { -0.4, -0.9 }, true },
			{ "отвесно вниз", { 0, 9.9 }, { 0, 0 }, false, -1 },
			{ "этажом ниже", { 0, 9.9 }, { 0, -1 }, false, 0, -14 },
		} :: { any }
	do
		local at = frame * Vector3.new(case[2][1], case[6] or -3.5, case[2][2])
		local look = frame:VectorToWorldSpace(Vector3.new(case[3][1], case[5] or -0.3, case[3][2])).Unit
		check(
			RoofCamera.Facing(frame, half, at, look, T.Probe) == case[4],
			("в зале, поворот %d, %s: гаснет не так"):format(turn, case[1])
		)
	end
end

print(("Камера на крыше: проверок %d, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
