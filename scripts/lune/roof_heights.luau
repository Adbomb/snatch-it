--!nocheck
-- Таблица «вид — рост на месте крыши» (D112 п. 5): правило роста игры (MonsterSize, место Roof) и размеры видов из
-- Config/Items; проверяет, что места не пересекаются и что любой Легендарный не выше своего роста. Запуск из корня репозитория:
-- lune run scripts/lune/roof_heights.luau [Old | X3]. Ошибка — код 1.

local process = require("@lune/process")

local Env = require("./env")

local SET = Env.UseArgSet() -- набор музея: Old или X3 (D117)
local STEP = if SET == "X3" then 246 else 90 -- шаг музеев в одном ряду
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local L = Env.Require("ReplicatedStorage.Shared.Config.MuseumSet").Layout
local MonsterSize = Env.Require("ReplicatedStorage.Shared.MonsterSize")
local TALL = Env.Require("ReplicatedStorage.Shared.Config.GameConfig").MonsterSize.Height.Legendary

local R, B = L.Roof, L.Boss
local ok = true
local function check(condition: boolean, message: string)
	if not condition then
		ok = false
		print("ОШИБКА " .. message)
	end
end
print(
	("место %.1f × %.1f, место босса %.1f × %.1f, зазор до соседа %g"):format(
		R.Width,
		R.Depth,
		B.MaxWidth,
		B.MaxDepth,
		STEP - 2 * R.Outer
	)
)
check(STEP - 2 * R.Outer >= 12, "до крыши соседа меньше 12")
for i, p in R.Places do
	local x, w, d = math.abs(p.X), R.Width / 2, R.Depth / 2
	check(x - w >= R.Inner and x + w <= R.Outer, ("место %d шире площадки"):format(i))
	check(p.Z - d >= R.Front and p.Z + d <= R.Back, ("место %d длиннее площадки"):format(i))
	for j = i + 1, #R.Places do
		local q = R.Places[j]
		check(math.abs(p.X - q.X) >= R.Width or math.abs(p.Z - q.Z) >= R.Depth, ("места %d и %d"):format(i, j))
	end
end
check(
	B.MaxWidth / 2 <= R.Inner and B.Front + B.MaxDepth <= R.BossBack,
	"босс шире или глубже площадки"
)
local rows = {}
for id, def in Items do
	if def.stage then
		local size = MonsterSize.Size(id, "Legendary", "Roof")
		table.insert(rows, { name = def.displayName, size = size })
		check(
			size.Y <= TALL + 0.5 and size.X <= R.Width + 1e-3 and size.Z <= R.Depth + 1e-3,
			def.displayName .. " не по месту"
		)
	end
end
table.sort(rows, function(a, b)
	return a.size.Y > b.size.Y or (a.size.Y == b.size.Y and a.name < b.name)
end)
for _, r in rows do
	print(("| %s | %.1f | %.1f × %.1f |"):format(r.name, r.size.Y, r.size.X, r.size.Z))
end
process.exit(if ok then 0 else 1)
