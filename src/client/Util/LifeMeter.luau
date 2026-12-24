-- Замер «живых монстров» (D114) — только Studio: сколько времени процессора уходит на анимации. Wrap(имя, шаг) — та же
-- функция кадра со счётчиком: раз в Every с пишет в workspace атрибут LifeCost<имя> — «среднее / худшее, мс; обновлений
-- за кадр». Атрибут workspace.DevLifeStop = true — шаг не выполняется (сравнить кадр с анимациями и без). В игре Wrap
-- возвращает функцию как есть, а Count ничего не делает.
-- Зависит только от RunService. Зовут Controllers/CreatureController и Controllers/BossAnimController.

local RunService = game:GetService("RunService")

local EVERY = 1 -- с

local LifeMeter = {}

local studio = RunService:IsStudio()
local counts: { [string]: number } = {}

function LifeMeter.Count(name: string)
	if studio then
		counts[name] = (counts[name] or 0) + 1
	end
end

function LifeMeter.Wrap(name: string, step: (...number) -> ()): (...number) -> ()
	if not studio then
		return step
	end
	local total, worst, frames, from = 0, 0, 0, os.clock()
	return function(...)
		if workspace:GetAttribute("DevLifeStop") then
			return
		end
		local at = os.clock()
		step(...)
		local now = os.clock()
		total += now - at
		worst = math.max(worst, now - at)
		frames += 1
		if now - from >= EVERY then
			workspace:SetAttribute(
				"LifeCost" .. name,
				("%.2f / %.2f; %.1f"):format(total / frames * 1000, worst * 1000, (counts[name] or 0) / frames)
			)
			total, worst, frames, from, counts[name] = 0, 0, 0, now, 0
		end
	end
end

return LifeMeter
