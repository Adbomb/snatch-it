-- Меши каньонов зон 1–4 (docs/LEVELS_VIDEO_SPEC.md §1.7, §2.7, §3.7, §4.7): id по именам и загрузка шаблонов. Пока
-- меши не загружены (id пустые) — World/Models/Canyon строит Part-версию. Меши делают scripts/blender/canyon_kit.py
-- (стены) и canyon_plants.py (растения), импорт — владелец, привязка — scripts/bind_meshes.py (группа «Каньон»): id и
-- center (центр габарита меша от начала координат, его пишет экспорт Blender) вписываются сюда.
-- Стены: кусок 48 вдоль на ПРАВУЮ сторону (+X), начало — ось трассы на верху пола в середине зоны, −Z — вглубь; левая
-- сторона — тот же меш, повёрнутый на 180° вокруг середины зоны (§1.7). Роль меша — цвет из темы (CanyonThemes): Tone1…
-- Tone3 — тона стены, Holes — дыры, Patches — накладки, Layer — верхний слой с подтёками и кочками. Растения: начало —
-- центр основания, +X — к стене, роль — ключ цвета в p.colors растения. Импорт FBX поворачивает меш на 180° (BUGS.md):
-- поправка FLIP, как у MeshBuilder; проверить на первом импорте.
-- Зависит от AssetService.

local AssetService = game:GetService("AssetService")

export type MeshRef = { id: string, center: Vector3 }

local CanyonMeshes = {}

local function none(): MeshRef
	return { id = "", center = Vector3.zero }
end

-- Стены по зонам: роль → меш (5 + 6 + 5 + 6 = 22 загрузки, §5).
CanyonMeshes.Walls = {
	[1] = { Tone1 = none(), Tone2 = none(), Holes = none(), Patches = none(), Layer = none() },
	[2] = { Tone1 = none(), Tone2 = none(), Tone3 = none(), Patches = none(), Holes = none(), Layer = none() },
	[3] = { Tone1 = none(), Tone2 = none(), Holes = none(), Patches = none(), Layer = none() },
	[4] = { Tone1 = none(), Tone2 = none(), Tone3 = none(), Holes = none(), Patches = none(), Layer = none() },
} :: { [number]: { [string]: MeshRef } }

-- Растения: модель (World/Models/CanyonPlants) → роль → меш. Пусто — Part-силуэт.
CanyonMeshes.Plants = {} :: { [string]: { [string]: MeshRef } }

CanyonMeshes.Flip = CFrame.Angles(0, math.pi, 0)

local function ready(set: { [string]: MeshRef }?): boolean
	if not set or next(set) == nil then
		return false
	end
	for _, ref in set do
		if ref.id == "" then
			return false
		end
	end
	return true
end

-- Все меши стен зоны заданы (тогда — меши и невидимые бруски столкновений).
function CanyonMeshes.WallsReady(index: number): boolean
	return ready(CanyonMeshes.Walls[index])
end

function CanyonMeshes.PlantReady(model: string): boolean
	return ready(CanyonMeshes.Plants[model])
end

local templates: { [string]: MeshPart | false } = {}

-- Шаблон MeshPart по id (грузится один раз; ждёт загрузки). nil — не загрузился (тогда деталь пропускается).
function CanyonMeshes.Template(id: string): MeshPart?
	if id == "" then
		return nil
	end
	local cached = templates[id]
	if cached ~= nil then
		return cached or nil
	end
	local ok, part = pcall(function()
		return AssetService:CreateMeshPartAsync(Content.fromUri(id), {
			CollisionFidelity = Enum.CollisionFidelity.Box,
			RenderFidelity = Enum.RenderFidelity.Automatic,
		})
	end)
	if not ok or not part then
		warn("CanyonMeshes: меш не загрузился", id, part)
		templates[id] = false
		return nil
	end
	templates[id] = part
	return part
end

-- Копии мешей набора в мир: frame — начало координат набора, colors — цвет по роли.
function CanyonMeshes.Place(
	set: { [string]: MeshRef },
	frame: CFrame,
	colors: { [string]: Color3 },
	variant: string?,
	parent: Instance
)
	for role, ref in set do
		local template = CanyonMeshes.Template(ref.id)
		if template then
			local part = template:Clone()
			part.Name = role
			part.Anchored = true
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
			part.CFrame = frame * CFrame.new(ref.center) * CanyonMeshes.Flip
			part.Color = colors[role] or part.Color
			part.Material = Enum.Material.Plastic
			if variant then
				part.MaterialVariant = variant
			end
			part.Parent = parent
		end
	end
end

return CanyonMeshes
