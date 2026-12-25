--!nocheck
-- Проверка загонов музея ×3 (D123 п. 2) без Roblox Studio (Lune): кто гуляет, а кто стоит на тумбе (Shared/PenRules);
-- поле, бортики и табличка на всех местах не лезут в стены, столбы, пандусы, лестницу на крышу и к соседям; дальности
-- подсказок; прогулка (Shared/PenWalk): все виды, Обычный и Редкий, каждое место — по часу времени, из загона ни разу не
-- вышли, не застряли, идут шагом, а не бегом; игрок рядом, возврат в центр, падение; сам Controllers/CreatureController с
-- подставным миром: первые секунды, вне кадра, вдали, подготовка, начало Судной ночи, обучение, новая постановка; кого
-- выводить при смене формы; музей целиком, собранный настоящим кодом: деталей не больше 450, совпадающих граней нет.
-- Запуск из корня репозитория: lune run scripts/lune/check_pens.luau. Ошибка — код 1.

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local task = require("@lune/task")

local Env = require("./env")
local roblox = Env.roblox
local Vector3, CFrame = roblox.Vector3, roblox.CFrame
Env.UseSet("X3")
local Shared = "ReplicatedStorage.Shared."
local GameConfig = Env.Require(Shared .. "Config.GameConfig")
local Items = Env.Require(Shared .. "Config.Items")
local CreatureRigs = Env.Require(Shared .. "Config.CreatureRigs")
local CreatureAnim = Env.Require(Shared .. "CreatureAnim")
local MonsterSize = Env.Require(Shared .. "MonsterSize")
local PedestalSpace = Env.Require(Shared .. "PedestalSpace")
local PenRules = Env.Require(Shared .. "PenRules")
local PenWalk = Env.Require(Shared .. "PenWalk")
local L = Env.Require(Shared .. "Config.MuseumSet").Layout
local W = GameConfig.MonsterWalk

local EPS = 1e-4
local passed, failed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

local kinds: { string } = {}
for id in Items do
	table.insert(kinds, id)
end
table.sort(kinds)

print("Кто гуляет:")
-- решение владельца (D123): эти Редкие не проходят, на главном месте — только Стрекоза; Бизон (4.95) и Ледяной
-- медведь (4.97) — по тому же правилу
local STAND = {
	Z1DaisywingDragonfly = true,
	Z5LollipopPanther = true,
	Z4SporeWolf = true,
	Z8FrosthornRhino = true,
	Z8FrostmaneBison = true,
	Z8IcespineBear = true,
	Z5PeppermintBoar = true,
	Z8CloudWhale = true,
	Z1Glowpuff = true,
	Z12GeodeBasilisk = true,
}
local standing, least = {}, math.huge
for _, id in kinds do
	for slot, place in L.Places do
		local center = place.zone == "Center"
		check(PenRules.Walks(slot, id, "Common"), ("Обычный %s стоит на месте %d"):format(id, slot))
		local common = PenRules.Radius(PenRules.Form(place, id, "Common").size.X, id, "Common")
		least = math.min(least, common)
		check(common >= L.Pen.Radius, ("Обычный %s, место %d: радиус %.2f"):format(id, slot, common))
		local want = if center then id ~= "Z1DaisywingDragonfly" else not STAND[id]
		check(
			PenRules.Walks(slot, id, "Rare") == want,
			("Редкий %s, место %d: ждали %s"):format(id, slot, tostring(want))
		)
		for _, rarity in { "Epic", "Legendary" } do
			check(not PenRules.Walks(slot, id, rarity), ("%s %s гуляет"):format(rarity, id))
		end
	end
	if not PenRules.Walks(2, id, "Rare") then
		table.insert(standing, ("%s %.2f"):format(id, PenRules.Radius(L.Pen.Field.Rare, id, "Rare")))
	end
end
print("  видов " .. #kinds .. "; Редкие на тумбе (радиус): " .. table.concat(standing, ", "))
print(("  радиус Обычных — не меньше %.2f"):format(least))
check(#standing == 10, "Редких на тумбе не 10, а " .. #standing)
check(
	not PenRules.Drops("Epic") and PenRules.Drops("Common") and PenRules.Drops("Rare"),
	"кто падает на место"
)

print("Места:")
local SMALL = "Z3BonsaiCrab" -- гуляет и Обычным, и Редким на любом месте
local function overlaps(aLo, aHi, bLo, bHi): boolean
	return aLo.X < bHi.X - EPS
		and bLo.X < aHi.X - EPS
		and aLo.Y < bHi.Y - EPS
		and bLo.Y < aHi.Y - EPS
		and aLo.Z < bHi.Z - EPS
		and bLo.Z < aHi.Z - EPS
end
local solid = {}
for i, box in L.Shell do
	table.insert(solid, { name = ("%s %d"):format(box.role, i), lo = box.lo, hi = box.hi })
end
for i, ramp in L.Ramps do
	local half = L.Ramp.Size / 2
	table.insert(solid, { name = "пандус " .. i, lo = ramp.center - half, hi = ramp.center + half })
end
local ladder = L.RoofAccess.Ladder
local half = Vector3.new(ladder.Width / 2, 0, 0)
table.insert(solid, {
	name = "лестница на крышу",
	lo = ladder.Foot:Min(ladder.Head) - half,
	hi = ladder.Foot:Max(ladder.Head) + half,
})
for i, at in L.Planters do
	local r = 1.4 * L.MeshScale.Planter
	table.insert(solid, { name = "кадка " .. i, lo = at - Vector3.new(r, 0, r), hi = at + Vector3.new(r, 4, r) })
end
local gapCommon, gapRare = math.huge, math.huge
for _, rarity in { "Common", "Rare" } do
	local boxes = {}
	local tall = GameConfig.MonsterSize.Height[rarity]
	for slot, place in L.Places do
		local name = ("%s, место %d"):format(rarity, slot)
		local center = place.zone == "Center"
		local form = PenRules.Form(place, SMALL, rarity)
		local field = if rarity == "Common" then (if center then 30 else 24) else (if center then 42 else 33)
		check(form.pen and form.size.X == field and form.size.Z == field, name .. ": поле не " .. field)
		check(form.size.Y <= 0.5, name .. ": пол выше 0.5")
		check(
			form.size.Y <= Env.Require(Shared .. "Config.UITokens").MuseumCamera.FloorTolerance,
			name .. ": пол гаснет"
		)
		check(form.plaqueSize == L.LecternBy.Common.Size, name .. ": табличка не как у Обычного")
		-- всё, что стоит на месте: пол, бортики, табличка; выше — место монстра
		local lo, hi = Vector3.new(-field / 2, 0, -field / 2), Vector3.new(field / 2, tall, field / 2)
		for _, rim in PenRules.Rims(form.size) do
			local thick = math.min(rim.size.X, rim.size.Z)
			check(
				math.abs(thick - 0.6) < EPS and math.abs(rim.size.Y - 1.1) < EPS,
				name .. ": бортик не 0.6 × 1.1"
			)
			lo, hi = lo:Min(rim.at - rim.size / 2), hi:Max(rim.at + rim.size / 2)
		end
		for _, y in { -1, 1 } do
			for _, z in { -1, 1 } do
				local corner = (form.plaque * CFrame.new(0, form.plaqueSize.Y / 2 * y, form.plaqueSize.Z / 2 * z)).Position
				lo, hi = lo:Min(corner), hi:Max(corner)
				check(
					corner.Z < -field / 2 + L.Pen.Gap,
					name .. ": табличка достаёт до монстра"
				)
			end
		end
		check(
			math.abs(form.plaque.LookVector.Y - math.sin(math.rad(45))) < EPS,
			name .. ": наклон таблички не 45"
		)
		local base = CFrame.lookAt(place.center, place.center + place.face)
		local a, b = base * lo, base * hi
		boxes[slot] = { lo = a:Min(b) + Vector3.new(0, 0.05, 0), hi = a:Max(b) }
		for _, thing in solid do
			check(
				not overlaps(boxes[slot].lo, boxes[slot].hi, thing.lo, thing.hi),
				name .. ": загон в " .. thing.name
			)
		end
		if center then
			check(boxes[slot].hi.X <= L.Central.Step / 2, name .. ": загон шире ступени")
		end
	end
	for i = 1, #boxes do
		for k = i + 1, #boxes do
			check(
				not overlaps(boxes[i].lo, boxes[i].hi, boxes[k].lo, boxes[k].hi),
				("%s: места %d и %d пересекаются"):format(rarity, i, k)
			)
			if math.abs(boxes[i].lo.Y - boxes[k].lo.Y) < 1 then
				local gap = (boxes[i].lo:Max(boxes[k].lo) - boxes[i].hi:Min(boxes[k].hi)) * Vector3.new(1, 0, 1)
				local far = math.max(gap.X, gap.Z)
				if rarity == "Common" then
					gapCommon = math.min(gapCommon, far)
				else
					gapRare = math.min(gapRare, far)
				end
			end
		end
	end
end
print(
	("  между соседними загонами: Обычные — %.1f, Редкие — %.1f"):format(
		gapCommon,
		gapRare
	)
)

print("Подсказки:")
local steal, show = GameConfig.Theft.Distance, GameConfig.Museum.DisplayDistance
for _, want in
	{
		-- место, вид, редкость, «Украсть», «Заменить»
		{ 2, SMALL, "Common", 14, 18 },
		{ 2, SMALL, "Rare", 16.25, 22.5 },
		{ 2, "Z1Glowpuff", "Rare", 16.25, 15.75 },
		{ 2, SMALL, "Epic", 23, 22.5 },
		{ 1, SMALL, "Common", 27.5, 21 },
		{ 1, SMALL, "Rare", 27.5, 27 },
		{ 1, "Z1Glowpuff", "Rare", 27.5, 27 },
	}
do
	local form = PenRules.Form(L.Places[want[1]], want[2], want[3])
	check(
		math.abs(steal + form.reach - want[4]) < EPS and math.abs(show + form.replace - want[5]) < EPS,
		("место %d, %s %s: «Украсть» %.2f, «Заменить» %.2f"):format(
			want[1],
			want[2],
			want[3],
			steal + form.reach,
			show + form.replace
		)
	)
end
local empty = PenRules.Form(L.Places[2])
check(not empty.pen and empty.size == Vector3.new(15, 2, 15), "пустое место — не тумба 15 × 2")
check(show + empty.reach == 13.5, "«Выставить» у пустого места — " .. show + empty.reach)

print("Кого выводить при смене формы:")
local FORMS = {
	empty = empty.size,
	pen = PenRules.Form(L.Places[2], SMALL, "Common").size,
	wide = PenRules.Form(L.Places[2], SMALL, "Rare").size,
	rare = PenRules.Form(L.Places[2], "Z1Glowpuff", "Rare").size,
	epic = PenRules.Form(L.Places[2], SMALL, "Epic").size,
}
for from, before in FORMS do
	for to, size in FORMS do
		local low = to == "pen" or to == "wide"
		local grew = size.Y > before.Y or size.X > before.X
		local top = PedestalSpace.Due(before, size)
		check(
			(top ~= nil) == (grew and not low),
			("%s → %s: выводить — %s"):format(from, to, tostring(top))
		)
		if top and (from == "pen" or from == "wide") then
			for _, legs in { 2.2, 3, 4.8 } do
				for _, x in { 0, size.X / 2 - 0.1, size.X / 2 + 0.9 } do
					local at = Vector3.new(x, before.Y + legs, 0)
					check(
						PedestalSpace.Inside(size, at, legs, top),
						("%s → %s: стоявший в загоне не найден"):format(from, to)
					)
				end
				local aside = Vector3.new(size.X / 2 + 1.1, before.Y + legs, 0)
				check(
					not PedestalSpace.Inside(size, aside, legs, top),
					("%s → %s: стоящий сбоку — внутри"):format(from, to)
				)
			end
		end
	end
end

print("Прогулка:")
local HOUR, DT = 3600, 0.1 -- шаг — реже, чем обновляет игра (GameConfig.MonsterLife.Slowest)
local walks, slowest, fastest, share = 0, math.huge, 0, 0
local started = os.clock()
for index, id in kinds do
	local clip = CreatureRigs[id].ClipSpeed
	for _, rarity in { "Common", "Rare" } do
		local size, scale = MonsterSize.Size(id, rarity, "Pedestal"), MonsterSize.Scale(id, rarity, "Pedestal")
		local pace = clip.walk * W.Pace
		local gait = CreatureAnim.NewGait(index)
		gait.scale = scale
		CreatureAnim.StepGait(gait, CreatureRigs[id], "Wander", true, pace, 1)
		check(
			gait.weight.walk == 1 and math.abs(gait.rate.walk - W.Pace) < EPS,
			("%s %s: на ходу не шаг ×%.1f"):format(id, rarity, W.Pace)
		)
		slowest, fastest = math.min(slowest, pace * scale), math.max(fastest, pace * scale)
		for slot, place in L.Places do
			if not PenRules.Walks(slot, id, rarity) then
				continue
			end
			local field = PenRules.Form(place, id, rarity).size.X
			local radius = PenRules.Radius(field, id, rarity)
			local seed = index * 7919 + slot * 104729
			local walk = PenWalk.New(seed, radius, clip.walk, scale, math.max(size.X, size.Z), rarity)
			local inner = field / 2 - L.Pen.Rim.Width + L.Pen.Rim.Out -- до бортика
			local out, idle, longest, moving, path, turn = 0, 0, 0, 0, 0, 0
			for n = 1, HOUR / DT do
				local x, z, yaw = walk.x, walk.z, walk.yaw
				PenWalk.Step(walk, DT, false, nil)
				turn = math.max(turn, math.abs(walk.yaw - yaw) / DT)
				local dx, dz = walk.x - x, walk.z - z
				if dx == 0 and dz == 0 then
					idle += DT
					longest = math.max(longest, idle)
				else
					idle = 0
					moving += 1
					path = math.max(path, math.sqrt(dx * dx + dz * dz) / DT)
				end
				if walk.x * walk.x + walk.z * walk.z > (radius + EPS) ^ 2 then
					out += 1
				elseif n % 5 == 0 then
					local c, s = math.abs(math.cos(walk.yaw)), math.abs(math.sin(walk.yaw))
					local ex, ez = (c * size.X + s * size.Z) / 2, (s * size.X + c * size.Z) / 2
					if math.max(math.abs(walk.x) + ex, math.abs(walk.z) + ez) > inner then
						out += 1
					end
				end
			end
			walks += 1
			share += moving * DT / HOUR
			local name = ("%s %s, место %d"):format(id, rarity, slot)
			check(out == 0, name .. ": вышел из загона, кадров " .. out)
			-- самая долгая остановка: 7 с, осмотрелся и развернулся
			check(longest < W.Rest[2] + 3, ("%s: простоял %.1f с"):format(name, longest))
			check(path <= pace * scale + EPS, name .. ": быстрее своего шага")
			local most = if rarity == "Common" then 150 else 75
			check(math.abs(math.deg(turn) - most) < 1e-3, ("%s: поворот %.1f°/с"):format(name, math.deg(turn)))
		end
	end
end
print(
	("  прогулок по часу %d, скорость %.1f–%.1f ст/с, в пути %.0f %% времени, считалось %.0f с"):format(
		walks,
		slowest,
		fastest,
		share / walks * 100,
		os.clock() - started
	)
)

print("Игрок, центр, падение:")
for _, rarity in { "Common", "Rare" } do
	for index, id in kinds do
		if not PenRules.Walks(2, id, rarity) then
			continue
		end
		local size, scale = MonsterSize.Size(id, rarity, "Pedestal"), MonsterSize.Scale(id, rarity, "Pedestal")
		local radius = PenRules.Radius(L.Pen.Field[rarity], id, rarity)
		local length = math.max(size.X, size.Z)
		local walk = PenWalk.New(index, radius, CreatureRigs[id].ClipSpeed.walk, scale, length, rarity)
		local name = id .. " " .. rarity
		local function run(seconds: number, home: boolean, at)
			for _ = 1, seconds / DT do
				PenWalk.Step(walk, DT, home, at)
			end
		end
		run(8, true)
		check(walk.x == 0 and walk.z == 0 and not walk.moving, name .. ": первые 8 с не в центре")
		repeat
			run(DT, false)
		until walk.going and walk.speed > 0
		-- игрок подошёл сбоку: стоит на месте и смотрит на него
		local x, z = walk.x, walk.z
		local at = Vector3.new(x + length / 2 + W.Meet - 0.1, 0, z)
		run(3, false, at)
		local look = PenWalk.Frame(walk, CFrame.new()).LookVector
		check(walk.x == x and walk.z == z and not walk.moving, name .. ": у игрока не остановился")
		check(
			look:Dot(Vector3.new(1, 0, 0)) > math.cos(math.rad(W.Face + 1)),
			name .. ": не повернулся к игроку"
		)
		run(W.Leave - 0.15, false)
		check(not walk.going, name .. ": пошёл раньше секунды")
		run(0.45, false)
		check(walk.going, name .. ": через секунду не пошёл")
		-- подготовка: за её время доходит в центр и встаёт лицом к табличке
		run(20, false)
		run(GameConfig.Time.PreparationLength, true, at)
		local face = PenWalk.Frame(walk, CFrame.new()).LookVector
		check(walk.x == 0 and walk.z == 0 and face.Z < -0.999, name .. ": в подготовку не в центре")
		check(not walk.moving, name .. ": в центре топчется")
		run(30, false)
		PenWalk.Home(walk)
		check(
			PenWalk.Frame(walk, CFrame.new()) == CFrame.new(),
			name .. ": в начале ночи не в центре"
		)
	end
end
local low = math.huge
for t = 0, W.Drop.Seconds - 1e-3, 1e-3 do
	low = math.min(low, PenWalk.Fall(t) or -1)
end
check(PenWalk.Fall(0) == 3 and low >= 0 and PenWalk.Fall(0.35) == nil, "падение: не с 3 за 0.35 с")

print("Контроллер:")
do
	local GameTime = Env.Require(Shared .. "GameTime")
	local time = GameConfig.Time
	-- до подготовки — 100 с: успевает погулять
	local at = GameTime.NextPrepAt(time.Epoch + 1e6) - 100
	GameTime.Now = function()
		return at
	end
	local step
	local quiet = {
		Connect = function()
			return { Disconnect = function() end }
		end,
	}
	local camera = { FieldOfView = 70, ViewportSize = { X = 1920, Y = 1080 } }
	local mine: { [string]: any } = {}
	local body = {
		Position = Vector3.new(0, 500, 0),
		IsA = function()
			return true
		end,
	}
	local me = {
		Character = {
			FindFirstChild = function()
				return body
			end,
		},
		GetAttribute = function(_, name)
			return mine[name]
		end,
	}
	-- монстр: только то, что читает контроллер; writes — сколько раз он двигал корень
	local function monster(id: string, rarity: string, place)
		local attributes: { [string]: any } = { ItemId = id, ItemUid = id .. rarity, Rarity = rarity, Slot = 2 }
		attributes.RigScale = MonsterSize.Scale(id, rarity, "Pedestal")
		local fields = { CFrame = place, Size = MonsterSize.Size(id, rarity, "Pedestal"), Anchored = true }
		local placed = nil
		local m = { writes = 0, fields = fields, attributes = attributes }
		m.root = setmetatable({
			DescendantAdded = quiet,
			IsA = function(_, class)
				return class == "BasePart"
			end,
			IsDescendantOf = function()
				return true
			end,
			GetDescendants = function()
				return {}
			end,
			GetAttribute = function(_, name)
				return attributes[name]
			end,
			GetAttributeChangedSignal = function(_, name)
				assert(name == "WalkFrom", name)
				return {
					Connect = function(_, fn)
						placed = fn
						return { Disconnect = function() end }
					end,
				}
			end,
		}, {
			__index = function(_, key)
				return if key == "Position" then fields.CFrame.Position else fields[key]
			end,
			__newindex = function(_, key, value)
				assert(key == "CFrame", key)
				m.writes += 1
				fields.CFrame = value
			end,
		})
		-- как Util/PartBuilder.Stand на сервере
		function m.stand(cf, field: number?)
			fields.CFrame = cf
			attributes.Walk, attributes.WalkSize = if field then cf else nil, field
			attributes.WalkFrom = if field then at + W.Wait else nil
			if placed then
				placed()
			end
		end
		return m
	end
	local home = CFrame.new(100, 10, 50) * CFrame.Angles(0, 1, 0)
	local crab = monster(SMALL, "Rare", home)
	crab.stand(home, 33)
	local boar = monster("Z5PeppermintBoar", "Rare", CFrame.new(100, 10, 90))
	local file = "src/client/Controllers/CreatureController.luau"
	local services = {
		ReplicatedStorage = Env.services.ReplicatedStorage,
		Players = { LocalPlayer = me },
		RunService = {
			IsStudio = function()
				return false
			end,
			PreSimulation = {
				Connect = function(_, fn)
					step = fn
				end,
			},
		},
	}
	local controller = luau.load(fs.readFile(file), {
		debugName = file,
		environment = setmetatable({
			CFrame = CFrame,
			Vector3 = Vector3,
			Instance = roblox.Instance,
			Enum = roblox.Enum,
			task = task,
			script = Env.services.StarterPlayer.StarterPlayerScripts.Client.Controllers.CreatureController,
			game = {
				GetService = function(_, name)
					return services[name]
				end,
			},
			workspace = {
				CurrentCamera = camera,
				DescendantAdded = quiet,
				GetDescendants = function()
					return { crab.root, boar.root }
				end,
				GetServerTimeNow = function()
					return at
				end,
				GetAttribute = function()
					return nil
				end,
			},
			require = function(target)
				return Env.Require(tostring(target))
			end,
		}, { __index = _G }),
	})()
	controller.Init()
	local function look(from)
		camera.CFrame = CFrame.lookAt(from, home.Position)
	end
	local function away(m): number
		return ((m.fields.CFrame.Position - home.Position) * Vector3.new(1, 0, 1)).Magnitude
	end
	local radius = PenRules.Radius(33, SMALL, "Rare")
	-- кадры seconds; возвращает наибольшее удаление от центра
	local function frames(seconds: number): number
		local far = 0
		for _ = 1, seconds * 60 do
			at += 1 / 60
			step(1 / 60)
			far = math.max(far, away(crab))
		end
		return far
	end
	look(home.Position + Vector3.new(0, 10, 60))
	check(frames(W.Wait - 0.1) == 0, "первые 8 с сошёл с места")
	local far = frames(40)
	check(far > 2 and far <= radius + 1e-3, ("гуляет: отошёл на %.2f из %.2f"):format(far, radius))
	check(boar.writes == 0, "корень стоящего на тумбе двигают")
	local function still(what: string, seconds: number)
		crab.writes = 0
		frames(seconds)
		check(crab.writes == 0, what .. ": корень двигается")
	end
	camera.CFrame = CFrame.lookAt(home.Position + Vector3.new(0, 10, 60), home.Position + Vector3.new(0, 10, 400))
	still("вне кадра", 10)
	look(home.Position + Vector3.new(0, 10, W.Far + 20))
	still("дальше 150", 10)
	look(home.Position + Vector3.new(0, 10, 60))
	-- подготовка в кадре: дошёл в центр и стоит
	at = GameTime.NextPrepAt(at) + 1
	frames(30)
	check(away(crab) == 0, "в подготовку не в центре")
	still("подготовка", 5)
	-- замок снят: 100 с погулял, отвернулись — Судная ночь началась без подготовки в кадре
	at = GameTime.NextDoomAt(at) + time.DoomNightLength + time.DeliveryGrace + 1
	repeat
		frames(1)
	until away(crab) > 2
	camera.CFrame = CFrame.lookAt(home.Position + Vector3.new(0, 10, 60), home.Position + Vector3.new(0, 10, 400))
	at = GameTime.NextDoomAt(at) - 1
	frames(0.5)
	check(away(crab) > 2, "вне кадра ушёл в центр раньше ночи")
	frames(1)
	check(away(crab) == 0, "ночь началась, а он не в центре")
	look(home.Position + Vector3.new(0, 10, 60))
	still("Судная ночь", 20)
	at = GameTime.NextDoomAt(at) - 1000
	-- шаг обучения Earned
	mine.GuideStep = 4
	still("шаг Earned", 20)
	mine.GuideStep = nil
	check(frames(30) > 0, "после замка не гуляет")
	-- украли: у вора корень не трогаем; вернули — снова из центра
	crab.fields.Anchored = false
	still("у вора", 10)
	crab.fields.Anchored = true
	home = CFrame.new(300, 60, 0)
	look(home.Position + Vector3.new(0, 10, 60))
	crab.stand(home, 33)
	check(
		frames(W.Wait - 0.1) == 0 and crab.fields.CFrame == home,
		"поставили заново — не в центре"
	)
	far = frames(40)
	check(far > 2 and far <= radius + 1e-3, "на новом месте не гуляет")
	-- падение: и гуляющий, и стоящий, и вне кадра
	for _, m in { crab, boar } do
		local base = CFrame.new(0, 7, 900)
		m.stand(base, if m == crab then 33 else nil)
		controller.Drop(m.root)
		check(math.abs(m.fields.CFrame.Position.Y - 10) < 1e-3, "падение не с 3 стадов")
		frames(0.4)
		check(m.fields.CFrame:FuzzyEq(base, 1e-3), "после падения не на месте")
		m.writes = 0
		frames(1)
		check(m.writes == 0, "после падения корень двигается")
	end
	-- сервер переставил стоящего посреди падения
	controller.Drop(boar.root)
	frames(0.1)
	local moved = CFrame.new(40, 7, 900) * CFrame.Angles(0, 0.5, 0)
	boar.stand(moved)
	frames(0.4)
	check(
		boar.fields.CFrame:FuzzyEq(moved, 1e-3),
		"переставили посреди падения — не на новом месте"
	)
end

print("Музей целиком:")
local noSignal = {
	Connect = function()
		return { Disconnect = function() end }
	end,
}
for _, name in { "ChildAdded", "ChildRemoved" } do
	roblox.implementProperty("Instance", name, function()
		return noSignal
	end, function() end)
end
for _, name in { "Position", "WorldPosition" } do
	roblox.implementProperty("Attachment", name, function()
		return Vector3.zero
	end, function() end)
end
roblox.implementMethod("Model", "GetPivot", function(model)
	return model.WorldPivot
end)
roblox.implementMethod("Model", "PivotTo", function(model, at)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CFrame = at * model.WorldPivot:Inverse() * part.CFrame
		end
	end
	model.WorldPivot = at
end)
Env.services.AssetService = {
	CreateMeshPartAsync = function()
		return roblox.Instance.new("MeshPart")
	end,
}
local PartBuilder = Env.Require("ServerScriptService.Server.Util.PartBuilder")
local FaceCheck = Env.Require("ServerScriptService.Server.World.FaceCheck")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
for _, fill in { { "Common" }, { "Rare" }, { "Common", "Rare", "Epic" } } do
	local folder = roblox.Instance.new("Folder")
	local plot = PartBuilder.BuildPlot(3, MapLayout.PlotCFrame(3), folder)
	PartBuilder.SetLevel(plot, 10) -- в мире все 20 мест
	local pens = 0
	for slot, showcase in plot.showcases do
		local id, rarity = kinds[slot % #kinds + 1], fill[slot % #fill + 1]
		if #fill == 1 then
			id = SMALL
		end
		PartBuilder.ShowPlace(showcase, id, rarity)
		local form = PenRules.Form(L.Places[slot], id, rarity)
		pens += if form.pen then 1 else 0
		local name = ("место %d, %s"):format(slot, rarity)
		check((showcase.Size - form.size).Magnitude < EPS, name .. ": размер не по форме")
		check(
			showcase.Transparency == (if form.pen then 0 else 1) and showcase.CanCollide,
			name .. ": пол не твёрдый и не виден"
		)
		local rims = 0
		for _, part in showcase.Dress:GetChildren() do
			if part.Name == "Rim" then
				rims += 1
				check(not part.CanCollide and not part.CanQuery, name .. ": бортик твёрдый")
			end
		end
		check(rims == (if form.pen then 4 else 0), name .. ": бортиков " .. rims)
		check((#showcase.Dress:GetChildren() == rims) == form.pen, name .. ": меши тумбы в загоне")
		local foot = PartBuilder.PlaqueAt(showcase)
		check((foot - form.plaque.Position).Magnitude < EPS, name .. ": табличка не по форме")
		-- D125 п. 3в: у загона доска маленькая — доход вдвое крупнее, чем на постаментах
		local rows = if form.pen then { 0.1, 0.42, 0.54, 0.4 } else { 0.1, 0.66, 0.77, 0.2 }
		local title, sub = showcase.Plaque.Text.Title, showcase.Plaque.Text.Sub
		for i, at in { title.Position, title.Size, sub.Position, sub.Size } do
			check(math.abs(at.Y.Scale - rows[i]) < EPS, name .. ": строки таблички не те")
		end
	end
	local count, shots = 0, {}
	for _, part in plot.model:GetDescendants() do
		if part:IsA("BasePart") then
			count += 1
		end
		if part:IsA("Part") then -- части Lune не знают Position — проверке отдаются их снимки (как в dump_museum)
			table.insert(shots, {
				Name = part.Name,
				Parent = part.Parent,
				Shape = part.Shape,
				Transparency = part.Transparency,
				CFrame = part.CFrame,
				Size = part.Size,
				Position = part.CFrame.Position,
				IsA = function(_, class)
					return part:IsA(class)
				end,
			})
		end
	end
	local root = {
		GetDescendants = function()
			return shots
		end,
	}
	local faces = 0
	for _, scan in { FaceCheck.Scan, FaceCheck.ScanAny } do
		local found, groups = scan(root)
		faces += found
		for key, g in groups do
			print(("  грани: %s — %d, %s"):format(key, g.n, tostring(g.example)))
		end
	end
	local what = table.concat(fill, " + ")
	print(
		("  %s: загонов %d, деталей %d, совпадающих граней %d"):format(
			what,
			pens,
			count,
			faces
		)
	)
	check(count <= 450, what .. ": деталей больше 450")
	check(faces == 0, what .. ": совпадающие грани")
end

print(("Проверок %d, ошибок %d"):format(passed + failed, failed))
process.exit(if failed > 0 then 1 else 0)
