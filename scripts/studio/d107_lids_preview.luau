-- D114: примерка век до загрузки в Roblox (только Edit). Сам файл в игру не входит: d107_lids_fixture.py кладёт его
-- копию рядом с веками, запуск через MCP execute_luau одной строкой:
--   return require(game.ServerScriptService.Server.Tests.MeshFixture.D107_LidsPreview:Clone())
-- Берёт модули MeshFixture.D107_Lids_<ID> (scripts/blender/d107/d107_lids_fixture.py), собирает вид из его мешей в игре
-- (Config/DevMonsters, ItemFactory) в трёх лицах — обычное, суровое, золотое — и ставит веки из EditableMesh: материал и
-- карта — части, на которой веко, место — как в игре. Каждое лицо снимает с открытым и закрытым глазом (свет двора,
-- графика 21) и пишет яркость века, брови над ним и кожи под глазом и сбоку; «!» — от обеих больше 60 (правило цвета —
-- DESIGN D114 п. 9). Если у вида уже есть веки в игре, меряет и их, и сверяет место и размер пробных.
-- Снимает вид само (CaptureService): окно Studio не активируется, при спящем мониторе кадров нет.
-- Посмотреть глазами: workspace._LidPreview.Show:Invoke("<ID>_Epic", 35, "проба"), потом screen_capture (Edit); без
-- последнего — глаз открыт. Закончить: workspace._LidPreview.Clean:Invoke(), затем fixture --clean.

local RARITIES = { "Common", "Epic", "Legendary" }
-- Глаза по бокам головы: спереди век не видно
local SIDE = { Z1BloomtailPeafowl = true, Z1IslebackSaur = true, Z2CactusHippo = true }
local AT, STEP = Vector3.new(0, 900, 0), 25 -- вдали от карты: светят только солнце и небо двора
local FAR, WIDE, PITCH = 40, 2.6, 4 -- студы до глаза, высота кадра в студах, градусы сверху
local LIMIT = 60

local AssetService = game:GetService("AssetService")
local CaptureService = game:GetService("CaptureService")
local HttpService = game:GetService("HttpService")
local Server = game:GetService("ServerScriptService").Server
local DevMonsters = require(game:GetService("ReplicatedStorage").Shared.Config.DevMonsters:Clone())
local ItemFactory = require(Server.Util.ItemFactory)

local old = workspace:FindFirstChild("_LidPreview")
if old then
	old.Clean:Invoke()
end
local rendering = settings().Rendering
local camera = workspace.CurrentCamera
local before = { rendering.EditQualityLevel, camera.CameraType, camera.FieldOfView, camera.CFrame }
rendering.EditQualityLevel = Enum.QualityLevel.Level21
camera.CameraType = Enum.CameraType.Scriptable

local folder = Instance.new("Folder")
folder.Name, folder.Archivable = "_LidPreview", false
folder.Parent = workspace
local sun = game:GetService("Lighting"):GetSunDirection()
local front = (sun * Vector3.new(1, 0, 1)).Unit -- монстр смотрит на солнце, ряд — поперёк: тени на соседей не падают
local faces = {}

local function vec(t)
	return Vector3.new(t[1], t[2], t[3])
end

-- Меши частей и век вида; не загрузился — ошибка, а не монстр без головы
local function loadMeshes(id, rig)
	local meshes, left, failed = {}, 0, nil
	for _, list in { rig.Parts, rig.Lids or {} } do
		for name, spec in list do
			left += 1
			task.spawn(function()
				local ok, mesh = pcall(ItemFactory.LoadCreaturePart, id, name, spec.mesh)
				meshes[name] = if ok then mesh else nil
				failed = if meshes[name] then failed else name
				left -= 1
			end)
		end
	end
	while left > 0 do
		task.wait()
	end
	assert(not failed, `{id}: не загрузилась часть {failed}`)
	return meshes
end

-- Пробное веко на части d.part: та же точка и те же оси, что у buildCreature
local function addLid(root, name, d)
	local on = root:FindFirstChild(d.part)
	local mesh, t = AssetService:CreateEditableMesh(), d.t
	for i = 1, #t, 15 do
		local p, v, u = {}, {}, {}
		for c = 1, 3 do
			local o = i + (c - 1) * 5
			p[c] = Vector3.new(t[o], t[o + 1], t[o + 2])
			v[c], u[c] = mesh:AddVertex(p[c]), mesh:AddUV(Vector2.new(t[o + 3], t[o + 4]))
		end
		local n = mesh:AddNormal((p[2] - p[1]):Cross(p[3] - p[1]).Unit)
		local face = mesh:AddTriangle(v[1], v[2], v[3])
		mesh:SetFaceUVs(face, u)
		mesh:SetFaceNormals(face, { n, n, n })
	end
	local lid = AssetService:CreateMeshPartAsync(Content.fromObject(mesh))
	lid.Name, lid.Material, lid.Color = name, on.Material, on.Color
	lid.Transparency, lid.CastShadow, lid.CanCollide, lid.Massless = 1, false, false, true
	local look = on:FindFirstChildOfClass("SurfaceAppearance")
	if look then
		look:Clone().Parent = lid
	end
	local weld = Instance.new("Weld")
	weld.Part0, weld.Part1 = on, lid
	weld.C0, weld.C1 = on:FindFirstChildOfClass("Motor6D").C1, CFrame.new(-vec(d.center))
	weld.Parent = lid
	lid.CFrame = on.CFrame * weld.C0 * weld.C1:Inverse()
	lid.Parent = root
	return lid
end

local function addFace(uid, rarity, data, index)
	local id = DevMonsters.Species[uid][rarity]
	local rig = DevMonsters.Rigs[id]
	local root = Instance.new("Part")
	root.Name, root.Size, root.Transparency, root.Anchored = `{uid}_{rarity}`, rig.Size, 1, true
	ItemFactory.BuildCreature(root, rig, loadMeshes(id, rig), 1)
	ItemFactory.DressRarity(root, id, rarity)
	local sets = { ["проба"] = {}, ["игра"] = {} }
	for name, d in data[id] do
		sets["проба"][name] = addLid(root, name, d)
	end
	for name in rig.Lids or {} do
		for _, c in root:GetChildren() do
			if c.Name == name and c ~= sets["проба"][name] then
				sets["игра"][name] = c
			end
		end
	end
	root.Parent = folder
	-- лицом к солнцу: лицо смотрит поперёк линии глаз
	local function side(letter)
		return root.CFrame:PointToObjectSpace(sets["проба"]["Lid" .. letter].Position)
	end
	local line = side("L") - side("R")
	local look = Vector3.new(line.Z, 0, -line.X).Unit
	look = if look.Z > 0 then -look else look
	root.CFrame = CFrame.lookAlong(AT + front:Cross(Vector3.yAxis) * STEP * index, front)
		* CFrame.lookAlong(Vector3.zero, look):Inverse()
	faces[root.Name] = { uid = uid, sets = sets, root = root }
	return faces[root.Name]
end

-- set — чьи веки закрыты («проба» или «игра»), пусто — глаз открыт
local function show(key, yaw, set)
	local f = faces[key]
	local mid, n = Vector3.zero, 0
	for name, lids in f.sets do
		for _, lid in lids do
			lid.Transparency = if name == set then 0 else 1
		end
	end
	for _, lid in f.sets["проба"] do
		mid, n = mid + lid.Position, n + 1
	end
	mid /= n
	local dir = CFrame.lookAlong(Vector3.zero, front)
		* CFrame.Angles(0, math.rad(yaw), 0)
		* CFrame.Angles(math.rad(PITCH), 0, 0)
	camera.FieldOfView = 2 * math.deg(math.atan(WIDE / 2 / FAR))
	camera.CFrame = CFrame.lookAt(mid + dir.LookVector * FAR, mid)
	camera.Focus = CFrame.new(mid)
end

-- Снимок вида → функция «яркость и цвет пикселя x, y»
local function capture()
	local uri
	CaptureService:CaptureScreenshot(function(id)
		uri = id
	end)
	local t0 = os.clock()
	while not uri do
		assert(os.clock() - t0 < 10, "нет кадра: Studio не рисует (спит монитор?)")
		task.wait()
	end
	local image = AssetService:CreateEditableImageAsync(Content.fromUri(uri))
	local w, h = image.Size.X, image.Size.Y
	local data = image:ReadPixelsBuffer(Vector2.zero, image.Size)
	image:Destroy()
	return function(x, y)
		if x < 0 or y < 0 or x >= w or y >= h then
			return nil
		end
		local i = (y * w + x) * 4
		return buffer.readu8(data, i), buffer.readu8(data, i + 1), buffer.readu8(data, i + 2)
	end
end

-- Кадр после того, как вид устоялся: карты нового лица догружаются несколько секунд, и недогруженная шкура в разнице
-- «открыт — закрыт» сходит за веко (вепрь, суровое спереди: 133 вместо 58)
local function settled()
	local size = camera.ViewportSize
	local last = capture()
	for _ = 1, 20 do
		task.wait(0.4)
		local now, moved = capture(), 0
		for y = 0, size.Y - 1, 4 do
			for x = size.X // 2 - size.Y // 2, size.X // 2 + size.Y // 2, 4 do
				local r, g, b = last(x, y)
				local r2, g2, b2 = now(x, y)
				if r and r2 and math.max(math.abs(r - r2), math.abs(g - g2), math.abs(b - b2)) > 6 then
					moved += 1
				end
			end
		end
		if moved < 10 then
			return now
		end
		last = now
	end
	error("вид не устоялся за 20 кадров")
end

local function luma(pixel, x, y)
	local r, g, b = pixel(x, y)
	return if r then 0.299 * r + 0.587 * g + 0.114 * b else nil
end

local function percentile(list, p)
	table.sort(list)
	return list[math.max(1, math.ceil(#list * p / 100))]
end

-- Яркость у одного века: open, shut — кадры с открытым и закрытым глазом; пиксели века — те, что изменились
local function measure(lid, open, shut)
	local k = camera.ViewportSize.Y / 625 -- отступы подобраны на виде высотой 625
	local x0, y0, x1, y1 = math.huge, math.huge, -math.huge, -math.huge
	for i = 0, 7 do
		local corner = Vector3.new(i % 2 - 0.5, i // 2 % 2 - 0.5, i // 4 - 0.5) * lid.Size
		local p = camera:WorldToViewportPoint(lid.CFrame * corner)
		x0, y0, x1, y1 = math.min(x0, p.X), math.min(y0, p.Y), math.max(x1, p.X), math.max(y1, p.Y)
	end
	local xs, ys, light, top, low = {}, {}, {}, {}, {}
	for y = math.floor(y0) - 4, math.ceil(y1) + 4 do
		for x = math.floor(x0) - 4, math.ceil(x1) + 4 do
			local r, g, b = open(x, y)
			local r2, g2, b2 = shut(x, y)
			if r and r2 and math.max(math.abs(r - r2), math.abs(g - g2), math.abs(b - b2)) > 12 then
				table.insert(xs, x)
				table.insert(ys, y)
				table.insert(light, luma(shut, x, y))
				top[x], low[x] = math.min(top[x] or y, y), math.max(low[x] or y, y)
			end
		end
	end
	if #light < 400 * k * k then
		return nil -- с этой стороны веко не видно
	end
	local function skin(x, y) -- не небо
		local r, g, b = shut(x, y)
		return if r and math.max(math.abs(r - 75), math.abs(g - 125), math.abs(b - 255)) >= 45
			then luma(shut, x, y)
			else nil
	end
	local lash = percentile(table.clone(light), 3)
	local edge = lash + (percentile(table.clone(light), 90) - lash) * 0.45
	local lidOnly, brow, under, beside = {}, {}, {}, {}
	for _, v in light do
		if v > edge then
			table.insert(lidOnly, v)
		end
	end
	local cx, cy = percentile(table.clone(xs), 50), percentile(table.clone(ys), 50)
	for x = cx - math.round(16 * k), cx + math.round(16 * k), 2 do
		if top[x] then
			for y = top[x] - math.round(13 * k), top[x] - math.round(5 * k) do
				table.insert(brow, luma(shut, x, y))
			end
			for y = low[x] + math.round(16 * k), low[x] + math.round(33 * k) do
				table.insert(under, skin(x, y))
			end
		end
	end
	local right = cx > camera.ViewportSize.X / 2
	local out = percentile(table.clone(xs), if right then 98 else 2)
	for y = cy - math.round(10 * k), cy + math.round(10 * k), 2 do
		for d = math.round(16 * k), math.round(33 * k) do
			table.insert(beside, skin(out + (if right then d else -d), y))
		end
	end
	return { percentile(lidOnly, 50), percentile(brow, 50), percentile(under, 50), percentile(beside, 50) }
end

local show_, clean = Instance.new("BindableFunction"), Instance.new("BindableFunction")
show_.Name, clean.Name = "Show", "Clean"
show_.OnInvoke = show
clean.OnInvoke = function()
	folder:Destroy()
	rendering.EditQualityLevel, camera.CameraType, camera.FieldOfView, camera.CFrame = table.unpack(before)
end
show_.Parent, clean.Parent = folder, folder

local report, index = {}, 0
local function num(v)
	return if v then string.format("%.0f", v) else "–"
end
for _, module in Server.Tests.MeshFixture:GetChildren() do
	local uid = string.match(module.Name, "^D107_Lids_(.+)$")
	if not uid then
		continue
	end
	local data = HttpService:JSONDecode(require(module:Clone()))
	for _, rarity in RARITIES do
		index += 1
		local f = addFace(uid, rarity, data, index)
		local names, apart, resized = {}, 0, 0
		for name, lid in f.sets["проба"] do
			table.insert(names, name)
			local game_ = f.sets["игра"][name]
			if game_ then
				apart = math.max(apart, (lid.Position - game_.Position).Magnitude)
				resized = math.max(resized, (lid.Size - game_.Size).Magnitude)
			end
		end
		table.sort(names)
		local live = next(f.sets["игра"]) ~= nil
		for i, yaw in if SIDE[uid] then { 35, 65 } else { 0, 35 } do
			show(f.root.Name, yaw)
			task.wait(if i == 1 then 1.5 else 0.5)
			local open = settled()
			for _, set in if live then { "проба", "игра" } else { "проба" } do
				show(f.root.Name, yaw, set)
				task.wait(0.3)
				local shut = settled()
				local row = {}
				for _, name in names do
					local m = measure(f.sets[set][name], open, shut)
					if m then
						local far = math.min(math.abs(m[1] - (m[3] or 999)), math.abs(m[1] - (m[4] or 999))) > LIMIT
						table.insert(
							row,
							`{name} веко {num(m[1])}{if far then "!" else ""} бровь {num(m[2])} под {num(
								m[3]
							)} сбоку {num(m[4])}`
						)
					else
						table.insert(row, `{name} не видно`)
					end
				end
				table.insert(report, `{f.root.Name} {yaw}° {set}: {table.concat(row, " | ")}`)
			end
		end
		if live then
			table.insert(
				report,
				string.format(
					"%s: проба и игра — место %.4f, размер %.4f студа",
					f.root.Name,
					apart,
					resized
				)
			)
		end
	end
end
return if index > 0 then table.concat(report, "\n") else "нет модулей D107_Lids_* (d107_lids_fixture.py)"
