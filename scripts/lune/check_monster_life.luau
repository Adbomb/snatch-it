--!nocheck
-- Проверка «Живых монстров» (D114) без Studio: Shared/CreatureLife, Config/MonsterLife, GameConfig.MonsterLife.
--   1) расписание: между морганиями 2–6 с, двойные — около доли DoubleBlink; живинки раз в 4–10 с, длина 0.6–1.5 с, видны
--      все; у разных особей — не в такт;
--   2) живинки вида: 2–3, части есть в скелете, корпус и ноги не трогают, начинаются и кончаются в позе покоя, рывок за
--      кадр 60 к/с не больше JUMP°;
--      глаза в живинке — только прищур, веко не ниже половины глаза (D114 п. 12); полностью глаз закрывает одно моргание,
--      не дольше BlinkTime; в руках — сопротивление и дыхание поверх него;
--   3) веки (rig.Lids): меши обоих лиц, размеры = <ID>_Lids.json, ≤ 50 треугольников на лицо (у всех век вместе); сборка
--      ItemFactory: сустав сходится, у открытого глаза веко прозрачно, закрытое — на месте, slide своего лица;
--   4) дыхание: у вида с живостью корпус в покое поднимается на 1–2 % роста, цикл 2.5–4 с; стопы не скользят (≤ SLIP) и
--      не ниже, чем в покое модели (≤ SINK). Мера дыхания — волна раз в цикл: покачивание парящих в неё не входит;
--   5) кто живой (Shared/InView): шар по габариту в кадре с запасом, рядом — всегда; обновления 60 / 30 / 20 в секунду, на
--      слабом устройстве не реже 15, прошедшее время передаётся всё, моргание при этом закрывает глаз; ушёл из кадра —
--      глаза открыты;
--   6) завеса (атрибут Veiled, ThrowService): пока капсула скрыта, CreatureController её веки не трогает, потом она
--      моргает;
--   7) поза не изменилась: сдвиги × масштаб только у частей, где они есть (CreatureAnim.Transforms), — как у всех
--      частей.
-- Ничего не пишет. Запуск из корня репозитория: lune run scripts/lune/check_monster_life.luau [Old|X3]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")
local task = require("@lune/task")

local Env = require("./env")
local CFrame, Vector3, Instance = Env.roblox.CFrame, Env.roblox.Vector3, Env.roblox.Instance

Env.UseArgSet() -- набор музея (D117)
local BossClips = Env.Require("ReplicatedStorage.Shared.BossClips")
local CreatureAnim = Env.Require("ReplicatedStorage.Shared.CreatureAnim")
local CreatureLife = Env.Require("ReplicatedStorage.Shared.CreatureLife")
local CreatureRigs = Env.Require("ReplicatedStorage.Shared.Config.CreatureRigs")
local InView = Env.Require("ReplicatedStorage.Shared.InView")
local ItemFactory = Env.Require("ServerScriptService.Server.Util.ItemFactory")
local ItemModels = Env.Require("ReplicatedStorage.Shared.Config.ItemModels")
local L = Env.Require("ReplicatedStorage.Shared.Config.GameConfig").MonsterLife
local MonsterLife = Env.Require("ReplicatedStorage.Shared.Config.MonsterLife")

local LID_TRIS = 50
local SQUINT = 0.5 -- доля глаза: ниже веко в живинке не опускается
local JUMP = 9 -- градусов за 1/60 с
local SLIP, SINK = 0.03, 0.01 -- стада при росте 5
local FLOATS = { Z8CloudWhale = 0.03 } -- покачивание парящего само идёт раз в цикл дыхания: предел доли роста выше

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

print("· расписание")
do
	local T0, SPAN, STEP = 1734790000, 1200, 1 / 60
	local lo, hi, double, count = math.huge, 0, 0, 0
	local mlo, mhi = math.huge, 0
	local seen = {}
	local starts = {}
	for i, seed in { 11, 4242, 987654 } do
		local lastBlink, lastMove, was, move = nil, nil, 0, nil
		starts[i] = {}
		for f = 0, SPAN / STEP do
			local t = T0 + f * STEP
			local b = CreatureLife.Blink(seed, t)
			if b > 0 and was == 0 then
				if lastBlink and t - lastBlink < 1 then
					double += 1
				else
					if lastBlink then
						lo, hi = math.min(lo, t - lastBlink), math.max(hi, t - lastBlink)
					end
					lastBlink = t
					count += 1
					table.insert(starts[i], t)
				end
			end
			was = b
			local m = CreatureLife.Move("Z4SporeWolf", seed, t)
			if m and not move then
				seen[m.Name] = (seen[m.Name] or 0) + 1
				if lastMove then
					mlo, mhi = math.min(mlo, t - lastMove), math.max(mhi, t - lastMove)
				end
				lastMove = t
			end
			move = m
		end
	end
	check(lo >= 1.98 and hi <= 6.02, ("между морганиями %.2f–%.2f с"):format(lo, hi))
	local share = double / count
	check(math.abs(share - L.DoubleBlink) < 0.07, ("двойных морганий %.0f %%"):format(share * 100))
	check(mlo >= 3.98 and mhi <= 10.02, ("между живинками %.2f–%.2f с"):format(mlo, mhi))
	local all, text = true, {}
	for _, m in MonsterLife.Z4SporeWolf do
		all = all and (seen[m.Name] or 0) > 20
		table.insert(text, ("%s %d"):format(m.Name, seen[m.Name] or 0))
	end
	check(all, "за 20 минут у трёх особей: " .. table.concat(text, ", "))
	local together = 0
	for _, a in starts[1] do
		for _, b in starts[2] do
			together += if math.abs(a - b) < 0.15 then 1 else 0
		end
	end
	check(
		together / #starts[1] < 0.2,
		("две особи моргают вместе в %d случаях из %d"):format(together, #starts[1])
	)
	local top = 0
	for f = 0, 6000 do
		top = math.max(top, CreatureLife.Blink(11, T0 + f / 240))
	end
	check(top > 0.99, "глаз закрывается полностью")
	check(
		L.MoveSpread + 1.5 < L.MoveEvery and L.BlinkSpread + L.DoubleGap + L.BlinkTime < L.BlinkEvery,
		"всё помещается в свой отрезок"
	)
end

for id, moves in MonsterLife do
	print("· " .. id)
	local rig = CreatureRigs[id]
	check(rig ~= nil and #moves >= 2 and #moves <= 3, ("живинок %d (2–3)"):format(#moves))
	for _, m in moves do
		local ok, names = m.Time >= 0.6 and m.Time <= 1.5, {}
		for part, keys in m.Tracks do
			local spec = rig.Parts[part]
			ok = ok and spec ~= nil and spec.role ~= "leg" and spec.role ~= "body" and part ~= "Body"
			local a, b = keys[1], keys[#keys]
			ok = ok
				and a[2] == 0
				and a[3] == 0
				and a[4] == 0
				and b[2] == 0
				and b[3] == 0
				and b[4] == 0
				and b[1] <= m.Time
			for i = 2, #keys do
				ok = ok and keys[i][1] > keys[i - 1][1]
			end
			table.insert(names, part)
		end
		table.sort(names)
		local jump, was = 0, {}
		for f = 0, math.ceil(m.Time * 60) + 1 do
			local out = {}
			CreatureLife.Pose(m, f / 60, 1, out)
			for part, cf in out do
				local _, ang = (cf:Inverse() * (was[part] or CFrame.identity)):ToAxisAngle()
				jump = math.max(jump, math.deg(math.abs(ang)))
				was[part] = cf
			end
		end
		check(
			ok and jump <= JUMP,
			("%s: %.1f с, %s; за кадр до %.1f°"):format(m.Name, m.Time, table.concat(names, ", "), jump)
		)
		local eyes = 0
		for u = 0, m.Time, 1 / 240 do
			eyes = math.max(eyes, CreatureLife.Pose(m, u, 1, {}))
		end
		check(
			eyes <= SQUINT + 1e-3,
			("%s: глаза закрыты не больше чем на %.0f %% (только прищур)"):format(
				m.Name,
				eyes * 100
			)
		)
	end

	-- глаза в игре: моргание и живинки вместе (как их складывает Step), 20 минут × 3 особи; у каждой головы — своё веко, у
	-- вида с огоньками (EyeGlow) — свечение карты
	local longest, alone, heads, together, blinks = 0, 0, 1, 0, 0
	local glow = L.EyeGlow[id]
	for _, seed in { 11, 4242, 987654 } do
		local life = CreatureLife.New(id, rig, seed)
		local look = { EmissiveStrength = 1.6 }
		local lids = {}
		heads = #life.eyes
		for head, eyes in life.eyes do
			lids[head] = { part = { Transparency = 1 }, motor = { Transform = CFrame.identity }, run = 0, top = 0 }
			eyes.lids.Lid = { motor = lids[head].motor, part = lids[head].part, slide = Vector3.new(0, 1, 0) }
		end
		life.glow = {
			FindFirstChildOfClass = function()
				return look
			end,
		}
		if not glow then
			life.glow = nil
		end
		for f = 0, 1200 * 60 do
			local t = 1734790000 + f / 60
			CreatureLife.Step(life, t, 1 / 60, true, true, {}, 1)
			local full = 0
			for head, lid in lids do
				local closed = if lid.part.Transparency == 0 then 1 - lid.motor.Transform.Position.Y else 0
				if glow then
					closed = 1 - look.EmissiveStrength / 1.6
				end
				lid.run = if closed > 0.95 then lid.run + 1 / 60 else 0
				longest = math.max(longest, lid.run)
				full += if closed > 0.95 then 1 else 0
				-- ниже половины глаза веко опускает только моргание
				local own = CreatureLife.Blink(seed + (head - 1) * 4211, t)
				if closed > SQUINT + 1e-3 and own < closed - 1e-3 then
					alone += 1
				end
			end
			blinks += if full > 0 then 1 else 0
			together += if full > 1 then 1 else 0
		end
	end
	if heads > 1 then
		check(
			together / blinks < 0.2,
			("голов %d: закрыты сразу в %.0f %% морганий"):format(
				heads,
				together / blinks * 100
			)
		)
	end
	if glow then
		check(
			rig.Parts[glow] ~= nil and not rig.Lids,
			"глаза-огоньки: свечение части " .. glow .. ", век нет"
		)
	end
	check(
		longest > 0 and longest <= L.BlinkTime,
		("глаз закрыт полностью не дольше %.2f с (моргание %.2f с)"):format(
			longest,
			L.BlinkTime
		)
	)
	check(
		alone == 0,
		("веко ниже половины глаза без моргания: кадров %d"):format(alone)
	)

	-- жест поимки: живость выключили в любой миг — начатое моргание догорает за Fade, новое не начинается
	local rose, late, cuts = 0, 0, 0
	for cut = 1, 600 do
		local life = CreatureLife.New(id, rig, 77)
		local lid = { motor = { Transform = CFrame.identity }, part = { Transparency = 1 } }
		life.eyes[1].lids.Lid = { motor = lid.motor, part = lid.part, slide = Vector3.new(0, 1, 0) }
		local start = 1734790000 + cut * 1.37
		local was = 0
		for f = 1, 72 do
			local on = f <= 24
			CreatureLife.Step(life, start + f / 60, 1 / 60, on, on, {}, 1)
			local closed = if lid.part.Transparency == 0 then 1 - lid.motor.Transform.Position.Y else 0
			if not on and closed > was + 1e-3 then
				rose += 1
			end
			if f > 24 + math.ceil(L.Fade * 60) + 1 and closed > 0 then
				late += 1
			end
			was = closed
		end
		cuts += 1
	end
	check(
		rose == 0 and late == 0,
		("в жесте не моргает: из %d жестов глаз начал закрываться в %d кадрах, закрыт позже %.2f с в %d"):format(
			cuts,
			rose,
			L.Fade,
			late
		)
	)

	-- в руках: сопротивление как у остальных видов, поверх — дыхание
	do
		local gait = CreatureAnim.NewGait(7)
		local plain, out = {}, {}
		local lo, hi, turn = math.huge, -math.huge, 0
		local face = if rig.Parts.Head then "Head" else "Body" -- у Светошара головы нет
		for _ = 1, 240 do
			CreatureAnim.StepGait(gait, rig, "Held", false, 0, 1 / 60)
			CreatureAnim.Transforms(rig, 7, 0, "Held", false, out, gait)
			for name, cf in out do
				plain[name] = cf
			end
			CreatureAnim.Breathe(rig, gait, out)
			if gait.weight.struggle >= 1 then
				local add = (plain.Body:Inverse() * out.Body).Position.Y
				lo, hi = math.min(lo, add), math.max(hi, add)
				local _, ang = out[face]:ToAxisAngle()
				turn = math.max(turn, math.deg(math.abs(ang)))
			end
		end
		local rise = (hi - lo) / rig.Size.Y
		check(
			turn > 5 and rise >= 0.01 and rise <= 0.0201,
			("в руках: вырывается (%s до %.0f°), дыхание поверх %.2f %% роста"):format(
				face,
				turn,
				rise * 100
			)
		)
	end

	-- веки (у вида с огоньками их нет)
	check(rig.Lids ~= nil or glow ~= nil, "глаз закрывается: веки или огоньки")
	local json = rig.Lids and serde.decode("json", fs.readFile(("assets/models/monsters/d107/%s_Lids.json"):format(id)))
	for _, face in if rig.Lids then { id, id .. "Stern" } else {} do
		local tris, ok, count = 0, true, 0
		for name, spec in rig.Lids do
			local r = json.faces[face][name]
			local box = if face == id then spec else spec.stern
			count += 1
			tris += r.tris
			ok = ok and ItemModels.Creatures[face][name] ~= nil and rig.Parts[spec.part] ~= nil
			ok = ok and (box.size - Vector3.new(r.size[1], r.size[2], r.size[3])).Magnitude < 2e-3
		end
		check(
			ok and count >= 2 and tris <= LID_TRIS,
			("%s: век %d, треугольников %d (≤ %d)"):format(face, count, tris, LID_TRIS)
		)
		-- сборка с подставными мешами
		local parts = {}
		for name in ItemModels.Creatures[face] do
			parts[name] = Instance.new("MeshPart")
		end
		local root = Instance.new("Part")
		root.Size = rig.Size * 2
		ItemFactory.BuildCreature(root, rig, parts, 2, face ~= id)
		local good, n = true, 0
		for name, spec in rig.Lids do
			local lid = root:FindFirstChild(name)
			local motor = lid and lid:FindFirstChild(name)
			local box = if face == id then spec else spec.stern
			good = good and motor ~= nil and lid.Transparency == 1 and lid:GetAttribute("GlassTransparency") == 1
			good = good and (lid:GetAttribute("Slide") - box.slide).Magnitude < 1e-4
			if motor then
				n += 1
				local want = motor.Part0.CFrame * motor.C0 * motor.C1:Inverse()
				good = good and (want.Position - lid.CFrame.Position).Magnitude < 1e-3
				-- веко — на своём месте: от точки вращения части с глазом, лицо модели — к −Z корня
				local on = rig.Parts[spec.part]
				local place = (on.pivot + box.center - rig.Center) * 2
				local at = root.CFrame:PointToObjectSpace(lid.CFrame.Position)
				place = Vector3.new(-place.X, at.Y, -place.Z)
				good = good and (at - place).Magnitude < 0.05
			end
		end
		check(
			good and n == count,
			face
				.. ": сборка — суставы век сходятся, открытые не видны, сдвиг своего лица"
		)
	end

	-- дыхание и стопы
	local clip = BossClips.Get(rig, "idle")
	local slip, sink = 0, 0
	local height = {}
	local first = {}
	local rest = math.huge
	for _, name in rig.Order do
		if name:match("^Foot") then
			local s = rig.Parts[name]
			rest = math.min(rest, s.pivot.Y + s.center.Y - s.size.Y / 2)
		end
	end
	for f = 1, clip.count do
		local world = {}
		for _, name in rig.Order do
			local s = rig.Parts[name]
			local up = s.parent and rig.Parts[s.parent]
			local base = if up then world[s.parent] * CFrame.new(s.pivot - up.pivot) else CFrame.new(s.pivot)
			world[name] = base * clip.frames[f][name]
			if name == "Body" then
				table.insert(height, world[name].Position.Y)
			elseif name:match("^Foot") then
				for _, x in { -0.5, 0.5 } do
					for _, z in { -0.5, 0.5 } do
						local p = world[name]:PointToWorldSpace(
							s.center + Vector3.new(x * s.size.X, -s.size.Y / 2, z * s.size.Z)
						)
						local key = name .. x .. z
						first[key] = first[key] or p
						local d = p - first[key]
						slip = math.max(slip, math.sqrt(d.X * d.X + d.Z * d.Z))
						sink = math.max(sink, rest - p.Y)
					end
				end
			end
		end
	end
	-- размах корпуса волной раз в цикл: у парящих поверх неё — своё покачивание, его в дыхание не считаем
	local a, b = 0, 0
	for f, y in height do
		local w = 2 * math.pi * f / #height
		a, b = a + y * math.cos(w), b + y * math.sin(w)
	end
	local rise = 4 * math.sqrt(a * a + b * b) / #height / rig.Size.Y
	local floats = FLOATS[id]
	check(
		rise >= 0.01 and rise <= (floats or 0.02),
		("дыхание: корпус %.2f %% роста%s"):format(
			rise * 100,
			if floats then " (вместе с покачиванием)" else ""
		)
	)
	check(clip.duration >= 2.5 and clip.duration <= 4, ("цикл дыхания %.1f с"):format(clip.duration))
	check(
		slip <= SLIP and sink <= SINK,
		("стопы: сдвиг %.3f, ниже покоя %.3f стада"):format(slip, sink)
	)
end

print("· кто живой")
do
	local cam = CFrame.new(0, 10, 0) -- смотрит в −z
	local view = InView.From(cam, 70, 16 / 9)
	local size = Vector3.new(20, 30, 40)
	local tan = math.tan(math.rad(35))
	local far = InView.Share(view, Vector3.new(0, 10, -400), size)
	check(math.abs(far - 40 / (800 * tan)) < 1e-3, ("доля высоты экрана: %.1f %%"):format(far * 100))
	-- край кадра на 400 стадах: по ширине 400 × tan × 16/9, с запасом 25 % с каждой стороны — в полтора раза дальше
	local edge = 400 * tan * 16 / 9
	local radius = size.Magnitude / 2
	check(
		InView.Share(view, Vector3.new(edge * 1.45, 10, -400), size) ~= nil,
		"в запасе кадра — живой"
	)
	check(
		InView.Share(view, Vector3.new(edge * 1.5 + radius * 0.9, 10, -400), size) ~= nil,
		"середина за кадром, край в кадре — живой"
	)
	check(
		InView.Share(view, Vector3.new(edge * 1.5 + radius * 2.5, 10, -400), size) == nil,
		"вне кадра — нет"
	)
	check(InView.Share(view, Vector3.new(0, 10, 200), size) == nil, "за спиной далеко — нет")
	check(
		InView.Share(view, Vector3.new(0, 10, 79), size) ~= nil,
		"за спиной ближе двух размеров — живой"
	)
	for _, case in
		{
			{ 60, 0.3, 60 },
			{ 60, 0.1, 30 },
			{ 60, 0.01, 20 },
			{ 30, 0.3, 30 },
			{ 30, 0.01, 15 },
			{ 25, 0.01, 15 },
			{ 144, 0.3, 60 },
		}
	do
		local fps, share, want = case[1], case[2], case[3]
		local worst, slowest, exact = math.huge, 0, true
		for seed = 1, 40 do
			local clock, total, count, gap = InView.Clock(seed), 0, 0, 0
			for f = 1, fps * 10 do
				gap += 1 / fps
				local passed = InView.Due(clock, 1 / fps, share)
				if passed then
					exact = exact and math.abs(passed - gap) < 1e-6
					slowest = math.max(slowest, if f > fps then gap else 0)
					total += passed
					count += 1
					gap = 0
				end
			end
			worst = math.min(worst, count / 10)
		end
		check(
			worst >= want * 0.97 and slowest <= 1 / math.min(15, fps) + 1e-3 and exact,
			("%d к/с, доля %.2f: %.1f раз/с (нужно %d), самый долгий перерыв %.0f мс"):format(
				fps,
				share,
				worst,
				want,
				slowest * 1000
			)
		)
	end
	-- сколько монстров обновляется в одном кадре: мелкие не все сразу
	local clocks, most = {}, 0
	for i = 1, 120 do
		clocks[i] = InView.Clock(i * 7919)
	end
	for f = 1, 240 do
		local n = 0
		for _, clock in clocks do
			n += if InView.Due(clock, 1 / 60, 0.02) then 1 else 0
		end
		most = if f > 10 then math.max(most, n) else most
	end
	check(most <= 60, ("120 мелких: в одном кадре не больше %d"):format(most))

	-- моргание при 20 и 15 обновлениях в секунду: глаз закрывается, а вне кадра — открыт
	local id = "Z4SporeWolf"
	local rig = CreatureRigs[id]
	for _, rate in { 20, 15 } do
		local shallow, blinks, stuck = 1, 0, 0
		for seed = 1, 60 do
			local life = CreatureLife.New(id, rig, seed)
			local lid = { motor = { Transform = CFrame.identity }, part = { Transparency = 1 } }
			life.eyes[1].lids.Lid = { motor = lid.motor, part = lid.part, slide = Vector3.new(0, 1, 0) }
			local deepest, whole = 0, false
			for f = 1, rate * 30 do
				CreatureLife.Step(life, 1734790000 + f / rate, 1 / rate, true, false, {}, 1)
				local closed = if lid.part.Transparency == 0 then 1 - lid.motor.Transform.Position.Y else 0
				if closed == 0 and deepest > 0 then
					shallow, blinks, deepest = math.min(shallow, deepest), blinks + 1, 0
				end
				-- первую секунду сила моргания только растёт; моргание, начатое в ней, не считается
				whole = whole or (f > rate and closed == 0)
				deepest = if whole then math.max(deepest, closed) else 0
			end
			CreatureLife.Open(life)
			stuck += if lid.part.Transparency == 1 and life.blink == 0 then 0 else 1
		end
		check(
			shallow >= 0.7 and stuck == 0,
			("%d раз/с: из %d морганий самое мелкое закрывает %.0f %%; вне кадра глаза открыты"):format(
				rate,
				blinks,
				shallow * 100
			)
		)
	end
end

print("· завеса")
do
	local id = "Z4SporeWolf"
	-- сам Controllers/CreatureController с подставным миром: одна капсула в руках перед камерой
	local at, step = 1734790000, nil
	local camera = { CFrame = CFrame.new(), FieldOfView = 70, ViewportSize = { X = 1920, Y = 1080 } }
	local signal = {
		Connect = function()
			return { Disconnect = function() end }
		end,
	}
	local lids, motors = {}, {}
	for name in CreatureRigs[id].Lids do
		local lid = {
			Transparency = 1,
			GetAttribute = function()
				return nil
			end,
			FindFirstAncestor = function()
				return nil -- не в шаре «Hatch» (D130)
			end,
		}
		table.insert(lids, lid)
		table.insert(motors, {
			Name = name,
			Part1 = lid,
			Transform = CFrame.identity,
			IsA = function(_, class)
				return class == "Motor6D"
			end,
			FindFirstAncestor = function()
				return nil
			end,
		})
	end
	local attributes = { ItemId = id, ItemUid = "check", Veiled = true }
	local root = {
		Position = Vector3.new(0, 0, -20),
		Size = Vector3.new(4, 5, 8),
		Anchored = false,
		DescendantAdded = signal,
		IsA = function(_, class)
			return class == "BasePart"
		end,
		IsDescendantOf = function()
			return true
		end,
		GetDescendants = function()
			return motors
		end,
		GetAttribute = function(_, name)
			return attributes[name]
		end,
		GetAttributeChangedSignal = function()
			return signal
		end,
	}
	local services = {
		ReplicatedStorage = Env.services.ReplicatedStorage,
		Players = {
			LocalPlayer = {
				GetAttribute = function()
					return nil
				end,
			},
		},
		RunService = {
			IsStudio = function()
				return false
			end,
			PreSimulation = {
				Connect = function(_, fn)
					step = fn
				end,
			},
		},
	}
	Env.Require("ReplicatedStorage.Shared.GameTime").Now = function()
		return at
	end
	local file = "src/client/Controllers/CreatureController.luau"
	local controller = luau.load(fs.readFile(file), {
		debugName = file,
		environment = setmetatable({
			CFrame = CFrame,
			Vector3 = Vector3,
			Instance = Instance,
			Enum = Env.roblox.Enum,
			task = task,
			script = Env.services.StarterPlayer.StarterPlayerScripts.Client.Controllers.CreatureController,
			game = {
				GetService = function(_, name)
					return services[name]
				end,
			},
			workspace = {
				CurrentCamera = camera,
				DescendantAdded = signal,
				GetDescendants = function()
					return { root }
				end,
				GetServerTimeNow = function()
					return at
				end,
				GetAttribute = function()
					return nil
				end,
			},
			require = function(target)
				return Env.Require(tostring(target))
			end,
		}, { __index = _G }),
	})()
	controller.Init()
	-- кадров из seconds, в которых видно хоть одно веко
	local function shown(seconds: number): number
		local n = 0
		for _ = 1, seconds * 60 do
			at += 1 / 60
			step(1 / 60)
			local seen = false
			for _, lid in lids do
				seen = seen or lid.Transparency < 1
			end
			n += if seen then 1 else 0
		end
		return n
	end
	check(
		#lids >= 2 and shown(60) == 0,
		"минута под завесой: век не видно ни в одном кадре"
	)
	attributes.Veiled = nil
	local open = shown(60)
	-- за минуту — около 15 морганий по 0.15 с
	check(
		open > 60 and open < 400,
		("завеса снята: моргает, веки видны в %d кадрах из 3600"):format(open)
	)
	-- завеса посреди моргания (в игре она стоит с рождения капсулы): глаза открываются сразу
	local cut = 0
	while shown(1 / 60) == 0 and cut < 3600 do
		cut += 1
	end
	attributes.Veiled = true
	check(
		cut < 3600 and shown(1 / 60) == 0,
		"завеса посреди моргания — веко не застряло"
	)
end

print("· поза и масштаб")
do
	local worst, parts, moved = 0, 0, 0
	for id, rig in CreatureRigs do
		if rig.Clips then
			local gait, plain = CreatureAnim.NewGait(11), CreatureAnim.NewGait(11)
			gait.scale = 2.7
			local a, b = {}, {}
			parts += #rig.Order
			moved += #BossClips.Get(rig, "idle").moved
			for f, mode in { "Calm", "Wander", "Held", "Calm", "Flee", "Catch" } do
				for _ = 1, 9 do -- 0.45 с на режим: и смешение клипов, и чистый клип
					for _, g in { gait, plain } do
						CreatureAnim.StepGait(g, rig, mode, f % 2 == 0, 20, 0.05)
					end
					CreatureAnim.Transforms(rig, 11, 0, mode, true, a, gait)
					CreatureAnim.Transforms(rig, 11, 0, mode, true, b, plain)
					for _, name in rig.Order do
						worst = math.max(worst, (a[name].Position - b[name].Position * 2.7).Magnitude)
						worst = math.max(worst, (a[name].LookVector - b[name].LookVector).Magnitude)
					end
				end
			end
		end
	end
	check(
		worst < 1e-4,
		("поза та же, что при умножении у всех частей (расхождение %.6f); в покое сдвиг у %d частей из %d"):format(
			worst,
			moved,
			parts
		)
	)
end

print(("Живые монстры: проверок %d, ошибок %d"):format(passed, failed))
if failed > 0 then
	process.exit(1)
end
