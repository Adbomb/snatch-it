-- Доступ на крышу музея (D112, кража с крыши — вариант «в»). Лестница у перил балкона: днём поднята — лежит вдоль края
-- крыши над двором, с началом Судной ночи опускается на балкон, с концом поднимается. Подъём — по невидимой наклонной
-- плите (персонаж идёт, а не лезет: одинаково на телефоне и ПК), ступени и тетивы — только вид. Опущенная плита твёрдая
-- и видна лучам: для проверки полёта (MoveGuard) это пол под ногами вора; для брошенного монстра — не пол (тег
-- RoofLadder, CarryService): утром она поднимется, и он повис бы в воздухе. Невидимый бортик по
-- наружному краю крыши и поперёк двора над фасадом: вор с Легендарным спрыгивает во двор, а не на улицу. Невидимый пол
-- поверх плит мест (сами плиты — меш без столкновений).
-- Всё — в папке Plot_N.RoofAccess: лестница — корень Ramp (закреплён), остальное приварено и двигается вместе с ним.
-- Точки «Украсть» — PartBuilder (RoofSpots), правила — TheftService. Числа — Layout.RoofAccess.
-- Зависит от PlotService, TimeService, Config/MuseumSet, Config/Textures.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local TweenService = game:GetService("TweenService")

local Layout = require(ReplicatedStorage.Shared.Config.MuseumSet).Layout -- раскладка музея по набору (D117)
local Textures = require(ReplicatedStorage.Shared.Config.Textures)
local PlotService = require(ServerScriptService.Server.Services.PlotService)
local TimeService = require(ServerScriptService.Server.Services.TimeService)

local V = Vector3.new
local A = Layout.RoofAccess
local R = Layout.Roof
local LADDER = A.Ladder
local THICK = 0.3 -- толщина невидимых деталей лестницы
local TAG = "RoofLadder" -- твёрдые детали лестницы (плита и поручни)
local WOOD, TREAD = Color3.fromHex("5D3A26"), Color3.fromHex("9A6238") -- дерево перил балкона (museum_b_kit)

type Ladder = { root: BasePart, solid: { BasePart }, down: CFrame, up: CFrame, tween: Tween? }

local RoofAccessService = {}

local ladders: { Ladder } = {}
local isDown = false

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

-- Рамка лестницы: середина верхней плоскости, −Z — вверх по лестнице, Y — от ступеней.
local function frameOf(foot: Vector3, head: Vector3): CFrame
	return CFrame.lookAt((foot + head) / 2, head)
end

local function buildLadder(origin: CFrame, parent: Instance): Ladder
	local length = (LADDER.Head - LADDER.Foot).Magnitude
	local half = LADDER.Width / 2
	local down = origin * frameOf(LADDER.Foot, LADDER.Head)
	local raised = V(LADDER.RaisedX, LADDER.Head.Y, LADDER.Head.Z)
	local up = origin * frameOf(raised - V(0, 0, length), raised)
	local sink = CFrame.new(0, -THICK / 2, 0) -- верх плиты — на линии лестницы
	local root = part("Ramp", V(A.Ladder.Guard.Gap * 2, THICK, length), down * sink, parent)
	local solid: { BasePart } = { root }
	local function weld(p: BasePart)
		local w = Instance.new("WeldConstraint")
		w.Part0 = root
		w.Part1 = p
		w.Parent = p
		p.Massless = true
		p.Anchored = false
	end
	for _, sx in { -1, 1 } do
		local rail = LADDER.Rail
		local at = down * CFrame.new(sx * (half - rail.X / 2), rail.Y / 2 - LADDER.RailSink, 0)
		weld(part("Rail", V(rail.X, rail.Y, length), at, parent, WOOD))
		local g = LADDER.Guard
		local guard = part(
			"Guard",
			V(THICK, g.Height, length - g.Short),
			down * CFrame.new(sx * (g.Gap + THICK / 2), g.Height / 2, g.Short / 2),
			parent
		)
		table.insert(solid, guard)
		weld(guard)
	end
	-- ступени горизонтальны, когда лестница опущена
	local run = down.LookVector
	local flat = V(run.X, 0, run.Z).Unit
	for k = 1, LADDER.Treads do
		local at = (down * CFrame.new(0, 0, length * (0.5 - (k - 0.5) / LADDER.Treads))).Position
		local size = V(LADDER.Width - LADDER.Rail.X * 2, LADDER.Tread.Y, LADDER.Tread.Z)
		weld(part("Tread", size, CFrame.lookAlong(at - V(0, size.Y / 2, 0), flat), parent, TREAD))
	end
	for _, p in solid do
		CollectionService:AddTag(p, TAG)
	end
	return { root = root, solid = solid, down = down * sink, up = up * sink }
end

local function solid(ladder: Ladder, on: boolean)
	for _, p in ladder.solid do
		p.CanCollide = on
		p.CanQuery = on -- твёрдую деталь лучи видят и так (MoveGuard: вор на лестнице не летит); здесь — чтобы это было явно
	end
end

-- Опустить или поднять лестницы всех музеев; твёрдая — только опущенная до конца. now — сразу, без движения.
function RoofAccessService.Set(down: boolean, now: boolean?)
	isDown = down
	for _, ladder in ladders do
		if ladder.tween then
			ladder.tween:Cancel()
			ladder.tween = nil
		end
		solid(ladder, false)
		local goal = if down then ladder.down else ladder.up
		if now then
			ladder.root.CFrame = goal
			solid(ladder, down)
			continue
		end
		local info = TweenInfo.new(LADDER.Seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)
		local tween = TweenService:Create(ladder.root, info, { CFrame = goal })
		ladder.tween = tween
		tween.Completed:Connect(function(state)
			if state == Enum.PlaybackState.Completed and ladder.tween == tween then
				ladder.tween = nil
				solid(ladder, down)
			end
		end)
		tween:Play()
	end
end

RoofAccessService.LadderTag = TAG

function RoofAccessService.IsDown(): boolean
	return isDown
end

function RoofAccessService.Init()
	for _, plot in PlotService.GetPlots() do
		local folder = Instance.new("Folder")
		folder.Name = "RoofAccess"
		local origin = plot.floorOrigin * CFrame.new(0, -Layout.Size.Floor, 0)
		buildEdge(origin, folder)
		table.insert(ladders, buildLadder(origin, folder))
		folder.Parent = plot.model
	end
	RoofAccessService.Set(TimeService.Current().phase == "DoomNight", true)
	TimeService.OnPhaseChanged(function(state)
		local want = state.phase == "DoomNight"
		if want ~= isDown then
			RoofAccessService.Set(want)
		end
	end)
end

return RoofAccessService
