--!nocheck
-- Проверка PvP Судной ночи без Roblox Studio (D37, D46, D124): удар — доля HP цели (равные — 5 ударов, сильный — 4,
-- слабый — 7, хозяин в своём музее — 4 / 3 / 5), робот, фиксированная частота ударов, выбор цели, Safe Zone, нокаут 8 с
-- с неуязвимостью (нельзя «добить» лежачего), восстановление HP; полоски HP: стороны, размер на экранах, жизнь и
-- уборка (UI/HpBars на деталях Lune, игроки — таблицы).
-- Запуск из корня репозитория: lune run scripts/lune/check_pvp.luau.

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local task = require("@lune/task")

local Env = require("./env")

local Vector3 = Env.roblox.Vector3
local Battle = Env.Require("ReplicatedStorage.Shared.Config.Battle")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local PvpRules = Env.Require("ReplicatedStorage.Shared.PvpRules")
local UITokens = Env.Require("ReplicatedStorage.Shared.Config.UITokens")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

local P = Battle.Player
local cfg = GameConfig.Pvp

-- Сколько ударов до нокаута и сколько HP снял каждый; share — доля HP за удар.
local function blows(share: number): (number, { number })
	local target = PvpRules.NewFighter(1, cfg.HP)
	local list = {}
	for n = 1, 100 do
		local dealt, ko = PvpRules.Hit(target, share, 0, cfg.KnockSeconds, cfg.Rest)
		table.insert(list, dealt)
		if ko then
			return n, list
		end
	end
	return math.huge, list
end

print("Удар — доля HP цели (D124), частота (Config/Battle.Player):")
do
	local TOP = 25e6 -- сила на конце карты
	local function hits(attacker: number, target: number, home: boolean?): number
		return (blows(PvpRules.Share(cfg.Blow, attacker, target, home == true)))
	end
	for _, strength in { 0, 80, 5e3, 1.3e6, TOP } do
		check(hits(strength, strength) == 5, ("равные, сила %d — 5 ударов"):format(strength))
		check(
			hits(strength, strength, true) == 4,
			("хозяин равному, сила %d — 4 удара"):format(strength)
		)
	end
	check(
		hits(TOP, 0) == 4 and hits(0, TOP) == 7,
		"сила 0 и 25M: сильный — 4 удара, слабый — 7"
	)
	check(
		hits(TOP, 0, true) == 3 and hits(0, TOP, true) == 5,
		"то же, бьёт хозяин в своём музее: 3 и 5"
	)
	-- пределы — на множитель силы: 1.5 — с отношения (1 + сила) 5.0625, 0.75 — с 0.3164
	local function share(attacker: number, target: number, home: boolean?): number
		return PvpRules.Share(cfg.Blow, attacker, target, home == true)
	end
	local function near(a: number, b: number): boolean
		return math.abs(a - b) < 1e-9
	end
	check(near(share(99, 99), 0.2), "равные — 20 % HP")
	check(
		near(share(15, 0), 0.3) and near(share(4, 0), 0.2 * 5 ^ 0.25),
		"сильнее — до 30 %, не больше"
	)
	check(
		near(share(0, 1), 0.2 * 0.5 ^ 0.25) and near(share(0, 1e9), 0.15),
		"слабее — от 15 %, не меньше"
	)
	check(near(share(TOP, 0, true), 0.45), "хозяин — ещё × 1.5 после пределов: 45 %")
	check(near(share(-5, 0), 0.2), "сила ниже нуля считается нулём")
	local before = 0
	local grows = true
	for k = -20, 20 do
		local s = share(1e4 * 1.3 ^ k, 1e4)
		grows = grows and s >= before - 1e-12
		before = s
	end
	check(grows, "удар не слабеет с ростом силы")
	check(
		PvpRules.MaxHP == nil and PvpRules.Damage == nil,
		"HP и урон от силы (бой с боссом) PvP не считает"
	)

	local t = PvpRules.NewFighter(1, cfg.HP)
	t.hp = 20.9
	local dealt, ko = PvpRules.Hit(t, 0.2, 0, cfg.KnockSeconds, cfg.Rest)
	check(ko and t.hp == 0 and dealt == 20.9, "остаток меньше 1 % HP — ноль и нокаут")
	t = PvpRules.NewFighter(1, cfg.HP)
	t.hp = 21.5
	dealt, ko = PvpRules.Hit(t, 0.2, 0, cfg.KnockSeconds, cfg.Rest)
	check(not ko and near(t.hp, 1.5) and near(dealt, 20), "остаток 1.5 % — ещё на ногах")
end

print("Робот (D124):")
do
	local robot = GameConfig.Defense.Robot
	local n, list = blows(robot.Damage)
	check(n == 10 and list[1] == cfg.HP * 0.1, "10 % HP вора за удар: нокаут с десятого")
	check(robot.Interval == 1.2 and robot.Hits == 8, "бьёт раз в 1.2 с, ломается за 8 ударов")
end

print("Частота ударов:")
do
	local weak, strong = PvpRules.NewFighter(1, 100), PvpRules.NewFighter(2, 100)
	local hitsWeak, hitsStrong = 0, 0
	for t = 0, 10, 0.05 do
		if PvpRules.CanSwing(weak, t, true, false, P.AttackInterval) == nil then
			weak.lastAttack = t
			hitsWeak += 1
		end
		if PvpRules.CanSwing(strong, t, true, false, P.AttackInterval) == nil then
			strong.lastAttack = t
			hitsStrong += 1
		end
	end
	check(
		hitsWeak == hitsStrong and hitsWeak == math.floor(10 / P.AttackInterval) + 1,
		"частота ударов одна и та же при любой силе"
	)
end

print("Запреты:")
do
	local f = PvpRules.NewFighter(1, 100)
	check(
		PvpRules.CanSwing(f, 0, false, false, P.AttackInterval) ~= nil,
		"не в Судную ночь — нельзя"
	)
	check(
		PvpRules.CanSwing(f, 0, true, true, P.AttackInterval) ~= nil,
		"у места появления — нельзя"
	)
	f.knockedUntil = 5
	check(PvpRules.CanSwing(f, 1, true, false, P.AttackInterval) ~= nil, "оглушённый не бьёт")
	f.knockedUntil = 0
	f.lastAttack = 10
	check(
		PvpRules.CanSwing(f, 10.5, true, false, P.AttackInterval) ~= nil,
		"перезарядка (повторный RemoteEvent)"
	)
	check(
		PvpRules.CanSwing(f, 10 + P.AttackInterval, true, false, P.AttackInterval) == nil,
		"после перезарядки можно"
	)
end

print("Выбор цели:")
do
	local me = Vector3.new(0, 0, 0)
	local look = Vector3.new(0, 0, -1)
	local function c(id, x, z, extra)
		local out = { id = id, position = Vector3.new(x, 0, z), knocked = false, safe = false, alive = true }
		for k, v in extra or {} do
			out[k] = v
		end
		return out
	end
	local pick = PvpRules.PickTarget(me, look, { c(1, 0, -5), c(2, 0, -3), c(3, 0, 3) }, cfg.Range, cfg.FrontDot)
	check(pick == 2, "ближайший впереди")
	check(
		PvpRules.PickTarget(me, look, { c(3, 0, 4) }, cfg.Range, cfg.FrontDot) == nil,
		"за спиной не бьём"
	)
	check(
		PvpRules.PickTarget(me, look, { c(4, 0, -(cfg.Range + 1)) }, cfg.Range, cfg.FrontDot) == nil,
		"дальше радиуса — мимо"
	)
	check(
		PvpRules.PickTarget(me, look, { c(5, 0, -2, { knocked = true }) }, cfg.Range, cfg.FrontDot) == nil,
		"лежачего не бьём"
	)
	check(
		PvpRules.PickTarget(me, look, { c(6, 0, -2, { safe = true }) }, cfg.Range, cfg.FrontDot) == nil,
		"в Safe Zone не бьём"
	)
	check(
		PvpRules.PickTarget(me, look, { c(7, 0, -2, { alive = false }) }, cfg.Range, cfg.FrontDot) == nil,
		"мёртвого не бьём"
	)
end

print("Нокаут D126: 8 с, неуязвим, встаёт с полным HP:")
do
	local function hit(t: any, share: number, now: number): (number, boolean)
		return PvpRules.Hit(t, share, now, cfg.KnockSeconds, cfg.Rest)
	end
	local t = PvpRules.NewFighter(1, 30)
	local dealt, ko = hit(t, 0.5, 0)
	check(dealt == 15 and not ko and t.hp == 15, "удар снимает долю наибольшего HP")
	dealt, ko = hit(t, 0.8, 1)
	check(dealt == 15 and ko and t.hp == 0, "HP 0 — нокаут, урон не уходит в минус")
	check(PvpRules.IsKnocked(t, 1 + cfg.KnockSeconds - 0.01), "лежит 8 с")
	dealt, ko = hit(t, 0.5, 5)
	check(
		dealt == 0 and not ko and t.knockedUntil == 1 + cfg.KnockSeconds,
		"лежачего не добить: таймер не продлевается"
	)
	check(not PvpRules.Recover(t, 8), "раньше 8 с не встаёт")
	check(PvpRules.Recover(t, 1 + cfg.KnockSeconds) and t.hp == t.maxHp, "встал с полным HP")
	check(cfg.KnockSeconds == 8 and cfg.ProtectSeconds == 3, "лежит 8 с, потом 3 с защиты — числа D126")
end

print("Полоски HP: стороны у зрителя:")
do
	local ME, A, B, C = 1, 2, 3, 4
	local shown = {}
	local function sides(attacker: number, target: number): string
		local a, b = PvpRules.Sides(ME, attacker, target, function(id)
			return shown[id]
		end)
		if attacker ~= target then
			shown[attacker] = a
		end
		shown[target] = b
		return a .. " " .. b
	end
	check(sides(ME, A) == "Ours Theirs", "бью я: моя — своя, его — чужая")
	check(sides(A, ME) == "Theirs Ours", "бьют меня: моя по-прежнему своя")
	shown = {}
	check(sides(A, B) == "Ours Theirs", "чужая драка: стороны разные")
	check(sides(B, A) == "Theirs Ours", "ответный удар цвета не меняет")
	check(sides(C, A) == "Theirs Ours", "третий встаёт против того, кого бьёт")
	check(sides(C, B) == "Ours Theirs", "ударил другого — тоже напротив")
	shown = { [A] = "Theirs" }
	check(
		sides(A, B) == "Theirs Ours",
		"у ударившего полоска уже есть — цель напротив"
	)
	shown = {}
	check(sides(A, A):match("%a+$") == "Theirs", "вора бьёт защита: полоска чужая")
	check(
		select(2, PvpRules.Sides(ME, ME, ME, function() end)) == "Ours",
		"меня бьёт защита: полоска моя"
	)
end

print("Полоски HP: размер и место:")
do
	local bar = UITokens.Pvp.Bar
	check(bar.Time == 5, "видна 5 с после удара")
	check(
		bar.Lift >= UITokens.Pvp.StarsLift + UITokens.Pvp.Stars.Y / 2,
		"низ полоски не ниже верха звёзд нокаута"
	)
	-- пикселей в стаде при обзоре 70° и расстоянии до камеры away
	local function size(height: number, away: number): (number, number)
		local k = height / (2 * math.tan(math.rad(35)) * away)
		return bar.Size.X * k + bar.Extra.X, bar.Size.Y * k + bar.Extra.Y
	end
	for _, screen in { { "667 × 375", 375 }, { "844 × 390", 390 }, { "1669 × 866", 866 } } do
		local w, h = size(screen[2], 20)
		local farW, farH = size(screen[2], cfg.EffectRadius)
		print(
			("    %s: в 20 стадах %d × %d px, в %d стадах %d × %d px"):format(
				screen[1],
				w,
				h,
				cfg.EffectRadius,
				farW,
				farH
			)
		)
		check(w >= 48 and h - 2 * bar.Edge >= 6, screen[1] .. ": в 20 стадах полоска читается")
		check(
			farH - 2 * bar.Edge >= 2,
			screen[1] .. ": и у самого края видимости не пропадает"
		)
		check(w <= 200 and h <= 40, screen[1] .. ": полоска не закрывает бойца")
	end
end

print("Полоски HP: жизнь и уборка (UI/HpBars):")
do
	local Instance = Env.roblox.Instance
	-- сигнал, который можно запустить: у деталей Lune своих нет
	local function signal()
		local list = {}
		return {
			Connect = function(_, callback)
				list[callback] = true
				return {
					Disconnect = function()
						list[callback] = nil
					end,
				}
			end,
			Fire = function()
				for callback in table.clone(list) do
					callback()
				end
			end,
			Count = function()
				local n = 0
				for _ in list do
					n += 1
				end
				return n
			end,
		}
	end
	local died: { [any]: any } = {}
	Env.roblox.implementProperty("Instance", "Destroying", function()
		return signal()
	end)
	Env.roblox.implementProperty("Instance", "AncestryChanged", function()
		return signal()
	end)
	Env.roblox.implementProperty("Humanoid", "Died", function(humanoid)
		local name = humanoid.Name
		died[name] = died[name] or signal()
		return died[name]
	end)

	local players = {}
	local function join(id: number)
		local p = { UserId = id, attributes = {}, changed = signal() }
		function p.GetAttribute(_, name)
			return p.attributes[name]
		end
		function p.GetAttributeChangedSignal(_, _name)
			return p.changed
		end
		function p.Hp(hp: number?)
			p.attributes.PvpHP, p.attributes.PvpMaxHP = hp, hp and cfg.HP
			p.changed.Fire()
		end
		function p.Spawn(tag: string)
			local character = Instance.new("Model")
			local head = Instance.new("Part")
			head.Name = "Head"
			head.Parent = character
			local humanoid = Instance.new("Humanoid")
			humanoid.Name = tag
			humanoid.Health = 100
			humanoid.Parent = character
			p.Character = character
			p.head = head
		end
		function p.Bars(): { any }
			local list = {}
			for _, child in p.head:GetChildren() do
				if child.Name == "PvpHP" then
					table.insert(list, child)
				end
			end
			return list
		end
		function p.Fill(): any
			return p.Bars()[1].Fond.Piste.Barre
		end
		p.Spawn("H" .. id)
		p.Hp(cfg.HP)
		players[id] = p
		return p
	end
	local me, foe, other = join(1), join(2), join(3)
	Env.services.Players = {
		LocalPlayer = me,
		GetPlayerByUserId = function(_, id)
			return players[id]
		end,
	}
	Env.services.TweenService = { -- полоска сразу в конце пути
		Create = function(_, object, _info, goal)
			return {
				Play = function()
					for key, value in goal do
						object[key] = value
					end
				end,
			}
		end,
	}
	local tokens = UITokens.Pvp.Bar
	tokens.Time = 0.3 -- вместо 5 с: ждать меньше
	-- среда — своя: TweenInfo и task в Lune не глобальные
	local world = {
		TweenInfo = { new = function() end },
		task = task,
		game = {
			GetService = function(_, name)
				return Env.services[name]
			end,
		},
		require = function(path)
			return Env.Require(tostring(path))
		end,
	}
	for _, name in { "Instance", "Vector2", "Vector3", "UDim", "UDim2", "Color3", "ColorSequence" } do
		world[name] = Env.roblox[name]
	end
	local HpBars = luau.load(fs.readFile("src/client/UI/HpBars.luau"), { debugName = "HpBars", environment = world })()

	foe.Hp(80)
	HpBars.Hit(1, 2)
	check(
		#me.Bars() == 1 and #foe.Bars() == 1 and #other.Bars() == 0,
		"удар — полоски над обоими бойцами"
	)
	local gui = foe.Bars()[1]
	check(
		gui.AlwaysOnTop and gui.MaxDistance == cfg.EffectRadius,
		"видна сквозь стены, но только рядом"
	)
	check(math.abs(foe.Fill().Size.X.Scale - 0.8) < 1e-6 and me.Fill().Size.X.Scale == 1, "длина — доля HP")
	local function top(p: any): any
		return p.Fill().UIGradient.Color.Keypoints[1].Value
	end
	check(
		top(me) == tokens.Ours[1] and top(foe) == tokens.Theirs[1],
		"моя синяя, соперника красная"
	)
	foe.Hp(60)
	check(math.abs(foe.Fill().Size.X.Scale - 0.6) < 1e-6, "HP изменилось — полоска за ним")
	task.wait(0.2)
	HpBars.Hit(2, 1)
	check(
		#foe.Bars() == 1 and foe.Bars()[1] == gui,
		"новый удар — та же полоска, второй нет"
	)
	task.wait(0.2)
	check(#foe.Bars() == 1 and #me.Bars() == 1, "удар продлил показ")
	task.wait(0.2)
	check(#foe.Bars() == 0 and #me.Bars() == 0, "после срока погасли обе")
	check(me.changed.Count() == 0 and foe.changed.Count() == 0, "подписок не осталось")

	HpBars.Hit(2, 2)
	check(
		#foe.Bars() == 1 and #me.Bars() == 0,
		"бьёт защита музея — полоска только у вора"
	)
	died.H2.Fire()
	check(#foe.Bars() == 0 and foe.changed.Count() == 0, "умер — полоски нет")
	foe.Spawn("H2b")
	HpBars.Hit(3, 2)
	check(#foe.Bars() == 1 and #other.Bars() == 1, "новый персонаж — новая полоска")
	foe.Hp(nil)
	check(#foe.Bars() == 0, "ночь кончилась (HP снято) — полоски нет")
	HpBars.Hit(3, 2)
	check(#foe.Bars() == 0, "без HP полоска не появляется")
	players[3] = nil
	HpBars.Hit(3, 1)
	check(#me.Bars() == 1, "ударивший вышел — у цели полоска есть, ошибки нет")
	other.Character = nil
	task.wait(0.4)
	check(#me.Bars() == 0 and other.changed.Count() == 0, "вышедший не держит подписок")
end

print(("Проверок: %d, не прошло: %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
print("Все проверки PvP прошли")
