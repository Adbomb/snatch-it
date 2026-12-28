--!nocheck
-- Проверка боя с Junkyard Dog (D139) без Roblox Studio: выключен до приёмки и только у пса; длина в Config/Throw — та же, что
-- у клипа; метки по порядку; модули данных меньше предела Roblox; поза не сглажена через склейку и не прыгает; камера в
-- пределах трассы; дорожки живы до конца; вспышки по бюджету World/CaptureGrade; разбор быстрый; картинки — не локальные.
-- Запуск из корня репозитория: lune run scripts/lune/check_boss_fight.luau [New | Old — новый или прежний пёс, D142;
-- без слова — тот, что включён в игре].

local fs = require("@lune/fs")
local process = require("@lune/process")

local Env = require("./env")
if process.args[1] then -- те же проверки с каждым телом (D142)
	Env.UseNewBoss(1, process.args[1] == "New")
end

local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local Data = Env.Require("ReplicatedStorage.Shared.Config.BossFight")
local Clip = Env.Require("ReplicatedStorage.Shared.BossFightClip")
local End = Env.Require("ReplicatedStorage.Shared.BossFightEnd")
local roblox = require("@lune/roblox")
local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

print("· где идёт")
local Cfg = Throw.Show.BossFight
check(
	Cfg.Live == true and Throw.Show.BossScene.Live == false,
	"бой выключен в опубликованной игре или включена «Гроза босса» — владелец принял только бой"
)
local bosses = 0
for boss, on in Cfg.Bosses do
	bosses += 1
	check(boss == 1 and on == true, "бой у босса " .. tostring(boss))
end
check(bosses == 1, "бой — только у Junkyard Dog")
check(
	Cfg.Length == 53.777 and Clip.Duration == 43.753, -- D140: конец боя длиннее клипа, его ведёт Shared/BossFightEnd
	"длина показа не равна дорожке ShowBossDog (docs/AUDIO.md)"
)
check(Data.Source == "58d9fce56181", "метка данных " .. tostring(Data.Source))
for _, name in fs.readDir("src/shared/Config/BossFight") do
	local size = #fs.readFile("src/shared/Config/BossFight/" .. name)
	check(size < 200000, ("%s: %d знаков — предел Roblox 200 000"):format(name, size))
end

print("· метки")
local M = Clip.Marks
local flat = {}
for name, at in M do
	if type(at) == "number" then
		table.insert(flat, { name = name, at = at })
	end
end
table.sort(flat, function(a, b)
	return a.at < b.at
end)
for _, mark in flat do
	check(mark.at >= 0 and mark.at <= Clip.Duration, "метка вне показа: " .. mark.name)
end
local function at(name: string): number
	return M[name]
end
check(
	at("caught") < at("sun") and at("sun") < at("card") and at("card") < at("finish"),
	"порядок: поймал → солнце → карточка → конец"
)
check(math.abs(at("finish") - Clip.Duration) < 0.01, "finish — конец клипа")

print("· поза")
local cuts: { [number]: boolean } = {}
for _, list in { Data.Cuts, Data.Jumps } do
	for _, frame in list do
		cuts[frame] = true
	end
end
local started = os.clock()
Clip.Prepare()
local prepared = os.clock() - started
local last = math.floor(Clip.Duration * 60)
local before = nil
local worst = { place = 0, dog = 0, hero = 0 }
local where = {}
local function note(key: string, value: number, t: number, what: string)
	if value > worst[key] then
		worst[key] = value
		where[key] = ("%s на T %.2f"):format(what, t)
	end
end
local function angle(a: CFrame, b: CFrame): number
	local _, turn = (a:Inverse() * b):ToAxisAngle()
	return math.deg(math.abs(turn))
end
for frame = 0, last do
	local t = frame / 60
	local pose = Clip.Pose(t)
	check(
		pose.eye.Z <= 85 and math.abs(pose.eye.X) <= 25.5,
		("камера вне пределов на T %.2f"):format(t)
	)
	check(pose.fov > 10 and pose.fov < 90, ("угол обзора %.1f на T %.2f"):format(pose.fov, t))
	check(Clip.Fx("World", t) ~= nil, ("World пропал на T %.2f"):format(t))
	if before and not cuts[frame] then
		note("place", (pose.torso.Position - before.torso.Position).Magnitude, t, "пёс")
		note("place", (pose.hips.Position - before.hips.Position).Magnitude, t, "игрок")
		note("place", (pose.ball.Position - before.ball.Position).Magnitude, t, "Ловибум")
		for name, cf in pose.dog do
			note("dog", angle(before.dog[name], cf), t, name)
		end
		for name, cf in pose.hero do
			note("hero", angle(before.hero[name], cf), t, name)
		end
	end
	before = pose
end
check(Clip.Fx("World", Clip.Duration) ~= nil, "World пропал в конце")
check(worst.place <= 3, ("прыжок места %.2f: %s"):format(worst.place, tostring(where.place)))
check(worst.dog <= 58, ("сустав пса %.1f°: %s"):format(worst.dog, tostring(where.dog)))
check(worst.hero <= 35, ("сустав игрока %.1f°: %s"):format(worst.hero, tostring(where.hero)))
-- через склейку поза не сглажена: за полкадра до неё — ещё старый план
for _, frame in Data.Cuts do
	local a, b = Clip.Pose((frame - 0.5) / 60), Clip.Pose((frame - 1) / 60)
	check((a.eye - b.eye).Magnitude < 0.05, ("склейка %d сглажена"):format(frame))
end
local spent = os.clock() - started
check(spent < 1.5, ("разбор и кадры: %.2f с"):format(spent))
print(
	("  место ≤ %.2f (%s), пёс ≤ %.1f° (%s), игрок ≤ %.1f° (%s); разбор %.2f с, всё %.2f с"):format(
		worst.place,
		tostring(where.place),
		worst.dog,
		tostring(where.dog),
		worst.hero,
		tostring(where.hero),
		prepared,
		spent
	)
)

print("· конец боя (D140)")
do
	local E = End.Marks
	-- удары дорожки ShowBossDog: REPORT.md отчёта 2026-12-26_2355, docs/AUDIO.md
	local want = {
		start = 35.273,
		lift = 36.277,
		spin = 37.943,
		snap = 39.610,
		caught = 46.277,
		rise = 48.360,
		clouds = 50.200,
		roof = 51.277,
		stop = 53.777,
	}
	for name, t in want do
		check(math.abs(E[name] - t) < 1e-3, ("метка %s: %.3f вместо %.3f"):format(name, E[name], t))
	end
	for i, t in { 41.277, 42.943, 44.610 } do
		check(math.abs(E.jerks[i] - t) < 1e-3, "рывок " .. i)
	end
	local museum = CFrame.new(-300, 0, 700)
	local home = CFrame.lookAt(museum * Vector3.new(0, 12, -49), museum * Vector3.new(0, 10, -17))
	local place = { origin = museum, home = home, roof = museum * Vector3.new(0, 180, 130), shake = 0 }
	local prev = nil
	local jolt, turn, move, low = 0, 0, 0, math.huge
	local floor = math.huge
	for frame = math.ceil(E.start * 60), math.floor(E.stop * 60) do
		local t = frame / 60
		local f = End.At(t, place)
		local pose = f.pose
		local look = (pose.look - pose.eye).Unit
		low = math.min(low, pose.eye.Y)
		local function screen(p: any): (number, number)
			local at = CFrame.lookAt(pose.eye, pose.look):PointToObjectSpace(p)
			local k = 0.5 / (math.max(0.1, -at.Z) * math.tan(math.rad(pose.fov) / 2))
			return 0.5 + at.X * k * 9 / 16, 0.5 - at.Y * k
		end
		if not f.away then
			floor = math.min(floor, pose.hips.Y - 1.2, pose.ball.Y)
			if t < E.rise then -- герой и Ловибум целиком в кадре
				for name, p in
					{
						["ступни"] = pose.hips * Vector3.new(0, -2.3, 0),
						["голова"] = pose.hips * Vector3.new(0, 3.4, 0),
						["Ловибум"] = pose.ball.Position + Vector3.new(0, 3.2 * pose.ballScale / 1.7, 0),
					}
				do
					local x, y = screen(p)
					check(
						x > 0.03 and x < 0.97 and y > 0.02 and y < 0.98,
						("%s вне кадра на T %.2f: %.2f %.2f"):format(name, t, x, y)
					)
				end
			end
			check(
				f.cover >= 1 or t < E.clouds - 0.02,
				("экран не закрыт перед переносом: T %.2f"):format(t)
			)
		elseif t < E.clouds + 0.1 then
			check(f.cover >= 1, ("экран открыт сразу после переноса: T %.2f"):format(t))
		end
		if prev and prev.away == f.away then
			local v = (pose.eye - prev.eye) * 60
			if prev.v then
				jolt = math.max(jolt, if f.cover < 1 then (v - prev.v).Magnitude else 0)
			end
			if f.cover < 1 then
				turn = math.max(turn, math.deg(math.acos(math.clamp(look:Dot(prev.look), -1, 1))))
			end
			if not f.away then
				move = math.max(
					move,
					(pose.hips.Position - prev.hips).Magnitude,
					(pose.ball.Position - prev.ball).Magnitude
				)
			end
			prev = {
				v = v,
				eye = pose.eye,
				look = look,
				away = f.away,
				hips = pose.hips.Position,
				ball = pose.ball.Position,
			}
		else
			prev = { eye = pose.eye, look = look, away = f.away, hips = pose.hips.Position, ball = pose.ball.Position }
		end
	end
	check(
		jolt < 20,
		("рывок камеры: скорость за кадр меняется на %.1f"):format(jolt)
	)
	check(turn < 2.5, ("камера поворачивается за кадр на %.1f°"):format(turn))
	check(move < 1.6, ("прыжок героя или Ловибума за кадр: %.2f"):format(move))
	check(low > 1, ("камера у земли: %.2f"):format(low))
	check(floor > -0.1, ("герой или Ловибум под землёй: %.2f"):format(floor))
	local last = End.At(E.stop, place).pose
	check(
		(last.eye - home.Position).Magnitude < 0.05,
		"последний кадр — не камера за спиной игрока"
	)
	check(
		End.At(E.snap + 0.01, place).seen == false and End.At(E.snap - 0.01, place).pose.size < 0.1,
		"пёс не сжался к захлопыванию"
	)
	print(
		("  камера: рывок ≤ %.1f, поворот ≤ %.2f° за кадр; герой и Ловибум ≤ %.2f за кадр"):format(
			jolt,
			turn,
			move
		)
	)
end

print("· рывки Ловибума (D140): герой настоящих размеров")
do
	local Hero = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.BossFightHero")
	local V = Vector3.new
	-- суставы R15 из Studio: обычная фигура и высокая тонкая (рост 1.05, ширина 0.7, пропорции и тип тела 1)
	local FIGURES = {
		["обычная"] = {
			hip = V(0.5, -0.2, 0.4208),
			knee = { -0.401, 0.379 },
			ankle = { -0.5472, 0.1019 },
			foot = V(1, 0.3, 1),
			waist = { 0.2, -0.8 },
			shoulder = { V(1, 0.563, 0), V(0.5, 0.3943, 0) },
			elbow = { -0.3341, 0.2587 },
			wrist = { -0.5009, 0.125 },
			neck = { 0.8, -0.586 },
		},
		["высокая"] = {
			hip = V(0.345, -0.2109, 0.619),
			knee = { -0.59, 0.5177 },
			ankle = { -0.7472, 0.1213 },
			foot = V(0.721, 0.357, 0.803),
			waist = { 0.211, -1.0115 },
			shoulder = { V(0.6337, 0.7119, 0), V(0.3512, 0.5001, 0) },
			elbow = { -0.4237, 0.328 },
			wrist = { -0.6353, 0.1541 },
			neck = { 1.0116, -0.5244 },
		},
	}
	local TURN = { UpperTorso = "Torso", Head = "Head" }
	for _, L in { "L", "R" } do
		local side = if L == "R" then "Right" else "Left"
		TURN[side .. "UpperArm"], TURN[side .. "LowerArm"] = "UArm" .. L, "FArm" .. L
		TURN[side .. "UpperLeg"], TURN[side .. "LowerLeg"] = "ULeg" .. L, "LLeg" .. L
	end
	local function figure(f: any): any
		local leg = f.hip.Z - f.knee[1] + f.knee[2] - f.ankle[1] + f.ankle[2] + f.foot.Y / 2
		local k = math.clamp(2.5 / leg, 0.85, 1.25)
		local bones = {}
		local function add(from: string, name: string, a: Vector3, b: Vector3)
			table.insert(bones, {
				part = { Name = name },
				from = from,
				a = CFrame.new(a * k),
				b = CFrame.new(b * k):Inverse(),
				turn = TURN[name],
			})
		end
		add("LowerTorso", "UpperTorso", V(0, f.waist[1], 0), V(0, f.waist[2], 0))
		add("UpperTorso", "Head", V(0, f.neck[1], 0), V(0, f.neck[2], 0))
		for _, x in { 1, -1 } do
			local side = if x > 0 then "Right" else "Left"
			local a, b = f.shoulder[1], f.shoulder[2]
			add("LowerTorso", side .. "UpperLeg", V(x * f.hip.X, f.hip.Y, 0), V(0, f.hip.Z, 0))
			add(side .. "UpperLeg", side .. "LowerLeg", V(0, f.knee[1], 0), V(0, f.knee[2], 0))
			add(side .. "LowerLeg", side .. "Foot", V(0, f.ankle[1], 0), V(0, f.ankle[2], 0))
			add("UpperTorso", side .. "UpperArm", V(x * a.X, a.Y, 0), V(-x * b.X, b.Y, 0))
			add(side .. "UpperArm", side .. "LowerArm", V(0, f.elbow[1], 0), V(0, f.elbow[2], 0))
			add(side .. "LowerArm", side .. "Hand", V(0, f.wrist[1], 0), V(0, f.wrist[2], 0))
		end
		local half = f.foot * k / 2
		return {
			bones = bones,
			hips = CFrame.new(0, -f.hip.Y * k, 0),
			feet = { { name = "LeftFoot", half = half }, { name = "RightFoot", half = half } },
			at = {},
		}
	end
	local function lowest(cf: any, half: any): number
		return cf.Y
			- math.abs(cf.RightVector.Y) * half.X
			- math.abs(cf.UpVector.Y) * half.Y
			- math.abs(cf.LookVector.Y) * half.Z
	end
	local E = End.Marks
	local WANT = { { -1, 8 }, { 1, 14 }, { -1, 22 } } -- куда и на сколько градусов кренится корпус
	for name, own in FIGURES do
		local hero = figure(own)
		local prev = nil
		local gap, low, high, move, turn = 0, math.huge, -math.huge, 0, 0
		local lean, back = { 0, 0, 0 }, { 0, 0, 0 }
		local slid = 0
		for frame = math.ceil(E.snap * 60), math.floor(E.rise * 60) do
			local t = frame / 60
			local final = End.At(t, { shake = 0 })
			local pose = final.pose
			local shift = Hero.Solve(hero, final.src, pose)
			local at = hero.at
			if pose.hold and pose.hold.k >= 1 then
				for L, side in { R = "Right", L = "Left" } do
					gap = math.max(gap, ((pose.ball + shift) * hero.grips[L] - at[side .. "Hand"].Position).Magnitude)
				end
			end
			if pose.plant and pose.plant.k >= 1 then
				for _, foot in hero.feet do
					local y = lowest(at[foot.name], foot.half)
					low, high = math.min(low, y), math.max(high, y)
				end
				slid = math.max(slid, -at.LowerTorso.X)
			end
			local up = at.UpperTorso.UpVector
			local roll = math.deg(math.atan2(up.X, up.Y))
			for i, jerk in E.jerks do
				local d = t - jerk
				if d >= 0 and d < 0.4 then
					lean[i] = math.max(lean[i], roll * WANT[i][1])
				elseif d >= 0.52 and d < 0.6 then
					back[i] = math.max(back[i], math.abs(roll))
				end
			end
			if prev then
				for part, cf in at do
					move = math.max(move, (cf.Position - prev[part].Position).Magnitude)
					turn = math.max(turn, angle(prev[part], cf))
				end
			end
			prev = table.clone(at)
		end
		check(gap < 0.02, ("%s: ладонь отошла от Ловибума на %.2f"):format(name, gap))
		check(low > -0.05 and high < 0.05, ("%s: ступни от пола %.2f…%.2f"):format(name, low, high))
		for i, want in WANT do
			check(
				math.abs(lean[i] - want[2]) <= 3,
				("%s: рывок %d, крен %.1f° вместо %d°"):format(name, i, lean[i], want[2])
			)
			check(
				back[i] < 6,
				("%s: рывок %d, не вернулся за 0.5 с: %.1f°"):format(name, i, back[i])
			)
		end
		check(
			move < 1 and turn < 45,
			("%s: прыжок части %.2f, %.0f° за кадр"):format(name, move, turn)
		)
		print(
			("  %s: крен %.1f°, %.1f°, %.1f°; ладони ≤ %.3f, ступни %.3f…%.3f; за кадр ≤ %.2f и %.0f°; таз ушёл на %.2f"):format(
				name,
				lean[1],
				lean[2],
				lean[3],
				gap,
				low,
				high,
				move,
				turn,
				slid
			)
		)
	end
	local a, b = End.At(E.jerks[3], { shake = 0 }).pose.plant.R, End.At(E.jerks[3] + 0.6, { shake = 0 }).pose.plant.R
	local far = (a.Position - b.Position).Magnitude
	check(far >= 1 and far <= 1.5, ("третий рывок протащил на %.2f стада"):format(far))
	local place = { shake = 0 }
	check(
		math.abs(End.At(E.caught + 0.6, place).pose.hips.X) < 1e-3,
		"после прыжка на «CAUGHT!» герой не на прежнем месте"
	)
end

print("· вспышки (бюджет World/CaptureGrade)")
do
	local Grade = Env.Require("StarterPlayer.StarterPlayerScripts.Client.World.CaptureGrade")
	-- сильные (≥ 0.7) — на весь экран, остальные и смены рисунка — в четверть силы
	local EVENTS = {
		{ 3.233, true, "full" },
		{ 6.234, true, "full" },
		{ 8.43, false, "edge" },
		{ 11.608, false, "edge" },
		{ 12.349, false, "edge" },
		{ 15.591, false, "edge" },
		{ 19.428, true, "full" },
		{ 20.301, false, "edge" },
		{ 22.856, true, "full" },
		{ 27.804, true, "full" },
		{ 30.656, true, "full" },
		{ 32.162, false, "edge" },
		{ 32.943, false, "edge" },
		{ 33.706, false, "edge" },
		{ 35.273, false, "edge" },
		{ 39.610, true, "full" }, -- конец (D140)
		{ 46.277, true, "full" },
		{ 51.277, true, "full" },
	}
	local log = Grade.NewLog()
	for _, e in EVENTS do
		local verdict = Grade.Admit(log, e[1], e[2])
		check(verdict == e[3], ("вспышка %.2f: %s, а ждали %s"):format(e[1], verdict, e[3]))
	end
end

print("· гроза на весь сервер (D140)")
do
	-- бой одного цвета в любой зоне (D142 п. 12): вид боя задаёт всё, чем отличаются зоны
	do
		local Zones = Env.Require("ReplicatedStorage.Shared.Config.ZoneAtmosphere")
		local Fx = Env.Require("ReplicatedStorage.Shared.Config.BossFightFx")
		for _, name in { "Fight", "Flat" } do
			local look = Fx[name]
			local missing = {}
			for _, profile in Zones.Profiles do
				for key, value in profile do
					if
						(string.find(tostring(key), "^Color") or type(value) == "number" or typeof(value) == "Color3")
						and key ~= "ColorCorrection"
					then
						if look.Lighting[key] == nil then
							missing[key] = true
						end
					end
				end
				for _, group in { "Atmosphere", "ColorCorrection" } do
					for key in profile[group] or {} do
						if look[group][key] == nil and not (name == "Flat" and group == "Atmosphere") then
							missing[group .. "." .. key] = true
						end
					end
				end
			end
			check(
				next(missing) == nil,
				("вид боя %s не задаёт: %s"):format(
					name,
					table.concat(
						(function()
							local list = {}
							for key in missing do
								table.insert(list, key)
							end
							return list
						end)(),
						", "
					)
				)
			)
			check(
				look.Lighting.ClockTime == 12.3 and look.Lighting.GeographicLatitude == 35.5,
				"солнце боя — не зоны 1: " .. name
			)
		end
		local faces = 0
		for _, id in Zones.NightSky do
			faces += if string.find(id, "^rbxassetid://%d+$") then 1 else 0
		end
		check(
			faces == 6,
			"у ночного неба боя картинок "
				.. faces
				.. " из 6: движок оставит небо прошлой зоны"
		)
	end
	local Storm = Env.Require("ReplicatedStorage.Shared.Config.BossStorm")
	local Rules = Env.Require("ReplicatedStorage.Shared.BossStormRules")
	local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
	local json = require("@lune/serde").decode("json", fs.readFile("assets/audio/tracks/BossStorm.json"))
	check(
		Storm.Length == json.length and Storm.Roof == json.roof,
		"длина или удар в крышу — не по groza.json"
	)
	check(
		Storm.Clear[1] == json.clear[1] and Storm.Clear[2] == json.clear[2],
		"тучи расходятся не по groza.json"
	)
	check(#Storm.Lightning == #json.lightning, "молний не столько, сколько в groza.json")
	local last = -math.huge
	for i, bolt in json.lightning do
		local own = Storm.Lightning[i]
		check(own.t == bolt.t and own.power == bolt.power and own.side == bolt.side, "молния " .. i)
		if bolt.power >= Storm.Full then
			check(
				bolt.t - last >= 1,
				("вспышки на всё небо чаще раза в секунду: %.2f"):format(bolt.t)
			)
			last = bolt.t
		end
	end
	check(
		Cfg.Roof == Storm.Roof,
		"удар в крышу в бою и в грозе — в разные секунды"
	)
	check(
		Rules.Sky(0) == 0 and Rules.Sky(60) == 1 and Rules.Sky(108.777) == 1 and Rules.Sky(120) == 0,
		"небо по секундам"
	)
	check(
		Rules.Rain(60) == 1 and Rules.Rain(119) == 0 and Rules.Vortex(119) == 0,
		"дождь или воронка до конца не ушли"
	)
	local a, b = 0, 0
	for i = 1, 120 * 60 do
		local t = i / 60
		local sky, whole = Rules.Sky(t), (Rules.Flash(t))
		check(math.abs(sky - a) < 0.02, ("небо прыгает на %.2f"):format(t))
		a = sky
		-- вспышка на всё небо — только у сильных
		if whole > b + 0.01 then
			local bolt = Rules.Strike(t - 1 / 60 - 1e-6, t)
			check(
				bolt and bolt.power >= Storm.Full,
				("вспышка на всё небо у слабой молнии: %.2f"):format(t)
			)
		end
		b = whole
	end
	-- громкость у бросившего: ноль до удара, за 0.04 с — громкость боя, за 4 с — общая
	local loud, common = 0.8, GameConfig.Sounds.Storm.Volume
	check(
		Rules.OwnVolume(Storm.Roof - 0.001, loud, common) == 0,
		"гроза слышна раньше удара в крышу"
	)
	check(
		math.abs(Rules.OwnVolume(Storm.Roof + Storm.Rise, loud, common) - loud) < 1e-6,
		"громкость после удара"
	)
	check(
		math.abs(Rules.OwnVolume(Storm.Roof + Storm.Rise + Storm.Fall, loud, common) - common) < 1e-6,
		"общая громкость"
	)
	-- подготовка к Судной ночи: за Cut секунд; у бросившего — не раньше конца показа
	check(
		Rules.Left(10, nil) == 1 and Rules.Left(100, 100) == 1 and Rules.Left(100 + Storm.Cut, 100) == 0,
		"уход грозы"
	)
	check(Rules.OwnCut(nil, true, 500) == nil, "грозу бросившего прервали без причины")
	check(
		Rules.OwnCut(470, true, 500) == 500 and Rules.OwnCut(510, true, 500) == 510,
		"гроза ушла посреди показа"
	)
	check(
		Rules.OwnCut(nil, false, 500) == 500,
		"гроза боя в подготовку не ушла после показа"
	)
	-- музыка по часам сервера (D141): скачок от 0.08 с — только в первую секунду, потом от 0.25 с; меньшее — скоростью
	do
		local near, far = Rules.Far(0.5), Rules.Far(1)
		check(
			near == 0.08 and Rules.Far(0) == 0.08 and far == 0.25 and Rules.Far(60) == 0.25,
			"пороги скачка"
		)
		check(
			(Rules.Hold(0.1, 0.03, near)) and (Rules.Hold(-0.1, 0.03, near)) and not (Rules.Hold(0.07, 0.03, near)),
			"первая секунда: скачок от 0.08 с"
		)
		check(
			not (Rules.Hold(0.24, 0.03, far)) and not (Rules.Hold(-0.24, 0.03, far)) and (Rules.Hold(0.26, 0.03, far)),
			"потом: скачок от 0.25 с"
		)
		for _, start in { -0.24, 0.24 } do
			local off, seconds = start, 0
			while math.abs(off) > 0.03 and seconds < 60 do
				local jump, speed = Rules.Hold(off, 0.03, far)
				check(
					not jump and math.abs(speed - 1) <= 0.02 + 1e-9,
					"догоняет скачком или слышной скоростью"
				)
				off += (speed - 1) / 60
				seconds += 1 / 60
			end
			check(math.abs(off) <= 0.03 and seconds < 15, ("%.2f с убраны за %.1f с"):format(start, seconds))
		end
		local _, speed = Rules.Hold(0.02, 0.03, far)
		check(speed == 1, "вровень — обычная скорость")
	end
	check(GameConfig.Sounds.Storm.Volume > 0 and GameConfig.Sounds.Storm.Duck < 1, "громкость грозы")
	check(
		Storm.Rain.Far.Count[2] < Storm.Rain.Far.Count[1],
		"на слабом устройстве дождя не меньше"
	)
end

if fs.isFile("src/shared/Config/BossFightFx.luau") then
	local source = fs.readFile("src/shared/Config/BossFightFx.luau")
	local loaded = Env.Require("ReplicatedStorage.Shared.Config.BossFightFx")
	if loaded.Uploaded == true then
		check(
			string.find(source, "rbxasset://textures/snatch/", 1, true) == nil,
			"BossFightFx: остался локальный адрес картинки"
		)
	end
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
