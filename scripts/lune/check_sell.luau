--!nocheck
-- Проверка чистых правил «Смысл игры», ч. 4 «Лишний монстр — не мусор» без Roblox Studio (Lune): список «Sell worse
-- ones» (Shared/Inventory.Worse) — только хранимое, что приносит меньше худшего на постаментах, без Легендарных и
-- передаваемых, пустой при свободном месте; нужен ли монстр музею (Inventory.Needed, D125) — пустое место или доход больше
-- худшего там, куда он встаёт; вес ноши по редкости особи и скорость; числа GameConfig.Sell; тумба у входа
-- музея ×3 — середина и ближайший край (Shared/RoofSlots.PlinthBox, Edge); прилавок лавки SELL — перед ней, над землёй.
-- Фильтр авто-продажи — check_throw_rules. Запуск: lune run scripts/lune/check_sell.luau. Ошибка — код 1.

local process = require("@lune/process")

local Env = require("./env")
local Vector3, CFrame = Env.roblox.Vector3, Env.roblox.CFrame
Env.UseSet("X3")
local Shared = "ReplicatedStorage.Shared."
local GameConfig = Env.Require(Shared .. "Config.GameConfig")
local Items = Env.Require(Shared .. "Config.Items")
local MuseumSet = Env.Require(Shared .. "Config.MuseumSet")
local Rarities = Env.Require(Shared .. "Config.Rarities")
local Inventory = Env.Require(Shared .. "Inventory")
local RoofSlots = Env.Require(Shared .. "RoofSlots")
local Speed = Env.Require(Shared .. "Speed")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

print("· «Sell worse ones»")
do
	local keep = GameConfig.Sell.Keep
	local function row(uid: string, income: number?, rarity: string, slot: number?, pending: boolean?)
		return { uid = uid, income = income, rarity = rarity, slot = slot, pending = pending }
	end
	local function uids(rows, slots: number): string
		local out = {}
		for _, item in Inventory.Worse(rows, slots, keep) do
			table.insert(out, item.uid)
		end
		table.sort(out)
		return table.concat(out, ",")
	end
	local roof = RoofSlots.Slot(1)
	local rows = {
		row("A", 14, "Common", 1),
		row("B", 44, "Rare", 2),
		row("R", 3, "Legendary", roof), -- крыша не в счёт: худший — на постаментах
		row("S1", 13, "Common"),
		row("S2", 14, "Common"),
		row("S3", 90, "Epic"),
		row("S4", 5, "Epic"),
		row("S5", 1, "Legendary"),
		row("S6", 1, "Common", nil, true),
		row("S7", nil, "Common"),
	}
	check(uids(rows, 2) == "S1,S4,S7", "не тот список: " .. uids(rows, 2))
	check(uids(rows, 3) == "", "есть пустое место — список не пустой: " .. uids(rows, 3))
	check(uids(rows, 0) == "", "мест нет — список не пустой")
	check(uids({}, 2) == "", "пустой инвентарь — список не пустой")
	-- закрытое место (номер больше уровня музея) не считается ни занятым, ни худшим
	local closed = { row("A", 14, "Common", 1), row("C", 1, "Common", 5), row("S", 10, "Common") }
	check(
		uids(closed, 1) == "S",
		"место выше уровня музея испортило счёт: " .. uids(closed, 1)
	)
	check(uids(closed, 2) == "", "закрытое место сочтено открытым")
end

print("· нужен ли монстр музею")
do
	local first, count = RoofSlots.Slot(1), RoofSlots.Count
	check(first == 21 and count == 4, "места крыши — не 21–24")
	local function row(income: number?, slot: number?)
		return { uid = "u", income = income, slot = slot }
	end
	local function need(rarity: string?, income: number?, rows, slots: number, want: string?, tag: string)
		local got = Inventory.Needed(rarity, income, rows, slots, { first = first, count = count })
		check(got == want, ("%s: %s, а не %s"):format(tag, tostring(got), tostring(want)))
	end
	need("Common", 1, {}, 2, "Empty", "пустой музей")
	need(
		"Common",
		1,
		{ row(14, 1), row(90, nil) },
		2,
		"Empty",
		"одно место свободно, лишний в инвентаре"
	)
	local full = { row(14, 1), row(44, 2), row(1, nil) }
	need("Common", 14, full, 2, nil, "как худший")
	need("Common", 13, full, 2, nil, "меньше худшего")
	need("Epic", 15, full, 2, "Better", "больше худшего")
	need("Common", nil, full, 2, nil, "без дохода")
	need("Common", 99, full, 3, "Empty", "открыли третье место")
	need("Common", 5, { row(14, 1), row(1, 5) }, 1, nil, "закрытое место не в счёт")
	need("Common", 5, {}, 0, nil, "открытых мест нет")
	-- Легендарный — только крыша, остальные — только постаменты
	need("Legendary", 1, full, 2, "Empty", "крыша пуста")
	local roof = { row(14, 1) }
	for slot = first, first + count - 1 do
		table.insert(roof, row(700 + slot, slot))
	end
	need("Legendary", 722, roof, 1, "Better", "Легендарный больше худшего на крыше")
	need("Legendary", 721, roof, 1, nil, "Легендарный как худший на крыше")
	need("Rare", 700, roof, 1, "Better", "Редкому крыша не в счёт")
	table.remove(roof)
	need("Legendary", 1, roof, 1, "Empty", "место 24 свободно")
	need("Common", 14, roof, 1, nil, "пустая крыша Обычному не нужна")
end

print("· числа")
do
	local sell, carry = GameConfig.Sell, GameConfig.Carry
	for _, rarity in Rarities.Order do
		check(carry.WeightSpeed[carry.Weight[rarity]] ~= nil, "нет веса у редкости " .. rarity)
	end
	check(
		carry.Weight.Common == "Light" and carry.Weight.Rare == "Light",
		"Обычный и Редкий — не лёгкие"
	)
	check(
		carry.Weight.Epic == "Heavy" and carry.Weight.Legendary == "Heavy" and carry.Weight.Stolen == "Heavy",
		"Эпический, Легендарный и краденое — не тяжёлые"
	)
	check(carry.WeightSpeed.Heavy < carry.WeightSpeed.Light, "тяжёлое не медленнее лёгкого")
	local plain = Speed.Walk(1000, nil)
	check(Speed.Walk(1000, "Light") == plain, "лёгкая ноша меняет скорость")
	check(Speed.Walk(1000, "Heavy") < plain, "тяжёлая ноша не замедляет")
	for id, item in Items do
		check(
			item.weight == nil,
			id .. ": поле weight вида больше ничего не решает — убрать"
		)
	end
	check(
		sell.Confirm.Epic and sell.Confirm.Legendary,
		"Эпический и Легендарный — без вопроса"
	)
	check(not sell.Confirm.Common and not sell.Confirm.Rare, "Обычный и Редкий — с вопросом")
	check(
		sell.Keep.Legendary and not sell.Keep.Epic,
		"«Sell worse ones» бережёт не только Легендарных"
	)
	check(
		sell.AskDelay == 0.5 and sell.AfterShow == 1 and sell.AfterList == 0.7 and sell.AfterSale == 1,
		"паузы кнопок продажи — не 0.5, 1, 0.7 и 1 с"
	)
	check(
		GameConfig.Museum.ReplaceHold == 0.5 and GameConfig.Museum.PlinthDistance == 7,
		"числа «Replace» и тумбы"
	)
end

print("· тумба у входа")
do
	local size = MuseumSet.Layout.Plinth.Size
	for plot in MuseumSet.Map.Plots do
		local origin = CFrame.new(100, 5, -40) * CFrame.Angles(0, math.rad(30 * plot), 0)
		local box = RoofSlots.PlinthBox(origin, plot)
		-- верх камня — там, где стоит Легендарный: низ модели нулевого роста (Plinth), середина по x — та же
		local top = box:PointToObjectSpace(RoofSlots.Plinth(origin, 0, plot).Position)
		check(
			math.abs(top.Y - size.Y / 2) < 1e-2 and math.abs(top.X) < 1e-2 and math.abs(top.Z) < size.Z / 2,
			("участок %d: Легендарный стоит не на тумбе"):format(plot)
		)
		local function edge(at: Vector3): number -- от точки (в осях тумбы) до края
			local point = box:PointToWorldSpace(at)
			return (RoofSlots.Edge(box, size, point) - point).Magnitude
		end
		check(math.abs(edge(Vector3.new(size.X / 2 + 7, 0, 10)) - 7) < 1e-2, "край сбоку: не 7")
		check(math.abs(edge(Vector3.new(size.X / 2 + 3, 0, size.Z / 2 + 4)) - 5) < 1e-2, "край у угла: не 5")
		check(edge(Vector3.new(1, 0, 2)) < 1e-2, "внутри камня: не 0")
	end
end

print("· лавка SELL")
do
	local found = 0
	for _, shop in MapLayout.Shops do
		if shop.kind == "Sell" then
			found += 1
			local frame = MapLayout.ShopFrame(shop.position)
			local counter = (frame * CFrame.new(GameConfig.Sell.Counter)).Position
			check(counter.Z > frame.Position.Z, "прилавок — не со стороны поля")
			check(counter.Y > MapLayout.Heights.Ground, "прилавок под землёй")
			check(
				(counter - frame.Position).Magnitude < GameConfig.Sell.Distance,
				"к прилавку не подойти"
			)
		end
	end
	check(found == 1, ("лавок SELL — %d"):format(found))
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
