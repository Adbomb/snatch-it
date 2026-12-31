-- Анимации боссов на клиенте (D18, D40): у каждой модели с тегом Boss каждый кадр ставит Transform суставов
-- (Motor6D) по состоянию с сервера — атрибуты State/StateAt, FromState/FromAt, Moving/MovingAt, AttackKind/AttackAt, HitAt — через
-- Shared/BossAnim. Все клиенты считают одинаково, поэтому анимации видны всем игрокам, а по сети идут только
-- атрибуты. Спящий босс выпускает «Z z z». У босса 4 (клипы, Shared/BossClips) ещё и план атаки — PlanKind, PlanAt,
-- PlanSeq, PlanCancelAt, AttackPlanAt; его анимации не считаются, когда он вне кадра и не рядом (боссы 1–3 — как раньше).
-- Босс 10 «Король-дракон» (этап B): тот же путь клипов; модель поворачивается на месте (сервер ограничивает скорость) —
-- здесь по пройденному углу считается шаг на месте (rig.Turn: turnDir, turnT, turnWeight для BossClips), лапы не
-- скользят; большой босс считается дальше (NEAR_BIG). Этап C: кости перепонок (skinned mesh) сидят на частях своих
-- суставов (BossService) — их двигает тот же Motor6D, здесь их не трогают; глаза (rig.Eyes) — цвет по каналу клипа.
-- Босс с новым телом (rig.Roof, D142 п. 12) на крыше живёт сам: состояние, дело и «Z z z» — из Shared/RoofBossLife.
-- Части из rig.Spin крутятся сами поверх клипа (шестерня Барахольщика, D142 п. 15). Пар из пасти и свет трещин — каналы клипа
-- (rig.Breath, rig.Glow — новый Йети, D142 п. 18), показывает World/BossBreath. Огонь нового Дракона (rig.Fire) — свечение груди,
-- горла и пасти по каналу glow клипа, пишет World/BossGlow.
-- Зависит от Shared/BossAnim, Shared/BossClips, Shared/RoofBossLife, Config/BossLooks, Config/Boss1DogRig, Config/Boss1Dog2Rig, Config/Boss2TraderRig, Config/Boss2Brute2Rig, Config/Boss3RatKingRig (D55), Config/Boss3RatKing2Rig, Config/Boss4SphinxRig, Config/Boss4Sphinx2Rig, Config/Boss5YetiRig (линза — rig.Eyes), Config/Boss5Yeti2Rig,
-- Config/Boss10DragonRig, Config/Boss10Dragon2Rig, Shared/PoseFade (этап C.2: разрыв позы при смене источника — план → залп в одном шаге
-- сервера, возврат в кадр — сглаживается только у скелета с rig.Fade, у дракона).
-- Босс на крыше музея (D101 шаг 6, тег RoofBoss, Services/RoofBossService): те же позы; копия уменьшена целиком
-- (атрибут RoofScale), поэтому сдвиги суставов умножаются на масштаб — иначе дыхание ходит в полный рост. Предела
-- дальности у него нет: живой, пока в кадре (шар по габариту) или рядом, мелкий на экране обновляется реже
-- (Shared/InView, владелец 2026-12-24); «Z z z» — по его масштабу. У боссов биомов — прежние числа. В грозу сервера у него
-- горит своя лампа (World/RoofBossLamp). «Z z z» нет ни у одного босса, пока идёт гроза, а у бросившего — с начала его боя:
-- гром, рык и молния в крышу — не сон (D142 п. 11).

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BossAnim = require(Shared:WaitForChild("BossAnim"))
local BossClips = require(Shared:WaitForChild("BossClips"))
local InView = require(Shared:WaitForChild("InView"))
local PoseFade = require(Shared:WaitForChild("PoseFade"))
local RoofBossLife = require(Shared:WaitForChild("RoofBossLife"))
local BossLooks = require(Shared:WaitForChild("Config"):WaitForChild("BossLooks"))
local Boss1DogRig = require(Shared:WaitForChild("Config"):WaitForChild("Boss1DogRig"))
local Boss1Dog2Rig = require(Shared:WaitForChild("Config"):WaitForChild("Boss1Dog2Rig"))
local Boss2Brute2Rig = require(Shared:WaitForChild("Config"):WaitForChild("Boss2Brute2Rig"))
local MuseumSet = require(Shared:WaitForChild("Config"):WaitForChild("MuseumSet"))
local Boss2TraderRig = require(Shared:WaitForChild("Config"):WaitForChild("Boss2TraderRig"))
local Boss3RatKingRig = require(Shared:WaitForChild("Config"):WaitForChild("Boss3RatKingRig"))
local Boss3RatKing2Rig = require(Shared:WaitForChild("Config"):WaitForChild("Boss3RatKing2Rig"))
local Boss4SphinxRig = require(Shared:WaitForChild("Config"):WaitForChild("Boss4SphinxRig"))
local Boss4Sphinx2Rig = require(Shared:WaitForChild("Config"):WaitForChild("Boss4Sphinx2Rig"))
local Boss5YetiRig = require(Shared:WaitForChild("Config"):WaitForChild("Boss5YetiRig"))
local Boss5Yeti2Rig = require(Shared:WaitForChild("Config"):WaitForChild("Boss5Yeti2Rig"))
local Boss10DragonRig = require(Shared:WaitForChild("Config"):WaitForChild("Boss10DragonRig"))
local Boss10Dragon2Rig = require(Shared:WaitForChild("Config"):WaitForChild("Boss10Dragon2Rig"))

local LifeMeter = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("LifeMeter"))
local BossBreath = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("BossBreath"))
local BossGlow = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("BossGlow"))
local RoofBossLamp = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("RoofBossLamp"))
local ServerStorm = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("ServerStorm"))

local RIGS: { [number]: any } = {
	[1] = Boss1DogRig,
	[2] = Boss2TraderRig,
	[3] = Boss3RatKingRig,
	[4] = Boss4SphinxRig,
	[5] = Boss5YetiRig,
	[10] = Boss10DragonRig,
}
if BossLooks.IsNew(1) then
	RIGS[1] = Boss1Dog2Rig :: any
end
if BossLooks.IsNew(2) then
	RIGS[2] = Boss2Brute2Rig :: any
end
if BossLooks.IsNew(3) then
	RIGS[3] = Boss3RatKing2Rig :: any
end
if BossLooks.IsNew(4) then
	RIGS[4] = Boss4Sphinx2Rig :: any
end
if BossLooks.IsNew(5) then
	RIGS[5] = Boss5Yeti2Rig :: any
end
if BossLooks.IsNew(10) then
	RIGS[10] = Boss10Dragon2Rig :: any
end
local TAG = "Boss"
local ROOF_TAG = "RoofBoss"
local MAX_DISTANCE = 220 -- босс биома дальше — анимации не считаются (экономия на телефонах)
-- Босс биома с клипами вне кадра и дальше NEAR не считается; рамка кадра расширена на MARGIN (босс большой).
local NEAR, MARGIN = 40, 0.25
local NEAR_BIG = 80 -- у босса с шагом на месте (rig.Turn — дракон, ~30 стадов от центра до кончика хвоста)
local ROOF_NEAR = MuseumSet.See.RoofBoss -- то же для босса на крыше: обычный и большой
-- «Z z z»: выше головы (стадов), размах вбок и вверх, видно с (стадов) — всё умножается на масштаб босса на крыше;
-- своё место босса — rig.Zzz (у Короля — к короне, от посоха, D142 п. 19)
local ZZZ = { Lift = 4.5, Side = 0.6, Rise = 2, Far = 90, Size = UDim2.fromOffset(90, 60) }
local TURN_MIN = 4 -- °/с: медленнее — модель стоит, шага нет
local TURN_FADE = 0.25 -- с: шаг на месте набирает силу и гаснет (своё — rig.Blend.Turn)

type Turn = { yaw: number?, acc: number, dir: number, weight: number }
type Tracked = {
	model: Model,
	rig: any,
	joints: { [string]: Motor6D },
	turn: Turn?,
	zzz: BillboardGui?,
	glow: BossGlow.Glow, -- сила свечения карт: гроза и огонь (rig.Fire)
	eyeValue: number?, -- последнее значение глаз (rig.Eyes), уже показанное
	fade: any, -- Shared/PoseFade: разрыв позы при смене источника (только rig.Fade — дракон)
	breath: BossBreath.Breath?, -- пар и свет карт по каналам клипа (rig.Breath, rig.Glow)
	plan: RoofBossLife.Plan?, -- жизнь на крыше: порядок действий вокруг этого мига (до смены атрибутов)
	scale: number, -- масштаб сдвигов суставов (босс на крыше уменьшен целиком; у боссов зон — 1)
	roof: { offset: CFrame, size: Vector3, clock: InView.Clock, lamp: RoofBossLamp.Lamp }?, -- босс на крыше: середина габарита от корня, габарит, лампа грозы
}

local tracked: { [Model]: Tracked } = {}

local BossAnimController = {}

local function zzzLabel(model: Model, scale: number): BillboardGui?
	local head = model:FindFirstChild("Head")
	if not head or not head:IsA("BasePart") then
		return nil
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "Zzz"
	gui.Size = ZZZ.Size
	gui.StudsOffsetWorldSpace = Vector3.new(0, ZZZ.Lift * scale, 0)
	gui.MaxDistance = ZZZ.Far * math.max(1, scale) -- у уменьшенного босса — не ближе прежнего
	gui.Adornee = head
	local text = Instance.new("TextLabel")
	text.Name = "Text"
	text.Size = UDim2.fromScale(1, 1)
	text.BackgroundTransparency = 1
	text.Font = Enum.Font.GothamBlack
	text.TextScaled = true
	text.TextColor3 = Color3.fromHex("DDEBFF")
	text.TextStrokeTransparency = 0.3
	text.Text = "Z z z"
	text.Parent = gui
	gui.Parent = head
	return gui
end

-- Глаза (rig.Eyes, отдельные меши у головы): цвет закрытого → открытого по каналу клипа, открытые — Neon (горят, как
-- в Blender); свойства меняются только при смене значения (шаг 0.05).
local function applyEyes(entry: Tracked, model: Model, value: number)
	local q = math.floor(math.clamp(value, 0, 1) * 20 + 0.5) / 20
	if entry.eyeValue == q then
		return
	end
	local cfg = entry.rig.Eyes
	local color = Color3.fromHex(cfg.Closed):Lerp(Color3.fromHex(cfg.Open), q)
	local material = if q >= 0.5 then Enum.Material.Neon else Enum.Material.SmoothPlastic
	local found = 0
	for _, name in cfg.Parts do
		local part = model:FindFirstChild(name, true)
		if part and part:IsA("BasePart") then
			part.Color = color
			part.Material = material
			found += 1
		end
	end
	if found == #cfg.Parts then
		entry.eyeValue = q -- глаза ещё не пришли (стриминг) — попробовать в следующем кадре
	end
end

-- Шаг на месте: по повороту корня за кадр — направление, пройденный угол (время в клипе шага) и сила.
local function turnInput(entry: Tracked, root: BasePart, dt: number): (number?, number?, number?)
	local turn = entry.turn
	if not turn then
		return nil, nil, nil
	end
	local look = root.CFrame.ZVector -- лицо модели — +Z
	local yaw = math.deg(math.atan2(look.X, look.Z))
	local d = if turn.yaw then (yaw - turn.yaw + 540) % 360 - 180 else 0
	turn.yaw = yaw
	local rate = if dt > 0 then math.abs(d) / dt else 0
	local turning = rate > TURN_MIN
	if turning then
		turn.dir = if d > 0 then 1 else -1
		turn.acc += math.abs(d)
	end
	local step = dt / (if entry.rig.Blend then entry.rig.Blend.Turn else TURN_FADE)
	turn.weight = math.clamp(turn.weight + (if turning then step else -step), 0, 1)
	local cfg = entry.rig.Turn
	local clip = BossClips.Get(entry.rig, if turn.dir > 0 then cfg.Left else cfg.Right)
	local t = (turn.acc % cfg.Degrees) / cfg.Degrees * clip.duration
	return turn.dir, t, turn.weight * turn.weight * (3 - 2 * turn.weight)
end

-- Босса на крышу приносит молния (D140): до мига ShowAt (часы сервера) его не видно ни у кого.
local function hideUntil(model: Model)
	local at = model:GetAttribute("ShowAt")
	local wait = if type(at) == "number" then at - workspace:GetServerTimeNow() else 0
	if wait <= 0 then
		return
	end
	local off = {}
	local function hide(d: Instance)
		if d:IsA("BasePart") or d:IsA("Decal") then
			off[d] = true
			(d :: any).LocalTransparencyModifier = 1
		end
	end
	for _, d in model:GetDescendants() do
		hide(d)
	end
	local link = model.DescendantAdded:Connect(hide)
	task.delay(wait, function()
		link:Disconnect()
		for d in off do
			(d :: any).LocalTransparencyModifier = 0
		end
	end)
end

local function track(model: Model)
	local zone = model:GetAttribute("Zone")
	local rig = RIGS[zone]
	if not rig or tracked[model] then
		return
	end
	hideUntil(model)
	local joints = {}
	for _, name in rig.Order do
		local part = model:WaitForChild(name, 10)
		local joint = part and part:WaitForChild(name, 10)
		if joint and joint:IsA("Motor6D") then
			joints[name] = joint
		end
	end
	local scale = model:GetAttribute("RoofScale") or 1
	local roof = nil
	local glow = BossGlow.New(model, rig.Fire)
	if model.PrimaryPart and CollectionService:HasTag(model, ROOF_TAG) then
		local box, size = model:GetBoundingBox()
		local offset = model.PrimaryPart.CFrame:ToObjectSpace(box)
		roof = {
			offset = offset,
			size = size,
			clock = InView.Clock(zone),
			lamp = RoofBossLamp.New(model, box, size, BossLooks.Id(zone), glow),
		}
	end
	local breath = BossBreath.New(model, rig, scale)
	tracked[model] = {
		model = model,
		rig = rig,
		joints = joints,
		breath = breath,
		turn = if rig.Turn then { yaw = nil, acc = 0, dir = 1, weight = 0 } else nil,
		zzz = zzzLabel(model, scale),
		glow = glow,
		fade = PoseFade.new(rig),
		scale = scale,
		roof = roof,
	}
	if roof and rig.Roof then -- сервер сменил молнию или конец грозы — порядок действий считается заново
		local entry = tracked[model]
		model.AttributeChanged:Connect(function()
			entry.plan = nil
		end)
	end
	if rig.Clips then
		-- клипы разбираются заранее, по одному за кадр (≈ 40 мс на все), а не посреди боя
		for _, name in rig.Clips.Names do
			BossClips.Get(rig, name)
			task.wait()
		end
	end
end

local function since(model: Model, attribute: string): number?
	local at = model:GetAttribute(attribute)
	if type(at) ~= "number" then
		return nil
	end
	return workspace:GetServerTimeNow() - at
end

-- Сколько длилось прошлое состояние к началу нынешнего (FromAt → StateAt), секунд.
local function lasted(model: Model): number?
	local from, at = model:GetAttribute("FromAt"), model:GetAttribute("StateAt")
	if type(from) ~= "number" or type(at) ~= "number" then
		return nil
	end
	return at - from
end

-- Виден ли босс: ближе near или в кадре (с запасом по краям).
local function visible(camera: Camera, at: Vector3, near: number): boolean
	if (camera.CFrame.Position - at).Magnitude <= near then
		return true
	end
	local point, front = camera:WorldToViewportPoint(at)
	if not front then
		return false
	end
	local size = camera.ViewportSize
	return point.X > -size.X * MARGIN
		and point.X < size.X * (1 + MARGIN)
		and point.Y > -size.Y * MARGIN
		and point.Y < size.Y * (1 + MARGIN)
end

-- Живой босс крыши: что он делает сейчас, в полях BossAnim.Sample.
local function lifeNow(entry: Tracked, clock: number): any
	local plan = entry.plan
	if not plan or clock < plan.from or clock >= plan.to then
		plan = RoofBossLife.Plan(entry.rig, RoofBossLife.Spec(entry.model), clock)
		entry.plan = plan
	end
	return RoofBossLife.Read(plan :: RoofBossLife.Plan, clock)
end

local function update(_time: number, dt: number)
	local camera = workspace.CurrentCamera
	local clock = workspace:GetServerTimeNow()
	local viewport = if camera then camera.ViewportSize else Vector2.one
	local view = if camera
		then InView.From(camera.CFrame, camera.FieldOfView, viewport.X / math.max(viewport.Y, 1))
		else nil
	local storm = ServerStorm.Now.own or ServerStorm.Now.share > 0
	for model, entry in tracked do
		if not model.Parent then
			tracked[model] = nil
			continue
		end
		local root = model.PrimaryPart
		local roof = entry.roof
		if roof then
			roof.lamp:Show(ServerStorm.Now.share)
		end
		if storm and entry.zzz then
			entry.zzz.Enabled = false
		end
		if roof and root and view then
			local center = root.CFrame * roof.offset.Position
			local share = InView.Share(view, center, roof.size)
			if
				not share
				and (view.frame.Position - center).Magnitude
					<= (if entry.rig.Turn then ROOF_NEAR.Y else ROOF_NEAR.X)
			then
				share = 1 -- рядом — живой и вне кадра
			end
			if not share then
				InView.Leave(roof.clock)
				if entry.breath then
					entry.breath:Rest()
				end
				continue
			elseif not InView.Due(roof.clock, dt, share) then
				continue
			end
		elseif camera and root and (camera.CFrame.Position - root.Position).Magnitude > MAX_DISTANCE then
			if entry.breath then
				entry.breath:Rest()
			end
			continue
		end
		local near = if entry.rig.Turn then NEAR_BIG else NEAR
		local turnDir, turnT, turnWeight
		if root then
			turnDir, turnT, turnWeight = turnInput(entry, root, dt) -- и вне кадра: угол копится, шаг не сбивается
		end
		if not roof and entry.rig.Clips and camera and root and not visible(camera, root.Position, near) then
			if entry.breath then
				entry.breath:Rest()
			end
			continue
		end
		LifeMeter.Count("Bosses")
		local input: any = if roof and entry.rig.Roof then lifeNow(entry, clock) else nil
		local state = if input then input.state else model:GetAttribute("State") or "Sleep"
		input = input
			or {
				state = state,
				t = since(model, "StateAt") or 0,
				moving = model:GetAttribute("Moving") == true,
				movingT = since(model, "MovingAt"),
				fromState = model:GetAttribute("FromState"),
				fromT = lasted(model),
				attackKind = model:GetAttribute("AttackKind"),
				attackT = since(model, "AttackAt"),
				hitT = since(model, "HitAt"),
				clock = clock,
				attackSeq = model:GetAttribute("AttackSeq"),
				attackPlanT = since(model, "AttackPlanAt"),
				planKind = model:GetAttribute("PlanKind"),
				planSeq = model:GetAttribute("PlanSeq"),
				planT = since(model, "PlanAt"),
				planCancelT = since(model, "PlanCancelAt"),
				turnDir = turnDir,
				turnT = turnT,
				turnWeight = turnWeight,
			}
		local pose = entry.fade:Apply(PoseFade.Key(input), BossAnim.Sample(entry.rig, input), clock)
		if entry.rig.Eyes then
			applyEyes(entry, model, BossClips.Eyes(entry.rig, input))
		end
		if entry.breath then
			entry.breath:Step(input)
		end
		if entry.rig.Fire then
			entry.glow:Fire(BossClips.Fire(entry.rig, input))
		end
		local spin = entry.rig.Spin
		for name, joint in entry.joints do
			local transform = pose[name]
			if transform then
				if spin and spin[name] then -- крутится само, поверх клипа (шестерня рюкзака Барахольщика)
					local s = spin[name]
					transform *= CFrame.fromAxisAngle(s.Axis, math.rad(clock * s.Speed % 360))
				end
				joint.Transform = if entry.scale == 1
					then transform
					else CFrame.new(transform.Position * entry.scale) * transform.Rotation
			end
		end
		local zzz = entry.zzz
		if zzz then
			zzz.Enabled = not storm and state == "Sleep" and clock >= (model:GetAttribute("ShowAt") or 0)
			if zzz.Enabled then
				local phase = clock % 2.4 / 2.4
				local drift = Vector3.new(ZZZ.Side * math.sin(phase * 6), ZZZ.Rise * phase, 0)
				local own = entry.rig.Zzz
				-- сдвиг считается в осях головы: у босса со своим местом (rig.Zzz) — в осях тела, как бы голова ни висела
				zzz.StudsOffsetWorldSpace = (
					if own
						then (zzz.Adornee :: BasePart).CFrame:VectorToObjectSpace(
							model:GetPivot():VectorToWorldSpace(own + drift)
						)
						else Vector3.yAxis * ZZZ.Lift + drift
				) * entry.scale
				local label = zzz:FindFirstChild("Text") :: TextLabel
				label.TextTransparency = phase ^ 2
			end
		end
	end
end

function BossAnimController.Init()
	for _, tag in { TAG, ROOF_TAG } do
		CollectionService:GetInstanceAddedSignal(tag):Connect(function(model)
			if model:IsA("Model") then
				task.spawn(track, model)
			end
		end)
		for _, model in CollectionService:GetTagged(tag) do
			if model:IsA("Model") then
				task.spawn(track, model)
			end
		end
	end
	-- Stepped: после анимаций движка и до физики, Transform попадает в кадр.
	RunService.Stepped:Connect(LifeMeter.Wrap("Bosses", update))
end

return BossAnimController
