-- Инструменты проверки только в Studio (GameConfig.DevMode): папка ServerStorage.DevTools с BindableFunction,
-- которые вызывает MCP (require из MCP даёт отдельную копию модулей без данных игроков, BUGS.md).
-- В опубликованной игре не создаётся. Зависит от DataService, GymService, GameConfig.
--   Info(userId) → { coins, strength, dumbbellLevel, museumLevel }
--   GiveCoins(userId, amount) → новые монеты (пока нет экономики шага 7)
--   RunServerTests(filter?) → отчёт серверных тестов на двух тестовых игроков (Server/Tests/ServerTests); filter —
--   часть имени теста. Из MCP — атрибутом RunTests ("" — все), отчёт — атрибут TestReport
--   TimeScale(scale) / TimeSkip(phase, secondsBefore) / TimeReset() → ускорение и переход к фазе (D37); из MCP —
--   атрибутом Command («TimeSkip DoomNight 5», «GiveCoins <userId> <сумма>»…), ответ — атрибут CommandResult
--   Battle(userId, slot) → бой настоящим персонажем с псом за предмет слота (показ анимаций)
--   BossState(state) → состояние пса для показа анимаций
--   Showroom(boss?, origin?) → все предметы коллекции босса в ряд (папка __Showroom, только показ)
--   Каньоны зон 1–4 по видео (docs/LEVELS_VIDEO_SPEC.md §8 п.4–5) — командами атрибутом (DevTools.Canyon):
--   «CanyonLong <N> [копий] | off» — длинная зона: вид зоны N повторён подряд (по умолчанию 5 × 48 = 240 н) вне острова
--   (x = CanyonThemes.Long.Origin), за ней хвост в дымку (D83 п.10, Canyon.BuildTail, без столкновений), папка
--   workspace.__CanyonLong (не сохраняется в место);
--   «CanyonCam <userId> <N> <long|map> | <userId> off» — камера кадра сравнения §x.8 у игрока (DevCanyonController):
--   long — в длинной зоне, map — в настоящей зоне N карты; свет, небо, частицы и острова — зоны N.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")
local ServerStorage = game:GetService("ServerStorage")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local DataService = require(ServerScriptService.Server.Services.DataService)
local GymService = require(ServerScriptService.Server.Services.GymService)
local MapLayout = require(ServerScriptService.Server.World.MapLayout)
local HonestRun = require(ServerScriptService.Server.Util.HonestRun)

local DevTools = {}

-- «DevWalk <userId> <куда>» (D133, только Studio): куда идти — точкой в атрибут игрока DevWalk, а ведёт персонажа его
-- клиент (DevWalkController), ничего не перенося. Ответ — «ок»; дошёл или застрял — атрибут DevWalkState у клиента.
local walks = 0
local presses = 0 -- касания «ThrowPress»
function DevTools.Walk(words: { string }): string
	local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
	local character = player and player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local where = words[3] or ""
	if not player or not root or not root:IsA("BasePart") then
		return "нет игрока"
	end
	local plot = require(ServerScriptService.Server.Services.PlotService).GetPlotOf(player)
	local line: string
	local function at(kind: string, v: Vector3): string
		return ("%s %.2f %.2f %.2f"):format(kind, v.X, v.Y, v.Z)
	end
	if where == "strip" then
		local edge = MapLayout.ThrowEdge
		local most = edge.halfX - GameConfig.Dev.WalkSide -- не на самый край: шаг в сторону — уже не полоса
		local x = math.clamp(root.Position.X, -most, most)
		line = at("strip", Vector3.new(x, MapLayout.Heights.Ground, (edge.z0 + edge.z1) / 2))
	elseif where == "home" then
		if not plot then
			return "нет участка"
		end
		line = at("point", plot.floorOrigin * GameConfig.Dev.WalkHome)
	elseif where == "slot" then
		local slot = tonumber(words[4]) or 1
		local part = plot and (plot.showcases[slot] or plot.roofSpots[slot])
		if not part then
			return "нет места"
		end
		local half = part.Size / 2 + Vector3.one * GameConfig.Dev.WalkSlot
		local turned = math.abs(part.CFrame.RightVector.X) < 0.5 -- место повёрнуто на четверть: стороны меняются
		line = at("box", part.Position + Vector3.new(0, part.Size.Y / 2, 0))
			.. (" %.2f %.2f"):format(if turned then half.Z else half.X, if turned then half.X else half.Z)
	elseif where == "ahead" then
		line = "ahead " .. (tonumber(words[4]) or 0)
	elseif where == "stop" then
		line = "stop"
	else
		local x, z = tonumber(where), tonumber(words[4])
		if not x or not z then
			return "DevWalk <userId> strip | home | slot <место> | <x> <z> [y] | ahead <сколько> | stop"
		end
		line = at("point", Vector3.new(x, tonumber(words[5]) or root.Position.Y, z))
	end
	walks += 1
	player:SetAttribute("DevWalk", walks .. " " .. line)
	return "ок"
end

-- D130: атрибуты HatchAfter (с) и HatchBall папки DevTools — монстры команд Exhibit, Keep и прочих закрыты на столько
-- секунд в этом Ловибуме; без них — открыты.
local function devHatch(): (number?, string?)
	local folder = ServerStorage:FindFirstChild("DevTools")
	local after = folder and folder:GetAttribute("HatchAfter")
	if type(after) ~= "number" then
		return nil, nil
	end
	return workspace:GetServerTimeNow() + after, (folder :: any):GetAttribute("HatchBall") or "Boom"
end

local function bind(folder: Folder, name: string, handler: (Player, ...any) -> any)
	local fn = Instance.new("BindableFunction")
	fn.Name = name
	fn.OnInvoke = function(userId: number, ...)
		if name ~= "Info" and HonestRun.On() then -- смотреть можно, менять — нет (D133)
			return HonestRun.Refuse(name)
		end
		local player = Players:GetPlayerByUserId(userId)
		if not player then
			return nil
		end
		return handler(player, ...)
	end
	fn.Parent = folder
end

function DevTools.Init()
	if not (RunService:IsStudio() and GameConfig.DevMode) then
		return
	end
	HonestRun.Init()
	local folder = Instance.new("Folder")
	folder.Name = "DevTools"
	bind(folder, "Info", function(player)
		local data = DataService.GetData(player)
		return data
			and {
				coins = data.coins,
				strength = data.strength,
				dumbbellLevel = data.dumbbellLevel,
				museumLevel = data.museumLevel,
				museumPower = GymService.MuseumPower(player),
			}
	end)
	bind(folder, "GiveCoins", function(player, amount: number)
		local coins = DataService.AddCoins(player, amount)
		GymService.SyncAttributes(player)
		return coins
	end)
	-- Бой настоящим персонажем для показа анимаций (тот же BattleService.Begin, что у подсказки «Забрать»). bossHp и
	-- bossDamage — только на этот бой (сильный игрок иначе побеждает с одного удара), потом числа возвращаются.
	bind(folder, "Battle", function(player, slot: number, bossHp: number?, bossDamage: number?)
		local Battle = require(ReplicatedStorage.Shared.Config.Battle)
		local BossLootService = require(ServerScriptService.Server.Services.BossLootService)
		local BattleService = require(ServerScriptService.Server.Services.BattleService)
		local _, part = BossLootService.SlotItem(1, slot)
		local character = player.Character
		if not part or not character then
			return "слот пуст или нет персонажа"
		end
		character:PivotTo(CFrame.new(part.Position + Vector3.new(0, 1, 5)))
		task.wait(0.3)
		local cfg = Battle.Bosses[1]
		local savedHp, savedDamage = cfg.HP, cfg.Damage
		cfg.HP, cfg.Damage = bossHp or savedHp, bossDamage or savedDamage
		local started = BattleService.Begin(player, 1, slot) ~= nil
		cfg.HP, cfg.Damage = savedHp, savedDamage
		return started
	end)
	-- Состояние пса для показа анимаций (Sleep, Wake, StandUp, ToCombat, Combat, Victory, Defeat, Return, FallAsleep).
	local bossState = Instance.new("BindableFunction")
	bossState.Name = "BossState"
	bossState.OnInvoke = function(state: string): any
		if HonestRun.On() then
			return HonestRun.Refuse("BossState")
		end
		local BossService = require(ServerScriptService.Server.Services.BossService)
		local boss = BossService.Get(1)
		if boss then
			BossService.SetState(boss, state)
		end
		return boss ~= nil
	end
	bossState.Parent = folder
	-- Выставка всех предметов коллекции босса в ряд на поле Safe Zone (только показ, без реестра и подсказок).
	local showroom = Instance.new("BindableFunction")
	showroom.Name = "Showroom"
	showroom.OnInvoke = function(boss: number?, origin: Vector3?): any
		if HonestRun.On() then
			return HonestRun.Refuse("Showroom")
		end
		local Items = require(ReplicatedStorage.Shared.Config.Items)
		local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
		local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory)
		local old = workspace:FindFirstChild("__Showroom")
		if old then
			old:Destroy()
		end
		local hall = Instance.new("Folder")
		hall.Name = "__Showroom"
		hall.Archivable = false
		local ids = {}
		for id, def in Items do
			if def.boss == (boss or 1) then
				table.insert(ids, id)
			end
		end
		table.sort(ids, function(a, b)
			local ra, rb = Rarities.Rank(Items[a].rarity), Rarities.Rank(Items[b].rarity)
			return if ra == rb then a < b else ra < rb
		end)
		local start = origin or Vector3.new(-60, 0.1, 70)
		for i, id in ids do
			local part = ItemFactory.Create(id)
			local row, col = (i - 1) // 10, (i - 1) % 10
			local x = start.X + col * 6
			local z = start.Z - row * 9
			part.CFrame = CFrame.new(x, start.Y + part.Size.Y / 2, z) -- лицом к −Z (к коридору уровней)
			part.Parent = hall
		end
		hall.Parent = workspace
		return #ids
	end
	showroom.Parent = folder
	local runTests = Instance.new("BindableFunction")
	runTests.Name = "RunServerTests"
	runTests.OnInvoke = function(filter: string?): any
		if HonestRun.On() then
			return HonestRun.Refuse("RunServerTests")
		end
		return require(ServerScriptService.Server.Tests.ServerTests).Run(filter)
	end
	runTests.Parent = folder
	-- Запуск тестов атрибутом (MCP): folder.RunTests = "" (все) или часть имени. Тесты идут в потоке этого скрипта —
	-- Studio не даёт потоку MCP вызывать BindableFunction с правами игры (Capabilities: Network, 2026-11-05).
	-- Отчёт — атрибут TestReport («идёт» → текст отчёта) и строка «[ServerTests] …» в Output.
	folder:GetAttributeChangedSignal("RunTests"):Connect(function()
		local filter = folder:GetAttribute("RunTests")
		if type(filter) ~= "string" then
			return
		end
		folder:SetAttribute("RunTests", nil)
		if HonestRun.On() then
			folder:SetAttribute("TestReport", HonestRun.Refuse("RunTests"))
			return
		end
		folder:SetAttribute("TestReport", "идёт")
		task.spawn(function()
			local ok, report = pcall(function()
				local plots = {} -- атрибут TestPlots "5,2" — на каких участках (только этот запуск и следующие, пока он есть)
				for index in string.gmatch(folder:GetAttribute("TestPlots") or "", "%d+") do
					table.insert(plots, tonumber(index))
				end
				return require(ServerScriptService.Server.Tests.ServerTests).Run(
					if filter == "" then nil else filter,
					if #plots > 0 then plots else nil
				)
			end)
			local text = if ok then report else "ошибка: " .. tostring(report)
			folder:SetAttribute("TestReport", text)
			-- и в Output: журнал MCP читает и тогда, когда вызовы на сервере Play не отвечают (BUGS.md, 2026-12-12)
			-- по строке: длинный текст Studio обрезает до ~1000 знаков, и имя упавшего теста пропадает; итог — последним
			local rows = string.split(text, "\n")
			for index = 2, #rows do
				print("[ServerTests] · " .. rows[index])
			end
			print("[ServerTests] " .. rows[1])
		end)
	end)
	local TimeService = require(ServerScriptService.Server.Services.TimeService)
	for name, handler in
		{
			TimeScale = TimeService.SetScale,
			TimeSkip = TimeService.SkipTo,
			TimeReset = TimeService.ResetClock,
		} :: { [string]: (...any) -> any }
	do
		local fn = Instance.new("BindableFunction")
		fn.Name = name
		fn.OnInvoke = function(...)
			if HonestRun.On() then
				return HonestRun.Refuse(name)
			end
			local state = handler(...)
			return state and ("%s, день %d"):format(state.phase, state.day) or nil
		end
		fn.Parent = folder
	end
	-- Команды атрибутом (MCP, проверка несколькими клиентами): folder.Command = "TimeSkip DoomNight 5 [quiet]" (quiet —
	-- круг может стать тихим, D126) |
	-- "TimeScale 10" | "TimeReset" | "GiveCoins <userId> <сумма>" | "MuseumLevel <userId> <1..10>" |
	-- "GiveDefense <userId> <вид> <сколько> [уровень музея]" | "Exhibit <userId> <место> [предмет] [редкость]" |
	-- "InstallDefense <userId> <вид> <x,z | Entrance | Gallery>" | "Strength <userId> <сила>" (только Studio, D53) |
	-- D55: "Lovibums <userId> <вид> <n>" | "Tutorial <userId> <шаг>" | "CatchRoll <0…1 | off>" |
	-- D104: "Guide <userId> <0…6>" (шаг обучения, D119) |
	-- "BossSlot <босс> <место> <предмет>" | "Fight <userId> <босс> <место> [сила]" |
	-- "FightTest <босс> <HP бойца | -> <HP босса | -> [x z]" (этап C босса 10) | "ThrowScale <период> <фаза> | off" |
	-- "DevWalk <userId> strip | home | slot <место> | <x> <z> [y] | ahead <сколько> | stop" (D133: персонаж идёт сам) |
	-- "ThrowPut <userId>" (перенос на полосу, только съёмка и тесты) | "ThrowPress <userId> [место 0…1]" (касание на шкале; место — ждать, пока бегунок
	-- поднимется до него) | "ThrowItem <предмет> [редкость]" |
	-- "ToCannon <userId>" (кнопка «To Cannon», D116) |
	-- "Carry <userId> <предмет> [редкость]" (сразу в руки) | "RoofShow <участок> …" (босс и Легендарные на крыше, D112) |
	-- "MuseumFill <участки… | all> [off]" (все места музея живыми монстрами для показа — замер D114) |
	-- "Storm [с какой секунды] | cut | off" (гроза на весь сервер без боя, D140; cut — уходит, как в подготовку к Судной ночи) |
	-- "OwnerTest <userId> Fill|Raid|Tutorial|Boss|Storm" (обработчики кнопок тестового сервера владельца; профиль — только в памяти) |
	-- "Keep <userId> <предмет> [редкость]" (особь в инвентарь через сундук) | "Card <userId> <действие> <uid | предмет> [место]"
	-- (кнопки карточки инвентаря: Display, Remove, Replace, Move, Rotate) |
	-- "ThrowSell <userId>" (продать пойманное из рук) |
	-- "DevStore <userId> <товар | restricted | allowed>" (магазин за Robux без покупки, D143) |
	-- "CannonBoard <userId> [x]" | "CannonCancel <userId>" (D102: на полосу — пушка и посадка; выход прыжком) |
	-- "CannonGhost <userId> <x> [с]" (D102: чужая пушка рядом, заряд и полёт — копия персонажа) |
	-- "ThrowLand <x> | off" (Ловибум следующего броска — у стены каньона, D80) |
	-- "MonsterStage <userId> <предмет> <front|34|side|back|face|turn|run|eyes|off> [с] [редкость]" (записи монстров D78).
	-- Выполняются в потоке этого скрипта (как RunTests),
	-- ответ — атрибут CommandResult.
	folder:GetAttributeChangedSignal("Command"):Connect(function()
		local line = folder:GetAttribute("Command")
		if type(line) ~= "string" then
			return
		end
		folder:SetAttribute("Command", nil)
		local words = string.split(line, " ")
		local ok, result = pcall(function(): any
			local command = words[1]
			local refusal = HonestRun.Refuse(command)
			if refusal then
				return refusal
			elseif command == "DevWalk" then
				return DevTools.Walk(words)
			elseif command == "TimeSkip" then
				local state = TimeService.SkipTo(words[2] :: any, tonumber(words[3]), words[4] == "quiet")
				return state and ("%s, день %d"):format(state.phase, state.day)
			elseif command == "TimeScale" then
				TimeService.SetScale(tonumber(words[2]) or 1)
				return "ок"
			elseif command == "TimeReset" then
				TimeService.ResetClock()
				return "ок"
			elseif command == "Fight" then
				-- «Fight <userId> <босс> <место> [сила]»: бой настоящим персонажем (показ анимаций и проверка в Play,
				-- интеграция босса 4) — тот же BattleService.Begin, что после поимки; сила — только для проверки в Studio.
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local zone, slot = tonumber(words[3]) or 1, tonumber(words[4]) or 1
				local BossLootService = require(ServerScriptService.Server.Services.BossLootService)
				local BattleService = require(ServerScriptService.Server.Services.BattleService)
				local _, part = BossLootService.SlotItem(zone, slot)
				if not player or not player.Character or not part then
					return "нет игрока, персонажа или предмета в слоте"
				end
				if words[5] then
					local data = DataService.GetData(player)
					DataService.AddStrength(player, (tonumber(words[5]) or 0) - (data and data.strength or 0))
				end
				player.Character:PivotTo(CFrame.new(part.Position + Vector3.new(0, 3, 5)))
				task.wait(0.3)
				return if BattleService.Begin(player, zone, slot)
					then "бой начат"
					else "бой не начался"
			elseif command == "FightTest" then
				-- «FightTest <босс> <HP бойца | -> <HP босса | -> [x z]» (этап C босса 10, проверка живым персонажем):
				-- HP только этого боя (длинный бой, победа, поражение) и место бойца в осях босса (x — левый бок босса,
				-- z — вперёд), лицом к боссу. Профиль, сила и числа боя не меняются.
				local BattleService = require(ServerScriptService.Server.Services.BattleService)
				local fight = BattleService.Handlers.Fight(tonumber(words[2]) or 0)
				if not fight then
					return "боя нет"
				end
				local hp, bossHp = tonumber(words[3]), tonumber(words[4])
				if hp then
					fight.hp, fight.maxHp = hp, hp
					fight.player:SetAttribute("BattleMaxHP", hp)
				end
				if bossHp then
					fight.bossHp, fight.bossMax = bossHp, bossHp
					fight.boss.model:SetAttribute("MaxHP", bossHp)
				end
				local x, z = tonumber(words[5]), tonumber(words[6])
				local character = fight.player.Character
				if x and z and character then
					local boss = fight.boss
					local at = boss.root.CFrame:PointToWorldSpace(Vector3.new(x, 0, z))
					local y = boss.home.Position.Y + 3
					local look = Vector3.new(boss.root.Position.X, y, boss.root.Position.Z)
					character:PivotTo(CFrame.lookAt(Vector3.new(at.X, y, at.Z), look))
				end
				local hpText = ("HP %.0f / %.0f"):format(fight.hp, fight.maxHp)
				return ("%s, босс %.0f / %.0f"):format(hpText, fight.bossHp, fight.bossMax)
			elseif command == "CanyonLong" or command == "CanyonCam" then
				return DevTools.Canyon(words)
			elseif command == "GiveCoins" then
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				if not player then
					return "нет игрока"
				end
				local coins = DataService.AddCoins(player, tonumber(words[3]) or 0)
				GymService.SyncAttributes(player)
				return coins
			elseif command == "MuseumLevel" or command == "GiveDefense" then
				-- проверка защиты (D47) и музея D48-C: уровень музея — сколько устройств можно поставить и сколько мест
				-- открыто (здание и места перестраиваются); устройство в запас — в том числе капкан, у которого нет
				-- утверждённой цены. Только в Studio. Ниже занятых мест уровень не опускается.
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local data = player and DataService.GetData(player)
				if not player or not data then
					return "нет игрока"
				end
				local DefenseService = require(ServerScriptService.Server.Services.DefenseService)
				if command == "MuseumLevel" then
					local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
					local level = math.clamp(math.floor(tonumber(words[3]) or 1), 1, 10)
					local open = GameConfig.Museum.SlotsByLevel[level]
					for _, record in data.items do
						if
							type(record) == "table"
							and record.place == "slot"
							and (record.slot or 0) > open
							and not RoofSlots.Is(record.slot)
						then
							return ("на месте %d экспонат — уровень ниже не ставится"):format(
								record.slot
							)
						end
					end
					data.museumLevel = level
					local PlotService = require(ServerScriptService.Server.Services.PlotService)
					local InventoryService = require(ServerScriptService.Server.Services.InventoryService)
					local plot = PlotService.GetPlotOf(player)
					if plot then
						PlotService.ShowLevel(plot, level)
					end
					InventoryService.Sync(player)
				else
					-- «GiveDefense <userId> <вид> <сколько> [уровень]»: в запас музея этого уровня (D56; без уровня —
					-- текущий уровень музея игрока)
					local DefenseRules = require(ReplicatedStorage.Shared.DefenseRules)
					local defense = DataService.Defense(player)
					local kind = words[3]
					if not DefenseRules.IsType(kind) then
						return "виды: " .. table.concat(DefenseRules.Types, ", ")
					end
					local count = math.max(0, math.floor(tonumber(words[4]) or 1))
					DefenseRules.Add(defense.owned, kind, tonumber(words[5]) or data.museumLevel, count)
				end
				DefenseService.Sync(player)
				return "ок"
			elseif command == "Exhibit" then
				-- подготовка проверки краж (D48-C, ТЗ «D49 — финальное тестирование»): экспонат на место slot тем же
				-- путём, что в игре — предмет на карте у игрока → «Поднять» → «Выставить» (обработчики подсказок, все
				-- проверки сервера: владелец, открытое место, фаза дня, расстояние). Игрока переносит к постаменту. Если в
				-- руках уже монстр (после броска, D104) — выставляется он, нового предмета нет.
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local slot = tonumber(words[3])
				local Server = ServerScriptService.Server
				local PlotService = require(Server.Services.PlotService)
				local plot = player and PlotService.GetPlotOf(player)
				local showcase = plot and slot and plot.showcases[slot]
				local root = player and player.Character and player.Character:FindFirstChild("HumanoidRootPart")
				if not plot or not showcase or not root then
					return "нет игрока, участка или места"
				end
				local CarryService = require(Server.Services.CarryService)
				local ItemRegistry = require(Server.Services.ItemRegistry)
				local MuseumService = require(Server.Services.MuseumService)
				local ItemFactory = require(Server.Util.ItemFactory)
				local stand = showcase.CFrame * CFrame.new(0, 0, -showcase.Size.Z / 2 - 2.5) -- перед постаментом любой ширины
				root.CFrame = CFrame.lookAt(stand.Position, showcase.Position)
				local carried = ItemRegistry.GetCarriedBy(player)
				if carried then
					MuseumService.Handlers.Display(player, plot, slot)
					local shown = ItemRegistry.Get(carried)
					return if shown and shown.state == "Displayed"
						then ("из рук на месте %d"):format(slot)
						else "не выставлено: " .. tostring(shown and shown.state)
				end
				local items = workspace:FindFirstChild("__DevItems") or Instance.new("Folder")
				items.Name = "__DevItems"
				items.Archivable = false
				items.Parent = workspace
				local itemId = words[4] or "Z3BonsaiCrab"
				local rarity = words[5] -- редкость особи (D100; у нового монстра зоны — лицо и рост, D110)
				local part = ItemFactory.Create(itemId, rarity)
				part.Anchored = true
				part.CFrame = root.CFrame * CFrame.new(0, 0, -2)
				part.Parent = items
				local uid = if rarity
					then ItemRegistry.CreateReward(itemId, part, 1, rarity, 1, devHatch())
					else ItemRegistry.CreateOnMap(itemId, part)
				CarryService.RegisterMapItem(uid, part)
				if rarity then
					ItemRegistry.Transition(uid, "Carried", { carrier = player })
					CarryService.AttachCarried(player, uid)
				else
					CarryService.Handlers.Pickup(player, uid)
				end
				MuseumService.Handlers.Display(player, plot, slot)
				local entry = ItemRegistry.Get(uid)
				return if entry and entry.state == "Displayed"
					then ("%s на месте %d"):format(itemId, slot)
					else "не выставлено: " .. tostring(entry and entry.state)
			elseif command == "InstallDefense" then
				-- подготовка проверки защиты: установка тем же обработчиком, что окно «Защита» (подготовка, лимит,
				-- зоны D48-C). Место — "x,z" в осях участка или имя места (Entrance, Gallery).
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				if not player then
					return "нет игрока"
				end
				local DefenseService = require(ServerScriptService.Server.Services.DefenseService)
				local kind = words[3]
				local x, z = string.match(words[4] or "", "^(%-?[%d%.]+),(%-?[%d%.]+)$")
				local spot: any = if x then Vector3.new(tonumber(x) :: number, 0, tonumber(z) :: number) else words[4]
				DefenseService.Handlers.Action(player, "Install", kind, spot)
				local installed = DefenseService.Handlers.Museum(player.UserId).installed[kind]
				return if installed
					then "установлено"
					else "отказ (см. уведомление игроку)"
			elseif command == "BossSlot" then
				-- «BossSlot <босс> <место> <предмет>» — в слот у босса именно этот предмет (показ и проверка каждого
				-- существа коллекции: вид, анимации, поимка); после рассвета слоты снова случайные. Только в Studio.
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local Items = require(ReplicatedStorage.Shared.Config.Items)
				local boss, slot, itemId = tonumber(words[2]), tonumber(words[3]), words[4]
				local def = itemId and Items[itemId]
				if not def or def.boss ~= boss or not slot or slot < 1 or slot > 4 then
					return "BossSlot <босс> <1–4> <предмет этого босса>"
				end
				local BossLootService = require(ServerScriptService.Server.Services.BossLootService)
				BossLootService.Handlers.FillWith(boss :: number, slot, itemId)
				local uid = BossLootService.SlotItem(boss :: number, slot)
				return if uid then ("%s в слоте %d"):format(itemId, slot) else "не положено"
			elseif command == "Carry" then
				-- «Carry <userId> <предмет> [редкость]» (только Studio): особь сразу в руки игрока, без броска и поимки
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local Items = require(ReplicatedStorage.Shared.Config.Items)
				local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory)
				local ItemRegistry = require(ServerScriptService.Server.Services.ItemRegistry)
				local CarryService = require(ServerScriptService.Server.Services.CarryService)
				local target = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local itemId, rarity = words[3] or "", words[4] or "Common"
				if not target or not Items[itemId] or ItemRegistry.GetCarriedBy(target) then
					return "нет игрока или предмета, либо руки заняты"
				end
				local part = ItemFactory.Create(itemId, rarity)
				part.Parent = workspace
				local uid = ItemRegistry.CreateReward(itemId, part, 1, rarity, 1, devHatch())
				CarryService.RegisterMapItem(uid, part)
				if not ItemRegistry.Transition(uid, "Carried", { carrier = target }) then
					return "реестр отказал"
				end
				return tostring(CarryService.AttachCarried(target, uid))
			elseif command == "ThrowItem" then
				-- записи D79 (только Studio): «ThrowItem <предмет> [редкость]» — существо следующего броска
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local Items = require(ReplicatedStorage.Shared.Config.Items)
				if not Items[words[2] or ""] then
					return "нет предмета " .. tostring(words[2])
				end
				local ThrowService = require(ServerScriptService.Server.Services.ThrowService)
				ThrowService.ForceItem = words[2]
				-- [редкость] — редкость особи (D110: лицо, рост и ступень сцены нового монстра)
				ThrowService.ForceRarity = words[3]
				return "следующий бросок: " .. words[2] .. " " .. (words[3] or "")
			elseif command == "ThrowSell" then
				-- 2026-12-20 (только Studio): «ThrowSell <userId>» — продать пойманное из рук, чтобы снять следующий бросок
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				if not RunService:IsStudio() or not player then
					return "только в Studio, игроку"
				end
				local ThrowService = require(ServerScriptService.Server.Services.ThrowService)
				return if ThrowService.SellCarried(player) then "продано" else "в руках пусто"
			elseif command == "ThrowRolls" then
				-- D75 (только Studio): «ThrowRolls <существо> <предмет> <босс>» — случайные числа 0…1 следующего
				-- броска по очереди (ThrowService.Random): 0.999 — самая редкая ступень; после броска — снова случайно
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local ThrowService = require(ServerScriptService.Server.Services.ThrowService)
				local rolls: { number } = {}
				for i = 2, #words do
					table.insert(rolls, math.clamp(tonumber(words[i]) or 0, 0, 0.9999))
				end
				ThrowService.Random = function(): number
					local value = table.remove(rolls, 1)
					if #rolls == 0 then
						ThrowService.Random = nil
					end
					return value or 0
				end
				return "ок"
			elseif command == "ThrowWind" then
				-- D121 (только Studio): «ThrowWind <м> | off» — ветер следующих выстрелов (ThrowService.ForceWind)
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local ThrowService = require(ServerScriptService.Server.Services.ThrowService)
				ThrowService.ForceWind = tonumber(words[2])
				return if ThrowService.ForceWind then "ок" else "выкл"
			elseif command == "ThrowScale" then
				-- 2026-12-01 (только Studio): «ThrowScale <период, с> <фаза 0…1> | off» — шкала следующих бросков
				-- (ThrowService.Scale), для записей: «ThrowScale 1000 0.5» — бегунок стоит наверху, «Идеально!»
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local ThrowService = require(ServerScriptService.Server.Services.ThrowService)
				local period, phase = tonumber(words[2]), tonumber(words[3])
				ThrowService.Scale = if period
						and phase
						and period > 0
					then { period = period, phase = math.clamp(phase, 0, 1) }
					else nil
				return if ThrowService.Scale then "ок" else "выкл"
			elseif command == "ThrowHatch" then
				-- D130 (только Studio): «ThrowHatch <множитель> | off» — срок вылупления следующих выстрелов × множитель
				-- (ThrowService.HatchScale): 0 — монстр сразу открыт, off — как в игре
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local ThrowService = require(ServerScriptService.Server.Services.ThrowService)
				ThrowService.HatchScale = math.max(0, tonumber(words[2]) or 1)
				return "срок × " .. ThrowService.HatchScale
			elseif command == "ThrowLand" then
				-- D80 п. 3 (только Studio): «ThrowLand <x> | off» — Ловибум следующего броска ложится в x поперёк трассы
				-- (±24 — у стены каньона; клиент держит его в пределах каньона): проверка камеры вида сбоку у стены
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local ThrowService = require(ServerScriptService.Server.Services.ThrowService)
				local x = tonumber(words[2])
				ThrowService.ForceLand = if x and x == x and math.abs(x) < 1e4 then x else nil
				return if ThrowService.ForceLand
					then ("следующий бросок: x = %g"):format(x :: number)
					else "выкл"
			elseif command == "CannonBoard" or command == "CannonCancel" then
				-- D101 шаг 9, D102 (только Studio; Studio в фоне, без клавиш): «CannonBoard <userId> [x]» — на полосу броска
				-- (пушка появляется и сажает тем же серверным путём; шкала откроется у клиента сама); «CannonCancel <userId>» — то
				-- же, что прыжок на заряде (атрибут игрока DevThrowCancel ловит ThrowController)
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local target = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local character = target and target.Character
				if not target or not character then
					return "нет игрока"
				end
				if command == "CannonCancel" then
					target:SetAttribute("DevThrowCancel", os.clock())
					return "ок"
				end
				-- D102: на полосу (x — третье слово, иначе x игрока); пушку ставит и сажает ThrowService сам (заход на полосу)
				local edge = MapLayout.ThrowEdge
				local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
				local x = tonumber(words[3])
					or (if root then math.clamp(root.Position.X, -edge.halfX, edge.halfX) else 0)
				character:PivotTo(CFrame.new(x, MapLayout.Heights.Ground + 3, (edge.z0 + edge.z1) / 2))
				local started = os.clock()
				while target:GetAttribute("InCannon") ~= true and os.clock() - started < 1.5 do
					task.wait(0.05)
				end
				return if target:GetAttribute("InCannon") == true then "в пушке" else "отказ"
			elseif command == "CannonGhost" then
				-- D101 шаг 9, D102 (только Studio, проверка чужого полёта в одном клиенте): «CannonGhost <userId> <x> [с
				-- заряда]» — у копии персонажа игрока появляется своя пушка на полосе (место — как у игрока: ближайшее
				-- свободное к x, MapLayout.CannonPlace), копия заряжает (атрибуты заряда, как у ThrowService) и вылетает в
				-- зону 1; сервер ведёт её корень тем же планом (Shared/FlightPath), всем — ThrowFlight с user −1 и ссылкой
				-- на копию (её ищет ThrowFlightController только в Studio); пушка исчезает, как у игрока
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local target = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local character = target and target.Character
				local Cannon = require(ServerScriptService.Server.World.Models.Cannon)
				local FlightPath = require(ReplicatedStorage.Shared.FlightPath)
				local Standing = require(ServerScriptService.Server.Util.Standing)
				local Throw = GameConfig.Throw
				local taken = {}
				for _, m in game:GetService("CollectionService"):GetTagged(Cannon.Tag) do
					if m:IsA("Model") and m:GetAttribute("Vanish") == nil then
						table.insert(taken, m.WorldPivot.X)
					end
				end
				local x = MapLayout.CannonPlace(tonumber(words[3]) or 0, taken)
				if not character or not x then
					return "нет игрока или места"
				end
				local map = workspace:FindFirstChild("Map", true)
				local model = Cannon.Build(
					MapLayout.CannonFrame(x),
					map and map:FindFirstChild("Cannons") or workspace,
					-1,
					workspace:GetServerTimeNow()
				)
				task.wait(0.5)
				character.Archivable = true
				local ghost = character:Clone()
				for _, d in ghost:GetDescendants() do
					if d:IsA("BaseScript") then
						d:Destroy()
					end
				end
				ghost.Name = "DevGhost"
				local root = ghost:FindFirstChild("HumanoidRootPart") :: BasePart
				local humanoid = ghost:FindFirstChildOfClass("Humanoid") :: Humanoid
				root.Anchored = true
				ghost.Parent = workspace
				ghost:PivotTo(Cannon.SeatFrame(model.WorldPivot))
				model:SetAttribute("ChargeAt", workspace:GetServerTimeNow())
				model:SetAttribute("ChargePeriod", GameConfig.Throw.Scale.Period)
				model:SetAttribute("ChargePhase", 0)
				task.wait(tonumber(words[4]) or 2.5)
				model:SetAttribute("ChargeAt", nil)
				model:SetAttribute("ChargePeriod", nil)
				model:SetAttribute("ChargePhase", nil)
				local from = Cannon.MuzzlePoint(model.WorldPivot)
				local landing = { x = from.X * 0.2, rollX = 0, rollZ = -3, arc = 1, bounce = 1 }
				local rest = FlightPath.Landing(1, 0.6, from.X, landing :: any)
				if not rest then
					ghost:Destroy()
					return "нет зоны 1"
				end
				local impact = FlightPath.Impact(rest, landing :: any, 0)
				local stand = Standing.Height(root, humanoid)
				local plan = FlightPath.Plan(from, impact, rest, stand, 1, 1)
				local at = workspace:GetServerTimeNow()
				local Remotes = require(ReplicatedStorage.Shared.Remotes)
				for _, other in Players:GetPlayers() do
					Remotes.FireClient(Remotes.Names.ThrowFlight, other, {
						user = -1,
						name = "Гость",
						kind = "Boom",
						zone = 1,
						depth = 0.6,
						landing = landing,
						at = at,
						dev = ghost,
						cannon = {
							cannon = model,
							from = from,
							impact = impact,
							rest = rest,
							stand = stand,
							flight = plan.flight,
							total = plan.total,
						},
					})
				end
				task.delay(Throw.Cannon.VanishAfter, function()
					model:SetAttribute("Vanish", workspace:GetServerTimeNow())
					task.delay(Throw.Cannon.VanishTime, function()
						model:Destroy()
					end)
				end)
				task.spawn(function()
					while workspace:GetServerTimeNow() - at < plan.total and ghost.Parent do
						root.CFrame = FlightPath.PoseAt(plan, workspace:GetServerTimeNow() - at)
						RunService.Heartbeat:Wait()
					end
					task.wait(4)
					ghost:Destroy()
				end)
				return "ок"
			elseif command == "ThrowPut" or command == "ThrowPress" or command == "ToCannon" then
				-- 2026-12-01 (только Studio; владелец: Studio в фоне, без имитации клавиш и мыши):
				-- «ThrowPut <userId>» — перенос, только съёмка и тесты (пешком — «DevWalk … strip», D133): игрок оказывается
				-- на поле и через 1.5 с — на середине полосы броска, шкала открывается сама; «ThrowPress <userId>» — касание: на шкале — бросок, в полёте и во
				-- время показа — ничего; атрибут игрока DevThrowPress, его ловит ThrowController (только в Studio);
				-- «ToCannon <userId>» — нажатие кнопки «To Cannon» (D116), атрибут DevToCannon
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local target = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local character = target and target.Character
				if not target or not character then
					return "нет игрока"
				end
				if command == "ToCannon" then
					target:SetAttribute("DevToCannon", os.clock())
					return "ок"
				elseif command == "ThrowPress" then
					-- «<номер> [место]»: номер — чтобы атрибут менялся каждый раз, место шкалы ждёт клиент
					presses += 1
					local place = tonumber(words[3])
					target:SetAttribute(
						"DevThrowPress",
						if place then ("%d %.3f"):format(presses, math.clamp(place, 0, 1)) else tostring(presses)
					)
					return "ок"
				end
				local edge = MapLayout.ThrowEdge
				local mid = (edge.z0 + edge.z1) / 2
				character:PivotTo(CFrame.lookAt(Vector3.new(0, 4.5, edge.z1 + 13), Vector3.new(0, 4.5, mid)))
				task.wait(1.5)
				character:PivotTo(CFrame.lookAt(Vector3.new(0, 4.5, mid), Vector3.new(0, 4.5, mid - 10)))
				return "ок"
			elseif command == "Monster" then
				-- пробные монстры D107 (только Studio): «Monster <вид> <редкость> <зона> [x z] [walk|stand] [копий]»
				return require(ServerScriptService.Server.Util.DevMonsters).Run(words)
			elseif command == "Keep" or command == "Card" then
				-- только Studio: «Keep» — особь в руки и в сундук; «Card» — то же, что кнопка карточки в окне «Инвентарь»
				-- (обработчик RemoteEvent InventoryAction со всеми проверками); вид вместо uid — первая такая особь игрока
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				return DevTools.Inventory(words)
			elseif command == "MuseumFill" then
				-- замер D114 (только Studio): «MuseumFill all» — во всех пяти музеях все места, крыша и босс; «… off»
				if not RunService:IsStudio() then
					return "только Studio"
				end
				return require(ServerScriptService.Server.Util.DevRoof).Fill(words)
			elseif command == "OwnerTest" then
				-- проверка кнопок тестового сервера в Play (только Studio): тот же обработчик, что у кнопки, — владелец места,
				-- пауза между действиями и предохранитель «профиль в памяти» проверяются там; ответ игроку — уведомлением
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local target = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local action = words[3] or ""
				if not target or not table.find({ "Fill", "Raid", "Tutorial", "Boss", "Storm", "Passes" }, action) then
					return "OwnerTest <userId> Fill | Raid | Tutorial | Boss | Storm | Passes"
				end
				if not require(ServerScriptService.Server.Util.OwnerTest).IsOwner(target) then
					return "не владелец места"
				end
				local OwnerTestProfile = require(ServerScriptService.Server.Util.OwnerTestProfile)
				require(ServerScriptService.Server.Services.OwnerTestService).Handlers.Run(target, action, "Test")
				if action == "Passes" then
					return require(ServerScriptService.Server.Services.StoreService).Holdings(target)
				end
				local GameTime = require(ReplicatedStorage.Shared.GameTime)
				local data = DataService.GetData(target)
				local now = TimeService.Current()
				return ("профиль %s, музей ур. %d, предметов %d, обучение — шаг %s; %s, ещё %d с"):format(
					if OwnerTestProfile.Is(target)
						then "в памяти"
						else "НАСТОЯЩИЙ (не менялся)",
					data and data.museumLevel or 0,
					DataService.CountItems(target),
					tostring(data and data.guide and data.guide.step),
					now.phase,
					math.ceil(now.endsAt - GameTime.Now())
				)
			elseif command == "Boss" or command == "Saved" then
				-- проба на двоих (только Studio): у игроков пробы нет прав владельца. «Boss <userId>» — следующий бросок в зоны
				-- 1–4 встретит Junkyard Dog, как кнопка «Boss» (D139), «Boss <userId> 2» — в зоны 5–8 — Bargain Brute; «Saved <userId>» — что лежит в сохранении игрока, в том
				-- числе уже вышедшего: боссы, крыша, предметы. «Boss <userId> <биом> roof» — босс этого биома уже
				-- пойман и стоит на крыше, запись и выбор — игровые (D142: до биомов 4 и дальше на карте ещё не долететь)
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local id = tonumber(words[2]) or 0
				if command == "Boss" then
					local target = Players:GetPlayerByUserId(id)
					if not target then
						return "нет игрока"
					end
					local ThrowService = require(ServerScriptService.Server.Services.ThrowService)
					local zone = tonumber(words[3]) or GameConfig.OwnerTest.NextBoss
					if words[4] == "roof" then
						local throw = DataService.Throw(target)
						if not throw then
							return "нет сохранения"
						end
						throw.bosses["Z" .. zone] = math.max(1, throw.bosses["Z" .. zone] or 0)
						return if ThrowService.SetRoof(target, zone) then "на крыше" else "отказ"
					end
					ThrowService.NextBoss[target] = zone
					return "ок"
				end
				local data, active = DataService.ReadSaved(id)
				if not data then
					return "сохранения нет"
				end
				local items = {}
				for _, record in data.items or {} do
					if type(record) == "table" then
						table.insert(items, ("%s (%s)"):format(tostring(record.id), tostring(record.place)))
					end
				end
				local HttpService = game:GetService("HttpService")
				return ("сессия %s; боссы %s, крыша %s, монет %s; предметы: %s"):format(
					if active then "открыта" else "закрыта",
					HttpService:JSONEncode(data.throw and data.throw.bosses or {}),
					tostring(data.throw and data.throw.roof),
					tostring(data.coins),
					table.concat(items, ", ")
				)
			elseif command == "Storm" then
				-- гроза на весь сервер без боя (D140, только Studio); на тестовом сервере — кнопка «Storm»
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local StormService = require(ServerScriptService.Server.Services.StormService)
				if words[2] == "cut" then
					StormService.Cut()
					return "гроза уходит"
				elseif words[2] == "off" then
					StormService.Forget()
					return "грозы нет"
				end
				local from = workspace:GetServerTimeNow() - (tonumber(words[2]) or 0)
				return if StormService.Start(nil, from)
					then "гроза"
					else "сейчас грозы нет: Судная ночь"
			elseif command == "RoofShow" then
				-- крыша D112 (только Studio): «RoofShow <участок> [биом босса] [4 вида | -]», «RoofShow <участок> off»
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				return require(ServerScriptService.Server.Util.DevRoof).Run(words)
			elseif command == "RoofRaid" then
				-- кража с крыши D112 (только Studio): «RoofRaid host [@участок] <вид…>» | «RoofRaid guard <вид:место…>» |
				-- «RoofRaid steal <userId> [номер]» | «RoofRaid off»
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				return require(ServerScriptService.Server.Util.DevRoof).Raid(words)
			elseif command == "MonsterStage" then
				-- записи 7–9 (пилот D78, только Studio): «MonsterStage <userId> <предмет> <режим> [секунд] [редкость]» — существо
				-- на пустом поле у полосы броска, игрок — в стороне; режимы и камера — Controllers/DevStageController
				-- (атрибуты игрока DevStage и DevStageAt). «off» — убрать. Профиль и реестр не трогаются.
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local target = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local character = target and target.Character
				if not target or not character then
					return "нет игрока"
				end
				local itemId, mode = words[3] or "", words[4] or "front"
				if itemId == "off" or mode == "off" then
					target:SetAttribute("DevStage", nil)
					return "сцена убрана"
				end
				local CreatureRigs = require(ReplicatedStorage.Shared.Config.CreatureRigs) :: any
				local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory)
				local InventoryService = require(ServerScriptService.Server.Services.InventoryService)
				local rig = CreatureRigs[itemId]
				if not rig then
					return "нет существа " .. itemId
				end
				local visible = 0
				for _, spec in rig.Parts do
					visible += if spec.hidden then 0 else 1
				end
				if ItemFactory.CreatureMeshCount(itemId) ~= visible then
					return "меши не загружены (будет Part-версия) — "
						.. ItemFactory.CreatureMeshCount(itemId)
						.. "/"
						.. visible
				end
				InventoryService.EnsurePreview(itemId, words[6]) -- модель у клиента (ReplicatedStorage.ItemPreviews)
				local edge = MapLayout.ThrowEdge
				local spot = Vector3.new(0, 50, (edge.z0 + edge.z1) / 2 - GameConfig.DevStage.Ahead)
				local params = RaycastParams.new()
				params.FilterType = Enum.RaycastFilterType.Exclude
				params.FilterDescendantsInstances = { character }
				local hit = workspace:Raycast(spot, Vector3.new(0, -100, 0), params)
				local ground = if hit then hit.Position else Vector3.new(spot.X, 0, spot.Z)
				-- лицом к игроку (+Z места — к краю обрыва), сам игрок — сбоку, вне кадра
				target:SetAttribute("DevStageAt", CFrame.new(ground) * CFrame.Angles(0, math.pi, 0))
				character:PivotTo(CFrame.new(ground + Vector3.new(GameConfig.DevStage.Aside, 4.5, 0)))
				target:SetAttribute(
					"DevStage",
					("%s %s %s %d %s"):format(itemId, mode, words[5] or "0", os.clock() * 1000, words[6] or "")
				)
				return "сцена: " .. itemId .. " " .. mode
			elseif command == "Guide" then
				-- D104 (только Studio): «Guide <userId> <0…6>» — шаг мини-обучения (0 — пройдено), для проверки и кадров
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local step = tonumber(words[3])
				local GuideService = require(ServerScriptService.Server.Services.GuideService)
				if not player or not step or not GuideService.Set(player, step) then
					return "нет игрока или шаг не 0…6"
				end
				return "шаг " .. step
			elseif command == "DevStore" then
				-- D143 (только Studio): «DevStore <userId> <товар>» — поддельный чек или пропуск тем же кодом, что и настоящие;
				-- товар — ключ из Config/Store.Products; «restricted» | «allowed» — ответ PolicyService для этого игрока
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local StoreService = require(ServerScriptService.Server.Services.StoreService)
				local Products = require(ReplicatedStorage.Shared.Config.Store).Products
				if not player then
					return "нет такого игрока"
				elseif words[3] == "restricted" or words[3] == "allowed" then
					StoreService.Handlers.SetRandom(player, words[3] == "allowed")
					StoreService.Sync(player)
					return words[3]
				elseif not Products[words[3]] then
					local keys = {}
					for key in Products do
						table.insert(keys, key)
					end
					table.sort(keys)
					return "товары: " .. table.concat(keys, ", ")
				end
				return StoreService.Dev(player, words[3])
			elseif command == "Strength" then
				-- проверка капкана и нокаута на трёх клиентах (D53): сила игрока — урон в PvP. Только в локальном
				-- Studio: в опубликованной игре DevTools не создаётся, и команда сама проверяет Studio ещё раз.
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local data = player and DataService.GetData(player)
				if not player or not data then
					return "нет игрока"
				end
				local value = math.floor(tonumber(words[3]) or 0)
				data.strength = math.clamp(value, 0, GameConfig.Gym.MaxStrength)
				GymService.SyncAttributes(player)
				require(ServerScriptService.Server.Services.CarryService).RefreshSpeed(player) -- скорость — от силы
				return data.strength
			elseif
				command == "Lovibums"
				or command == "Tutorial"
				or command == "CatchRoll"
				or command == "CatchThrow"
			then
				-- D55 (только Studio): «Lovibums <userId> <вид> <сколько>» — Ловибумы в запас без покупки (цены не
				-- утверждены); «Tutorial <userId> <шаг>» — шаг обучения (Done — пройдено); «CatchRoll <0…1 | off>» —
				-- исход шанса захвата для проверки (0 — поймано, 0.999 — побег, off — случайно); «CatchThrow <userId>
				-- <hit | miss> [вид]» — бросок за игрока тем же серверным обработчиком, жест — по той же модели
				-- (CatchThrow.GestureFor): проверка на нескольких клиентах, где MCP не может слать remote с клиента, а
				-- мышь MCP смахивает слишком медленно.
				if not RunService:IsStudio() then
					return "только в Studio"
				end
				local Server = ServerScriptService.Server
				if command == "CatchRoll" then
					local value = tonumber(words[2])
					require(Server.Services.CatchService).Handlers.SetRoll(value)
					return if value then ("шанс: %.3f"):format(value) else "случайно"
				end
				local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
				local data = player and DataService.GetData(player)
				if not player or not data then
					return "нет игрока"
				end
				if command == "CatchThrow" then
					local CatchService = require(Server.Services.CatchService)
					local CatchThrow = require(ReplicatedStorage.Shared.CatchThrow)
					local a = CatchService.Handlers.Active(player)
					if not a then
						return "игрок не ловит"
					end
					local g = GameConfig.Catch.Game
					local t = workspace:GetServerTimeNow()
					local center = CatchService.Handlers.CenterAt(a.target, t + g.FlightTime)
					local look = a.camera.LookVector
					local plane = Vector3.new(look.X, 0, look.Z).Unit
					local point = center
					if words[3] == "miss" then
						local side = if (center - a.stage):Dot(a.camera.RightVector) > 0 then -1 else 1
						point = center + a.camera.RightVector * side * (g.Circle.Max * a.target.params.scale * 2 + 0.5)
					end
					local gesture = CatchThrow.GestureFor(a.camera, point - plane * (point - a.stage):Dot(plane))
					if not gesture then
						return "жест не найден"
					end
					local before = a.last
					CatchService.Handlers.Action(player, "Throw", words[4] or "Boom", gesture, t)
					return if a.last and a.last ~= before then a.last.outcome else "не принят"
				end
				local ShopService = require(Server.Services.ShopService)
				if command == "Lovibums" then
					local CatchRules = require(ReplicatedStorage.Shared.CatchRules)
					local kind, n = words[3], math.floor(tonumber(words[4]) or 1)
					local lovibums = DataService.Lovibums(player) :: any
					if not lovibums or not table.find({ "Turbo", "Mega", "Omega" }, kind) or n < 0 then
						return "вид Turbo | Mega | Omega и сколько оставить (0…"
							.. GameConfig.Catch.MaxStored
							.. ")"
					end
					lovibums[kind] = n
					CatchRules.Normalize(lovibums)
					ShopService.Sync(player)
					return lovibums[kind] or 0
				end
				local TutorialRules = require(ReplicatedStorage.Shared.TutorialRules)
				local step = words[3]
				if not TutorialRules.IsStep(step) then
					return "шаги: " .. table.concat(TutorialRules.Steps, ", ")
				end
				data.tutorial = if step == "Done" then { step = "Done", migrated = true } else { step = step }
				ShopService.Sync(player)
				require(Server.Services.TutorialService).Handlers.Reset(player) -- учебные существо и пёс, панель
				return (DataService.Tutorial(player) :: any).step
			end
			return "неизвестная команда"
		end)
		folder:SetAttribute("CommandResult", (if ok then "" else "ошибка: ") .. tostring(result))
	end)
	folder.Parent = ServerStorage
end

-- «Keep <userId> <предмет> [редкость]» и «Card <userId> <действие> <uid | предмет> [место]» (места крыши — 21–24).
function DevTools.Inventory(words: { string }): string
	local Services = ServerScriptService.Server.Services
	local Items = require(ReplicatedStorage.Shared.Config.Items)
	local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory)
	local ItemRegistry = require(Services.ItemRegistry)
	local CarryService = require(Services.CarryService)
	local InventoryService = require(Services.InventoryService)
	local PlotService = require(Services.PlotService)
	local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
	local plot = player and PlotService.GetPlotOf(player)
	if not player or not plot then
		return "нет игрока или участка"
	end
	if words[1] == "Keep" then
		local itemId, rarity = words[3] or "", words[4] or "Common"
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		if not root or not Items[itemId] or ItemRegistry.GetCarriedBy(player) then
			return "нет персонажа или предмета, либо руки заняты"
		end
		local part = ItemFactory.Create(itemId, rarity)
		part.Parent = workspace
		local uid = ItemRegistry.CreateReward(itemId, part, 1, rarity, 1, devHatch())
		CarryService.RegisterMapItem(uid, part)
		ItemRegistry.Transition(uid, "Carried", { carrier = player })
		CarryService.AttachCarried(player, uid)
		root.CFrame = plot.chest.CFrame * CFrame.new(0, 2, -5)
		InventoryService.Handlers.StoreCarried(player, plot)
		local entry = ItemRegistry.Get(uid)
		return ("%s %s"):format(uid, tostring(entry and entry.state))
	end
	local uid = words[4] or ""
	if Items[uid] then
		for _, own in ItemRegistry.GetOwnedBy(player.UserId) do
			local entry = ItemRegistry.Get(own)
			if entry and entry.itemId == uid then
				uid = own
				break
			end
		end
	end
	InventoryService.Handlers.Action(player, words[3], uid, tonumber(words[5]))
	local entry = ItemRegistry.Get(uid)
	return ("%s: %s, место %s"):format(uid, tostring(entry and entry.state), tostring(entry and entry.slot))
end

-- ── Каньоны зон 1–4 по видео: длинная зона и камера кадра сравнения (только Studio DevMode) ──────────────────────
function DevTools.Canyon(words: { string }): any
	local World = ServerScriptService.Server.World
	local Canyon = require(World.Models.Canyon)
	local CanyonThemes = require(World.CanyonThemes)
	local H = MapLayout.Heights
	local outer = MapLayout.CanyonOuter
	local origin = CanyonThemes.Long.Origin
	if words[1] == "CanyonLong" then
		local old = workspace:FindFirstChild("__CanyonLong")
		if old then
			old:Destroy()
		end
		if words[2] == "off" then
			return "длинная зона убрана"
		end
		local index = tonumber(words[2]) or 0
		if not CanyonThemes.Of(index) then
			return "нет каньона у зоны " .. tostring(words[2]) .. " (есть 1–4)"
		end
		local copies = math.clamp(math.floor(tonumber(words[3]) or CanyonThemes.Long.Copies), 1, 10)
		local folder = Instance.new("Folder")
		folder.Name = "__CanyonLong"
		folder.Archivable = false
		folder:SetAttribute("Zone", index)
		folder.Parent = workspace
		local low = require(World.WorldBuilder).CanyonOptions(index).low -- низ стен — как у карты
		local total = Canyon.BuildLong(index, copies, folder, H.Path, low, outer, origin)
		return ("зона %d × %d (%d н) у x = %d: деталей %d"):format(
			index,
			copies,
			copies * MapLayout.ZoneSegment,
			origin,
			total
		)
	end
	local player = Players:GetPlayerByUserId(tonumber(words[2]) or 0)
	if not player then
		return "нет игрока"
	end
	if words[3] == "off" then
		player:SetAttribute("DevCanyonCam", nil)
		player:SetAttribute("DevCanyonZone", nil)
		player:SetAttribute("DevCanyonOrigin", nil)
		player:SetAttribute("DevCanyonFov", nil)
		return "камера снята"
	end
	local index = tonumber(words[3]) or 0
	if not CanyonThemes.Of(index) then
		return "нет каньона у зоны " .. tostring(words[3]) .. " (есть 1–4)"
	end
	local mode = if words[4] == "map" then "map" else "long"
	local note = ""
	local start, originX = 0, origin
	if mode == "map" then
		start, originX = MapLayout.ZoneStartZ(index), 0
	else
		local long = workspace:FindFirstChild("__CanyonLong")
		if not long or long:GetAttribute("Zone") ~= index then
			note = " (длинной зоны " .. index .. " нет: «CanyonLong " .. index .. "»)"
		end
	end
	local cframe, fov = Canyon.Camera(index, mode, start, H.Path, originX)
	-- сначала зона и вход (их читает DevCanyonController по смене DevCanyonCam)
	player:SetAttribute("DevCanyonZone", index)
	player:SetAttribute("DevCanyonOrigin", CFrame.new(originX, H.Path, start))
	player:SetAttribute("DevCanyonFov", fov)
	player:SetAttribute("DevCanyonCam", cframe)
	return ("камера зоны %d (%s) у %s, FOV %d%s"):format(index, mode, tostring(cframe.Position), fov, note)
end

return DevTools
