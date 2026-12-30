--!nocheck
-- Проверка босса на крыше музея Б (D101 шаг 6, D112 п. 5–6) без Roblox Studio (Lune): масштаб целиком — рост не выше
-- Height (25, у музея ×3 — 75), ширина не больше MaxWidth, глубина не больше MaxDepth, хотя бы одно из трёх ровно на пределе; мусор — 0;
-- босс лицом к площади (−z), низ — на плите места, габарит — внутри площадки босса. Fit (D142): без crown — ровно
-- прежний результат (рост по стойке, ширина и глубина по Room), с crown — рост по макушке, а рюкзак выше неё.
-- Источники — Shared/RoofBossRules, Config/MuseumSet, скелеты с Room: Config/Boss1Dog2Rig, Config/Boss2Brute2Rig, Config/Boss3RatKing2Rig (с Top),
-- Config/Boss4Sphinx2Rig, Config/Boss5Yeti2Rig, Config/Boss10Dragon2Rig.
-- Запуск из корня репозитория: lune run scripts/lune/check_roof_boss.luau [Old | X3]. Ошибка — код 1.

local process = require("@lune/process")
local roblox = require("@lune/roblox")

local Env = require("./env")

local Vector3, CFrame = roblox.Vector3, roblox.CFrame
local SET = Env.UseArgSet() -- набор музея: Old или X3 (D117)
local L = Env.Require("ReplicatedStorage.Shared.Config.MuseumSet").Layout
local Rules = Env.Require("ReplicatedStorage.Shared.RoofBossRules")

local failed = 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if not ok then
		failed += 1
	end
end

local B, R = L.Boss, L.Roof
local EPS = 1e-3 -- Vector3 — числа float32
local TALL = if SET == "X3" then 75 else 25
check(B.Height == TALL, ("рост %d — самый большой на крыше (D111, D115)"):format(TALL))
check(
	B.Front >= R.BossFront and B.Front + B.MaxDepth <= R.BossBack and B.MaxWidth <= 2 * R.Inner,
	"пределы босса — внутри его площадки"
)

-- Габариты в масштабе 1: высокий, широкий (крылья), длинный (хвост), маленький, кубик.
local cases = {
	{ "высокий", Vector3.new(6, 20, 8) },
	{ "широкий", Vector3.new(60, 12, 20) },
	{ "длинный", Vector3.new(10, 9, 50) },
	{ "маленький", Vector3.new(2, 3, 2.5) },
	{ "кубик", Vector3.new(30, 30, 30) },
	{ "дракон", Vector3.new(44, 26, 58) },
}
for _, case in cases do
	local name, size = case[1], case[2]
	local k = Rules.Scale(size)
	local scaled = size * k
	check(k > 0, name .. ": масштаб положительный")
	check(
		scaled.Y <= B.Height + EPS and scaled.X <= B.MaxWidth + EPS and scaled.Z <= B.MaxDepth + EPS,
		("%s: %.2f × %.2f × %.2f в пределах %g × %g × %g"):format(
			name,
			scaled.X,
			scaled.Y,
			scaled.Z,
			B.MaxWidth,
			B.Height,
			B.MaxDepth
		)
	)
	check(
		math.abs(scaled.Y - B.Height) < EPS
			or math.abs(scaled.X - B.MaxWidth) < EPS
			or math.abs(scaled.Z - B.MaxDepth) < EPS,
		name .. ": упирается в один из пределов (не меньше нужного)"
	)
	local frame = Rules.BoxFrame(scaled)
	local face = frame:VectorToWorldSpace(Vector3.new(0, 0, 1))
	check(face.Z < -0.999, name .. ": лицо (+Z модели) смотрит на площадь (−z)")
	local bottom = frame.Position.Y - scaled.Y / 2
	check(math.abs(bottom - (R.Top + R.Pad)) < EPS, name .. ": низ на плите места")
	local front, back = frame.Position.Z - scaled.Z / 2, frame.Position.Z + scaled.Z / 2
	check(
		front >= R.BossFront and back <= R.BossBack,
		("%s: z %.1f…%.1f внутри площадки"):format(name, front, back)
	)
	check(
		math.abs(frame.Position.X) < EPS and scaled.X / 2 <= R.Inner,
		name .. ": между местами Легендарных"
	)
end

for _, bad in { Vector3.new(0, 5, 5), Vector3.new(5, -1, 5), Vector3.new(5, 5, 0 / 0), Vector3.new(math.huge, 5, 5) } do
	check(Rules.Scale(bad) == 0, ("мусор %s → 0"):format(tostring(bad)))
	check(Rules.Fit(bad) == 0, ("Fit: мусор %s → 0"):format(tostring(bad)))
end
check(Rules.Scale(nil) == 0, "nil → 0")

-- Fit: рост — по стойке или по макушке, ширина и глубина — по стойке или по месту на все позы
local function restOf(rig: any): any
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, info in rig.Parts do
		lo = lo:Min(info.pivot + info.center - info.size / 2)
		hi = hi:Max(info.pivot + info.center + info.size / 2)
	end
	return hi - lo
end
local Dog = Env.Require("ReplicatedStorage.Shared.Config.Boss1Dog2Rig")
local Brute = Env.Require("ReplicatedStorage.Shared.Config.Boss2Brute2Rig")
local King = Env.Require("ReplicatedStorage.Shared.Config.Boss3RatKing2Rig")
local Sphinx = Env.Require("ReplicatedStorage.Shared.Config.Boss4Sphinx2Rig")
local Yeti = Env.Require("ReplicatedStorage.Shared.Config.Boss5Yeti2Rig")
local Dragon = Env.Require("ReplicatedStorage.Shared.Config.Boss10Dragon2Rig")
local rooms = {
	{ "без места", nil },
	{ "место пса", Dog.Room.Max - Dog.Room.Min },
	{ "место Барахольщика", Brute.Room.Max - Brute.Room.Min },
	{ "место короля", King.Room.Max - King.Room.Min },
	{ "место Сфинкса", Sphinx.Room.Max - Sphinx.Room.Min },
	{ "место Йети", Yeti.Room.Max - Yeti.Room.Min },
	{ "место Дракона", Dragon.Room.Max - Dragon.Room.Min },
}
local fits = table.clone(cases)
table.insert(fits, { "пёс", restOf(Dog) })
table.insert(fits, { "Барахольщик", restOf(Brute) })
table.insert(fits, { "король", restOf(King) })
table.insert(fits, { "Сфинкс", restOf(Sphinx) })
table.insert(fits, { "Йети", restOf(Yeti) })
table.insert(fits, { "Дракон", restOf(Dragon) })
for _, case in fits do
	local name, rest = case[1], case[2]
	for _, place in rooms do
		local title, room = ("%s, %s"):format(name, place[1]), place[2]
		local own = room or rest
		-- прежнее правило слово в слово (до третьего параметра): Scale от роста стойки и места
		local before = Rules.Scale(Vector3.new(own.X, rest.Y, own.Z))
		check(
			Rules.Fit(rest, room) == before and Rules.Fit(rest, room, nil) == before and before > 0,
			("%s: Fit без crown — прежние %.4f"):format(title, before)
		)
		check(
			Rules.Fit(rest, room, rest.Y) == before,
			title .. ": crown = рост стойки — то же самое"
		)
		for _, share in { 0.9, 0.6, 0.3 } do
			local crown = rest.Y * share
			local k = Rules.Fit(rest, room, crown)
			local tall, wide, deep = crown * k, own.X * k, own.Z * k
			check(
				k >= before
					and tall <= B.Height + EPS
					and wide <= B.MaxWidth + EPS
					and deep <= B.MaxDepth + EPS
					and (
						math.abs(tall - B.Height) < EPS
						or math.abs(wide - B.MaxWidth) < EPS
						or math.abs(deep - B.MaxDepth) < EPS
					),
				("%s, макушка %.0f %%: рост по ней %.2f — ровно %g либо упор в ширину %.1f или глубину %.1f"):format(
					title,
					share * 100,
					tall,
					B.Height,
					wide,
					deep
				)
			)
		end
		for _, bad in { 0, 0 / 0, -1, math.huge, -math.huge } do
			check(Rules.Fit(rest, room, bad) == 0, ("%s: crown %s → 0"):format(title, tostring(bad)))
			check(Rules.Fit(rest, room, rest.Y, bad) == 0, ("%s: top %s → 0"):format(title, tostring(bad)))
		end
		-- top (D142 п. 18): ниже макушки ничего не меняет, выше — не выше предела
		for _, share in { 0.9, 0.6 } do
			local crown = rest.Y * share
			local k = Rules.Fit(rest, room, crown)
			check(
				Rules.Fit(rest, room, crown, crown * 0.9) == k,
				title .. ": top ниже макушки что-то меняет"
			)
			local own2 = Rules.Fit(rest, room, crown, rest.Y)
			check(
				own2 <= k and own2 == math.min(k, before) and rest.Y * own2 <= B.Height + EPS,
				("%s: верх посоха %.2f из %g"):format(title, rest.Y * own2, B.Height)
			)
		end
	end
end
check(Dog.Crown == nil, "у пса Crown нет — на крыше он прежнего роста")
-- высокому с запасом по ширине и глубине рост по макушке — ровно предел
local slim = Rules.Fit(Vector3.new(6, 20, 8), nil, 16)
check(
	math.abs(slim * 16 - B.Height) < EPS,
	("высокий с рюкзаком: макушка ровно %.2f"):format(slim * 16)
)
for name, rig in
	{
		["Барахольщик"] = Brute,
		["Крысиный король"] = King,
		["Сфинкс"] = Sphinx,
		["Йети"] = Yeti,
	}
do
	local rest, room = restOf(rig), rig.Room.Max - rig.Room.Min
	local k = Rules.Fit(rest, room, rig.Crown, rig.Top)
	check(
		rig.Top == nil or rig.Top * k <= B.Height + EPS,
		("%s: верх посоха %.2f из %g"):format(name, (rig.Top or 0) * k, B.Height)
	)
	check(
		k > 0 and rig.Crown * k <= B.Height + EPS and room.X * k <= B.MaxWidth + EPS and room.Z * k <= B.MaxDepth + EPS,
		("%s: макушка %.2f из %g, со всем, что выше, %.2f; ширина %.1f из %g, глубина %.1f из %g"):format(
			name,
			rig.Crown * k,
			B.Height,
			rest.Y * k,
			room.X * k,
			B.MaxWidth,
			room.Z * k,
			B.MaxDepth
		)
	)
end

print(
	if failed == 0
		then "Босс на крыше: всё верно"
		else ("Босс на крыше: ошибок %d"):format(failed)
)
process.exit(if failed == 0 then 0 else 1)
