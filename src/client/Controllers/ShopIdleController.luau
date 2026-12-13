-- Живость фигурок лавок (D106 п.7): продавец «Продажи» и волшебник «Ауры» едва заметно дышат (тело и голова
-- покачиваются вверх-вниз), а голова изредка поворачивается в сторону и обратно. Только вид у этого клиента:
-- сервер ставит метку ShopIdle и атрибуты (IdleKind = "body" | "head", IdlePivot — центр головы, IdlePhase — сдвиг
-- фазы, World/Models/Shops), клиент двигает детали без влияния на сервер. Далеко от камеры фигурки не двигаются.
-- Зависит от меток CollectionService «ShopIdle».

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local ShopIdleController = {}

local TAG = "ShopIdle"
local STEP = 1 / 30 -- чаще незачем: движение медленное
local BREATH_HEIGHT = 0.06 -- ст.: размах «дыхания»
local BREATH_PERIOD = 3.2 -- с
local TURN_ANGLE = math.rad(24) -- поворот головы
local TURN_TIME = 0.7 -- с: поворот туда или обратно
local TURN_HOLD = 1.6 -- с: сколько голова смотрит в сторону
local TURN_PAUSE = NumberRange.new(5, 10) -- с между поворотами
local NEAR = 140 -- ст.: дальше камеры фигурки стоят

type Entry = {
	base: CFrame,
	head: boolean,
	pivot: Vector3?,
	phase: number,
	rng: Random,
	nextTurn: number,
	side: number,
}

local parts: { [BasePart]: Entry } = {}

local function track(instance: Instance)
	if not instance:IsA("BasePart") or parts[instance] then
		return
	end
	local phase = instance:GetAttribute("IdlePhase")
	local pivot = instance:GetAttribute("IdlePivot")
	local seed = math.floor((instance.Position.X * 13 + instance.Position.Z * 7) % 100000)
	local rng = Random.new(seed)
	parts[instance] = {
		base = instance.CFrame,
		head = instance:GetAttribute("IdleKind") == "head",
		pivot = if typeof(pivot) == "Vector3" then pivot else nil,
		phase = if typeof(phase) == "number" then phase else 0,
		rng = rng,
		nextTurn = os.clock() + rng:NextNumber(TURN_PAUSE.Min, TURN_PAUSE.Max),
		side = 1,
	}
end

-- Угол головы: 0 → поворот за TURN_TIME → держит TURN_HOLD → обратно за TURN_TIME; плавно (косинус).
local function headYaw(e: Entry, now: number): number
	local t = now - e.nextTurn
	if t < 0 then
		return 0
	end
	local total = TURN_TIME * 2 + TURN_HOLD
	if t >= total then
		e.nextTurn = now + e.rng:NextNumber(TURN_PAUSE.Min, TURN_PAUSE.Max)
		e.side = if e.rng:NextNumber() < 0.5 then -1 else 1
		return 0
	end
	local k
	if t < TURN_TIME then
		k = t / TURN_TIME
	elseif t < TURN_TIME + TURN_HOLD then
		k = 1
	else
		k = 1 - (t - TURN_TIME - TURN_HOLD) / TURN_TIME
	end
	return e.side * TURN_ANGLE * (1 - math.cos(k * math.pi)) / 2
end

function ShopIdleController.Init()
	for _, instance in CollectionService:GetTagged(TAG) do
		track(instance)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(function(instance)
		parts[instance :: BasePart] = nil
	end)
	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc < STEP then
			return
		end
		acc = 0
		local camera = workspace.CurrentCamera
		if not camera then
			return
		end
		local eye = camera.CFrame.Position
		local now = os.clock()
		for part, e in parts do
			if not part.Parent then
				parts[part] = nil
				continue
			end
			if (e.base.Position - eye).Magnitude > NEAR then
				continue
			end
			local lift = Vector3.new(0, math.sin(now * 2 * math.pi / BREATH_PERIOD + e.phase) * BREATH_HEIGHT, 0)
			local cf = e.base
			if e.head and e.pivot then
				local yaw = headYaw(e, now)
				cf = CFrame.new(e.pivot) * CFrame.Angles(0, yaw, 0) * CFrame.new(-e.pivot) * cf
			end
			part.CFrame = cf + lift
		end
	end)
end

return ShopIdleController
