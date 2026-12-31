-- Серверные тесты магазина за Robux (D143, только Studio): чеки (дважды, сбой записи, до загрузки профиля, выход сразу после
-- покупки, поздний), пропуска и множители, регион, товар с номером 0, Store.Live = false, Money Party, Omega в выстреле, ловушки
-- Bubble и Disco (поймала, не поймала, хозяин вышел ночью, предел устройств). Чеки поддельные — через тот же код, что и
-- настоящие (StoreService.Handlers.Receipt); профили — в памяти. Названия начинаются с «D143».
-- Список тестов и помощники — ServerTests: Add(t) вызывает он. Зависит от StoreService, PerkService, ShopService,
-- DefenseService, PvpService, IncomeService, GymService, DataService, OwnerTestService, Util/OwnerTest, Shared/StoreRules.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Server = ServerScriptService.Server
local CatchRules = require(ReplicatedStorage.Shared.CatchRules)
local DefenseRules = require(ReplicatedStorage.Shared.DefenseRules)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local HatchRules = require(ReplicatedStorage.Shared.HatchRules)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local StoreRules = require(ReplicatedStorage.Shared.StoreRules)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local GymService = require(Server.Services.GymService)
local IncomeService = require(Server.Services.IncomeService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local PerkService = require(Server.Services.PerkService)
local PvpService = require(Server.Services.PvpService)
local ShopService = require(Server.Services.ShopService)
local OwnerTestService = require(Server.Services.OwnerTestService) :: any
local StoreService = require(Server.Services.StoreService)
local TimeService = require(Server.Services.TimeService)
local OwnerTest = require(Server.Util.OwnerTest) :: any
local Standing = require(Server.Util.Standing)

local GRANTED = Enum.ProductPurchaseDecision.PurchaseGranted
local LATER = Enum.ProductPurchaseDecision.NotProcessedYet
local receipt = StoreService.Handlers.Receipt

local StoreTests = {}

function StoreTests.Add(t: any)
	local check, settle = t.check, t.settle

	local function test(name: string, fn: (any, any, any) -> ())
		t.test("D143 " .. name, function(A, B, ctx)
			local save = DataService.SaveAndWait
			local ok, err = pcall(fn, A, B, ctx)
			DataService.SaveAndWait = save
			StoreRules.Force = nil
			PerkService.Handlers.ClearParty()
			if not ok then
				error(err, 0)
			end
		end)
	end

	-- запись профиля: true — удалась сразу, false — не удалась
	local function saves(works: boolean)
		DataService.SaveAndWait = function(): boolean
			return works
		end
	end
	local function store(player: any): any
		return DataService.Store(player)
	end
	local function stock(player: any, kind: string): number
		return CatchRules.Stock(DataService.Lovibums(player), kind)
	end
	local function notices(player: any): string
		return table.concat(player:Notices(), "; ")
	end

	test(
		"чек дважды — выдан один раз, запись настоящая; два сразу — тоже один; что получено — покупателю",
		function(A)
			check(receipt(A, "Omega", "r1") == GRANTED, "первый чек не принят")
			check(stock(A, "Omega") == 3, "Omega не выдана: " .. stock(A, "Omega"))
			local bought = t.lastSent(A, Remotes.Names.StoreBought)
			check(bought and bought.key == "Omega" and bought.got[1].n == 3, "нет строки «получено»")
			local saved = DataService.IsSaved(A, function(data)
				return StoreRules.HasReceipt(data, "r1") and data.throw.lovibums.Omega == 3
			end)
			check(saved, "«выдано» сказано раньше записи профиля")
			A:ClearSent()
			check(
				receipt(A, "Omega", "r1") == GRANTED and stock(A, "Omega") == 3,
				"тот же чек выдан снова"
			)
			check(
				t.lastSent(A, Remotes.Names.StoreBought) == nil,
				"повторный чек показал покупку"
			)

			saves(true)
			local answers = {}
			for _ = 1, 2 do
				task.spawn(function()
					table.insert(answers, receipt(A, "Boost", "r2"))
				end)
			end
			check(
				#answers == 2 and answers[1] == GRANTED and answers[2] == GRANTED,
				"два сразу: не приняты"
			)
			check(store(A).boost == 1800, "два сразу: усиление " .. store(A).boost)
		end
	)

	test(
		"запись профиля не удалась — «ещё не обработано», второй раз не выдаётся, удалась — «выдано»",
		function(A)
			saves(false)
			check(receipt(A, "Crate", "r1") == LATER, "без записи ответ — «выдано»")
			check(stock(A, "Turbo") == 10 and stock(A, "Mega") == 10, "ящик не выдан")
			check(receipt(A, "Crate", "r1") == LATER, "снова без записи — «выдано»")
			check(stock(A, "Turbo") == 10, "чек повторно выдан: " .. stock(A, "Turbo"))
			saves(true)
			check(receipt(A, "Crate", "r1") == GRANTED, "записалось, а ответ — «позже»")
			check(stock(A, "Turbo") == 10 and stock(A, "Mega") == 10, "выдан ещё раз")
		end
	)

	test(
		"чек раньше загрузки профиля ждёт её; игрок ушёл, не дождавшись, — «ещё не обработано»",
		function(_A, _B, ctx)
			saves(true)
			local C = t.new("Тест_рано")
			ctx.track(C)
			local answer
			task.spawn(function()
				answer = receipt(C, "Bubble", "r1")
			end)
			task.wait(0.2)
			check(answer == nil, "ответ до профиля: " .. tostring(answer))
			check(t.join(C), "не вошёл")
			check(t.eventually(3, function()
				return answer ~= nil
			end) and answer == GRANTED, "после загрузки: " .. tostring(answer))
			check(store(C).traps.Bubble == 5, "ловушки не выданы")

			local D = t.new("Тест_ушёл")
			ctx.track(D)
			local late
			task.spawn(function()
				late = receipt(D, "Bubble", "r1")
			end)
			D.Parent = nil
			check(t.eventually(3, function()
				return late ~= nil
			end) and late == LATER, "ушёл без профиля: " .. tostring(late))
		end
	)

	test(
		"вышел сразу после покупки — купленное и номер чека целы, чек снова — без второй выдачи",
		function(A, _B, ctx)
			local userId = A.UserId
			local first
			task.spawn(function()
				first = receipt(A, "Starter", "r1")
			end)
			local coins = DataService.GetData(A).coins
			check(coins >= StoreRules.Coins(30, 1), "монеты не выданы")
			t.leave(A)
			check(
				t.eventually(5, function()
					return first ~= nil
				end),
				"чек завис после выхода"
			)
			local again = t.new("Тест_вернулся")
			again.UserId = userId
			ctx.track(again)
			check(t.join(again), "не вошёл снова")
			check(
				store(again).starter and store(again).traps.Bubble == 5,
				"набор пропал при выходе"
			)
			local boost = store(again).boost
			check(boost > 1700 and boost <= 1800, "усиление: " .. boost)
			check(receipt(again, "Starter", "r1") == GRANTED, "повторный чек не принят")
			check(store(again).traps.Bubble == 5 and store(again).boost <= boost, "выдано второй раз")
		end
	)

	test(
		"поздний чек выдаётся: выходные кончились, второй Starter Pack, запас полон",
		function(A)
			saves(true)
			for i, key in { "Weekend1", "Weekend2", "Weekend3" } do
				check(receipt(A, key, "w" .. i) == GRANTED, key .. " не выдан")
			end
			local traps = store(A).traps
			check(traps.Bubble == 5 and traps.Disco == 5, "Weekend 2: ловушки")
			check(
				DataService.GetData(A).coins >= StoreRules.Coins(90 + 30 * 3, 1),
				"монеты наборов: " .. DataService.GetData(A).coins
			)
			check(PerkService.PartyLeft() > 1700, "Weekend 3: два праздника")
			receipt(A, "Starter", "s1")
			check(StoreService.Refusal(A, "Starter") ~= nil, "второй Starter Pack предложен")
			receipt(A, "Starter", "s2")
			check(store(A).traps.Bubble == 15, "второй Starter Pack не выдан")
			t.giveLovibums(A, "Omega", 99)
			check(
				StoreService.Refusal(A, "Omega") == StoreRules.NoRoom,
				"полный запас, а Omega продаётся"
			)
			receipt(A, "Omega", "o1")
			check(stock(A, "Omega") == 102, "сверх запаса не выдано: " .. stock(A, "Omega"))
		end
	)

	test(
		"регион не разрешён или Roblox не ответил: Omega, Big Crate, Turbo и Mega не продаются, остальное — да",
		function(A)
			DataService.AddCoins(A, 1e9)
			local zone = ThrowRules.ReachZone(DataService.GetData(A).strength)
			for _, answer in { "restricted", "none" } do
				StoreService.Handlers.SetRandom(A, if answer == "none" then nil else false)
				for _, key in { "Omega", "Crate" } do
					check(
						StoreService.Refusal(A, key) == StoreRules.Restricted,
						answer .. ": продаётся " .. key
					)
				end
				for _, kind in { "Turbo", "Mega" } do
					settle()
					A:ClearSent()
					ShopService.Handlers.Action(A, "Buy", kind, CatchRules.Price(zone, kind))
					check(stock(A, kind) == 0, answer .. ": продан " .. kind)
					check(notices(A) == StoreRules.Restricted, answer .. ": игроку — " .. notices(A))
				end
				for _, key in { "Bubble", "Disco", "Bag", "Boost", "Starter", "Party", "VIP", "Strength2" } do
					check(StoreService.Refusal(A, key) == nil, answer .. ": не продаётся " .. key)
				end
			end
			StoreService.Handlers.SetRandom(A, true)
			settle()
			ShopService.Handlers.Action(A, "Buy", "Turbo", CatchRules.Price(zone, "Turbo"))
			check(stock(A, "Turbo") == 3, "разрешённому не продан Turbo: " .. notices(A))
			check(StoreService.Refusal(A, "Omega") == nil, "разрешённому не продаётся Omega")
		end
	)

	test(
		"товар с номером 0 в игре не виден и не продаётся; чек с номером 0 ничего не выдаёт",
		function(A)
			StoreRules.Force = true -- как в опубликованной игре с включённым магазином
			for key, product in StoreRules.Config.Products do
				local id = product.id
				product.id = 0
				local visible, refusal = StoreRules.Visible(key), StoreService.Refusal(A, key)
				product.id = id
				check(not visible, "виден " .. key)
				check(refusal ~= nil, "продаётся " .. key)
			end
			local answer = StoreService.Handlers.Process({ PlayerId = A.UserId, ProductId = 0, PurchaseId = "z" })
			check(answer == LATER and #store(A).receipts == 0, "чек с номером 0 принят")
			-- в Studio товар виден, но окна Roblox нет — и ничего не выдано
			StoreRules.Force = nil
			settle()
			A:ClearSent()
			local omega = StoreRules.Config.Products.Omega
			local id = omega.id
			omega.id = 0
			local ok, err = pcall(StoreService.Handlers.Action, A, "Buy", "Omega")
			omega.id = id
			check(ok, tostring(err))
			check(string.find(notices(A), "DevStore", 1, true) ~= nil, "Studio: " .. notices(A))
			check(stock(A, "Omega") == 0, "нажатие без чека выдало товар")
		end
	)

	test(
		"Store.Live = false: магазин молчит, Turbo за монеты — как раньше и без вопроса о регионе; купленное действует",
		function(A)
			PerkService.SetPass(A, "Strength4", true)
			StoreService.Handlers.SetRandom(A, nil)
			StoreRules.Force = false
			settle()
			A:ClearSent()
			for _, action in { "Open", "Buy", "Seen" } do
				StoreService.Handlers.Action(A, action, "Omega")
			end
			check(#A.Sent == 0, "выключенный магазин ответил")
			check(StoreService.Refusal(A, "Omega") ~= nil, "Omega продаётся")
			DataService.AddCoins(A, 1e6)
			settle()
			local zone = ThrowRules.ReachZone(DataService.GetData(A).strength)
			ShopService.Handlers.Action(A, "Buy", "Turbo", CatchRules.Price(zone, "Turbo"))
			check(stock(A, "Turbo") == 3, "Turbo за монеты не продан: " .. notices(A))
			check(PerkService.Strength(A) == 4, "купленная сила пропала")
			saves(true)
			check(
				receipt(A, "Handful", "r1") == GRANTED,
				"чек при выключенном магазине не принят"
			)
		end
	)

	test(
		"сила: ×8 без ×4 не продаётся, но купленный мимо порядка действует; множители не перемножаются",
		function(A)
			local data = DataService.GetData(A)
			data.dumbbellLevel = 3
			local plain = GymService.Gain(A, 1)
			check(StoreService.Refusal(A, "Strength2") == nil, "×2 не продаётся")
			check(StoreService.Refusal(A, "Strength8") ~= nil, "×8 продаётся первым")
			StoreService.GivePass(A, "Strength2", true)
			check(GymService.Gain(A, 1) == plain * 2, "×2 не действует")
			local reason = StoreService.Refusal(A, "Strength8")
			check(reason and Loc.English(reason) == "Get ×4 first", "×8 без ×4: " .. tostring(reason))
			StoreService.GivePass(A, "Strength8", true)
			check(GymService.Gain(A, 1) == plain * 8, "×8 — не ×8: " .. GymService.Gain(A, 1) / plain)
			check(StoreService.Refusal(A, "Strength4") ~= nil, "×4 после ×8 продаётся")
			check(StoreService.Refusal(A, "Strength16") == nil, "×16 после ×8 не продаётся")
			-- приземление — тем же множителем; число игроку — уже с ним
			data.strength = 100
			t.throwRolls(0.1, 0, 0.9)
			local result = t.throwOnce(A, "Boom", true)
			local want = GymService.Gain(A, GameConfig.Throw.Training.Perfect)
			t.throwCleanup()
			check(
				result.training and math.abs(result.training - want) < 1e-6,
				("приземление: %s, ждали %.2f"):format(tostring(result.training), want)
			)
		end
	)

	test(
		"создатель места — обычный игрок: Roblox отвечает «есть», а действует только «Passes» тестового сервера; у другого купленное работает",
		function(A, B)
			local isOwner = OwnerTest.IsOwner
			local run = OwnerTestService.Handlers.Run
			local asked = {}
			local function state(player: any): string
				return ("x%d x%d x%.1f %s"):format(
					PerkService.Strength(player),
					PerkService.Money(player),
					PerkService.Hatch(player),
					tostring(player:GetAttribute("VIP"))
				)
			end
			local plain, all = "x1 x1 x1.0 nil", "x16 x2 x0.5 true"
			local ok, err = pcall(function()
				OwnerTest.IsOwner = function(player: any): boolean
					return player == A
				end
				StoreService.Handlers.SetOwns(function(userId: number): boolean
					asked[userId] = true
					return true -- так Roblox и отвечает создателю
				end)
				StoreService.Handlers.CheckPasses(A)
				StoreService.Handlers.CheckPasses(B)
				settle()
				check(state(A) == plain and not asked[A.UserId], "создатель: " .. state(A))
				check(
					state(B) == all and asked[B.UserId],
					"другой игрок с пропусками: " .. state(B)
				)
				check(
					StoreService.Refusal(A, "Strength2") == nil,
					"создателю не виден первый пропуск"
				)

				local pause = GameConfig.OwnerTest.CommandCooldown + 0.1
				local function press(player: any, kind: string)
					run(player, "Passes", kind :: any)
					task.wait(pause)
				end
				press(A, "Normal")
				press(A, "Off")
				check(
					state(A) == plain,
					"«Passes» сработал не на тестовом сервере: " .. state(A)
				)
				press(B, "Test")
				check(state(B) == all, "«Passes» послушался чужого: " .. state(B))
				press(A, "Test")
				check(state(A) == all, "тестовый сервер, «Passes»: " .. state(A))
				press(A, "Test")
				check(state(A) == plain, "«Passes» второй раз: " .. state(A))
			end)
			OwnerTest.IsOwner = isOwner
			StoreService.Handlers.SetOwns(nil)
			check(ok, tostring(err))
		end
	)

	test(
		"деньги: пропуск, усиление и праздник складываются до ×4; усиление и праздник кончаются",
		function(A, B, ctx)
			t.ensureDay()
			saves(true)
			t.displayOwn(ctx, A, 1)
			t.displayOwn(ctx, B, 1)
			local base = IncomeService.TotalFor(A.UserId) + IncomeService.RoofOf(A)
			check(base > 0, "дохода нет")
			local function paid(player: any): number
				return IncomeService.Handlers.Tick({ A, B })[player]
			end
			check(paid(A) == base, "без покупок")
			PerkService.SetPass(A, "Money2", true)
			check(paid(A) == base * 2, "пропуск — ×2")
			receipt(A, "Boost", "b1")
			check(paid(A) == base * 3, "пропуск и усиление — ×3")
			local plainB = paid(B)
			receipt(A, "Party", "p1")
			check(paid(A) == base * 4, "все вместе — ×4")
			check(paid(B) == plainB * 2, "праздник — и соседу")
			receipt(A, "Boost", "b2")
			receipt(A, "Party", "p2")
			check(paid(A) == base * 4, "больше ×4")
			check(
				store(A).boost > 3500 and PerkService.PartyLeft() > 1700,
				"второе усиление и второй праздник не сложились"
			)
			check(A:GetAttribute("Coins") ~= nil, "монеты игроку не показаны")
			store(A).boost = 1
			PerkService.Handlers.ClearParty()
			paid(A)
			check(paid(A) == base * 2 and store(A).boost == 0, "усиление не кончилось")
		end
	)

	test(
		"Money Party: сервер закрылся — остаток покупателю усилением, ушёл сам — праздник остаётся другим",
		function(A, B)
			saves(true)
			receipt(A, "Party", "p1")
			receipt(B, "Party", "p2")
			check(
				store(A).party > 890 and store(B).party == 900,
				"остаток не записан в профиль"
			)
			PerkService.Tick({ A, B }, 100)
			check(
				store(A).party <= 800 and store(B).party == 900,
				"идёт первый праздник, а убывает второй"
			)
			PerkService.Handlers.Settle(A, true) -- последняя запись при закрытии сервера
			local data = DataService.GetData(A)
			StoreRules.Load(data)
			check(
				data.store.boost > 750 and data.store.party == 0,
				"остаток не стал усилением: " .. data.store.boost
			)
			PerkService.Handlers.Settle(B, false) -- ушёл сам
			check(
				store(B).party == 0 and PerkService.PartyLeft() > 1600,
				"ушёл сам: праздник забран"
			)
		end
	)

	test(
		"Fast Hatch: срок вылупления вдвое короче и считается в миг выстрела; Omega — +50 м и лучший из 5",
		function(A)
			t.ensureDay()
			local ok, err = pcall(function()
				local function fire(kind: string, ...: number): (any, number)
					t.throwRolls(...)
					local result = t.throwOnce(A, kind, true, nil, 1)
					local left = ItemRegistry.Get(result.uid).hatchAt - result.at
					t.clearHands(A)
					return result, left
				end
				local slow, before = fire("Boom", 0.1, 0, 0.9)
				PerkService.SetPass(A, "FastHatch", true)
				local fast, after = fire("Boom", 0.1, 0, 0.9)
				local want = HatchRules.Seconds(slow.price)
				check(math.abs(before - want) <= 1, "обычный срок: " .. before)
				check(
					fast.price == slow.price and math.abs(after - want / 2) <= 1,
					("с пропуском: %.1f, ждали %.1f"):format(after, want / 2)
				)
				t.giveLovibums(A, "Omega", 1)
				-- пять розыгрышей редкости (ближе к 1 — реже): четыре Обычных, Легендарная только в пятом
				local omega = fire("Omega", 0, 0, 0, 0, 0.999999, 0, 0.9)
				check(omega.shot.turbo == 50 and stock(A, "Omega") == 0, "Omega: метры или запас")
				check(omega.rarity == "Legendary", "лучший из пяти: " .. tostring(omega.rarity))
			end)
			t.throwCleanup()
			if not ok then
				error(err, 0)
			end
		end
	)

	-- ── Ловушки ──────────────────────────────────────────────────────────────────────────────────────────────

	-- Поставить ловушку kind на пол зала A; сразу — подготовка.
	local function place(player: any, kind: string, spot: any): any
		settle()
		DefenseService.Handlers.Action(player, "Install", kind, spot)
		return DefenseService.Handlers.Museum(player.UserId).installed[kind]
	end
	-- вор B стоит на точке spot зала A один такт; height — высота корня (3 — обычный рост)
	local function stand(A: any, B: any, spot: Vector3, height: number?)
		B:MoveTo(t.plotOf(A).floorOrigin * (spot + Vector3.new(0, height or 3, 0)))
		table.clear(DefenseService.Handlers.Museum(A.UserId).last)
		DefenseService.Handlers.Tick()
	end
	local SPOT = t.spot

	test(
		"ловушки: поймала — 5 с, свой вид, бить можно, потрачена, второй раз за ночь не ловит; не поймала — утром в запасе",
		function(A, B, ctx)
			t.displayOwn(ctx, A, 1)
			DataService.GetData(A).museumLevel = 3
			store(A).traps = { Bubble = 5, Disco = 5 }
			TimeService.SkipTo("Preparation", -5)
			check(place(A, "Bubble", SPOT.Trap), "Bubble не встала: " .. notices(A))
			check(place(A, "Disco", SPOT.TrapRight), "Disco не встала: " .. notices(A))
			check(store(A).traps.Bubble == 4 and store(A).traps.Disco == 4, "запас не убавился")
			t.doomNight()
			PvpService.Handlers.Reset()
			PvpService.Unprotect(B)
			local uid = t.carry(ctx, B)
			A:ClearSent()
			stand(A, B, SPOT.Trap)
			local began = os.clock()
			check(
				B:GetAttribute("Snared") == true and B:GetAttribute("SnareLook") == "Bubble",
				"пузырь не поймал"
			)
			check(ItemRegistry.GetCarriedBy(B) == uid, "ноша пропала")
			check(#A:Notices() == 1, "хозяину: " .. notices(A))
			local fb = PvpService.Handlers.Fighter(B)
			t.face(A, B, B.Character.PrimaryPart.Position)
			PvpService.Handlers.Attack(A)
			check(fb.hp < fb.maxHp, "пойманного не ударить")
			check(
				t.eventually(6, function()
					return B:GetAttribute("Snared") == nil
				end),
				"не отпустила"
			)
			local held = os.clock() - began
			check(held > 4.5 and held < 5.8, ("держала %.1f с"):format(held))
			check(B:GetAttribute("SnareLook") == nil, "вид остался")
			stand(A, B, SPOT.Trap)
			check(B:GetAttribute("Snared") == nil, "сработала второй раз за ночь")
			t.farAway(B)
			DefenseService.Handlers.EndNight()
			check(
				store(A).traps.Bubble == 4,
				"поймала, а вернулась: " .. tostring(store(A).traps.Bubble)
			)
			check(
				store(A).traps.Disco == 5,
				"не поймала, а потрачена: " .. tostring(store(A).traps.Disco)
			)
			check(next(DataService.Defense(A).installed) == nil, "утром запись осталась")
		end
	)

	test(
		"ловушки: ловят и высокого — корень стоит выше порога; в прыжке не ловят никого",
		function(A, B, ctx)
			t.displayOwn(ctx, A, 1)
			DataService.GetData(A).museumLevel = 3
			store(A).traps = { Bubble = 5, Disco = 5 }
			TimeService.SkipTo("Preparation", -5)
			check(
				place(A, "Bubble", SPOT.Trap) and place(A, "Disco", SPOT.TrapRight),
				"не встали: " .. notices(A)
			)
			t.doomNight()
			PvpService.Handlers.Reset()
			PvpService.Unprotect(B)
			-- вор стоит на ловушке (over — на сколько ступни над полом) один такт; поймала ли
			local humanoid = B.Character:FindFirstChildOfClass("Humanoid")
			local function caught(spot: Vector3, over: number): boolean
				stand(A, B, spot, Standing.Height(B.Character.PrimaryPart, humanoid) + over)
				return B:GetAttribute("Snared") == true
			end
			check(not caught(SPOT.Trap, 1.5), "обычный: поймала в прыжке")
			humanoid.HipHeight = 1.84 -- вместе с ногами R6 корень на 4.84: столько же у аватара владельца
			check(not caught(SPOT.Trap, 1.5), "высокий: поймала в прыжке")
			check(
				caught(SPOT.Trap, 0) and B:GetAttribute("SnareLook") == "Bubble",
				"высокого пузырь не поймал"
			)
			check(
				t.eventually(6, function()
					return B:GetAttribute("Snared") == nil
				end),
				"не отпустила"
			)
			check(
				caught(SPOT.TrapRight, 0) and B:GetAttribute("SnareLook") == "Disco",
				"высокого диско не поймало"
			)
		end
	)

	test(
		"ловушки: хозяин вышел посреди ночи — неиспользованная в запасе, сработавшая потрачена",
		function(A, B, ctx)
			t.displayOwn(ctx, A, 1)
			DataService.GetData(A).museumLevel = 3
			store(A).traps = { Bubble = 5, Disco = 5 }
			TimeService.SkipTo("Preparation", -5)
			check(
				place(A, "Bubble", SPOT.Trap) and place(A, "Disco", SPOT.TrapRight),
				"не встали: " .. notices(A)
			)
			t.doomNight()
			PvpService.Handlers.Reset()
			PvpService.Unprotect(B)
			stand(A, B, SPOT.TrapRight)
			check(B:GetAttribute("SnareLook") == "Disco", "диско не поймало")
			local userId = A.UserId
			t.leave(A)
			local again = t.new("Тест_хозяин_снова")
			again.UserId = userId
			ctx.track(again)
			check(t.join(again), "хозяин не вошёл")
			local traps = store(again).traps
			check(
				traps.Bubble == 5 and traps.Disco == 4,
				("запас: %s и %s"):format(tostring(traps.Bubble), tostring(traps.Disco))
			)
		end
	)

	test(
		"ловушки: общий предел устройств прежний, каждого вида одна, снятая — в запас; рост музея их не продаёт",
		function(A)
			local data = DataService.GetData(A)
			data.museumLevel = 1
			store(A).traps = { Bubble = 5, Disco = 5 }
			TimeService.SkipTo("Preparation", -5)
			check(DefenseRules.MaxDevices(GameConfig.Defense, 1) == 1, "на уровне 1 — одно место")
			check(place(A, "Bubble", SPOT.Trap), "не встала: " .. notices(A))
			A:ClearSent()
			check(not place(A, "Disco", SPOT.TrapRight), "вторая встала сверх предела")
			check(#A:Notices() == 1 and store(A).traps.Disco == 5, "отказ: " .. notices(A))
			data.museumLevel = 2
			settle()
			A:ClearSent()
			DefenseService.Handlers.Action(A, "Install", "Bubble", SPOT.TrapRight)
			check(
				#A:Notices() == 1 and store(A).traps.Bubble == 4,
				"вторая того же вида: " .. notices(A)
			)
			check(
				place(A, "Disco", SPOT.TrapRight),
				"на уровне 2 второй нет места: " .. notices(A)
			)
			settle()
			DefenseService.Handlers.Action(A, "Remove", "Bubble")
			check(
				store(A).traps.Bubble == 5,
				"снятая не вернулась: " .. tostring(store(A).traps.Bubble)
			)
			local coins = data.coins
			data.museumLevel = 3
			DefenseService.OnPlayerLoaded(A) -- при входе чужие уровни продаются (D126 п. 7) — ловушки не трогаются
			check(data.coins == coins and store(A).traps.Bubble == 5, "ловушки проданы")
		end
	)

	test(
		"настоящих игроков поддельные чеки не касаются: незнакомый товар и чужой номер — «ещё не обработано»",
		function(A)
			local process = StoreService.Handlers.Process
			check(
				process({ PlayerId = A.UserId, ProductId = 987654321, PurchaseId = "x" }) == LATER,
				"незнакомый товар"
			)
			check(#store(A).receipts == 0, "чек записан")
			for _, player in Players:GetPlayers() do
				check(
					not StoreRules.HasReceipt(DataService.GetData(player) or {}, "x"),
					"чек записан " .. player.Name
				)
			end
		end
	)
end

return StoreTests
