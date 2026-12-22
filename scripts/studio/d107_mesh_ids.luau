-- D107: номера и размеры мешей загруженных моделей (Edit, через MCP execute_luau; вставить текст целиком).
-- Только читает: InsertService:LoadAsset каждой модели из MODELS, у деталей — MeshId и Size, модель сразу убирается.
-- MODELS: имя FBX без расширения = ID модели из ответа загрузки Open Cloud (ниже — пример, вепрь и веки пачки 2 D114).
-- Ответ целиком, вместе со строкой sum, передать в scripts/d107_mesh_ids.py: по сумме он ловит ошибку копирования,
-- потом сверяет части и размеры со скелетом и пишет d107_ids.json.

local MODELS = {
	Z5PeppermintBoar = 127546397015708,
	Z5PeppermintBoarStern = 116816758444537,
	D114_Lids_2 = 108040666236689,
}

local InsertService = game:GetService("InsertService")

local names = {}
for name in MODELS do
	table.insert(names, name)
end
table.sort(names)

local out = {}
for _, name in names do
	local model = InsertService:LoadAsset(MODELS[name])
	local rows = {}
	for _, d in model:GetDescendants() do
		if d:IsA("MeshPart") then
			local id = string.match(d.MeshId, "%d+") or "-"
			table.insert(rows, string.format("%s %s %.6f %.6f %.6f", d.Name, id, d.Size.X, d.Size.Y, d.Size.Z))
		end
	end
	model:Destroy()
	table.sort(rows)
	table.insert(out, string.format("model %s %d", name, MODELS[name]))
	table.move(rows, 1, #rows, #out + 1, out)
end

-- контрольная сумма Adler-32 (в Python — zlib.adler32)
local text = table.concat(out, "\n")
local a, b = 1, 0
for i = 1, #text do
	a = (a + string.byte(text, i)) % 65521
	b = (b + a) % 65521
end
return text .. string.format("\nsum %d", b * 65536 + a)
