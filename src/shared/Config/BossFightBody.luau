--!strict
-- Тело пса в бою D139 и в конце боя D140: скелет, дорожки и точки, где у него пасть, глаза, живот и подошвы — отсюда лучи, свет,
-- пыль, пар и рисованные глаза комикса. Два тела: прежнее и новое (D142); какое в игре — Config/BossLooks.
-- Точки — от точки вращения сустава, в стадах скелета (в бою — на Config/BossFight.DogScale). Места на земле — {секунда,
-- вправо, вперёд} или Vector2(вправо, вперёд) от ступней игрока, в стадах боя.
-- Зависит от Config/BossLooks, Config/Boss1DogRig, Config/Boss1Dog2Rig, Config/BossFightDog2 (только у нового), Config/BossFightFx.

local Config = script.Parent
local BossLooks = require(Config.BossLooks)
local Fx = require(Config.BossFightFx)

local V = Vector3.new

export type Spot = { joint: string, at: Vector3 }
export type Body = {
	Rig: any,
	Tracks: any, -- корпус и повороты частей вместо записанных в клипе; nil — как в клипе
	Aim: { [string]: Spot }, -- куда бьёт луч (Config/BossFight.Beams.to)
	Loops: { [string]: { joint: string, at: Vector3, face: boolean, x: number, z: number, h: number } }, -- петля луча
	Mouth: Spot, -- откуда рёв
	Face: Spot, -- лицо: перед ним не летают комья
	Fur: Spot, -- откуда сыплется шерсть
	Paws: { [string]: Spot }, -- за чем тянутся следы
	Steam: Vector3, -- ноздря, от Head; x — в обе стороны
	Bolt: Spot, -- куда бьёт молния
	Chest: Vector3, -- откуда сила в конце боя, от Torso
	Eye: { at: Vector3, size: Vector3, roll: number, yaw: number }, -- глаз силуэта, от Head
	Lit: boolean, -- глаза силуэта горят с первого кадра; false — разгораются к первой молнии
	Gaze: Vector3, -- сияние глаза
	Squint: { at: Vector3, apart: number, size: Vector3, roll: number, yaw: number }, -- «> <» комикса
	Spark: Vector3, -- искра в глазу
	Speed: Vector3, -- куда сходятся линии скорости
	Flames: { [string]: number }, -- языки огня: сустав → сколько
	Flat: number, -- доля габарита детали, на которой растут языки (выпуклая деталь меньше своей коробки)
	Comic: { { [string]: string } }, -- три перекраски: карта → картинка
	Slam: Vector2, -- удар на 12,35 с
	Hook: Vector2, -- удар с разворота, 10,54 с
	Land: Vector2, -- приземлился на 18,38 с
	Steps: { { number } },
	Arc: { { any } }?, -- камера конца боя до первого рывка Ловибума {секунда, откуда, куда, угол}; nil — общая (Shared/BossFightEnd)
}

local OLD: Body = {
	Rig = nil,
	Tracks = nil,
	Aim = {
		Jaw = { joint = "Jaw", at = V(0, -0.2, 2.2) },
		Belly = { joint = "Torso", at = V(0, -1.3, 0.8) },
		Paw = { joint = "BLowerR", at = V(0, -1.6, 0) },
		Torso = { joint = "Torso", at = Vector3.zero },
	},
	Loops = {
		Paw = { joint = "BLowerR", at = V(0, -1.55, 0), face = false, x = 0.95, z = 0.95, h = 0.42 },
		Jaw = { joint = "Head", at = V(0, 0.1, 2.3), face = true, x = 1.35, z = 1.45, h = 0.3 },
	},
	Mouth = { joint = "Jaw", at = V(0, -0.1, 2.6) },
	Face = { joint = "Head", at = V(0, 0.6, 1.4) },
	Fur = { joint = "Torso", at = V(0, 0, -2) },
	Paws = {
		FL = { joint = "FLowerL", at = V(0, -1.6, 0) },
		FR = { joint = "FLowerR", at = V(0, -1.6, 0) },
		BL = { joint = "BLowerL", at = V(0, -1.6, 0) },
		BR = { joint = "BLowerR", at = V(0, -1.6, 0) },
	},
	Steam = V(0.45, 0.45, 3.5),
	Bolt = { joint = "Torso", at = V(0, 2.75, 2.6) },
	Chest = V(0, 1.4, 1.6),
	Eye = { at = V(0.735, 1.05, 2.62), size = V(1, 0.5, 0.12), roll = 0.32, yaw = 0 },
	Lit = false,
	Gaze = V(0.735, 1.05, 2.7),
	Squint = { at = V(0.84, 1.05, 2.66), apart = 0.17, size = V(0.78, 0.17, 0.1), roll = 0.46, yaw = 0 },
	Spark = V(-0.98, 1.12, 2.66),
	Speed = V(0, 0.2, 2.6),
	Flames = {
		Torso = 6,
		Head = 3,
		Tail = 1,
		FUpperL = 1,
		FUpperR = 1,
		BUpperL = 1,
		BUpperR = 1,
		FLowerL = 1,
		BLowerR = 1,
	},
	Flat = 0.9,
	Comic = Fx.Comic,
	Slam = Vector2.new(-5.4, -6.6),
	Hook = Vector2.new(-12, -9.6),
	Land = Vector2.new(0, -54),
	-- stylua: ignore
	Steps = {
		{ 3.15, 7.6, 107.7 }, { 3.23, -0.5, 104.8 }, { 3.45, 6.5, 85.7 }, { 3.53, -0.8, 82.1 }, { 3.82, 6, 79.7 },
		{ 3.9, -2.2, 75.9 }, { 4.13, 4.9, 55 }, { 4.22, -2.4, 51.4 }, { 4.35, 5, 53.7 }, { 4.4, -2.9, 51.9 },
		{ 4.68, 4.6, 38.1 }, { 6.18, 3.6, 0.5 }, { 6.18, -3.6, 0.5 }, { 6.28, 4, 11.6 }, { 6.28, -4, 11.6 },
		{ 6.78, -4.5, 2 }, { 6.9, -2, -1 }, { 6.93, 0.3, 12 }, { 7.08, -7.2, 3.8 }, { 7.13, 5.7, 6.2 },
		{ 7.85, -4.4, -4.7 }, { 7.85, -10.1, 1.6 }, { 7.85, 4, 3.3 }, { 7.85, -1.4, 9.2 }, { 10.45, -12, 0.5 },
		{ 10.52, -12, -9.6 }, { 10.7, 0.3, -2.6 }, { 10.88, -2.9, 5 }, { 11.12, -8.2, -6.5 }, { 11.62, 2, 3.2 },
		{ 11.73, -4.9, 6.6 }, { 12.32, -2.5, -8.2 }, { 12.32, -9.1, -5.8 }, { 13.15, 1.2, 8.6 }, { 13.23, -7.4, -2.1 },
		{ 13.4, 1.8, -1.8 }, { 13.42, -5.3, 9.3 }, { 14.03, 2.3, -0.4 }, { 14.23, -4.2, 0.7 }, { 14.38, 3.9, 12 },
		{ 14.52, -4, 12.8 }, { 14.63, 3.5, 2.5 }, { 14.63, -3.6, 2.5 }, { 14.65, 4, 13.2 }, { 15.17, 4.1, -0.5 },
		{ 15.23, -3, -1.6 }, { 15.58, 4.6, 3.9 }, { 15.67, -3.4, 2.4 }, { 15.88, 4.2, -12.6 }, { 15.97, -3, -14.6 },
		{ 16.23, 4.6, -12.3 }, { 16.3, -3.4, -14.8 }, { 18.35, 3.8, -54 }, { 18.35, -3.8, -54 }, { 19.28, 0.2, -60 },
		{ 19.38, -1.1, -51.9 }, { 20.6, 3.5, -60.4 }, { 20.65, -6.6, -68.1 }, { 20.67, -7.4, -60.1 },
		{ 21.07, 3.3, -58.1 }, { 21.12, -5, -58 }, { 21.15, 2.7, -68.9 }, { 21.22, -5, -68.7 },
	},
}

-- Новый пёс стоит на кулаках: голова ниже и меньше прежней, руки длинные, корпус шире. Тело гибкое (25 частей): таз и грудь
-- отдельно, кисти и стопы — свои части.
local NEW: Body = {
	Rig = nil,
	Tracks = nil,
	Aim = {
		Jaw = { joint = "Jaw", at = V(0, 0.2, 1.2) },
		Belly = { joint = "Torso", at = V(0, 1, 2.4) },
		Paw = { joint = "BLowerR", at = V(0.1, -1, -0.5) },
		Torso = { joint = "Torso", at = V(0, 2.2, 0.8) },
	},
	Loops = {
		Paw = { joint = "BLowerR", at = V(0.13, -0.95, -0.95), face = false, x = 1, z = 1.15, h = 0.4 },
		Jaw = { joint = "Head", at = V(0, -0.59, 2.14), face = true, x = 1.25, z = 1.35, h = 0.3 },
	},
	Mouth = { joint = "Jaw", at = V(0, 0.3, 1.5) },
	Face = { joint = "Head", at = V(0, -0.09, 1.39) },
	Fur = { joint = "Torso", at = V(0, 2, -2.4) },
	Paws = {
		FL = { joint = "FHandL", at = V(0.09, -1.68, 0.28) },
		FR = { joint = "FHandR", at = V(-0.09, -1.68, 0.28) },
		BL = { joint = "BFootL", at = V(0.4, -0.2, 0.6) },
		BR = { joint = "BFootR", at = V(-0.4, -0.2, 0.6) },
	},
	Steam = V(0.25, 0.06, 3.14),
	Bolt = { joint = "Torso", at = V(0, 6.3, 0.8) },
	Chest = V(0, 3.2, 2.4),
	Eye = { at = V(0.79, 0.62, 2.03), size = V(0.66, 0.34, 0.1), roll = 0.34, yaw = 0.55 },
	Lit = true,
	Gaze = V(0.79, 0.62, 2.09),
	Squint = { at = V(0.79, 0.61, 2.15), apart = 0.13, size = V(0.6, 0.13, 0.08), roll = 0.46, yaw = 0.55 },
	Spark = V(-0.86, 0.65, 2.09),
	Speed = V(0, -0.29, 2.59),
	Flames = {
		Torso = 4,
		Pelvis = 2,
		Head = 3,
		Tail = 1,
		FUpperL = 1,
		FUpperR = 1,
		BUpperL = 1,
		BUpperR = 1,
		FLowerL = 1,
		BLowerR = 1,
	},
	Flat = 0.7,
	Comic = { -- scripts/bosses2/comic_maps.py
		{
			Head = "rbxassetid://119973965145324",
			Body = "rbxassetid://107869674300506",
			Limbs = "rbxassetid://76682178428533",
		},
		{
			Head = "rbxassetid://134612816782040",
			Body = "rbxassetid://126727109051520",
			Limbs = "rbxassetid://112975187081297",
		},
		{
			Head = "rbxassetid://93676977643076",
			Body = "rbxassetid://100618240106034",
			Limbs = "rbxassetid://106255824116128",
		},
	},
	Slam = Vector2.zero,
	Hook = Vector2.zero,
	Land = Vector2.zero,
	Steps = {},
	-- Камера плавно отъезжает: пёс, вытянутый лучом, целиком в кадре, ближняя рука ниже и позади морды (D142 п. 11).
	Arc = {
		{ 35.2733, V(19.5, 6.6, 13.5), V(0.6, 9.4, 33), 63 },
		{ 36.277, V(27, 6.8, 17.5), V(0.4, 8.8, 36), 65 },
		{ 37.1, V(31.5, 7.4, 20), V(0.4, 8.8, 38), 65 },
		{ 37.943, V(35, 7.6, 24.5), V(0.2, 10.6, 37), 66 },
		{ 38.7, V(29, 6.4, 32), V(0.2, 8.6, 32), 62 },
		{ 39.61, V(14.5, 4.4, 39.5), V(0.2, 4, 26), 54 },
	},
}

local body: Body = if BossLooks.IsNew(1) then NEW else OLD
if body == NEW then
	local tracks = require(Config.BossFightDog2) :: any
	body.Rig = require(Config.Boss1Dog2Rig)
	body.Tracks = tracks
	body.Slam = Vector2.new(tracks.Slam.x, tracks.Slam.ahead)
	body.Hook = Vector2.new(tracks.Hook.x, tracks.Hook.ahead)
	body.Land = Vector2.new(tracks.Land.x, tracks.Land.ahead)
	body.Steps = tracks.Steps
else
	body.Rig = require(Config.Boss1DogRig)
end

return body
