-- Новый босс (D142): примерка запечённой модели в Studio без загрузки (Edit, через MCP execute_luau; вставить текст целиком).
-- Берёт модули MeshFixture.BOSS2_<поза>_<Карта> (scripts/blender/bosses2/boss2_fixture.py), собирает по мешу на карту и
-- ставит позы в ряд от ORIGIN с шагом GAP. LIGHT: "day" — свет зоны как есть (перед этим d107_zone_light.luau с
-- ZONE = 1), "storm" — вид ночи боя из Config/BossFightFx.Fight поверх зоны. После проверки: workspace.__Boss2Preview:Destroy(),
-- d107_zone_light.luau с MODE = "off" и boss2_fixture.py --clean. Тени от таких мешей Studio не рисует.
local ORIGIN = CFrame.new(-9, -15.7, -76) -- на полу зоны 1 (бой: SCALE 2.0325, GAP 34)
local GAP = 18
local SCALE = 1

local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")

local function load(folder, name, count)
	local s = {}
	for i = 1, count do
		s[i] = require(folder[name .. i]:Clone())
	end
	return EncodingService:Base64Decode(buffer.fromstring(table.concat(s)))
end

local function picture(rgba)
	local n = math.floor(math.sqrt(buffer.len(rgba) / 4))
	local image = AssetService:CreateEditableImage({ Size = Vector2.new(n, n) })
	image:WritePixelsBuffer(Vector2.zero, Vector2.new(n, n), rgba)
	task.wait()
	return Content.fromObject(image)
end

local function flat(value)
	local rgba = buffer.create(16 * 16 * 4)
	buffer.fill(rgba, 0, value)
	for i = 3, 1023, 4 do
		buffer.writeu8(rgba, i, 255)
	end
	return picture(rgba)
end

local function shape(folder)
	local info = require(folder.Info:Clone())
	local vb, tb = load(folder, "Verts", info.Verts), load(folder, "Tris", info.Tris)
	local mesh = AssetService:CreateEditableMesh()
	local v, nn, uv = {}, {}, {}
	for i = 0, info.nv - 1 do
		local f = function(j)
			return buffer.readf32(vb, i * 32 + j * 4)
		end
		v[i + 1] = mesh:AddVertex(Vector3.new(f(0), f(1), f(2)) * SCALE)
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
	return mesh
end

local fixture = game:FindFirstChild("MeshFixture", true)
local old = workspace:FindFirstChild("__Boss2Preview")
if old then
	old:Destroy()
end
local model = Instance.new("Model")
model.Name, model.Archivable = "__Boss2Preview", false
local looks, poses, list = {}, {}, {}
for _, f in fixture:GetChildren() do
	local pose, kind = string.match(f.Name, "^BOSS2_(%w+)_(%w+)$")
	if pose and f:FindFirstChild("Info") then
		table.insert(list, { folder = f, pose = pose, kind = kind })
	end
end
table.sort(list, function(a, b)
	return a.folder.Name < b.folder.Name
end)
local rough, metal = flat(178), flat(0)
for _, one in list do
	local info = require(one.folder.Info:Clone())
	if info.Color > 0 then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMapContent = picture(load(one.folder, "Color", info.Color))
		look.NormalMapContent = picture(load(one.folder, "Normal", info.Normal))
		look.RoughnessMapContent, look.MetalnessMapContent = rough, metal
		look.EmissiveMaskContent = picture(load(one.folder, "Emis", info.Emis))
		look.EmissiveStrength = 1.5
		looks[one.kind] = look
	end
end
for _, one in list do
	local mesh = shape(one.folder)
	local part =
		AssetService:CreateMeshPartAsync(Content.fromObject(mesh), { CollisionFidelity = Enum.CollisionFidelity.Box })
	part.Name, part.Material, part.Anchored = one.pose .. "_" .. one.kind, Enum.Material.SmoothPlastic, true
	part.Color = Color3.new(1, 1, 1)
	part.CanCollide, part.CanQuery = false, false
	if not table.find(poses, one.pose) then
		table.insert(poses, one.pose)
	end
	part.CFrame = ORIGIN * CFrame.new((table.find(poses, one.pose) - 1) * GAP, 0, 0)
	looks[one.kind]:Clone().Parent = part
	part.Parent = model
	task.wait()
end
model.Parent = workspace
return table.concat(poses, " ") .. " · " .. #model:GetChildren()
