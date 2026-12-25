--!strict
-- Вылупление (D130): чем дороже монстр, тем дольше он сидит в закрытом Ловибуме. Чистые функции — их вызывают сервер
-- (ThrowService, ItemRegistry, IncomeService) и клиент (HatchController, CreatureController, окно «Инвентарь»), проверяет
-- scripts/lune/check_hatch.luau. Миг вылупления hatchAt — время сервера; нет его — монстр уже вылупился.
-- Зависит от Config/Throw (Hatch, Kinds).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Throw = require(ReplicatedStorage.Shared.Config.Throw)

local HatchRules = {}

local H = Throw.Hatch

HatchRules.Model = "Hatch" -- имя модели закрытого Ловибума внутри корня монстра (HatchController)

-- Срок вылупления, секунд: Seconds × (цена продажи / Price)^Power, не меньше Seconds и не больше Max; до минуты — шагом
-- Step, дальше — LongStep. Дороже — никогда не быстрее. Мусор вместо цены — Seconds.
function HatchRules.Seconds(price: any): number
	if type(price) ~= "number" or price ~= price or price <= 0 or price == math.huge then
		return H.Seconds
	end
	local raw = math.clamp(H.Seconds * (price / H.Price) ^ H.Power, H.Seconds, H.Max)
	local step = if raw < H.Minute then H.Step else H.LongStep
	return math.clamp(math.floor(raw / step + 0.5) * step, H.Seconds, H.Max)
end

-- Миг вылупления из записи профиля или атрибута: число; иначе nil.
function HatchRules.Valid(hatchAt: any): number?
	return if type(hatchAt) == "number" and hatchAt == hatchAt and math.abs(hatchAt) ~= math.huge then hatchAt else nil
end

-- Вид Ловибума, в котором сидит монстр: незнакомый — Бум.
function HatchRules.Ball(kind: any): string
	return if type(kind) == "string" and Throw.Kinds[kind] then kind else "Boom"
end

-- Высота закрытого Ловибума, стадов, у монстра с корнем высотой size.
function HatchRules.Height(size: number): number
	return math.clamp(size * H.Height, H.Clamp.X, H.Clamp.Y)
end

-- Ещё закрыт в миг now (время сервера).
function HatchRules.Closed(hatchAt: any, now: number): boolean
	local at = HatchRules.Valid(hatchAt)
	return at ~= nil and at > now
end

-- Секунд до вылупления; 0 — уже вылупился.
function HatchRules.Left(hatchAt: any, now: number): number
	local at = HatchRules.Valid(hatchAt)
	return if at then math.max(0, at - now) else 0
end

return HatchRules
