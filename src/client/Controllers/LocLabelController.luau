-- Надписи в мире и подсказки ProximityPrompt со вставками (D105): сервер ставит на надпись английский текст, ключ таблицы перевода и вставки
-- (атрибуты LocKey / LocArgs, метка Loc.TAG); здесь текст пересобирается на языке игрока. Сервер меняет текст или
-- вставки — надпись собирается заново. Надписи без ключа переводит сам Roblox (AutoLocalize). У надписи с атрибутом
-- BreakBox (рамка текста в px, Vector2: имя на табличке постамента) длинный текст делится на 2 строки (Shared/TextBreak).
-- Зависит от Shared/Loc, Shared/TextBreak.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Loc = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Loc"))
local TextBreak = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("TextBreak"))

local LocLabelController = {}

local rendered: { [Instance]: string } = setmetatable({}, { __mode = "k" }) :: any

local function render(label: Instance)
	local msg = Loc.FromAttributes(label)
	if not msg then
		return
	end
	local text = Loc.Text(msg)
	local box = label:GetAttribute("BreakBox")
	if typeof(box) == "Vector2" then
		text = TextBreak.Name(text, { width = box.X, height = box.Y })
	end
	local gui = label :: any
	local prop = Loc.TextProperty(label)
	rendered[label] = text
	gui.AutoLocalize = false
	if gui[prop] ~= text then
		gui[prop] = text
	end
end

local function watch(label: Instance)
	if not (label:IsA("TextLabel") or label:IsA("TextButton") or label:IsA("ProximityPrompt")) then
		return
	end
	render(label)
	label:GetAttributeChangedSignal("LocArgs"):Connect(function()
		render(label)
	end)
	label:GetAttributeChangedSignal("LocKey"):Connect(function()
		render(label)
	end)
	-- сервер прислал новый английский текст — собрать заново на своём языке
	local prop = Loc.TextProperty(label)
	label:GetPropertyChangedSignal(prop):Connect(function()
		if (label :: any)[prop] ~= rendered[label] then
			render(label)
		end
	end)
end

function LocLabelController.Init()
	CollectionService:GetInstanceAddedSignal(Loc.TAG):Connect(watch)
	for _, label in CollectionService:GetTagged(Loc.TAG) do
		watch(label)
	end
	-- переводчик игрока грузится в фоне: когда загрузится, пересобрать уже показанные надписи
	Loc.OnReady(function()
		for _, label in CollectionService:GetTagged(Loc.TAG) do
			render(label)
		end
	end)
end

return LocLabelController
