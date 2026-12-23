-- D107: показать запечённых существ в Studio без загрузки в Roblox (Edit, через MCP execute_luau; вставить текст целиком).
-- Берёт модули ServerScriptService…MeshFixture.D107_* (scripts/blender/d107/d107_studio_fixture.py), собирает меш
-- EditableMesh и карты EditableImage (цвет, рельеф, шероховатость, свечение) и ставит в ряд в workspace.__D107Preview.
-- Над каждым — подпись; модель не сохраняется вместе с местом (Archivable = false) и не переживает перезапуск Studio.
-- Пол и место по умолчанию — только для замеров, владельцу не показывать (2026-12-23): на показ — ORIGIN на полу настоящей
-- зоны, без Floor, со светом d107_zone_light.luau.
-- После проверки: workspace.__D107Preview:Destroy() и fixture --clean. GAIN — множитель яркости (1 — карта как есть). Чего показ не умеет: тени от таких мешей и свечение не рисуются; в окне Edit
-- графика 1 (settings().Rendering.EditQualityLevel) — сравнивать на 21, потом вернуть 1.

local AssetService = game:GetService("AssetService")
local HEIGHT, GAP = 5, 9 -- студы: рост вида в игре и шаг ряда
local NAMES = {
	Z3BlossomKirin = "Кирин",
	Z3PagodaCeratops = "Цератопс",
	Z4MushroomToad = "Жаба",
	Z2CactusHippo = "Бегемот",
	Z3BonsaiCrab = "Бонсай-краб",
	Z2CactusCockatrice = "Кокатрикс",
}
local GAIN = 1 -- множитель яркости карты цвета (линейный)
local ROUGH = 166 -- шероховатость тела 0.65 (без карты SmoothPlastic даёт белые пятна бликов)
local ORIGIN = CFrame.new(0, 400, 0) -- вдали от карты: освещают только солнце и небо зоны

local EncodingService = game:GetService("EncodingService")

local function load(folder, name, count)
	local s = {}
	for i = 1, count do
		s[i] = require(folder[name .. i]:Clone())
	end
	return EncodingService:Base64Decode(buffer.fromstring(table.concat(s)))
end

local lut = {}
for i = 0, 255 do
	local c = i / 255
	c = if c <= 0.04045 then c / 12.92 else ((c + 0.055) / 1.055) ^ 2.4
	c = math.min(1, c * GAIN)
	c = if c <= 0.0031308 then c * 12.92 else 1.055 * c ^ (1 / 2.4) - 0.055
	lut[i] = math.clamp(math.round(c * 255), 0, 255)
end

-- Картинка n×n: value(i, k) — байт канала k (0–2) пикселя i
local function picture(n, value)
	local rgba = buffer.create(n * n * 4)
	for i = 0, n * n - 1 do
		for k = 0, 2 do
			buffer.writeu8(rgba, i * 4 + k, value(i, k))
		end
		buffer.writeu8(rgba, i * 4 + 3, 255)
	end
	local image = AssetService:CreateEditableImage({ Size = Vector2.new(n, n) })
	image:WritePixelsBuffer(Vector2.zero, Vector2.new(n, n), rgba)
	task.wait()
	return Content.fromObject(image)
end

local function build(folder)
	local info = require(folder.Info:Clone())
	local n = info.size
	local rgb = load(folder, "Color", info.Color)
	local color = picture(n, function(i, k)
		return lut[buffer.readu8(rgb, i * 3 + k)]
	end)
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
	part.Color = Color3.new(1, 1, 1) -- карта SurfaceAppearance умножается на цвет детали: серый по умолчанию её темнит
	part.TextureContent = color
	if info.Normal > 0 then
		local normal, emis = load(folder, "Normal", info.Normal), load(folder, "Emis", info.Emis)
		local look = Instance.new("SurfaceAppearance")
		look.ColorMapContent = color
		look.NormalMapContent = picture(n, function(i, k)
			return buffer.readu8(normal, i * 3 + k)
		end)
		look.RoughnessMapContent = picture(16, function()
			return ROUGH
		end)
		look.MetalnessMapContent = picture(16, function()
			return 0
		end)
		look.EmissiveMaskContent = picture(n, function(i)
			return buffer.readu8(emis, i)
		end)
		look.Parent = part
	end
	return part
end

-- Сфинкса из прошлого показа не трогаем: он собран из деталей босса и стоит рядом для сравнения
local model = workspace:FindFirstChild("__D107Preview") or Instance.new("Model")
model.Name = "__D107Preview"
for _, c in model:GetChildren() do
	if string.sub(c.Name, 1, 5) == "D107_" or c.Name == "Floor" then
		c:Destroy()
	end
end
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
