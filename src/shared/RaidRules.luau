-- Кого в Судную ночь грабить нельзя (D126 п. 1): одно правило на всех. Его берут начало кражи (TheftService), начало взлома
-- (DefenseService) и подсказки ночи (RaidGuideService). Закрытая дверь — не запрет: её ломают. Факты о хозяине собирает
-- сервер (Services/RaidService). Чистые функции без Instance; проверка — scripts/lune/check_theft.luau.
-- Зависит от Shared/GuideRules.

local GuideRules = require(script.Parent.GuideRules)

local RaidRules = {}

export type Reason = "Student" | "Newcomer" | "Robbed" | "Empty" | "Only"
export type Facts = {
	student: boolean, -- проходит шаги 1–4 обучения (IsStudent)
	newcomer: boolean, -- под защитой первой ночи (D119, Shared/NewcomerRules)
	robbed: boolean, -- этой ночью уже потерял монстра
	displayed: number, -- сколько монстров на постаментах и крыше (того, что сейчас снимает вор, считать)
	items: number, -- сколько монстров всего, вместе с инвентарём (DataService.CountItems)
}

-- Почему нельзя — вору. Строка о потере — та же, что у лимита ночи (Server/Util/TheftLedger).
RaidRules.Texts = {
	Student = "This player is new — try another museum",
	Newcomer = "This player is new — try another museum",
	Robbed = "This museum already lost an item tonight",
	Empty = "This museum is empty — try another one",
	Only = "This is their only monster",
} :: { [Reason]: string }

-- Ученик (D55): шаги обучения от пушки до первой прибавки; карточка ночи и гантель — уже не учёба.
function RaidRules.IsStudent(data: any): boolean
	local step = GuideRules.StepOf(data)
	return step ~= GuideRules.Done and step <= GuideRules.Events.Earned
end

-- nil — грабить можно; иначе причина (текст — Texts).
function RaidRules.Block(f: Facts): Reason?
	if f.student then
		return "Student"
	elseif f.newcomer then
		return "Newcomer"
	elseif f.robbed then
		return "Robbed"
	elseif f.displayed <= 0 then
		return "Empty"
	elseif f.items <= 1 then -- с инвентарём: иначе выставят лучшего, а остальных спрячут
		return "Only"
	end
	return nil
end

return RaidRules
