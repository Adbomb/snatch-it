-- PvP в Судную ночь (D37, D46, D124): клиент только просит удар (RemoteEvent PvpAttack, ЛКМ на ПК или кнопка «Удар»
-- на телефоне), сервер решает всё — фаза, Safe Zone у места появления, оглушение, перезарядка (частота фиксирована:
-- Battle.Player.AttackInterval), цель (ближайший соперник впереди в радиусе), урон — доля HP цели (PvpRules.Share):
-- сила обоих сдвигает её в пределах, хозяин в своём музее (внутри и на крыше) бьёт сильнее. HP у всех одно —
-- GameConfig.Pvp.HP; HP бойца — атрибуты игрока PvpHP и PvpMaxHP (полоски рисует клиент, UI/HpBars).
-- HP 0 — нокаут: отброс от ударившего, KnockSeconds лежит со звёздами над головой, не ходит, не прыгает, не бьёт и
-- неуязвим, потом встаёт на месте с полным HP. Вор с добычей проиграл — добыча сразу у владельца (TheftService.OnDefeated).
-- Защита (D126): встал — ещё ProtectSeconds его не бьют и устройства музеев не видят (Protect, IsProtected; без срока —
-- для гостя, RaidService); попал ударом по игроку или роботу, начал кражу или взлом — защиты нет, взмах в пустоту её
-- не снимает. Достал только защищённого — бьющему строка, почему удара нет (D127).
-- Эффекты (замах, попадание, нокаут) — событие PvpEffect игрокам рядом, рисует клиент (PvpController).
-- Правила — Shared/PvpRules (проверяются в Lune). Бой с боссами — отдельно (BattleService), общих формул нет.
-- Зависит от MoveGuard (D52), DataService, CarryService, PlotService, RaidService, TheftService, TimeService,
-- Shared/PvpRules, Shared/RaidRules (ученик), Shared/GameTime, Shared/MuseumSpace, World/MapLayout, Util/*, Remotes,
-- Config/Battle (частота и отброс), GameConfig.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local StarterPlayer = game:GetService("StarterPlayer")

local Battle = require(ReplicatedStorage.Shared.Config.Battle)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local KnockStars = require(ReplicatedStorage.Shared.KnockStars)
local MuseumSpace = require(ReplicatedStorage.Shared.MuseumSpace)
local PvpRules = require(ReplicatedStorage.Shared.PvpRules)
local RaidRules = require(ReplicatedStorage.Shared.RaidRules)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local CarryService = require(Server.Services.CarryService)
local DataService = require(Server.Services.DataService)
local PlotService = require(Server.Services.PlotService)
local MoveGuard = require(Server.Services.MoveGuard)
local RaidService = require(Server.Services.RaidService)
local TheftService = require(Server.Services.TheftService)
local TimeService = require(Server.Services.TimeService)
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)
local RateLimiter = require(Server.Util.RateLimiter)
local Validate = require(Server.Util.Validate)
local MapLayout = require(Server.World.MapLayout)

local cfg = GameConfig.Pvp

local fighters: { [any]: PvpRules.Fighter } = {}
-- Дополнительные цели удара (роботы-охранники, D37): provider(attacker) → { { position, onHit() } }.
local targetProviders: { (any) -> { any } } = {}
local protected: { [any]: number } = {} -- игрок под защитой → до какого os.clock (math.huge — без срока)
local told: { [any]: number } = {} -- бьющий → os.clock строки «этот игрок под защитой»
local knockHooks: { (any) -> () } = {}
local limiter = RateLimiter.new(GameConfig.RateLimits.PvpAttack)
local snareCount = 0 -- номер последнего капкана (атрибут SnareToken)

local PvpService = {}

local function isOpen(): boolean
	return GameTime.TheftPhase(GameTime.Now()) == "Open"
end

-- Safe Zone у места появления: урона нет (D37).
local function inSafe(position: Vector3): boolean
	local spawn = MapLayout.Spawn.position
	return Vector3.new(position.X - spawn.X, 0, position.Z - spawn.Z).Magnitude <= cfg.SpawnSafeRadius
end

local function strengthOf(player: any): number
	local data = DataService.GetData(player)
	return if data then data.strength or 0 else 0
end

local function publish(player: any, f: PvpRules.Fighter)
	player:SetAttribute("PvpHP", f.hp)
	player:SetAttribute("PvpMaxHP", f.maxHp)
end

local function fighter(player: any): PvpRules.Fighter
	local f = fighters[player]
	if not f then
		f = PvpRules.NewFighter(player.UserId, cfg.HP)
		fighters[player] = f
		publish(player, f)
	end
	return f
end

-- Защита игрока (D126): seconds — на столько секунд, nil — без срока, пока не снимут; более долгую короткая не урежет.
function PvpService.Protect(player: any, seconds: number?)
	protected[player] = math.max(protected[player] or 0, if seconds then os.clock() + seconds else math.huge)
end

-- Напал сам: защиты нет, и гостя (D126 п. 8) с этого мига можно грабить.
function PvpService.Unprotect(player: any)
	RaidService.Expose(player)
	if protected[player] then
		protected[player] = nil
		RaidService.Changed()
	end
end

function PvpService.IsProtected(player: any): boolean
	return (protected[player] or 0) > os.clock()
end

-- Игрок вошёл (PlayerSession.Join, до загрузки музея): гостя Судной ночи не бьют, пока сам не нападёт.
function PvpService.OnPlayerLoaded(player: any)
	if RaidService.Enter(player) then
		PvpService.Protect(player)
	end
end

local function isStudent(player: any): boolean
	return RaidRules.IsStudent(DataService.GetData(player))
end

-- Игрок в своём музее: внутри или на крыше.
local function atHome(player: any, position: Vector3): boolean
	local plot = PlotService.GetPlotOf(player)
	return plot ~= nil and MuseumSpace.WithinLocal(MuseumSpace.Local(plot, position))
end

-- Все игроки с участками (настоящие и тестовые).
local function participants(): { any }
	local list = {}
	for _, plot in PlotService.GetPlots() do
		if plot.owner then
			table.insert(list, plot.owner)
		end
	end
	return list
end

local function byUserId(userId: number): any
	for _, player in participants() do
		if player.UserId == userId then
			return player
		end
	end
	return nil
end

-- Эффект для клиентов рядом: kind ("Swing" | "Hit" | "Knock"), кто бил, по кому, снято HP.
local function effect(kind: string, attacker: any, target: any?, damage: number)
	local root = Validate.GetLiveRoot(attacker)
	local payload = { kind = kind, attacker = attacker.UserId, target = target and target.UserId, damage = damage }
	for _, player in participants() do
		local other = Validate.GetLiveRoot(player)
		if root and other and (other.Position - root.Position).Magnitude <= cfg.EffectRadius then
			Remotes.FireClient(Remotes.Names.PvpEffect, player, payload)
		end
	end
end

-- Отброс от точки from (как отброс боя с боссом, Battle.Knockback): LinearVelocity на короткое время.
local function knockback(player: any, from: Vector3)
	local root = Validate.GetLiveRoot(player)
	if not root then
		return
	end
	local away = Vector3.new(root.Position.X - from.X, 0, root.Position.Z - from.Z)
	away = if away.Magnitude > 0.01 then away.Unit else Vector3.new(0, 0, 1)
	local k = Battle.Knockback
	local attachment = Instance.new("Attachment")
	attachment.Name = "PvpKnockback"
	attachment.Parent = root
	local push = Instance.new("LinearVelocity")
	push.Name = "PvpKnockback"
	push.Attachment0 = attachment
	push.RelativeTo = Enum.ActuatorRelativeTo.World
	push.MaxForce = math.huge
	push.VectorVelocity = away * k.Speed + Vector3.new(0, k.Up, 0)
	push.Parent = root
	task.delay(k.Time, function()
		push:Destroy()
		attachment:Destroy()
	end)
end

-- Звёзды над головой оглушённого (видны всем; крутит их клиент по тегу).
local function stars(player: any, show: boolean)
	local character = player.Character
	local head = character and (character:FindFirstChild("Head") or character.PrimaryPart)
	if not head then
		return
	end
	local old = head:FindFirstChild("Etoiles")
	if old then
		old:Destroy()
	end
	if not show then
		return
	end
	KnockStars.Add(head, cfg.EffectRadius)
end

local function setFrozen(player: any, frozen: boolean)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return
	end
	if frozen then
		humanoid.WalkSpeed = 0
		humanoid.JumpHeight = 0
		-- игра прыгает по JumpPower (StarterPlayer.CharacterUseJumpPower): без этого пойманный и оглушённый
		-- подпрыгивали на ~10 ст. и «скакали» в сторону (D53, проверка капкана на трёх клиентах)
		humanoid.JumpPower = 0
	else
		humanoid.JumpHeight = StarterPlayer.CharacterJumpHeight
		humanoid.JumpPower = StarterPlayer.CharacterJumpPower
		CarryService.RefreshSpeed(player)
	end
end

local function release(player: any)
	MoveGuard.Unpin(player)
	if player:GetAttribute("Snared") then
		player:SetAttribute("Snared", nil)
		player:SetAttribute("SnareLook", nil)
	end
end

local function recover(player: any)
	local f = fighters[player]
	if f then
		f.knockedUntil = 0
		f.hp = f.maxHp
		publish(player, f)
	end
	if player:GetAttribute("Knocked") and player.Parent then
		PvpService.Protect(player, cfg.ProtectSeconds)
	end
	player:SetAttribute("Knocked", nil)
	release(player)
	stars(player, false)
	setFrozen(player, false)
end

-- HP 0: нокаут (D37).
local function knockOut(target: any, from: Vector3, attacker: any?)
	release(target) -- капкан снимается, начинается обычное оглушение (таймеры не складываются, D37)
	target:SetAttribute("Knocked", true)
	local f = fighters[target]
	local untilAt = f and f.knockedUntil or 0
	-- подъём назначается первым: что бы ни случилось дальше, игрок не останется лежать навсегда
	task.delay(cfg.KnockSeconds, function()
		-- встаёт, если за это время его не нокаутировали заново (неуязвим, поэтому не должны)
		local now = fighters[target]
		if not now or now.knockedUntil == untilAt then
			recover(target)
		end
	end)
	local ok, err = pcall(TheftService.OnDefeated, target) -- добыча вора — сразу владельцу
	if not ok then
		Log.Warn("PvpService", "возврат добычи после нокаута: " .. tostring(err))
	end
	for _, hook in knockHooks do
		hook(target)
	end
	knockback(target, from)
	setFrozen(target, true)
	stars(target, true)
	effect("Knock", attacker or target, target, 0)
	Log.Debug(
		"PvpService",
		("%s нокаутирован (%s)"):format(target.Name, if attacker then attacker.Name else "защита")
	)
end

-- Бьющему: удара нет, потому что цель под защитой. Удерживает кнопку — строка не чаще раза в ProtectedNoteGap.
local function tellProtected(player: any, now: number)
	if now - (told[player] or -math.huge) >= cfg.ProtectedNoteGap then
		told[player] = now
		Notify.Send(player, "This player is protected for now", "Stop")
	end
end

-- Запрос удара от клиента (без аргументов: цель выбирает сервер).
local function tryAttack(player: any)
	if not limiter:Allow(player) then
		return
	end
	if isStudent(player) then
		return -- D55: на ученика PvP не действует
	end
	local root, humanoid = Validate.GetLiveRoot(player)
	if not root or not humanoid then
		return
	end
	local now = os.clock()
	local f = fighter(player)
	local interval = Battle.Player.AttackInterval - cfg.SwingTolerance -- клиент шлёт не чаще AttackInterval; запас на сеть
	if PvpRules.CanSwing(f, now, isOpen(), inSafe(root.Position), interval) then
		return
	end
	if player:GetAttribute("Snared") then
		return -- в капкане не бьют (D37)
	end
	f.lastAttack = now
	local candidates, shielded = {}, {} -- shielded — кто под защитой (D126): кого достал бы удар, не будь её
	for _, other in participants() do
		if other ~= player then
			local r, h = Validate.GetLiveRoot(other)
			if r and h then
				local guarded = PvpService.IsProtected(other)
				local candidate = {
					id = other.UserId,
					position = r.Position,
					knocked = PvpRules.IsKnocked(fighter(other), now),
					safe = inSafe(r.Position) or isStudent(other) or guarded, -- D55, D126
					alive = h.Health > 0,
				}
				table.insert(candidates, candidate)
				if guarded then
					local open = table.clone(candidate)
					open.safe = inSafe(r.Position)
					table.insert(shielded, open)
				end
			end
		end
	end
	local look = root.CFrame.LookVector
	local targetId = PvpRules.PickTarget(root.Position, look, candidates, cfg.Range, cfg.FrontDot)
	local target = targetId and byUserId(targetId)
	if not target then
		-- робот-охранник ближе любого игрока? (вор может его сломать, D37)
		local flatLook = Vector3.new(look.X, 0, look.Z)
		local best, bestDistance = nil, cfg.Range
		for _, provider in targetProviders do
			for _, extra in provider(player) do
				local offset = extra.position - root.Position
				local flat = Vector3.new(offset.X, 0, offset.Z)
				local dot = if flat.Magnitude > 1e-3 and flatLook.Magnitude > 1e-3
					then flat.Unit:Dot(flatLook.Unit)
					else 1
				if offset.Magnitude <= bestDistance and dot >= cfg.FrontDot then
					best, bestDistance = extra, offset.Magnitude
				end
			end
		end
		effect("Swing", player, nil, 0)
		if best then
			PvpService.Unprotect(player)
			best.onHit()
		elseif PvpRules.PickTarget(root.Position, look, shielded, cfg.Range, cfg.FrontDot) then
			tellProtected(player, now)
		end
		return
	end
	PvpService.Unprotect(player)
	local tf = fighter(target)
	local share = PvpRules.Share(cfg.Blow, strengthOf(player), strengthOf(target), atHome(player, root.Position))
	local dealt, ko = PvpRules.Hit(tf, share, now, cfg.KnockSeconds, cfg.Rest)
	publish(target, tf)
	effect("Hit", player, target, dealt)
	if ko then
		knockOut(target, root.Position, player)
	end
end

-- Новая Судная ночь — у всех полный HP; после неё — PvP-состояния сбрасываются (лежачие встают
-- по своему таймеру).
local function reset()
	for player, f in fighters do
		if not PvpRules.IsKnocked(f, os.clock()) then
			fighters[player] = nil
			player:SetAttribute("PvpHP", nil)
			player:SetAttribute("PvpMaxHP", nil)
		end
	end
end

-- Урон от защиты музея (D37): ловушка, лазер, робот. share — доля наибольшего HP; HP 0 — нокаут, как от удара.
function PvpService.DamagePlayer(target: any, share: number, from: Vector3)
	if not isOpen() or isStudent(target) or PvpService.IsProtected(target) then
		return
	end
	local tf = fighter(target)
	local now = os.clock()
	local dealt, ko = PvpRules.Hit(tf, share, now, cfg.KnockSeconds, cfg.Rest)
	if dealt <= 0 then
		return
	end
	publish(target, tf)
	effect("Hit", target, target, dealt)
	if ko then
		knockOut(target, from, nil)
	end
end

-- Капкан (D37): seconds обездвижен и не бьёт, по нему можно бить; нокаут снимает капкан. look — вид у всех на экране
-- (D143, Controllers/SnareFxController): "Bubble" | "Disco"; nil — обычный капкан.
function PvpService.Snare(target: any, seconds: number, look: string?): boolean
	if target:GetAttribute("Knocked") or target:GetAttribute("Snared") then
		return false -- уже лежит или пойман: капкан не тратится
	end
	snareCount += 1
	local token = snareCount
	target:SetAttribute("SnareLook", look)
	target:SetAttribute("Snared", true)
	target:SetAttribute("SnareToken", token)
	setFrozen(target, true)
	MoveGuard.Pin(target) -- из капкана не уйти даже читом: дальше PinRadius сервер вернёт (D52)
	task.delay(seconds, function()
		-- снимает только свой капкан: после нокаута и нового капкана старый таймер не освобождает раньше срока
		if
			target:GetAttribute("SnareToken") == token
			and target:GetAttribute("Snared")
			and not target:GetAttribute("Knocked")
		then
			release(target)
			setFrozen(target, false)
		end
	end)
	return true
end

-- Ловушка (вариант Slow): скорость × factor на seconds.
function PvpService.Slow(target: any, factor: number, seconds: number)
	local character = target.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid or target:GetAttribute("Knocked") or target:GetAttribute("Snared") then
		return
	end
	-- замедление учитывает CarryService.RefreshSpeed, пока не истечёт (пересчёт скорости его не снимает)
	local untilAt = workspace:GetServerTimeNow() + seconds
	target:SetAttribute("SlowFactor", factor)
	target:SetAttribute("SlowUntil", untilAt)
	CarryService.RefreshSpeed(target)
	task.delay(seconds, function()
		if target:GetAttribute("SlowUntil") == untilAt then
			target:SetAttribute("SlowFactor", nil)
			target:SetAttribute("SlowUntil", nil)
			CarryService.RefreshSpeed(target)
		end
	end)
end

-- Дополнительные цели удара (роботы-охранники).
function PvpService.AddTargetProvider(provider: (any) -> { any })
	table.insert(targetProviders, provider)
end

-- callback(игрок) — его нокаутировали (DefenseService стирает начатый взлом).
function PvpService.OnKnocked(callback: (any) -> ())
	table.insert(knockHooks, callback)
end

function PvpService.Init()
	Remotes.Get(Remotes.Names.PvpAttack).OnServerEvent:Connect(tryAttack)
	TimeService.OnPhaseChanged(function(state, previous)
		if state.phase == "DoomNight" or (previous and previous.phase == "DoomNight") then
			reset()
		end
		if state.phase ~= "DoomNight" or (previous and previous.phase == "DoomNight") then
			table.clear(protected) -- защита — только на эту ночь; ночь стала тихой — гостю она не нужна
			table.clear(told)
		end
	end)
	TheftService.OnBegan(PvpService.Unprotect)
	Players.PlayerRemoving:Connect(function(player)
		fighters[player] = nil
		protected[player] = nil
		told[player] = nil
	end)
	-- Новый персонаж (упал в пустоту и т. п.) — без нокаута и капкана: прыжок и скорость как обычно.
	local function watch(player: Player)
		player.CharacterAdded:Connect(function()
			if player:GetAttribute("Knocked") or player:GetAttribute("Snared") then
				recover(player)
			end
		end)
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
end

-- Для серверных тестов: тот же обработчик, что у RemoteEvent, и доступ к состоянию.
PvpService.Handlers = {
	Attack = tryAttack,
	Fighter = fighter,
	Recover = recover,
	Snare = PvpService.Snare,
	Reset = reset,
}

return PvpService
