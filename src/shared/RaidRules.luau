-- Кого в Судную ночь грабить нельзя (D126 п. 1): одно правило на всех. Его берут начало кражи (TheftService), начало взлома
-- (DefenseService), подсказки ночи (RaidGuideService) и знак над музеем (Sign, RaidSignService). Закрытая дверь — не
-- запрет: её ломают. Факты о хозяине собирает сервер (Services/RaidService). Чистые функции без Instance; проверка —
-- scripts/lune/check_theft.luau.
-- Зависит от Shared/GuideRules.

local GuideRules = require(script.Parent.GuideRules)

local RaidRules = {}

export type Reason = "Student" | "Newcomer" | "Guest" | "Robbed" | "Empty" | "Only"
export type Sign = "Open" | "Door" | "Safe" | "Robbed" | "Empty"
export type Facts = {
	student: boolean, -- проходит шаги 1–4 обучения (IsStudent)
	newcomer: boolean, -- под защитой первой ночи (D119, Shared/NewcomerRules)
	guest: boolean, -- гость этой ночи, который сам ещё не нападал (IsGuest)
	robbed: boolean, -- этой ночью уже потерял монстра
	displayed: number, -- сколько монстров на постаментах и крыше (того, что сейчас снимает вор, считать)
	items: number, -- сколько монстров всего, вместе с инвентарём (DataService.CountItems)
}

-- Почему нельзя — вору. Строка о потере — та же, что у лимита ночи (Server/Util/TheftLedger).
RaidRules.Texts = {
	Student = "This player is new — try another museum",
	Newcomer = "This player is new — try another museum",
	Guest = "This player just joined — try another museum",
	Robbed = "This museum already lost an item tonight",
	Empty = "This museum is empty — try another one",
	Only = "This is their only monster",
} :: { [Reason]: string }

-- Ученик (D55): шаги обучения от пушки до первой прибавки; карточка ночи и гантель — уже не учёба.
function RaidRules.IsStudent(data: any): boolean
	local step = GuideRules.StepOf(data)
	return step ~= GuideRules.Done and step <= GuideRules.Events.Earned
end

-- Гость ли вошедший (D126 п. 8). night — номер Судной ночи, которая идёт или вот-вот начнётся (nil — далеко); stats — из
-- профиля: nightSeen — ночь, которую он уже застал, leftAt — когда вышел (os.time). Уже застал эту ночь или вернулся
-- раньше чем через away секунд — не гость: перезаход защиты не даёт. now — os.time().
function RaidRules.IsGuest(stats: any, night: number?, now: number, away: number): boolean
	if night == nil or stats.nightSeen == night then
		return false
	end
	return type(stats.leftAt) ~= "number" or now - stats.leftAt >= away
end

-- nil — грабить можно; иначе причина (текст — Texts).
function RaidRules.Block(f: Facts): Reason?
	if f.student then
		return "Student"
	elseif f.newcomer then
		return "Newcomer"
	elseif f.guest then
		return "Guest"
	elseif f.robbed then
		return "Robbed"
	elseif f.displayed <= 0 then
		return "Empty"
	elseif f.items <= 1 then -- с инвентарём: иначе выставят лучшего, а остальных спрячут
		return "Only"
	end
	return nil
end

-- Знак над музеем для всех (D126 п. 10): reason — почему нельзя грабить (Block), door — стоит ли целая Стальная дверь.
-- Любая причина, кроме потери и пустых постаментов, — музей под защитой.
function RaidRules.Sign(reason: Reason?, door: boolean): Sign
	if reason == nil then
		return if door then "Door" else "Open"
	elseif reason == "Robbed" or reason == "Empty" then
		return reason
	end
	return "Safe"
end

return RaidRules
