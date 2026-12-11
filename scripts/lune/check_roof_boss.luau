--!nocheck
-- Проверка босса на крыше музея Б (D101 шаг 6) без Roblox Studio (Lune): масштаб целиком — рост не выше Height, ширина
-- не больше MaxWidth, глубина не больше MaxDepth, хотя бы одно из трёх ровно на пределе; мусор — 0; босс лицом к
-- площади (−z), низ — над зубцами парапета, габарит — внутри заднего корпуса (z 40…61) и между башенками; подиум — на
-- крыше, перед — за передним парапетом, зад — не дальше Back. Источники — Shared/RoofBossRules, Config/MuseumLayoutB.
-- Запуск из корня репозитория: lune run scripts/lune/check_roof_boss.luau. Ошибка — код 1.

local process = require("@lune/process")
local roblox = require("@lune/roblox")

local Env = require("./env")

local Vector3, CFrame = roblox.Vector3, roblox.CFrame
local L = Env.Require("ReplicatedStorage.Shared.Config.MuseumLayoutB")
local Rules = Env.Require("ReplicatedStorage.Shared.RoofBossRules")

local failed = 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if not ok then
		failed += 1
	end
end

local B, S = L.Boss, L.Size
local EPS = 1e-4 -- Vector3 — числа float32
check(
	B.Height == 11 and B.MaxWidth == 24 and B.MaxDepth == 19,
	"рост 11, ширина ≤ 24, глубина ≤ 19 (D101)"
)
check(
	B.Podium > B.Merlon,
	"подиум выше зубцов парапета — зубцы не прячут ноги"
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
		("%s: %.2f × %.2f × %.2f в пределах 24 × 11 × 19"):format(name, scaled.X, scaled.Y, scaled.Z)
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
	check(math.abs(bottom - (S.Roof + B.Podium)) < EPS, name .. ": низ на подиуме")
	check(bottom > S.Roof + B.Merlon, name .. ": низ выше зубцов парапета")
	local front, back = frame.Position.Z - scaled.Z / 2, frame.Position.Z + scaled.Z / 2
	check(
		front >= 41.1 and back <= S.Depth,
		("%s: z %.1f…%.1f внутри заднего корпуса"):format(name, front, back)
	)
	check(
		math.abs(frame.Position.X) < EPS and scaled.X / 2 <= S.HalfWidth - 4.2,
		name .. ": между башенками по x"
	)
	local lo, hi = Rules.Podium(scaled)
	check(
		math.abs(lo.Y - S.Roof) < EPS and math.abs(hi.Y - S.Roof - B.Podium) < EPS,
		name .. ": подиум стоит на крыше"
	)
	check(
		math.abs(lo.Z - B.Front) < EPS and hi.Z <= B.Back + EPS and hi.Z > lo.Z,
		name .. ": подиум от Front до Back"
	)
	check(
		hi.X - lo.X >= scaled.X and hi.X <= S.HalfWidth - 4.2,
		name .. ": подиум шире следа, между башенками"
	)
end

for _, bad in { Vector3.new(0, 5, 5), Vector3.new(5, -1, 5), Vector3.new(5, 5, 0 / 0), Vector3.new(math.huge, 5, 5) } do
	check(Rules.Scale(bad) == 0, ("мусор %s → 0"):format(tostring(bad)))
end
check(Rules.Scale(nil) == 0, "nil → 0")

print(
	if failed == 0
		then "Босс на крыше: всё верно"
		else ("Босс на крыше: ошибок %d"):format(failed)
)
process.exit(if failed == 0 then 0 else 1)
