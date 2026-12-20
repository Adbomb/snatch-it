--!nocheck
-- Таблица «вид — рост на месте крыши» (D112 п. 5) по числам болванки Server/Util/RoofDraftRules и размерам видов из
-- Config/Items. Запуск из корня репозитория: lune run scripts/lune/roof_heights.luau.

local Env = require("./env")

local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local Rules = Env.Require("ServerScriptService.Server.Util.RoofDraftRules")

local place = Rules.Places[1]
print(
	("место %.1f × %.2f, место босса %.1f × %.1f, зазор до соседа %g"):format(
		place.width,
		place.depth,
		Rules.Boss.width,
		Rules.Boss.depth,
		Rules.Gap
	)
)
local rows = {}
for id, def in Items do
	if def.stage then
		local k = Rules.Scale(def.size, place, 22.5)
		table.insert(
			rows,
			{ name = def.displayName, id = id, size = def.size * k, full = def.size * (22.5 / def.size.Y) }
		)
	end
end
table.sort(rows, function(a, b)
	return a.size.Y > b.size.Y or (a.size.Y == b.size.Y and a.name < b.name)
end)
for _, r in rows do
	print(
		("| %s | %.1f | %.1f × %.1f | %.1f × %.1f |"):format(r.name, r.size.Y, r.size.X, r.size.Z, r.full.X, r.full.Z)
	)
end
