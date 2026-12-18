-- D107: показать запечённых существ в Studio без загрузки в Roblox (Edit, через MCP execute_luau; вставить текст целиком).
-- Берёт модули ServerScriptService…MeshFixture.D107_* (scripts/blender/d107/d107_studio_fixture.py), собирает меш
-- EditableMesh и карту EditableImage (свечение: карта светлее там, где emis) и ставит в ряд в workspace.__D107Preview.
-- Над каждым — подпись; модель не сохраняется вместе с местом (Archivable = false) и не переживает перезапуск Studio.
-- После проверки: workspace.__D107Preview:Destroy() и fixture --clean. Роли карт roughness/normal здесь нет — только цвет.

local AssetService = game:GetService("AssetService")
local HEIGHT, GAP = 5, 9 -- студы: рост вида в игре и шаг ряда
local NAMES = {
	Z3BlossomKirin = "Кирин",
	Z3PagodaCeratops = "Цератопс",
	Z4MushroomToad = "Жаба",
	z2_hippo_boss_kind = "Бегемот (не запечён)",
	z2_hippo_boss_stern = "Бегемот (не запечён), суровое",
}
local ORIGIN = CFrame.new(0, 400, 0) -- вдали от карты: освещают только солнце и небо зоны

local EncodingService = game:GetService("EncodingService")

local function load(folder, name, count)
	local s = {}
	for i = 1, count do
		s[i] = require(folder[name .. i]:Clone())
	end
	return EncodingService:Base64Decode(buffer.fromstring(table.concat(s)))
end

local function build(folder)
	local info = require(folder.Info:Clone())
	local n = info.size
	local rgb = load(folder, "Color", info.Color)
	local rgba = buffer.create(n * n * 4)
	for i = 0, n * n - 1 do
		for k = 0, 2 do
			buffer.writeu8(rgba, i * 4 + k, buffer.readu8(rgb, i * 3 + k))
		end
		buffer.writeu8(rgba, i * 4 + 3, 255)
	end
	local image = AssetService:CreateEditableImage({ Size = Vector2.new(n, n) })
	image:WritePixelsBuffer(Vector2.zero, Vector2.new(n, n), rgba)
	local vb, tb = load(folder, "Verts", info.Verts), load(folder, "Tris", info.Tris)
	local mesh = AssetService:CreateEditableMesh()
	local v, nn, uv = {}, {}, {}
	local lo, hi = math.huge, -math.huge
	for i = 0, info.nv - 1 do
		local y = buffer.readf32(vb, i * 32 + 4)
		lo, hi = math.min(lo, y), math.max(hi, y)
	end
	local k = HEIGHT / (hi - lo)
	for i = 0, info.nv - 1 do
		local f = function(j)
			return buffer.readf32(vb, i * 32 + j * 4)
		end
		v[i + 1] = mesh:AddVertex(Vector3.new(f(0), f(1) - lo, f(2)) * k)
		nn[i + 1] = mesh:AddNormal(Vector3.new(f(3), f(4), f(5)).Unit)
		uv[i + 1] = mesh:AddUV(Vector2.new(f(6), f(7)))
	end
	for t = 0, info.nt - 1 do
		local a = buffer.readu16(tb, t * 6) + 1
		local b = buffer.readu16(tb, t * 6 + 2) + 1
		local c = buffer.readu16(tb, t * 6 + 4) + 1
		local face = mesh:AddTriangle(v[a], v[b], v[c])
		mesh:SetFaceNormals(face, { nn[a], nn[b], nn[c] })
		mesh:SetFaceUVs(face, { uv[a], uv[b], uv[c] })
	end
	local part =
		AssetService:CreateMeshPartAsync(Content.fromObject(mesh), { CollisionFidelity = Enum.CollisionFidelity.Box })
	part.Name, part.Material, part.Anchored = folder.Name, Enum.Material.SmoothPlastic, true
	part.TextureContent = Content.fromObject(image)
	return part
end

local old = workspace:FindFirstChild("__D107Preview")
if old then
	old:Destroy()
end
local model = Instance.new("Model")
model.Name = "__D107Preview"
local fixture = game:FindFirstChild("MeshFixture", true)
local list = {}
for _, f in fixture:GetChildren() do
	if string.sub(f.Name, 1, 5) == "D107_" and f:FindFirstChild("Info") then
		table.insert(list, f)
	end
end
table.sort(list, function(a, b)
	return a.Name < b.Name
end)
local out = {}
for i, f in list do
	local part = build(f)
	part.CFrame = ORIGIN * CFrame.new((i - (#list + 1) / 2) * GAP, 0, 0)
	part.Parent = model
	local id = string.sub(f.Name, 6)
	local base = string.gsub(id, "Stern$", "")
	local gui = Instance.new("BillboardGui")
	gui.Size, gui.StudsOffsetWorldSpace = UDim2.fromScale(7, 0.7), Vector3.new(0, HEIGHT + 1.2, 0)
	local text = Instance.new("TextLabel")
	text.Size, text.BackgroundTransparency, text.TextScaled = UDim2.fromScale(1, 1), 1, true
	text.TextColor3, text.TextStrokeTransparency, text.Font = Color3.new(1, 1, 1), 0, Enum.Font.GothamBold
	text.Text = NAMES[id] or ((NAMES[base] or base) .. if base ~= id then ", суровое" else "")
	text.Parent = gui
	gui.Parent = part
	table.insert(out, `{f.Name} {part.Size}`)
	task.wait()
end
local floor = Instance.new("Part")
floor.Name, floor.Anchored, floor.Size = "Floor", true, Vector3.new(GAP * #list + 20, 1, 40)
floor.CFrame, floor.Color, floor.Material =
	ORIGIN * CFrame.new(0, -0.5, 0), Color3.fromHex("C9A0A8"), Enum.Material.SmoothPlastic
floor.Parent = model
model.Archivable = false
model.Parent = workspace
return table.concat(out, "; ")
