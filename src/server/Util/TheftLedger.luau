--!strict
-- Учёт краж Судной ночи на сервере (D37, D46): кто что крадёт, резервы и лимиты. Чистый модуль без Instance —
-- проверяется в Lune (scripts/lune/check_theft.luau); живые объекты (подсказки, Part, профили) — в TheftService.
-- Правила: красть можно только в Судную ночь (фаза Open), только чужой выставленный экспонат; удержание HoldSeconds;
-- у вора одна кража за раз и одна успешная за событие (по UserId), у музея — один украденный предмет за событие;
-- резерв атомарный (пока экспонат крадут, его и этот музей другой вор не трогает); провал резерв снимает и лимит
-- не тратит, но вор ждёт retry секунд до новой попытки (D52: повторным удержанием нельзя держать музей занятым всю
-- ночь); хозяин вышел, а вор уже нёс, — лимит вора потрачен (OwnerLeft, D126 п. 9). Донести можно в Судную ночь и в
-- окно доставки (фаза Delivery). Причины отказа — английский текст или Loc.Msg (D105). Зависит от Shared/Loc.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Loc = require(ReplicatedStorage.Shared.Loc)

local TheftLedger = {}
TheftLedger.__index = TheftLedger

export type Stage = "Lifting" | "Carrying" | "Delivering"

export type Theft = {
	thief: number,
	owner: number,
	uid: string,
	slot: number,
	event: number,
	stage: Stage,
	startedAt: number,
}

export type BeginArgs = {
	event: number, -- номер Судной ночи (GameTime.DoomEventId)
	phase: string?, -- GameTime.TheftPhase: "Open" | "Delivery" | nil
	thief: number,
	owner: number, -- владелец музея, где стоит экспонат
	uid: string,
	slot: number,
	displayedBy: number?, -- владелец экспоната, если он сейчас выставлен (Displayed), иначе nil
	carrying: boolean, -- у вора что-то в руках
	thiefDone: boolean, -- в профиле вора уже есть успешная кража этого события
	ownerLost: boolean, -- в профиле владельца уже есть потеря этого события
	knocked: boolean?, -- вор оглушён (PvP)
	student: boolean?, -- D55: вор проходит обучение
	protected: boolean?, -- D55: стартовое существо владельца (навсегда защищено от кражи)
	blocked: string?, -- музей этого хозяина грабить нельзя (Shared/RaidRules): причина для вора
}

-- Лимиты события — часть BeginArgs: их же проверяет дверь до взлома (DefenseService).
export type LimitArgs = {
	event: number,
	thief: number,
	owner: number,
	thiefDone: boolean,
	ownerLost: boolean,
}

export type Ledger = typeof(setmetatable(
	{} :: {
		hold: number,
		tolerance: number,
		byThief: { [number]: Theft },
		byOwner: { [number]: Theft },
		byUid: { [string]: Theft },
		done: { [number]: number }, -- вор → событие его успешной кражи
		lost: { [number]: number }, -- владелец → событие потери
		retry: number, -- пауза после сорванной попытки, секунд
		retryAt: { [number]: number }, -- вор → когда снова можно начать
	},
	TheftLedger
))

function TheftLedger.new(holdSeconds: number, tolerance: number?, retrySeconds: number?): Ledger
	return setmetatable({
		hold = holdSeconds,
		tolerance = tolerance or 0.25,
		byThief = {},
		byOwner = {},
		byUid = {},
		done = {},
		lost = {},
		retry = retrySeconds or 0,
		retryAt = {},
	}, TheftLedger)
end

-- Лимиты события (D37): вор уже унёс своё или музей уже потерял своё — причина отказа; nil — лимиты целы.
function TheftLedger.Limit(self: Ledger, a: LimitArgs): Loc.Text?
	if a.thiefDone or self.done[a.thief] == a.event then
		return "You already snatched an item tonight"
	end
	if a.ownerLost or self.lost[a.owner] == a.event then
		return "This museum already lost an item tonight"
	end
	return nil
end

-- Можно ли начать кражу (now — для паузы после сорванной попытки). Возвращает причину отказа для игрока.
function TheftLedger.CanBegin(self: Ledger, a: BeginArgs, now: number?): (boolean, Loc.Text?)
	if a.phase ~= "Open" then
		return false, "You can snatch only during Raid Night"
	end
	local waitUntil = self.retryAt[a.thief]
	if now and waitUntil and now < waitUntil then
		return false, Loc.Msg("Theft.RetryIn", math.ceil(waitUntil - now))
	end
	if a.thief == a.owner then
		return false, "This is your own exhibit"
	end
	if a.student then
		return false, "Finish the tutorial first"
	end
	if a.protected then
		return false, "Starter creatures can't be snatched"
	end
	local limit = self:Limit(a) -- до причин музея: уже унёс своё — другой музей не поможет
	if limit then
		return false, limit
	end
	if a.blocked then
		return false, a.blocked
	end
	if a.displayedBy ~= a.owner then
		return false, "This exhibit isn't on its pedestal"
	end
	if a.knocked then
		return false, "You're stunned"
	end
	if a.carrying or self.byThief[a.thief] then
		return false, "Hands full — a thief carries only one item"
	end
	if self.byUid[a.uid] then
		return false, "Someone is already snatching this exhibit"
	end
	if self.byOwner[a.owner] then
		return false, "Someone is already snatching from this museum"
	end
	return true, nil
end

-- Начало удержания: резервирует экспонат, музей и вора. Проверки — те же, что CanBegin.
function TheftLedger.Begin(self: Ledger, a: BeginArgs, now: number): (boolean, Loc.Text?)
	local ok, reason = self:CanBegin(a, now)
	if not ok then
		return false, reason
	end
	local theft: Theft = {
		thief = a.thief,
		owner = a.owner,
		uid = a.uid,
		slot = a.slot,
		event = a.event,
		stage = "Lifting",
		startedAt = now,
	}
	self.byThief[a.thief] = theft
	self.byOwner[a.owner] = theft
	self.byUid[a.uid] = theft
	self.retryAt[a.thief] = nil
	return true, nil
end

-- Удержание закончено: экспонат у вора. Проверяет, что удержание шло не меньше HoldSeconds и фаза ещё Open.
function TheftLedger.Complete(self: Ledger, thief: number, uid: string, now: number, phase: string?): (boolean, string?)
	local theft = self.byThief[thief]
	if not theft or theft.uid ~= uid or theft.stage ~= "Lifting" then
		return false, "No heist in progress"
	end
	if phase ~= "Open" then
		return false, "Raid Night is over"
	end
	if now - theft.startedAt < self.hold - self.tolerance then
		return false, "Too fast"
	end
	theft.stage = "Carrying"
	return true, nil
end

-- Вор у своего сундука: начинается передача владения (журнал §6). Повторный вызов отклоняется.
function TheftLedger.StartDelivery(self: Ledger, thief: number, uid: string, phase: string?): (boolean, string?)
	local theft = self.byThief[thief]
	if not theft or theft.uid ~= uid or theft.stage ~= "Carrying" then
		return false, "Nothing to deliver"
	end
	if phase ~= "Open" and phase ~= "Delivery" then
		return false, "Time's up"
	end
	theft.stage = "Delivering"
	return true, nil
end

local function release(self: Ledger, theft: Theft)
	if self.byThief[theft.thief] == theft then
		self.byThief[theft.thief] = nil
	end
	if self.byOwner[theft.owner] == theft then
		self.byOwner[theft.owner] = nil
	end
	if self.byUid[theft.uid] == theft then
		self.byUid[theft.uid] = nil
	end
end

-- Успех: предмет перешёл вору. Лимиты события тратятся, резервы снимаются. Повтор — false.
function TheftLedger.Finish(self: Ledger, thief: number, uid: string): (boolean, Theft?)
	local theft = self.byThief[thief]
	if not theft or theft.uid ~= uid or theft.stage ~= "Delivering" then
		return false, nil
	end
	self.done[thief] = theft.event
	self.lost[theft.owner] = theft.event
	release(self, theft)
	return true, theft
end

-- Провал (отпустил E, ушёл, проиграл, время вышло, вышел из игры): резервы снимаются, лимиты не тратятся.
-- Возвращает кражу, чтобы сервис вернул экспонат владельцу. Во время передачи (Delivering) не срабатывает.
-- now — провал по вине вора (отпустил, сорвалась): до now + retry новая попытка не начнётся; nil — не его вина.
function TheftLedger.Fail(self: Ledger, thief: number, now: number?): Theft?
	local theft = self.byThief[thief]
	if not theft or theft.stage == "Delivering" then
		return nil
	end
	release(self, theft)
	if now then
		self.retryAt[thief] = now + self.retry
	end
	return theft
end

-- Хозяин вышел посреди кражи (D126 п. 9), в том числе во время передачи: резервы снимаются, потеря ему не засчитана.
-- paid — вор уже нёс добычу и получает деньги: это его успешная кража события. Повтор — nil.
function TheftLedger.OwnerLeft(self: Ledger, uid: string, paid: boolean): Theft?
	local theft = self.byUid[uid]
	if not theft then
		return nil
	end
	release(self, theft)
	if paid then
		self.done[theft.thief] = theft.event
	end
	return theft
end

-- Передача владения сорвалась (журнал не записан): резерв снимается, лимиты не тратятся.
function TheftLedger.AbortDelivery(self: Ledger, thief: number): Theft?
	local theft = self.byThief[thief]
	if not theft or theft.stage ~= "Delivering" then
		return nil
	end
	release(self, theft)
	return theft
end

function TheftLedger.ByThief(self: Ledger, thief: number): Theft?
	return self.byThief[thief]
end

function TheftLedger.ByUid(self: Ledger, uid: string): Theft?
	return self.byUid[uid]
end

function TheftLedger.ByOwner(self: Ledger, owner: number): Theft?
	return self.byOwner[owner]
end

-- Все идущие кражи (копия списка).
function TheftLedger.All(self: Ledger): { Theft }
	local out = {}
	for _, theft in self.byThief do
		table.insert(out, theft)
	end
	return out
end

return TheftLedger
