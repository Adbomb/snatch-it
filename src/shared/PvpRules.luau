--!strict
-- Правила PvP Судной ночи (D37, D46, D124) без Instance — проверяются в Lune (scripts/lune/check_pvp.luau): удар — доля
-- наибольшего HP цели (сила лишь сдвигает её в пределах), остаток меньше Rest — ноль, фиксированная частота ударов,
-- выбор цели (ближайший соперник впереди в радиусе удара), запреты (не Судная ночь, Safe Zone у места появления,
-- оглушён, перезарядка), нокаут: 15 с лежит, неуязвим, потом HP полный; цвета полосок HP у зрителя (Sides).
-- Живые объекты — в Services/PvpService, полоски — в UI/HpBars. Бой с боссами считает сам (BattleService).
-- Зависит только от переданных чисел (GameConfig.Pvp).

local PvpRules = {}

export type Fighter = {
	id: number,
	hp: number,
	maxHp: number,
	lastAttack: number, -- os.clock последнего удара (-inf — не бил)
	knockedUntil: number, -- до какого момента лежит (0 — не оглушён)
}

export type Candidate = { id: number, position: Vector3, knocked: boolean, safe: boolean, alive: boolean }

export type Side = "Ours" | "Theirs"

-- Удар долей наибольшего HP цели (D124): Share × ((1 + сила бьющего) / (1 + сила цели)) ^ Power, множитель силы — в
-- пределах Min…Max; хозяин в своём музее (home) — ещё × Home, уже после пределов. Случайного разброса нет.
function PvpRules.Share(blow: any, attacker: number, target: number, home: boolean): number
	local ratio = (1 + math.max(attacker, 0)) / (1 + math.max(target, 0))
	local byStrength = math.clamp(ratio ^ blow.Power, blow.Min, blow.Max)
	return blow.Share * byStrength * (if home then blow.Home else 1)
end

function PvpRules.NewFighter(id: number, maxHp: number): Fighter
	return { id = id, hp = maxHp, maxHp = maxHp, lastAttack = -math.huge, knockedUntil = 0 }
end

function PvpRules.IsKnocked(f: Fighter, now: number): boolean
	return now < f.knockedUntil
end

-- Можно ли ударить сейчас (без цели): фаза, оглушение, Safe Zone, перезарядка. nil — можно.
function PvpRules.CanSwing(f: Fighter, now: number, phaseOpen: boolean, safe: boolean, interval: number): string?
	if not phaseOpen then
		return "PvP only during Raid Night"
	end
	if PvpRules.IsKnocked(f, now) then
		return "You're stunned"
	end
	if safe then
		return "No fighting near the spawn"
	end
	if now - f.lastAttack < interval - 1e-6 then
		return "Cooldown"
	end
	return nil
end

-- Цель удара: ближайший живой, не оглушённый, не в Safe Zone соперник в радиусе range и не за спиной
-- (cos угла между взглядом и направлением на цель ≥ frontDot). nil — некого бить.
function PvpRules.PickTarget(
	position: Vector3,
	look: Vector3,
	candidates: { Candidate },
	range: number,
	frontDot: number
): number?
	local best, bestDistance = nil, math.huge
	local flatLook = Vector3.new(look.X, 0, look.Z)
	flatLook = if flatLook.Magnitude > 1e-3 then flatLook.Unit else Vector3.new(0, 0, -1)
	for _, c in candidates do
		if c.alive and not c.knocked and not c.safe then
			local offset = c.position - position
			local distance = offset.Magnitude
			local flat = Vector3.new(offset.X, 0, offset.Z)
			local dot = if flat.Magnitude > 1e-3 then flat.Unit:Dot(flatLook) else 1
			if distance <= range and dot >= frontDot and distance < bestDistance then
				best, bestDistance = c.id, distance
			end
		end
	end
	return best
end

-- Урон share (доля наибольшего HP); остаток меньше доли rest — ноль. Оглушённую цель бить нельзя (неуязвима).
-- Возвращает (снято HP, нокаут).
function PvpRules.Hit(
	target: Fighter,
	share: number,
	now: number,
	knockSeconds: number,
	rest: number
): (number, boolean)
	if PvpRules.IsKnocked(target, now) or share <= 0 then
		return 0, false
	end
	local before = target.hp
	local left = before - target.maxHp * share
	if left < target.maxHp * rest then
		target.hp = 0
		target.knockedUntil = now + knockSeconds
		return before, true
	end
	target.hp = left
	return before - left, false
end

-- Оглушение прошло: HP снова полный. true — встал.
function PvpRules.Recover(f: Fighter, now: number): boolean
	if f.knockedUntil > 0 and now >= f.knockedUntil then
		f.knockedUntil = 0
		f.hp = f.maxHp
		return true
	end
	return false
end

-- Чьи полоски HP у зрителя viewer: (ударивший, цель). Своя — всегда "Ours", соперник своей — "Theirs". Чужая драка: уже
-- показанная полоска (known) сторону не меняет, второй боец — напротив; новая драка — первый ударивший "Ours".
-- Бьёт защита музея (attacker = target) — полоска одна, вора.
function PvpRules.Sides(viewer: number, attacker: number, target: number, known: (number) -> Side?): (Side, Side)
	if viewer == target then
		return "Theirs", "Ours"
	elseif viewer == attacker then
		return "Ours", "Theirs"
	end
	local side = known(target)
	if not side then
		side = if known(attacker) == "Theirs" and attacker ~= target then "Ours" else "Theirs"
	end
	return if side == "Ours" then "Theirs" else "Ours", side :: Side
end

return PvpRules
