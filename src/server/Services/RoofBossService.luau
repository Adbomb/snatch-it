-- Босс на крыше музея (D101 шаг 6): у игрока, чей пойманный босс выбран на крышу (DataService.Throw(player).roof —
-- биом босса), на крыше музея Б стоит живая копия босса — BossService.Preview, уменьшенная целиком и поставленная по
-- Shared/RoofBossRules (рост 25, у скелета с Crown — по макушке; самый большой на крыше, лицом к площади), лапами на плите места (отделка — меш
-- RoofStone). Модель — Plot_N.RoofBoss с копией Boss; у Boss тег RoofBoss и атрибуты
-- Zone, State, StateAt — позы считает каждый клиент (Controllers/BossAnimController), сервер его не двигает.
-- Без столкновений. У биома без модели босса крыша пустая (доход идёт — IncomeService.RoofOf).
-- Показ — после загрузки музея (PlayerSession) и после смены босса на крыше (ThrowService), снятие — при выходе.
-- Копия собирается по сети (меши), поэтому у каждого показа номер: устаревшая сборка не ставится.
-- Пока босса на крыше нет, на его плите — подпись «BOSS SPOT» (RoofAccessService, D123).
-- Конец боя с псом (D140): Strike — молния ставит босса на крышу: до мига ShowAt клиенты его прячут (BossAnimController),
-- потом он рычит Throw.Show.BossFight.Growl с и засыпает.
-- Босс с новым телом (у скелета есть Roof, D142 п. 12) на крыше живёт: просыпается сам, а после своего боя стоит до конца
-- грозы. Что он делает — считает Shared/RoofBossLife, отсюда только атрибуты LifePhase, GrowlAt, RiseAt, LieAt, LastLie;
-- гроза кончилась раньше — LieAt переносится.
-- Зависит от BossService, DataService, PlotService, RoofAccessService, StormService, Shared/RoofBossRules,
-- Shared/RoofBossLife, Config/MuseumSet.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Battle = require(ReplicatedStorage.Shared.Config.Battle)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)
local Layout = MuseumSet.Layout -- раскладка музея по набору (D117)
local RoofBossLife = require(ReplicatedStorage.Shared.RoofBossLife)
local RoofBossRules = require(ReplicatedStorage.Shared.RoofBossRules)
local Server = ServerScriptService.Server
local BossService = require(Server.Services.BossService)
local DataService = require(Server.Services.DataService)
local PlotService = require(Server.Services.PlotService)
local RoofAccessService = require(Server.Services.RoofAccessService)
local StormService = require(Server.Services.StormService)

local NAME = "RoofBoss"
local TAG = "RoofBoss"
-- Босс на крыше дремлет: дыхание сна и «Z z z» — живой, но спокойный (бой и шаг на крыше не нужны).
local STATE = "Sleep"
local PLOTS = #MuseumSet.Map.Plots

local RoofBossService = {}

local versions: { [any]: number } = {}

local function clear(plot: PlotService.Plot)
	local old = plot.model:FindFirstChild(NAME)
	if old then
		old:Destroy()
	end
	RoofAccessService.ShowLabel(plot, RoofAccessService.Boss, true)
end

-- Уменьшенная копия босса zone на месте крыши участка plot — ещё не в мире и без тега. Копия-источник не меняется.
-- nil — размеры копии негодны.
function RoofBossService.Copy(plot: PlotService.Plot, zone: number, source: Model): Model?
	local boss = source:Clone()
	-- копия собрана в масштабе 1, оси габарита — оси модели (лицо +Z). rig.Room — место на все позы крыши сразу (сон, рык,
	-- засыпание): в покое новый пёс (D142) уже, чем во сне, и лапы свисали бы с крыши
	local box, size = boss:GetBoundingBox()
	local offset = boss:GetPivot():ToObjectSpace(box)
	-- rig.Crown — рост по макушке: рюкзак Барахольщика выше головы в счёт роста не идёт; rig.Top — а посох короля не выше предела
	local rig = BossService.RigOf(zone)
	local room = rig.Room
	local scale = RoofBossRules.Fit(size, room and room.Max - room.Min, rig.Crown, rig.Top)
	if room then
		offset, size = CFrame.new((room.Min + room.Max) / 2), room.Max - room.Min
	end
	if scale <= 0 then
		boss:Destroy()
		return nil
	end
	boss:ScaleTo(scale)
	offset = CFrame.new(offset.Position * scale) * offset.Rotation
	local origin = plot.floorOrigin * CFrame.new(0, -Layout.Size.Floor, 0) -- начало музея: фасад на земле
	boss:PivotTo(origin * RoofBossRules.BoxFrame(size * scale) * offset:Inverse())
	boss.Name = "Boss"
	boss:SetAttribute("Zone", zone)
	boss:SetAttribute("State", STATE)
	boss:SetAttribute("StateAt", workspace:GetServerTimeNow())
	boss:SetAttribute("Moving", false)
	boss:SetAttribute("RoofScale", scale)
	if rig.Roof then -- просыпается сам, на каждой крыше в своё время
		boss:SetAttribute("LifePhase", (plot.index - 1) / PLOTS * GameConfig.RoofBossLife.Every)
	end
	return boss
end

-- Молния в миг at: живой босс вскакивает и рычит, потом стоит до конца идущей грозы.
local function rise(boss: Model, at: number, rig: any)
	local t = workspace:GetServerTimeNow()
	boss:SetAttribute("LastLie", RoofBossLife.Down(rig, RoofBossLife.Spec(boss)))
	boss:SetAttribute("RiseAt", t)
	boss:SetAttribute("LieAt", math.max(at, StormService.Over() or at))
	boss:SetAttribute("GrowlAt", at)
end

-- Гроза кончилась, оборвалась или сменилась новой: своя кончается не позже, чем было решено.
local function calmer()
	local t = workspace:GetServerTimeNow()
	local over = StormService.Over() or t
	for _, boss in CollectionService:GetTagged(TAG) do
		local lieAt = boss:GetAttribute("LieAt")
		if type(lieAt) == "number" and lieAt > t and over < lieAt then
			boss:SetAttribute("LieAt", over)
		end
	end
end

local function setState(boss: Model, state: string, at: number)
	boss:SetAttribute("FromState", boss:GetAttribute("State"))
	boss:SetAttribute("FromAt", boss:GetAttribute("StateAt"))
	boss:SetAttribute("StateAt", at)
	boss:SetAttribute("State", state)
end

-- Рык с мига at, потом сон. Новый удар или уборка — прежний порядок бросает.
local function growl(boss: Model, at: number)
	local rig = BossService.RigOf(boss:GetAttribute("Zone") :: number)
	if rig.Roof then
		rise(boss, at, rig)
		return
	end
	boss:SetAttribute("GrowlAt", at)
	local function later(moment: number, state: string)
		task.delay(moment - workspace:GetServerTimeNow(), function()
			if boss.Parent and boss:GetAttribute("GrowlAt") == at then
				setState(boss, state, moment)
			end
		end)
	end
	if boss:GetAttribute("State") ~= "Victory" then
		later(at, "Victory")
	end
	local asleep = at + GameConfig.Throw.Show.BossFight.Growl
	later(asleep, "FallAsleep")
	later(asleep + Battle.Timeline.FallAsleep, STATE)
end

-- strikeAt — босса приносит молния (Strike): до неё клиенты его не показывают. fought — с ним был бой: рычит.
local function build(plot: PlotService.Plot, zone: number, source: Model, strikeAt: number?, fought: boolean): Model?
	local boss = RoofBossService.Copy(plot, zone, source)
	if not boss then
		return nil
	end
	boss:SetAttribute("ShowAt", strikeAt)
	if fought and not BossService.RigOf(zone).Roof then -- молния приносит его уже рычащим: до неё он скрыт, и спящим его никто не увидит
		boss:SetAttribute("State", "Victory")
		boss:SetAttribute("StateAt", strikeAt)
	end
	local holder = Instance.new("Model")
	holder.Name = NAME
	holder:SetAttribute("Zone", zone)
	boss.Parent = holder
	holder.Parent = plot.model
	RoofAccessService.ShowLabel(plot, RoofAccessService.Boss, false)
	CollectionService:AddTag(boss, TAG)
	return holder
end

-- Показать босса крыши владельца (или убрать, если на крыше никого). Повторный вызов заменяет прежний показ. strikeAt —
-- миг молнии после боя (часы сервера): рычит только тот, с кем был бой.
local function show(player: any, strikeAt: number?)
	local version = (versions[player] or 0) + 1
	versions[player] = version
	local plot = PlotService.GetPlotOf(player)
	if not plot then
		return
	end
	local throw = DataService.Throw(player)
	local zone = throw and throw.roof
	local shown = plot.model:FindFirstChild(NAME)
	if type(zone) ~= "number" then
		clear(plot)
		return
	end
	local fought = strikeAt ~= nil and GameConfig.Throw.Show.BossFight.Bosses[zone] == true
	if shown and shown:GetAttribute("Zone") == zone then
		local boss = shown:FindFirstChild("Boss")
		if fought and boss and boss:IsA("Model") then
			growl(boss, strikeAt :: number)
		end
		return -- тот же босс уже стоит
	end
	task.spawn(function()
		local source = BossService.Preview(zone) -- ждёт меши при первой сборке
		if versions[player] ~= version or PlotService.GetPlotOf(player) ~= plot then
			return -- игрок вышел или босса сменили, пока копия собиралась
		end
		clear(plot)
		local holder = if source then build(plot, zone, source, strikeAt, fought) else nil
		if fought and holder then
			growl(holder:FindFirstChild("Boss") :: Model, strikeAt :: number)
		end
	end)
end

function RoofBossService.Show(player: any)
	show(player)
end

-- Молния в крышу в миг at (часы сервера) — конец боя (D140).
function RoofBossService.Strike(player: any, at: number)
	show(player, at)
end

-- Убрать босса с крыши участка игрока (выход).
function RoofBossService.Hide(player: any)
	versions[player] = (versions[player] or 0) + 1
	local plot = PlotService.GetPlotOf(player)
	if plot then
		clear(plot)
	end
end

function RoofBossService.Init()
	for _, name in { "StormAt", "StormCut" } do
		ReplicatedStorage:GetAttributeChangedSignal(name):Connect(calmer)
	end
	Players.PlayerRemoving:Connect(function(player)
		versions[player] = nil
	end)
end

-- Для серверных тестов: имя модели на участке и тег копии.
RoofBossService.Name = NAME
RoofBossService.Tag = TAG

return RoofBossService
