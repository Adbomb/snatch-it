--!strict
-- Облик пойманной особи — до её первого показа. Карты вида в первый раз за вход догружались уже в кадре, и монстр доли
-- секунды стоял серым. Begin зовёт ThrowController сразу, как пришёл результат броска (Ловибум ещё летит):
--   1) меш, карты лица и золота этой особи — вперёд в очереди ContentProvider (PreloadAsync);
--   2) крошечная копия перед камерой: карты собираются движком только у того, что попало в кадр, одной загрузки мало.
-- Грузится только копия этой особи из ReplicatedStorage.ItemPreviews (имя — Shared/MonsterSize.Preview: вид, лицо,
-- золото), остальные виды не трогаются. Сцену ничто не ждёт: не успело — показ идёт как обычно.
-- Числа — GameConfig.AssetLoad.Warm. Зависит от Config/GameConfig.

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))

local W = GameConfig.AssetLoad.Warm

local MonsterWarm = {}

local token = 0
local copy: Model? = nil
local follow: RBXScriptConnection? = nil

-- Убрать копию (сцена кончилась, прервана или началась новая).
function MonsterWarm.Stop()
	token += 1
	if follow then
		follow:Disconnect()
		follow = nil
	end
	if copy then
		copy:Destroy()
		copy = nil
	end
end

local function place(model: Model)
	local camera = workspace.CurrentCamera
	if camera then
		local half = math.tan(math.rad(camera.FieldOfView) / 2) * W.Ahead
		model:PivotTo(camera.CFrame * CFrame.new(0, -half * W.Low, -W.Ahead))
	end
end

-- name — имя копии в ItemPreviews (её кладёт сервер до ThrowResult).
function MonsterWarm.Begin(name: string, parent: Instance)
	MonsterWarm.Stop()
	local mine = token
	task.spawn(function()
		local previews = ReplicatedStorage:WaitForChild("ItemPreviews", W.Wait)
		local source = previews and previews:WaitForChild(name, W.Wait)
		if mine ~= token or not (source and source:IsA("Model")) then
			return
		end
		local list = { source :: Instance }
		for _, d in source:GetDescendants() do
			if d:IsA("MeshPart") or d:IsA("SurfaceAppearance") then
				table.insert(list, d)
			end
		end
		task.spawn(function()
			pcall(function()
				ContentProvider:PreloadAsync(list)
			end)
		end)
		local model = source:Clone()
		model.Name = "MonsterWarm"
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = true
				d.CanCollide = false
				d.CanQuery = false
				d.CanTouch = false
				d.CastShadow = false
			elseif d:IsA("JointInstance") or d:IsA("LayerCollector") or d:IsA("BaseScript") then
				d:Destroy()
			end
		end
		local _, size = model:GetBoundingBox()
		model:ScaleTo(W.Size / math.max(size.X, size.Y, size.Z))
		copy = model
		place(model)
		model.Parent = parent
		follow = RunService.PreRender:Connect(function()
			place(model)
		end)
	end)
end

return MonsterWarm
