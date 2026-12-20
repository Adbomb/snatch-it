--!nocheck
-- Проверка мини-обучения нового цикла без Roblox Studio (D104 п.9, Shared/GuideRules): кому назначается (новый
-- профиль без монстров — шаг 1; с монстрами, со «передаётся», после выстрела — 0; уже назначенное не меняется),
-- испорченная запись — 0, переходы по событиям (по порядку, перескок вперёд, назад нельзя, магазин — только на
-- шаге 5, после 0 — ничего), 5 шагов и тексты владельца. Запуск: lune run scripts/lune/check_guide.luau.

local process = require("@lune/process")

local Env = require("./env")

local GuideRules = Env.Require("ReplicatedStorage.Shared.GuideRules")
local ProfileTemplate = Env.Require("ReplicatedStorage.Shared.Config.ProfileTemplate")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

local function fresh(): any
	local data = {}
	for k, v in ProfileTemplate do
		data[k] = if type(v) == "table" then table.clone(v) else v
	end
	data.throw = { record = 0, bosses = {}, bossStage = {} }
	return data
end

print("Кому назначается")
local new = fresh()
check(
	new.guide == nil,
	"в шаблоне профиля записи нет (назначается при загрузке)"
)
check(GuideRules.Start(new) and new.guide.step == 1, "новый профиль без монстров — шаг 1")
check(
	not GuideRules.Start(new) and new.guide.step == 1,
	"повторная загрузка — запись не меняется"
)
local veteran = fresh()
veteran.items = { u1 = { id = "Z3BonsaiCrab", place = "slot", slot = 1 } }
check(GuideRules.Start(veteran) and veteran.guide.step == 0, "с монстром — сразу пройдено")
local pending = fresh()
pending.items = { u2 = { id = "Z3BonsaiCrab", place = "storage", pending = "t1" } }
check(
	GuideRules.Start(pending) and pending.guide.step == 0,
	"с монстром «передаётся» — пройдено"
)
local shooter = fresh()
shooter.throw.record = 37
check(GuideRules.Start(shooter) and shooter.guide.step == 0, "уже стрелял — пройдено")
local noThrow = fresh()
noThrow.throw = nil
check(GuideRules.Start(noThrow) and noThrow.guide.step == 1, "без записи throw — как новый")
local broken = { guide = { step = 9 } }
GuideRules.Normalize(broken)
check(broken.guide.step == 0, "испорченный шаг — пройдено")
local junk = { guide = "x" }
GuideRules.Normalize(junk)
check(junk.guide.step == 0, "запись не таблица — пройдено")

print("Переходы")
local A = GuideRules.Advance
check(A(1, "Board") == 2, "1 полоса → 2 выстрел")
check(A(2, "Shot") == 3, "2 выстрел → 3 постамент")
check(A(3, "Displayed") == 4, "3 постамент → 4 доход")
check(A(4, "Paid") == 5, "4 доход → 5 магазин")
check(A(5, "ShopOpened") == 0, "5 магазин открыт → пройдено")
check(A(1, "Shot") == 3, "выстрел без шага 1 — сразу 3")
check(A(1, "Displayed") == 4, "постамент раньше — сразу 4")
check(A(3, "Board") == 3, "назад не идёт (снова сел в пушку на шаге 3)")
check(A(4, "Displayed") == 4, "ещё один монстр на шаге 4 — без изменений")
check(A(5, "Paid") == 5, "доход на шаге 5 — без изменений")
check(A(2, "ShopOpened") == 2, "магазин раньше шага 5 не завершает")
check(A(0, "Board") == 0 and A(0, "ShopOpened") == 0, "после пройденного — ничего")
check(A(2, "Unknown") == 2, "неизвестное событие — без изменений")

print("Шаги и тексты")
check(#GuideRules.Steps == 5, "шагов 5")
for i, name in GuideRules.Steps do
	check(
		type(GuideRules.Texts[name]) == "string" and GuideRules.Name(i) == name,
		("шаг %d — %s, текст есть"):format(i, name)
	)
end
check(
	GuideRules.Texts.Shop:find("farther") ~= nil and GuideRules.Texts.Shop:lower():find("miss") == nil,
	"шаг 5: «сильнее летит дальше», без «промахов»"
)
check(
	GuideRules.Texts.Shoot == "Fire — the Boom is free",
	"шаг 2 — слово в слово"
)

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
