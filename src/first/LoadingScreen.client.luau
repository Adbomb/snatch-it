-- Экран загрузки при входе (D104 п.8): название игры, полоса и проценты, без картинок; под полосой по очереди — о чём игра
-- (D119: «Catch monsters!», «They make coins!», «Guard them on Raid Night!»). Стоит, пока клиент грузит
-- материалы мира и всё рядом с точкой появления (атрибуты игрока AssetLoadWorld / AssetLoadCritical ставит
-- Controllers/AssetLoaderController), но не дольше GameConfig.Loading.MaxSeconds от старта клиента; кнопка
-- «Пропустить» — через SkipAfter секунд. Игру ничто не ждёт: экран только закрывает вид, пока мир «мыльный».
-- Лежит в ReplicatedFirst — запускается раньше всех; стандартный экран Roblox снимается, как только пришли модули
-- оформления (ReplicatedStorage.Shared). Только в Studio (GameConfig.DevMode): атрибут игрока DevShowLoading (сервер
-- DevTools) показывает экран снова — для кадров.
-- Зависит от Shared/StudUI, Config/GameConfig, Config/UITokens.

local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local started = os.clock() -- таймер от самого старта клиента, до прихода модулей
local player = Players.LocalPlayer

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))

local cfg = GameConfig.Loading
local T = UITokens.Loading

-- Доля полосы на каждом этапе: этап пройден — полоса не ниже его доли; внутри этапа она ползёт к следующей.
local function stage(): (number, number)
	-- Arrived — сервер поставил игрока на место (D120: спавн или свой музей): переноса на глазах не видно
	if player:GetAttribute("AssetLoadCritical") ~= nil and player:GetAttribute("Arrived") then
		return 1, 1
	elseif player:GetAttribute("AssetLoadWorld") ~= nil then
		return T.Stages.World, 1
	elseif game:IsLoaded() then
		return T.Stages.Loaded, T.Stages.World
	end
	return 0, T.Stages.Loaded
end

local function show(since: number)
	local gui = UI.ScreenGui("Chargement", T.DisplayOrder, { Menu = false })
	gui.IgnoreGuiInset = true
	gui.ScreenInsets = Enum.ScreenInsets.None
	gui.Parent = player:WaitForChild("PlayerGui")

	local back = Instance.new("Frame")
	back.Name = "Fond"
	back.Size = UDim2.fromScale(1, 1)
	back.BackgroundColor3 = Color3.new(1, 1, 1)
	back.BorderSizePixel = 0
	back.Parent = gui
	local gradient = Instance.new("UIGradient")
	gradient.Color = T.Background
	gradient.Rotation = 90
	gradient.Parent = back

	local box = Instance.new("Frame")
	box.Name = "Centre"
	box.AnchorPoint = Vector2.new(0.5, 0.5)
	box.Position = UDim2.fromScale(0.5, 0.5)
	box.Size = UDim2.fromOffset(T.Box.X, T.Box.Y)
	box.BackgroundTransparency = 1
	box.Parent = back
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = box
	-- Масштаб — каждый кадр, по виду камеры. Первые секунды входа размер ещё не известен: вид камеры 1 × 1, слой —
	-- заглушка 800 × 600 (замер в Studio 2026-12-12; Motion.BindResponsive дал бы мелкие надписи). Тогда фон уже
	-- закрывает мир, а надписи и полоса ждут настоящего размера.
	local function fitScale()
		local camera = workspace.CurrentCamera
		local view = if camera then camera.ViewportSize else Vector2.zero
		local known = view.X > T.UnknownView and view.Y > T.UnknownView
		box.Visible = known
		if known then
			scale.Scale = math.clamp(
				math.min(view.X / Motion.REFERENCE.X, view.Y / Motion.REFERENCE.Y),
				Motion.MIN_SCALE,
				Motion.MAX_SCALE
			)
		end
	end
	fitScale()

	UI.ShadowText(box, T.Title, {
		Name = "Titre",
		Size = UDim2.new(1, 0, 0, T.TitleText + 10),
		Position = UDim2.new(0.5, 0, 0, T.TitleText / 2 + 5),
		TextSize = T.TitleText,
		Gradient = UI.TextGradients.Money,
	})
	local status = UI.Text(box, "Loading the world…", {
		Name = "Etat",
		Size = UDim2.new(1, 0, 0, T.StatusText + 6),
		Position = UDim2.new(0.5, 0, 0, T.StatusTop),
		TextSize = T.StatusText,
		Font = "Bold",
		Color = T.Muted,
	})
	local bar = UI.ProgressBar(box, {
		Size = UDim2.fromOffset(T.Bar.X, T.Bar.Y),
		Position = UDim2.new(0.5, 0, 0, T.BarTop),
		AnchorPoint = Vector2.new(0.5, 0.5),
		Progress = 0,
		Text = "0%",
		Max = T.PercentText,
	})
	local fill = bar:FindFirstChild("Remplissage") :: Frame
	local value = bar:FindFirstChild("Valeur", true) :: TextLabel

	local tip = UI.Text(box, "", {
		Name = "Conseil",
		Size = UDim2.new(1, 0, 0, T.TipText + 8),
		Position = UDim2.new(0.5, 0, 0, T.TipTop),
		TextSize = T.TipText,
	})

	local skip = UI.Button(box, {
		Name = "Passer",
		Theme = "gray",
		Size = Vector2.new(T.Skip.X, T.Skip.Y),
		Position = UDim2.new(0.5, 0, 0, T.SkipTop),
		Text = "Skip",
		TextSize = T.SkipText,
	})
	skip.Visible = false

	local closed = false
	local function close()
		if closed then
			return
		end
		closed = true
		local fade = TweenInfo.new(T.Fade)
		TweenService:Create(back, fade, { BackgroundTransparency = 1 }):Play()
		for _, d in gui:GetDescendants() do
			if d:IsA("GuiObject") then
				d.Visible = false
			end
		end
		task.delay(T.Fade, function()
			gui:Destroy()
		end)
	end
	Motion.BindButton(skip, 1.04, nil, close)

	local shown = 0
	local connection
	connection = RunService.RenderStepped:Connect(function(dt)
		if closed then
			connection:Disconnect()
			return
		end
		local elapsed = os.clock() - since
		fitScale()
		local base, nextStage = stage()
		-- внутри этапа полоса ползёт к следующей доле, но проходит только CreepShare пути, пока этап не кончился
		local target = base + (nextStage - base) * (if nextStage > base then T.CreepShare else 1)
		shown = math.max(shown, base)
		shown += (math.max(target, shown) - shown) * math.min(1, dt * T.Creep)
		fill.Size = UDim2.fromScale(math.clamp(shown, 0, 1), 1)
		value.Text = ("%d%%"):format(math.floor(math.clamp(shown, 0, 1) * 100))
		status.Text = if base >= T.Stages.World then "Loading everything around…" else "Loading the world…"
		tip.Text = T.Tips[math.floor(elapsed / cfg.TipSeconds) % #T.Tips + 1]
		skip.Visible = elapsed >= cfg.SkipAfter
		if base >= 1 or elapsed >= cfg.MaxSeconds then
			fill.Size = UDim2.fromScale(1, 1)
			value.Text = "100%"
			close()
		end
	end)
end

ReplicatedFirst:RemoveDefaultLoadingScreen()
show(started)

if GameConfig.DevMode then
	player:GetAttributeChangedSignal("DevShowLoading"):Connect(function()
		if player:GetAttribute("DevShowLoading") then
			show(os.clock())
		end
	end)
end
