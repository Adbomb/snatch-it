-- Новый Дракон (D142 п. 18): примерка мягкой кожи и карт в Studio без загрузки (Edit, через MCP execute_luau; вставить текст целиком).
-- Берёт модули MeshFixture.BOSS10_<Часть>, BOSS10MAP_<Карта> и BOSS10_Poses (scripts/blender/bosses2/dragon2_fixture.py) и собирает его так же, как
-- Services/BossService: 36 MeshPart, кости мягкой кожи — по одной на сустав, внутри его части, позы ставятся местом частей. Позы — в ряд от
-- ORIGIN с шагом GAP; SCALE — рост через Model:ScaleTo (проверка, что кожа держится и у уменьшенной или увеличенной копии).
-- Свет: день — зона как есть (перед этим d107_zone_light.luau), гроза — вид боя из Config/BossFightFx.Fight поверх зоны.
-- После проверки: workspace.__Boss10Preview:Destroy() и dragon2_fixture.py --clean. Тени от таких мешей Studio не рисует.
local ORIGIN = CFrame.new(-9, -15.7, -76)
local GAP = 60
local SCALE = 1
local STRENGTH = 1.5 -- сила свечения карт: проба, готовое число — scripts/make_looks.py (GLOW)

local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local Rig = require(game:GetService("ReplicatedStorage").Shared.Config.Boss10Dragon2Rig)
local fixture = game:FindFirstChild("MeshFixture", true)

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

local parts, order = {}, {}
for _, f in fixture:GetChildren() do
	local name = string.match(f.Name, "^BOSS10_(%w+)$")
	if name and name ~= "Poses" and name ~= "Preview" then
		local info = require(f.Info:Clone())
		parts[name] = { folder = f, info = info }
		order[info.Index] = name
	end
end

local function shape(name)
	local folder, info = parts[name].folder, parts[name].info
	local vb, tb, hb =
		load(folder, "Verts", info.Verts), load(folder, "Tris", info.Tris), load(folder, "Hold", info.Hold)
	local mesh = AssetService:CreateEditableMesh()
	local v, nn, uv, bones = {}, {}, {}, {}
	for i = 0, info.nv - 1 do
		local f = function(j)
			return buffer.readf32(vb, i * 32 + j * 4)
		end
		v[i + 1] = mesh:AddVertex(Vector3.new(f(0), f(1), f(2)))
		nn[i + 1] = mesh:AddNormal(Vector3.new(f(3), f(4), f(5)).Unit)
		uv[i + 1] = mesh:AddUV(Vector2.new(f(6), f(7)))
		if info.Soft then
			local ids, shares = {}, {}
			for k = 0, 3 do
				local joint = buffer.readu8(hb, i * 20 + k)
				if joint > 0 then
					if not bones[joint] then
						local at = parts[order[joint]].info.Pivot - (info.Pivot + info.Center)
						bones[joint] =
							mesh:AddBone({ Name = order[joint] .. "Bone", CFrame = CFrame.new(at), Virtual = false })
					end
					table.insert(ids, bones[joint])
					table.insert(shares, buffer.readf32(hb, i * 20 + 4 + k * 4))
				end
			end
			mesh:SetVertexBones(v[i + 1], ids)
			mesh:SetVertexBoneWeights(v[i + 1], shares)
		end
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

local old = workspace:FindFirstChild("__Boss10Preview")
if old then
	old:Destroy()
end
local all = Instance.new("Model")
all.Name, all.Archivable = "__Boss10Preview", false
local looks = {}
local rough, metal = flat(178), flat(0)
for _, f in fixture:GetChildren() do
	local kind = string.match(f.Name, "^BOSS10MAP_(%w+)$")
	if kind then
		local info = require(f.Info:Clone())
		local look = Instance.new("SurfaceAppearance")
		look.ColorMapContent = picture(load(f, "Color", info.Color))
		look.NormalMapContent = picture(load(f, "Normal", info.Normal))
		look.RoughnessMapContent, look.MetalnessMapContent = rough, metal
		look.EmissiveMaskContent = picture(load(f, "Emis", info.Emis))
		look.EmissiveStrength = STRENGTH
		looks[kind] = look
	end
end
local rest = Instance.new("Model")
local names = {}
for _, name in order do
	local info = parts[name].info
	local part = AssetService:CreateMeshPartAsync(
		Content.fromObject(shape(name)),
		{ CollisionFidelity = Enum.CollisionFidelity.Box }
	)
	part.Name, part.Material, part.Anchored = name, Enum.Material.SmoothPlastic, true
	part.DoubleSided = Rig.DoubleSided[name] == true
	part.Color, part.CanCollide, part.CanQuery = Color3.new(1, 1, 1), false, false
	part.CFrame = CFrame.new(info.Pivot + info.Center)
	looks[info.Map]:Clone().Parent = part
	local bone = Instance.new("Bone")
	bone.Name, bone.CFrame = name .. "Bone", CFrame.new(-info.Center)
	bone.Parent = part
	part.Parent = rest
	table.insert(names, name)
	task.wait()
end
local poses = require(fixture.BOSS10_Poses.Info:Clone())
for i, pose in poses do
	local model = rest:Clone()
	model.Name = pose.name
	model:ScaleTo(SCALE)
	local home = ORIGIN * CFrame.new((i - 1) * GAP, 0, 0)
	for k, name in order do
		local j = pose.joints[k]
		model[name].CFrame = home
			* CFrame.new(j.Position * SCALE)
			* j.Rotation
			* CFrame.new(parts[name].info.Center * SCALE)
	end
	-- кожа находит кости соседних частей, только когда все части — одна сборка: в игре их держат Motor6D, здесь — тоже
	for _, name in order do
		if name ~= "Pelvis" then
			local hold = Instance.new("Motor6D")
			hold.Name = "Fix"
			hold.Part0, hold.Part1 = model.Pelvis, model[name]
			hold.C0 = model.Pelvis.CFrame:ToObjectSpace(model[name].CFrame)
			hold.Parent = model[name]
			model[name].Anchored = false
		end
	end
	model.Parent = all
end
rest:Destroy()
all.Parent = workspace
return ("поз %d, частей %d, мягкая: %s"):format(
	#poses,
	#names,
	tostring(all:GetChildren()[1].Torso.HasSkinnedMesh)
)
