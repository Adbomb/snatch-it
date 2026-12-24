-- Тексты игры на английском и их перевод (D105). Таблица перевода — LocalizationService.Game
-- (src/localization/Game.csv, колонки Key, Source, Context, Example, ru).
-- Строка без вставок — просто английский текст: надпись с AutoLocalize сама найдёт перевод по Source.
-- Строка со вставками (числа, имена) — сообщение Loc.Msg(key, ...): сервер шлёт его таблицей, текст собирает клиент
-- на языке игрока (Translator:FormatByKey). Имя из конфигов во вставке (предмет, босс, зона, редкость) — Loc.Name:
-- клиент сначала переводит его. Имена игроков и числа вставляются как есть.
-- Надпись в мире (видят игроки с разными языками): сервер ставит английский текст, ключ и вставки в атрибуты
-- LocKey / LocArgs и метку TAG; клиент (LocLabelController) пересобирает текст на своём языке.
-- В Lune таблицы нет: Loc.English отдаёт ключ со вставками, проверки сверяют ключи.
-- Зависит только от служб Roblox.

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local LocalizationService = game:GetService("LocalizationService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local TextCase = require(script.Parent.TextCase)

local Loc = {}

export type Name = { name: string }
export type Msg = { key: string, args: { any } }
export type Text = string | Msg

Loc.TAG = "LocText" -- надпись в мире с ключом и вставками в атрибутах
Loc.TABLE = "Game" -- имя таблицы в LocalizationService
Loc.CAPS = "Caps" -- ключ «{1}» заглавными: имя переводится, потом TextCase.Upper (кириллица тоже)

-- Сообщение по ключу таблицы со вставками {1}, {2}… (числа, строки, Loc.Name, вложенное Loc.Msg).
function Loc.Msg(key: string, ...: any): Msg
	return { key = key, args = { ... } }
end

-- Текст заглавными буквами: сначала перевод, потом TextCase.Upper (у string.upper кириллицы нет).
function Loc.Caps(value: any): Msg
	return { key = Loc.CAPS, args = { value } }
end

-- Переводимое имя во вставке (из конфигов: предмет, босс, зона, редкость).
function Loc.Name(text: string): Name
	return { name = text }
end

-- Форма слова при числе n: окончание ключа One / Few / Many (русский: 1 монета, 2 монеты, 5 монет).
function Loc.Form(n: number): string
	local whole = math.floor(math.abs(n))
	local tail, tens = whole % 10, whole % 100
	if tail == 1 and tens ~= 11 then
		return "One"
	elseif tail >= 2 and tail <= 4 and (tens < 12 or tens > 14) then
		return "Few"
	end
	return "Many"
end

function Loc.IsMsg(value: any): boolean
	return type(value) == "table" and type(value.key) == "string"
end

-- Английские шаблоны по ключам (Source таблицы); пусто, пока таблицы нет (Lune).
local sources: { [string]: string }? = nil

local function sourceOf(key: string): string?
	if not sources then
		local found: { [string]: string } = {}
		local ok, entries = pcall(function()
			local tbl = LocalizationService:FindFirstChild(Loc.TABLE)
			return if tbl and tbl:IsA("LocalizationTable") then tbl:GetEntries() else nil
		end)
		if ok and entries then
			for _, entry in entries do
				if entry.Key and entry.Key ~= "" then
					found[entry.Key] = entry.Source
				end
			end
			sources = found
		else
			return nil -- таблица ещё не пришла: спросить снова в следующий раз
		end
	end
	return (sources :: any)[key]
end

-- Есть ли ключ в таблице (проверки).
function Loc.Has(key: string): boolean
	return sourceOf(key) ~= nil
end

local function argText(arg: any, translate: ((string) -> string)?): string
	if type(arg) == "table" and type(arg.name) == "string" then
		return if translate then translate(arg.name) else arg.name
	elseif Loc.IsMsg(arg) then -- вложенное сообщение («босс зоны 3» внутри объявления)
		return if translate then Loc.Text(arg) else Loc.English(arg)
	end
	return tostring(arg)
end

local function fill(template: string, args: { any }, translate: ((string) -> string)?): string
	return (
		template:gsub("{(%d+)}", function(n)
			local arg = args[tonumber(n) :: number]
			return if arg == nil then "" else argText(arg, translate)
		end)
	)
end

-- Английский текст (сервер: журнал, тесты, надпись до перевода на клиенте).
function Loc.English(value: Text): string
	if type(value) == "string" then
		return value
	end
	local msg = value :: Msg
	if msg.key == Loc.CAPS then
		return TextCase.Upper(if msg.args[1] == nil then "" else argText(msg.args[1]))
	end
	local template = sourceOf(msg.key)
	if template then
		return fill(template, msg.args)
	end
	local parts = {}
	for _, arg in msg.args do
		table.insert(parts, argText(arg))
	end
	return msg.key .. (if #parts > 0 then "(" .. table.concat(parts, ", ") .. ")" else "")
end

-- Переводчик игрока (только клиент; грузится в фоне, до загрузки — английский).
local translator: Translator? = nil
local loading = false
local readyListeners: { () -> () } = {}

local function clientTranslator(): Translator?
	if RunService:IsServer() then
		return nil
	end
	if not translator and not loading then
		loading = true
		task.spawn(function()
			local ok, result = pcall(function()
				return LocalizationService:GetTranslatorForPlayerAsync(Players.LocalPlayer)
			end)
			if ok then
				translator = result
				for _, fn in readyListeners do
					task.spawn(fn)
				end
			end
		end)
	end
	return translator
end

-- Вызвать fn, когда загрузится переводчик игрока (клиент): пересобрать уже показанные сообщения.
function Loc.OnReady(fn: () -> ())
	if translator then
		task.spawn(fn)
		return
	end
	table.insert(readyListeners, fn)
	clientTranslator()
end

-- Текст на языке игрока (клиент). Строка возвращается как есть — её переведёт AutoLocalize надписи.
function Loc.Text(value: Text): string
	if type(value) == "string" then
		return value
	end
	local msg = value :: Msg
	local t = clientTranslator()
	if not t then
		return Loc.English(msg)
	elseif msg.key == Loc.CAPS then
		return TextCase.Upper(if msg.args[1] == nil then "" else argText(msg.args[1], Loc.Tr))
	end
	local args = {}
	for i, arg in msg.args do
		args[i] = argText(arg, Loc.Tr)
	end
	local ok, out = pcall(function()
		return (t :: Translator):FormatByKey(msg.key, args)
	end)
	if ok and type(out) == "string" then
		return out
	end
	local template = sourceOf(msg.key)
	return if template then fill(template, msg.args, Loc.Tr) else Loc.English(msg)
end

-- Перевод готовой английской строки на язык игрока (клиент) — для текста, который собирается из кусков. На сервере
-- и до загрузки переводчика — как есть.
function Loc.Tr(text: string): string
	local t = clientTranslator()
	if not t or text == "" then
		return text
	end
	local ok, out = pcall(function()
		return (t :: Translator):Translate(game, text)
	end)
	return if ok and type(out) == "string" then out else text
end

-- Поставить собранный на клиенте текст (куски уже переведены Loc.Tr / Loc.Text): AutoLocalize выключен, иначе
-- облачная таблица собирала бы склеенные строки как новые.
function Loc.Raw(label: Instance, text: string)
	local gui = label :: any
	gui.AutoLocalize = false
	gui.Text = text
end

-- Клиент: надписи с сообщением, поставленные до загрузки переводчика (тогда — английским), пересобираются, когда он
-- загрузится (П5: «Raid Night in 4 days» у русского игрока оставалось английским до смены дня). Ключи слабые.
local early: { [Instance]: Text } = setmetatable({}, { __mode = "k" }) :: any
local earlyHooked = false

local function rememberEarly(label: Instance, value: Text?)
	early[label] = value
	if value == nil or earlyHooked then
		return
	end
	earlyHooked = true
	Loc.OnReady(function()
		local list = {}
		for l, v in early do
			table.insert(list, { l, v })
		end
		table.clear(early)
		for _, pair in list do
			if pair[1].Parent then
				Loc.Set(pair[1], pair[2])
			end
		end
	end)
end

-- Поставить текст надписи (или подсказки ProximityPrompt — ObjectText). Клиент: сообщение — уже переведённым текстом (AutoLocalize выключен), строка — как есть
-- с AutoLocalize. Сервер (надпись в мире): сообщение — английский текст + ключ и вставки в атрибутах для клиента.
function Loc.Set(label: Instance, value: Text)
	local isMsg = Loc.IsMsg(value)
	local gui = label :: any
	local prop = Loc.TextProperty(label)
	if RunService:IsServer() then
		if isMsg then
			local msg = value :: Msg
			label:SetAttribute("LocKey", msg.key)
			label:SetAttribute("LocArgs", HttpService:JSONEncode(msg.args))
			CollectionService:AddTag(label, Loc.TAG)
		elseif label:GetAttribute("LocKey") then
			label:SetAttribute("LocKey", nil)
			label:SetAttribute("LocArgs", nil)
			CollectionService:RemoveTag(label, Loc.TAG)
		end
		gui.AutoLocalize = not isMsg
		gui[prop] = Loc.English(value)
		return
	end
	gui.AutoLocalize = not isMsg
	gui[prop] = Loc.Text(value)
	rememberEarly(label, if isMsg and not translator then value else nil)
end

-- Свойство с текстом: у подсказки ProximityPrompt — ObjectText, у надписей — Text.
function Loc.TextProperty(label: Instance): string
	return if label:IsA("ProximityPrompt") then "ObjectText" else "Text"
end

-- Сообщение из атрибутов надписи в мире (клиент) или nil.
function Loc.FromAttributes(label: Instance): Msg?
	local key = label:GetAttribute("LocKey")
	if type(key) ~= "string" then
		return nil
	end
	local raw = label:GetAttribute("LocArgs")
	local ok, args = pcall(function()
		return HttpService:JSONDecode(raw)
	end)
	return { key = key, args = if ok and type(args) == "table" then args else {} }
end

return Loc
