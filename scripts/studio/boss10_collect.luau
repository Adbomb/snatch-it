-- Новый Дракон (D142 п. 18): что пришло из Roblox после загрузки Boss10Dragon2.fbx (Edit, через MCP execute_luau; вставить текст целиком).
-- Вставляет модель MODEL, печатает JSON {часть: {mesh, size, bones}} для assets/models/Boss10Dragon2_import.json — его берёт
-- scripts/bosses2/dragon_ids.py — и убирает её: место не меняется. bones — CFrame костей от своего меша, 12 чисел, пусто — кожа жёсткая.
local MODEL = 115716176482870 -- номер загруженной модели

local HttpService = game:GetService("HttpService")
local model = game:GetObjects("rbxassetid://" .. MODEL)[1]
local out = {}
for _, d in model:GetDescendants() do
	if not d:IsA("MeshPart") then
		continue
	end
	local part = string.match(d.Name, "^Boss10Dragon2%a+_(%w+)$") or d.Name
	local bones = {}
	if d.HasSkinnedMesh then
		for _, b in model:GetDescendants() do
			if b:IsA("Bone") then
				local at = { d.CFrame:ToObjectSpace(b.WorldCFrame):GetComponents() }
				for i, v in at do
					at[i] = math.round(v * 1000) / 1000 -- ответ MCP не длиннее 100 000 знаков
				end
				bones[b.Name] = at
			end
		end
	end
	out[part] = {
		mesh = string.match(d.MeshId, "%d+"),
		size = { d.Size.X, d.Size.Y, d.Size.Z },
		bones = bones,
	}
end
model:Destroy()
return HttpService:JSONEncode(out)
