-- Меши каньонов зон 1–4 (docs/LEVELS_VIDEO_SPEC.md §1.7, §2.7, §3.7, §4.7): id по именам и загрузка шаблонов. Пока
-- меши не загружены (id пустые) — World/Models/Canyon строит Part-версию. Меши делают scripts/blender/canyon_kit.py
-- (стены) и canyon_plants.py (растения), загрузка — Open Cloud, привязка стен — scripts/canyon_bind.py (манифест
-- canyon_walls.json + canyon_ids.json): id, center (центр габарита меша), цвет и вариант материала вписываются сюда.
-- Стены: кусок 48 вдоль на ПРАВУЮ сторону (+X), начало — ось трассы на верху пола в середине зоны, −Z — вглубь; левая
-- сторона — тот же меш, повёрнутый на 180° вокруг середины зоны (§1.7). Роль меша — цвет из темы (CanyonThemes): Tone1…
-- Tone3 — тона стены, Holes — дыры, Patches — накладки, Layer — верхний слой с подтёками и кочками. Растения: начало —
-- центр основания, +X — к стене, роль — ключ цвета в p.colors растения. Импорт FBX поворачивает меш на 180° (BUGS.md):
-- поправка FLIP, как у MeshBuilder; проверить на первом импорте.
-- Зависит от AssetService.

local AssetService = game:GetService("AssetService")

-- color — цвет меша (hex, из манифеста Blender), variant — MaterialVariant; без них — цвет роли из темы и общий вариант.
export type MeshRef = { id: string, center: Vector3, color: string?, variant: string? }

local CanyonMeshes = {}

local function none(): MeshRef
	return { id = "", center = Vector3.zero }
end

-- Стены по зонам: роль → меш (роли и цвета — из манифеста Blender, 19 загрузок 2026-12-03). Пусто — Part-версия.
-- walls:begin (scripts/canyon_bind.py — не править руками)
CanyonMeshes.Walls = {
	[1] = {
		Holes = {
			id = "rbxassetid://75668439519820",
			center = Vector3.new(85.045, 87.31, 1.12),
			color = "1D0200",
			variant = "LegoSquaresDeep",
		},
		Layer = {
			id = "rbxassetid://129827870319689",
			center = Vector3.new(148.3, 99.22, 0),
			color = "076100",
			variant = "LegoSquares",
		},
		Tone1 = {
			id = "rbxassetid://84366283173284",
			center = Vector3.new(148.5, 86.8, 0),
			color = "471C01",
			variant = "LegoSquaresDeep",
		},
		Tone2 = {
			id = "rbxassetid://72582017234748",
			center = Vector3.new(148.5, 86.085, 0),
			color = "2A0B00",
			variant = "LegoSquaresDeep",
		},
	},
	[2] = {
		Edge = {
			id = "rbxassetid://93175462314257",
			center = Vector3.new(148.325, 56.474, 0),
			color = "963600",
			variant = "LegoSquaresDeep",
		},
		Holes = {
			id = "rbxassetid://77413447136976",
			center = Vector3.new(56.046, 50.359, -0.912),
			color = "3C0500",
			variant = "LegoSquaresDeep",
		},
		Sand = {
			id = "rbxassetid://126964216332791",
			center = Vector3.new(40.075, 14.134, 4.844),
			color = "B05510",
			variant = "LegoSquaresDeep",
		},
		ToneA = {
			id = "rbxassetid://88964680584375",
			center = Vector3.new(55.746, 40, 0),
			color = "6A1D00",
			variant = "LegoSquaresDeep",
		},
		ToneB = {
			id = "rbxassetid://111871191375160",
			center = Vector3.new(148.5, 51.95, 0),
			color = "561200",
			variant = "LegoSquaresDeep",
		},
		ToneC = {
			id = "rbxassetid://96840888309118",
			center = Vector3.new(56.571, 51.083, 0),
			color = "430800",
			variant = "LegoSquaresDeep",
		},
	},
	[3] = {
		Dark = {
			id = "rbxassetid://107440950521300",
			center = Vector3.new(148.5, 58.55, 0),
			color = "3A090C",
			variant = "LegoSquaresDeep",
		},
		Holes = {
			id = "rbxassetid://81413990012076",
			center = Vector3.new(59.332, 55.7, 1.333),
			color = "1D0000",
			variant = "LegoSquaresDeep",
		},
		Layer = {
			id = "rbxassetid://136426470789253",
			center = Vector3.new(148.3, 59.983, 0),
			color = "A45494",
			variant = "LegoSquares",
		},
		Light = {
			id = "rbxassetid://71788392895906",
			center = Vector3.new(148.5, 56.35, 0),
			color = "450C10",
			variant = "LegoSquaresDeep",
		},
	},
	[4] = {
		Dark = {
			id = "rbxassetid://134146851748246",
			center = Vector3.new(55.999, 44.335, 0),
			color = "0C001C",
			variant = "LegoSquaresDeep",
		},
		Holes = {
			id = "rbxassetid://91629916509004",
			center = Vector3.new(54.999, 48.335, 0.667),
			color = "040018",
			variant = "LegoSquaresDeep",
		},
		Light = {
			id = "rbxassetid://105496106070026",
			center = Vector3.new(55.999, 53.333, 0),
			color = "220225",
			variant = "LegoSquaresDeep",
		},
		Mid = {
			id = "rbxassetid://129970954152432",
			center = Vector3.new(148.5, 49, 0),
			color = "160025",
			variant = "LegoSquaresDeep",
		},
		Moss = {
			id = "rbxassetid://110424966516289",
			center = Vector3.new(148.35, 52.668, 0),
			color = "172B1B",
			variant = "LegoSquares",
		},
	},
} :: { [number]: { [string]: MeshRef } }
-- walls:end

-- Растения: модель (World/Models/CanyonPlants) → роль → меш. Пусто — Part-силуэт.
CanyonMeshes.Plants = {} :: { [string]: { [string]: MeshRef } }

-- Поправка поворота меша. Экспорт canyon_kit.py уже в осях Roblox: загрузка Open Cloud (2026-12-03) кладёт меш как в
-- манифесте, без поворота 180° (с поворотом стена смотрела в трассу обратной стороной — проверено в Studio).
CanyonMeshes.Flip = CFrame.identity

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

-- Загрузить шаблоны всех мешей стен и растений разом (параллельно): по одному постройка карты ждала бы каждую
-- загрузку подряд (19 мешей — ~13 с вместо ~1).
function CanyonMeshes.Preload()
	local ids: { [string]: true } = {}
	for _, set in CanyonMeshes.Walls do
		for _, ref in set do
			if ref.id ~= "" then
				ids[ref.id] = true
			end
		end
	end
	for _, set in CanyonMeshes.Plants do
		for _, ref in set do
			if ref.id ~= "" then
				ids[ref.id] = true
			end
		end
	end
	local missing = {}
	for id in ids do
		if templates[id] == nil then
			table.insert(missing, id)
		end
	end
	local left = #missing
	if left == 0 then
		return
	end
	local waiting: thread? = nil
	for _, id in missing do
		task.spawn(function()
			CanyonMeshes.Template(id)
			left -= 1
			if left == 0 and waiting then
				task.spawn(waiting)
			end
		end)
	end
	if left > 0 then
		waiting = coroutine.running()
		coroutine.yield()
	end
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
			part.Color = if ref.color then Color3.fromHex(ref.color) else colors[role] or part.Color
			part.Material = Enum.Material.Plastic
			local v = ref.variant or variant
			if v then
				part.MaterialVariant = v
			end
			part.Parent = parent
		end
	end
end

return CanyonMeshes
