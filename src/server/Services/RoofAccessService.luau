-- Доступ на крышу музея (D112, D123). Лестница от перил балкона к площадке босса стоит всегда, твёрдая, открыта всем. Подъём —
-- по невидимой наклонной плите (персонаж идёт, а не лезет: одинаково на телефоне и ПК), ступени и тетивы — только вид.
-- Плита и поручни видны лучам: для проверки полёта (MoveGuard) это пол под ногами; брошенный монстр на лестницу не
-- ложится, а падает на пол под ней (тег RoofLadder, CarryService). Над её началом — табличка «TO THE ROOF ↑» на двух
-- столбах, надпись с обеих сторон. Невидимый бортик — по наружному краю крыши и поперёк двора над фасадом: вор с
-- Легендарным спрыгивает во двор, а не на улицу. Невидимый пол — поверх плит мест (сами плиты — меш без столкновений).
-- Подписи пустых плит — «LEGENDARY SPOT», «BOSS SPOT» и у места 21, если днём оно у входа, «RAID NIGHT SPOT» (D125): видны,
-- пока на самой плите никто не стоит (место 21, пока его монстр у входа, — тоже пустая плита). Доски музея ×3 — в стороне
-- от золотого узора плиты (Label.Shift). Место освободилось (атрибут Occupied точки места) — подпись возвращается здесь;
-- прячут и показывают ещё MuseumService (монстр встал, место 21 переехало), RoofBossService и показ Util/DevRoof.
--   ShowLabel(plot, spot, on) — подпись места крыши spot (номер места или RoofAccessService.Boss).
-- Всё — в папке Plot_N.RoofAccess. Точки «Украсть» и «Display» — PartBuilder (RoofSpots), правила — TheftService и
-- MuseumService. Числа — Layout.RoofAccess. Зависит от PlotService, World/Models/MuseumB (доски), Shared/RoofSlots,
-- Config/MuseumSet, Config/Textures.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Layout = require(ReplicatedStorage.Shared.Config.MuseumSet).Layout -- раскладка музея по набору (D117)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local Textures = require(ReplicatedStorage.Shared.Config.Textures)
local PlotService = require(ServerScriptService.Server.Services.PlotService)
local MuseumB = require(ServerScriptService.Server.World.Models.MuseumB)

local V = Vector3.new
local A = Layout.RoofAccess
local R = Layout.Roof
local LADDER = A.Ladder
local SIGN, LABEL = A.Sign, A.Label
local THICK = 0.3 -- толщина невидимых деталей лестницы
local TAG = "RoofLadder" -- твёрдые детали лестницы (плита и поручни)
local WOOD, TREAD = Color3.fromHex("5D3A26"), Color3.fromHex("9A6238") -- дерево перил балкона (museum_b_kit)

local RoofAccessService = {}
RoofAccessService.LadderTag = TAG
RoofAccessService.Boss = "Boss" -- место босса для ShowLabel

local labels: { [number]: { [number | string]: BasePart } } = {} -- участок → место крыши → подпись

local function part(name: string, size: Vector3, frame: CFrame, parent: Instance, color: Color3?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = frame
	p.Anchored = true
	p.CanQuery = false
	p.CanTouch = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Material = Enum.Material.Plastic
	if color then
		p.Color = color
		p.CanCollide = false
		p.MaterialVariant = Textures.SquaresSoft.name
	else
		p.Transparency = 1
		p.CastShadow = false
	end
	p.Parent = parent
	return p
end

-- Коробка по углам в осях музея.
local function box(name: string, origin: CFrame, lo: Vector3, hi: Vector3, parent: Instance)
	part(name, hi - lo, origin * CFrame.new((lo + hi) / 2), parent)
end

-- Бортик и пол мест (оси музея).
local function buildEdge(origin: CFrame, parent: Instance)
	local t, y0, y1 = A.Edge.Thick, R.Top, R.Top + A.Edge.Height
	local pad = R.Top + R.Pad
	box("EdgeCourt", origin, V(-R.Inner, A.Edge.Court, -t), V(R.Inner, y1, 0), parent)
	box("EdgeBoss", origin, V(-R.Inner - t, y0, R.BossBack), V(R.Inner + t, y1, R.BossBack + t), parent)
	box(
		"FloorBoss",
		origin,
		V(-A.Floor.Boss, R.Top, R.BossFront + A.Floor.BossGap),
		V(A.Floor.Boss, pad, R.BossBack - A.Floor.BossGap),
		parent
	)
	for _, sx in { -1, 1 } do
		local function side(name: string, xa: number, za: number, xb: number, zb: number, low: number, high: number)
			box(name, origin, V(math.min(sx * xa, sx * xb), low, za), V(math.max(sx * xa, sx * xb), high, zb), parent)
		end
		side("EdgeSide", R.Outer, R.Front - t, R.Outer + t, R.Back + t, y0, y1)
		side("EdgeFront", R.Inner - t, R.Front - t, R.Outer, R.Front, y0, y1)
		side("EdgeReturn", R.Inner - t, R.Front, R.Inner, -t, y0, y1)
		side("EdgeBack", R.Inner + t, R.Back, R.Outer, R.Back + t, y0, y1)
		side("EdgeBossSide", R.Inner, R.Back, R.Inner + t, R.BossBack, y0, y1)
		side(
			"FloorWing",
			A.Floor.WingIn,
			R.Front + A.Floor.WingGap,
			A.Floor.WingOut,
			R.Back - A.Floor.WingGap,
			R.Top,
			pad
		)
	end
end

-- Столбы и доска «TO THE ROOF ↑» над началом лестницы: лицо и оборот — вдоль подъёма flat.
local function buildSign(origin: CFrame, flat: Vector3, parent: Instance)
	local at = CFrame.lookAlong(origin * LADDER.Foot - flat * SIGN.Back, -flat)
	local size = SIGN.Size
	for _, sx in { -1, 1 } do
		local tall = SIGN.Low + SIGN.Post / 2 -- верх столба — в доске
		local post = V(SIGN.Post, tall, SIGN.Post)
		part("SignPost", post, at * CFrame.new(sx * (LADDER.Width / 2 + SIGN.Post), tall / 2, 0), parent, WOOD)
	end
	local center = at * CFrame.new(0, SIGN.Low + size.Y / 2, 0)
	MuseumB.Board(parent, "RoofSign", center, size, SIGN.Pixels, "TO THE ROOF ↑")
end

-- Лестница: рамка — середина верхней плоскости, −Z — вверх по лестнице, Y — от ступеней.
local function buildLadder(origin: CFrame, parent: Instance)
	local length = (LADDER.Head - LADDER.Foot).Magnitude
	local half = LADDER.Width / 2
	local frame = origin * CFrame.lookAt((LADDER.Foot + LADDER.Head) / 2, LADDER.Head)
	-- верх плиты — на линии лестницы
	local solid = {
		part("Ramp", V(LADDER.Guard.Gap * 2, THICK, length), frame * CFrame.new(0, -THICK / 2, 0), parent),
	}
	for _, sx in { -1, 1 } do
		local rail = LADDER.Rail
		local at = frame * CFrame.new(sx * (half - rail.X / 2), rail.Y / 2 - LADDER.RailSink, 0)
		part("Rail", V(rail.X, rail.Y, length), at, parent, WOOD)
		local g = LADDER.Guard
		table.insert(
			solid,
			part(
				"Guard",
				V(THICK, g.Height, length - g.Short),
				frame * CFrame.new(sx * (g.Gap + THICK / 2), g.Height / 2, g.Short / 2),
				parent
			)
		)
	end
	for _, p in solid do
		p.CanQuery = true -- твёрдую деталь лучи видят и так (MoveGuard: на лестнице не летят); здесь — чтобы это было явно
		CollectionService:AddTag(p, TAG)
	end
	-- ступени горизонтальны
	local run = frame.LookVector
	local flat = V(run.X, 0, run.Z).Unit
	for k = 1, LADDER.Treads do
		local at = (frame * CFrame.new(0, 0, length * (0.5 - (k - 0.5) / LADDER.Treads))).Position
		local size = V(LADDER.Width - LADDER.Rail.X * 2, LADDER.Tread.Y, LADDER.Tread.Z)
		part("Tread", size, CFrame.lookAlong(at - V(0, size.Y / 2, 0), flat), parent, TREAD)
	end
	buildSign(origin, flat, parent)
end

-- Подписи плит: доски стоят на плитах мест, надпись — к площади и к задней стене; сдвиг Shift — в осях музея.
local function buildLabels(plot: PlotService.Plot, origin: CFrame, parent: Instance)
	local up = LABEL.Size.Y - LABEL.Sink * 2 -- доска утоплена в плиту на Sink
	local shift = (LABEL :: any).Shift -- у прежнего музея нет: доски в середине
	local list: { [number | string]: BasePart } = {}
	for slot, spot in plot.roofSpots do
		local along = if shift then shift.Places[RoofSlots.Index(slot)] else 0
		local at = RoofSlots.Frame(slot, plot.floorOrigin, up, plot.side) * CFrame.new(0, 0, along)
		local text = if RoofSlots.AtPlinth(slot, false) then "RAID NIGHT SPOT" else "LEGENDARY SPOT"
		list[slot] = MuseumB.Board(parent, "SpotLabel" .. slot, at, LABEL.Size, LABEL.Pixels, text)
		spot:GetAttributeChangedSignal("Occupied"):Connect(function()
			if not spot:GetAttribute("Occupied") then
				RoofAccessService.ShowLabel(plot, slot, true)
			end
		end)
	end
	local boss = origin
		* CFrame.new(0, R.Top + R.Pad + up / 2, (R.BossFront + R.BossBack) / 2)
		* CFrame.new(0, 0, if shift then shift.Boss else 0)
	list[RoofAccessService.Boss] = MuseumB.Board(parent, "SpotLabelBoss", boss, LABEL.Size, LABEL.Pixels, "BOSS SPOT")
	labels[plot.index] = list
end

-- Показать или убрать подпись места крыши (номер места или RoofAccessService.Boss).
function RoofAccessService.ShowLabel(plot: PlotService.Plot, spot: number | string, on: boolean)
	local label = labels[plot.index] and labels[plot.index][spot]
	if label then
		label.Parent = if on then plot.model:FindFirstChild("RoofAccess") else nil
	end
end

function RoofAccessService.Init()
	for _, plot in PlotService.GetPlots() do
		local folder = Instance.new("Folder")
		folder.Name = "RoofAccess"
		local origin = plot.floorOrigin * CFrame.new(0, -Layout.Size.Floor, 0)
		buildEdge(origin, folder)
		buildLadder(origin, folder)
		buildLabels(plot, origin, folder)
		folder.Parent = plot.model
	end
end

return RoofAccessService
