-- Показ монстра на шаге 4 обучения (D119): камера один раз плавно отходит к постаменту, показывает монстра целиком и
-- возвращается. Начинается, когда экспонат уже в мире и игрок стоит на месте. Любое движение игрока сразу возвращает камеру,
-- Skip — тоже; смерть, перенос и другая камера (пушка, поимка) обрывают показ в тот же кадр.
-- Камера Roblox не выключается: каждый кадр она считает свой вид, как обычно, а показ ставится поверх него и снимается перед
-- следующим кадром. Поэтому возвращаться всегда есть куда и застрять в чужой камере нельзя. Свой персонаж, пока камера
-- отошла (Guide.Show.Hide), спрятан целиком: он стоит перед табличкой; полупрозрачным не бывает — у полупрозрачного
-- пропадала голова. Стены и экспонаты музея не прозрачны (MuseumCameraController.Pause).
-- Откуда смотреть — Shared/MonsterView; сторона — первая без преград. Числа — GameConfig.Guide.Show.
-- Зависит от Shared/MonsterView, Config/GameConfig, UI/HudLayout, Controllers/MuseumCameraController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local MonsterView = require(Shared:WaitForChild("MonsterView"))
local Client = script.Parent.Parent
local HudLayout = require(Client:WaitForChild("UI"):WaitForChild("HudLayout"))
local MuseumCameraController = require(Client:WaitForChild("Controllers"):WaitForChild("MuseumCameraController"))

local cfg = GameConfig.Guide.Show
local HOME, SHOW = "MonsterShowHome", "MonsterShow"
local SEEN = 0.9 -- прозрачнее этого деталь взгляду не мешает
local MAX_HITS = 12 -- сколько прозрачных деталей проходит один луч
local player = Players.LocalPlayer

local MonsterShow = {}

type Show = {
	showcase: BasePart,
	exhibit: BasePart?,
	changed: () -> (),
	waited: number, -- сколько ждали монстра и пока игрок остановится, с
	found: number, -- сколько монстр уже стоит на постаменте с новой табличкой, с
	time: number, -- сколько идёт показ, с
	away: number, -- насколько камера сейчас отошла, 0…1
	leave: number?, -- сколько секунд назад камеру отозвали раньше срока
	leaveFrom: number, -- насколько она к этому времени отошла
	view: CFrame?, -- куда смотреть; nil — ещё не начали
	home: CFrame?, -- вид обычной камеры в этом кадре
	last: Vector3?,
	bodies: { [Instance]: number }, -- детали персонажа → прозрачность от обычной камеры в этом кадре
}

local show: Show? = nil

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local function exhibitOf(showcase: BasePart): BasePart?
	local plot = showcase.Parent and showcase.Parent.Parent
	local exhibits = plot and plot:FindFirstChild("Exhibits")
	local slot = showcase:GetAttribute("Slot")
	for _, part in if exhibits then exhibits:GetChildren() else {} do
		if part:IsA("BasePart") and part:GetAttribute("Slot") == slot then
			return part
		end
	end
	return nil
end

-- Таблички постаментов: лучи их не видят (CanQuery = false), а низкого монстра такая табличка закрывает.
local function plaques(showcase: BasePart): { BasePart }
	local list = {}
	for _, other in if showcase.Parent then showcase.Parent:GetChildren() else {} do
		local plate = other:FindFirstChild("Plaque")
		if plate and plate:IsA("BasePart") then
			table.insert(list, plate)
		end
	end
	return list
end

-- Сколько из точек монстра закрыто от камеры. Свой постамент (без таблички) и персонажи не в счёт.
local function hidden(from: Vector3, exhibit: BasePart, showcase: BasePart, plates: { BasePart }): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local skip: { Instance } = { exhibit, showcase }
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(skip, other.Character)
		end
	end
	local count = 0
	for _, to in MonsterView.Points(exhibit.CFrame, exhibit.Size, cfg.Seen) do
		local list = table.clone(skip)
		local behind = false
		for _, plate in plates do
			if MonsterView.Crosses(from, to, plate.CFrame, plate.Size) then
				behind = true
				break
			end
		end
		count += if behind then 1 else 0
		for _ = 1, if behind then 0 else MAX_HITS do
			params.FilterDescendantsInstances = list
			local hit = workspace:Raycast(to, (from - to) * cfg.Beyond, params)
			if not hit then
				break
			elseif hit.Instance.Transparency < SEEN then
				count += 1
				break
			end
			table.insert(list, hit.Instance)
		end
	end
	return count
end

-- Откуда смотреть: по порядку cfg.Yaws, первая сторона без преград; нет такой — где их меньше.
local function choose(exhibit: BasePart, showcase: BasePart): CFrame
	local camera = workspace.CurrentCamera
	local view = camera.ViewportSize
	local lens = {
		fov = camera.FieldOfView,
		aspect = view.X / math.max(view.Y, 1),
		top = (HudLayout.TopBar() + HudLayout.TopCenter()) / math.max(view.Y, 1),
	}
	local front = showcase.CFrame.LookVector -- табличка и зритель — со стороны -z постамента (PartBuilder.PlaqueAt)
	local plates = plaques(showcase)
	local best: CFrame? = nil
	local least = math.huge
	for _, yaw in cfg.Yaws do
		local cf = MonsterView.Frame(exhibit.CFrame, exhibit.Size, front, yaw, lens, cfg)
		local count = hidden(cf.Position, exhibit, showcase, plates)
		if count < least then
			best, least = cf, count
		end
		if count == 0 then
			break
		end
	end
	return best :: CFrame
end

-- Вернуть персонажу прозрачность, которую считает обычная камера (вид от первого лица прячет его сама).
local function restoreBody(s: Show)
	for d, was in s.bodies do
		(d :: any).LocalTransparencyModifier = was
	end
	table.clear(s.bodies)
end

local function fadeBody(s: Show, amount: number)
	local character = player.Character
	for _, d in if character then character:GetDescendants() else {} do
		if d:IsA("BasePart") or d:IsA("Decal") then
			local part = d :: any
			local was = part.LocalTransparencyModifier
			s.bodies[d] = was
			part.LocalTransparencyModifier = math.max(was, amount)
		end
	end
end

-- Кончить показ в этот же кадр: камера, персонаж и музей — как были. Звать можно сколько угодно раз.
function MonsterShow.Stop()
	local s = show
	if not s then
		return
	end
	show = nil
	RunService:UnbindFromRenderStep(HOME)
	RunService:UnbindFromRenderStep(SHOW)
	MuseumCameraController.Pause(false)
	local camera = workspace.CurrentCamera
	if s.home and camera.CameraType == Enum.CameraType.Custom then
		camera.CFrame = s.home
	end
	restoreBody(s)
	s.changed()
end

-- Вернуть камеру плавно, но сразу (Skip). Показ ещё не начался — просто отменить.
function MonsterShow.Leave()
	local s = show
	if s and not s.view then
		MonsterShow.Stop()
	elseif s and not s.leave then
		s.leave, s.leaveFrom = 0, s.away
		MuseumCameraController.Pause(false)
	end
end

-- Камера сейчас отошла к монстру (линия шага в это время мешает).
function MonsterShow.Active(): boolean
	return show ~= nil and show.view ~= nil
end

local function step(dt: number)
	local s = show
	if not s then
		return
	end
	local camera = workspace.CurrentCamera
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local moved = root and s.last and (root.Position - s.last).Magnitude > GameConfig.Practice.Jump
	if
		not root
		or not humanoid
		or humanoid.Health <= 0
		or moved -- перенесли
		or camera.CameraType ~= Enum.CameraType.Custom
	then
		s.home = nil -- камера в этом кадре уже посчитана своим хозяином: прошлый вид ей не возвращать
		MonsterShow.Stop()
		return
	end
	s.last = root.Position
	-- идёт сам, прыгает или его сдвинули (ввод ещё не всё: толкнуть может и другой игрок)
	local moves = humanoid.MoveDirection.Magnitude > 0.05
		or humanoid.Jump
		or root.AssemblyLinearVelocity.Magnitude > cfg.Walk
	if not s.view then
		s.waited += dt
		local exhibit = exhibitOf(s.showcase)
		-- табличку сервер ставит заново вместе с монстром: пока она не пришла, сторону не выбрать
		s.found = if exhibit and s.showcase:FindFirstChild("Plaque") then s.found + dt else 0
		if exhibit and s.found >= cfg.Settle and not moves then
			s.exhibit = exhibit
			s.view = choose(exhibit, s.showcase)
			MuseumCameraController.Pause(true)
			s.changed()
		elseif s.waited > cfg.Wait then
			MonsterShow.Stop()
		end
		return
	end
	s.home = camera.CFrame
	s.time += dt
	if moves then
		MonsterShow.Leave()
	end
	local back = s.time - cfg.In - cfg.Hold
	if s.leave then
		s.leave += dt
		s.away = s.leaveFrom * (1 - smooth(s.leave / cfg.Quick))
	else
		s.away = smooth(s.time / cfg.In) * (1 - smooth(back / cfg.Out))
		if back > 0 then
			MuseumCameraController.Pause(false) -- стены у обычной камеры гаснут заранее: вернётся без рывка
		end
	end
	if (s.leave and s.leave >= cfg.Quick) or back >= cfg.Out then
		MonsterShow.Stop()
		return
	end
	camera.CFrame = s.home:Lerp(s.view, s.away)
	fadeBody(s, if s.away >= cfg.Hide then 1 else 0)
end

-- Показать монстра на постаменте showcase. changed — показ начался или кончился (Active).
function MonsterShow.Start(showcase: BasePart, changed: () -> ())
	MonsterShow.Stop()
	show = {
		showcase = showcase,
		exhibit = nil,
		changed = changed,
		waited = 0,
		found = 0,
		time = 0,
		away = 0,
		leave = nil,
		leaveFrom = 0,
		view = nil,
		home = nil,
		last = nil,
		bodies = {},
	}
	-- до ввода и камеры: они считают от обычного вида, а не от показа
	RunService:BindToRenderStep(HOME, Enum.RenderPriority.Input.Value - 1, function()
		local s = show
		if s then
			restoreBody(s) -- игрок мог за это время отдалить камеру от первого лица: прежний снимок оставил бы его невидимым
			if s.home then
				workspace.CurrentCamera.CFrame = s.home
			end
		end
	end)
	RunService:BindToRenderStep(SHOW, Enum.RenderPriority.Camera.Value + 2, step)
end

return MonsterShow
