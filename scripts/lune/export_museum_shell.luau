--!nocheck
-- Выгрузка корпуса музея Б (Config/MuseumLayoutB.Shell) для проверки совпадающих граней отделки в Blender
-- (scripts/blender/museum_b_kit.py): assets/models/museum/museum_b_shell.json — список коробок [x0, y0, z0, x1, y1, z1].
-- Запускать из корня репозитория после каждой правки корпуса: lune run scripts/lune/export_museum_shell.luau.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local Env = require("./env")

local L = Env.Require("ReplicatedStorage.Shared.Config.MuseumLayoutB")

local list = {}
for _, s in L.Shell do
	local row = {}
	for _, v in { s.lo.X, s.lo.Y, s.lo.Z, s.hi.X, s.hi.Y, s.hi.Z } do
		table.insert(row, math.round(v * 1e4) / 1e4)
	end
	table.insert(list, row)
end
fs.writeFile("assets/models/museum/museum_b_shell.json", serde.encode("json", list))
print("Корпус:", #list, "коробок")
