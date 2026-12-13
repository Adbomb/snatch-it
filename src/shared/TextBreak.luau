-- Перенос имени на две строки (D105 П5, дизайнер): длинное имя не мельчит шрифт, а ложится на 2 строки — по пробелу
-- (пробел убирается) или после дефиса (дефис остаётся в конце первой строки: «Бетономешалка-» / «броненосец»).
-- Выбирается то, при чём текст в рамке крупнее: одна строка или лучший из разрывов (самые ровные строки). Размеры
-- считает TextService:GetTextSize по шрифту Enum.Font (у FontFace синхронного замера нет): Enum.Font.GothamBlack
-- меряет ровно как Montserrat Heavy надписей Stud-UI (сверено с GetTextBoundsAsync в Studio, П5). Строка с готовым
-- переносом не меняется.
-- Зависит только от TextService.

local TextService = game:GetService("TextService")

local TextBreak = {}

local REF = 100 -- размер шрифта для замера; итог масштабируется к рамке
local FREE = Vector2.new(1e5, 1e5)

export type Box = {
	width: number, -- рамка текста, px
	height: number,
	max: number?, -- предел размера шрифта (UITextSizeConstraint.MaxTextSize); нет — сколько влезет
	font: Enum.Font?,
}

-- Размер шрифта, при котором text целиком влезает в рамку (не больше box.max).
local function fitSize(text: string, box: Box): number
	local bounds = TextService:GetTextSize(text, REF, box.font or Enum.Font.GothamBlack, FREE)
	if bounds.X <= 0 or bounds.Y <= 0 then
		return box.max or REF
	end
	local size = REF * math.min(box.width / bounds.X, box.height / bounds.Y)
	return if box.max then math.min(size, box.max) else size
end

-- Имя для надписи в рамке box: как есть или с одним переносом «\n», если так шрифт крупнее.
function TextBreak.Name(text: string, box: Box): string
	if text == "" or string.find(text, "\n", 1, true) then
		return text
	end
	local single = fitSize(text, box)
	if box.max and single >= box.max - 1e-3 then
		return text -- в одну строку и так полным размером
	end
	local best, bestSize = text, single
	-- байты пробела и дефиса не встречаются внутри многобайтных символов UTF-8: резать по ним можно
	for i = 2, #text - 1 do
		local c = string.sub(text, i, i)
		if c == " " or c == "-" then
			local head = if c == " " then string.sub(text, 1, i - 1) else string.sub(text, 1, i)
			local tail = string.sub(text, i + 1)
			if head ~= "" and tail ~= "" and not string.find(tail, "^[ %-]") then
				local candidate = head .. "\n" .. tail
				local size = fitSize(candidate, box)
				if size > bestSize + 0.5 then
					best, bestSize = candidate, size
				end
			end
		end
	end
	return best
end

return TextBreak
