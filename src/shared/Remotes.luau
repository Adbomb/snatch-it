-- Имена всех RemoteEvent'ов игры. Сервер создаёт их при старте (CreateAll),
-- клиент получает через Get, который ждёт их появления (WaitForChild).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local FOLDER_NAME = "Remotes"

local Remotes = {}

Remotes.Names = {
	DropItem = "DropItem", -- клиент → сервер: «брось то, что я несу» (без аргументов)
	Notify = "Notify", -- сервер → клиент: короткое сообщение (текст, вид)
	Announce = "Announce", -- сервер → всем на сервере: строка объявления вверху (текст, редкость; D100)
	InventoryChanged = "InventoryChanged", -- сервер → владельцу: весь инвентарь { {uid, itemId, slot?} } (D46)
	InventoryAction = "InventoryAction", -- клиент → сервер: ("Display" | "Remove" | "Replace" | "Sell" | …, uid, постамент?) | ("SellWorse")
	ExhibitPlaced = "ExhibitPlaced", -- сервер → владельцу и игрокам рядом: { itemId, slot, plot }
	GymUpgrade = "GymUpgrade", -- клиент → сервер: «улучши мою гантель» (без аргументов)
	GymGain = "GymGain", -- сервер → владельцу: прибавка силы за такт качания (число)
	DefenseAction = "DefenseAction", -- клиент → сервер: ("BuyDefense", вид) | ("BuyHack", уровень) | ("Install", вид, место) | ("Remove", вид)
	-- сервер → владельцу: { owned (вид → n для музея этого уровня, D56), hacks, installed, level, max, hacked }
	DefenseChanged = "DefenseChanged",
	PvpAttack = "PvpAttack", -- клиент → сервер: «ударь» (без аргументов, цель выбирает сервер), D46
	PvpEffect = "PvpEffect", -- сервер → игрокам рядом: { kind = "Swing" | "Hit" | "Knock", attacker, target?, damage }
	OpenWindow = "OpenWindow", -- сервер → владельцу: открыть окно ("Inventory" | "Defense") — подсказки хранилища D48-C;
	-- ("Sell") — продать монстра из рук (лавка SELL): спросить или сразу, решает клиент (CarryController)
	-- D75, бросок вдаль. ThrowAction — клиент → сервер: ("Start", вид) | ("Press", момент нажатия по
	-- времени сервера) | ("Cancel") | ("Sell", uid ноши) | ("AutoSell", { below = доход/с }) | ("Roof", зона босса) |
	-- ("Shown") — показ у бросавшего кончился: капсула в руках становится видна, объявления уходят |
	-- ("ToCannon") — перенеси к пушке (D116; без аргументов: место считает сервер).
	-- ThrowState — сервер → бросающему: { kind, at, period, phase, timeout } (шкала идёт) | nil. Вид — которым заряжено:
	-- просил Турбо или Мегу, а их нет — Бум (D121).
	-- shot — из чего сложилась дальность, целые метры: { power, press, turbo, wind, total, least } (ThrowRules.Shot).
	-- ThrowResult — сервер → бросавшему: { distance, shot, zone, biome, stage, depth, luck, itemId, rarity, chance, oneIn,
	-- duplicate, sold, price, uid?, boss?, bossPrice? (босс слабее стоящего — продан), record,
	-- bossFight? (второй акт — бой, D139), ready? (до этого мига GetServerTimeNow сервер держит показ боя), … }.
	-- ThrowFlight — сервер → всем: { user, name, kind,
	-- distance, shot, zone, depth, quality, at } (чужие полёты и треск земли у ног видны всем).
	ThrowAction = "ThrowAction",
	ThrowState = "ThrowState",
	ThrowResult = "ThrowResult",
	ThrowFlight = "ThrowFlight",
	-- D55: магазин Ловибумов, поимка, обучение
	ShopAction = "ShopAction", -- клиент → сервер: ("Buy", вид, цена, которую вижу) — набор из 3 (D61, D121) | ("Open")
	LovibumsChanged = "LovibumsChanged", -- сервер → владельцу: { lovibums = { Turbo?, Mega?, Omega? }, coins, open, reason? }
	-- D143: магазин за Robux (Services/StoreService). Количество и цену клиент не шлёт — только ключ товара (Config/Store)
	StoreAction = "StoreAction", -- клиент → сервер: ("Buy", ключ) | ("Open") | ("Seen") — набор выходных просмотрен
	StoreChanged = "StoreChanged", -- сервер → владельцу: { passes, starter, boost, traps, seen, random, meters }
	StoreBought = "StoreBought", -- сервер → владельцу: { key, got = { { what, n } } } — покупка дошла
	CatchAction = "CatchAction", -- клиент → сервер: ("Throw", вид, точка прилёта Vector3, время отпускания) | ("Leave")
	CatchState = "CatchState", -- сервер → ловящему: { state, boss, slot, uid, since, throws, max, face, … } | nil
	CatchEffect = "CatchEffect", -- сервер → игрокам рядом: { kind = "Throw" | "Result" | …, … } (видят все рядом)
	TutorialChanged = "TutorialChanged", -- сервер → ученику: { step, target?, … }
	-- D104: мини-обучение нового цикла (Services/GuideService)
	GuideChanged = "GuideChanged", -- сервер → ученику: { step, index, total, text, target? } | nil — обучения нет
	GuideAction = "GuideAction", -- клиент → сервер: ("Skip") — «Пропустить» | ("RaidSeen") — карточка закрыта (D119)
	RaidHint = "RaidHint", -- сервер → новичку: { text, seconds?, door? } | nil — подсказка первой Судной ночи (D119)
	-- D56: улучшение музея
	MuseumUpgrade = "MuseumUpgrade", -- клиент → сервер: (уровень, который хочу купить, — только следующий)
	MuseumUpgradeResult = "MuseumUpgradeResult", -- сервер → владельцу: { ok, code?, message?, level, slots, coins }
	-- тестовый режим владельца (Server/Services/OwnerTestService): клиент → сервер: имя действия ("Test" | "Goto" |
	-- "Fight" | "Win" | "Day" | "Night" | "Fill" | "Raid" | "Tutorial" | "Boss" | "Exit"); сервер слушает только в подтверждённом
	-- DEV-месте и только владельца
	OwnerTest = "OwnerTest",
	-- D80, настройки игрока: клиент → сервер: (ключ ProfileTemplate.Settings, значение boolean) — «поставь так»;
	-- сервер (Services/SettingsService) пишет профиль и отвечает атрибутом игрока с тем же именем.
	SettingsAction = "SettingsAction",
}

function Remotes.CreateAll()
	assert(RunService:IsServer(), "Remotes.CreateAll вызывается только на сервере")
	local folder = Instance.new("Folder")
	folder.Name = FOLDER_NAME
	for _, name in Remotes.Names do
		local remote = Instance.new("RemoteEvent")
		remote.Name = name
		remote.Parent = folder
	end
	folder.Parent = ReplicatedStorage
end

function Remotes.Get(name: string): RemoteEvent
	assert(Remotes.Names[name], "Неизвестный RemoteEvent: " .. tostring(name))
	if RunService:IsServer() then
		return ReplicatedStorage:FindFirstChild(FOLDER_NAME):FindFirstChild(name) :: RemoteEvent
	end
	return ReplicatedStorage:WaitForChild(FOLDER_NAME):WaitForChild(name) :: RemoteEvent
end

-- Событие сервера одному игроку. Тестовый игрок (Server/Tests/TestPlayer — таблица, а не Instance) получает его
-- в свой журнал Sent вместо отправки: так серверные тесты проходят тем же путём, что и игра.
function Remotes.FireClient(name: string, player: Player, ...: any)
	if typeof(player) ~= "Instance" then
		local sent = (player :: any).Sent
		if type(sent) == "table" then
			table.insert(sent, { name = name, args = table.pack(...) })
		end
		return
	end
	Remotes.Get(name):FireClient(player, ...)
end

return Remotes
