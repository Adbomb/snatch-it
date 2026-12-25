--!nocheck
-- Окна меню без Studio (Shared/StudUI/StudMotion, D127): CloseNow в одном кадре возвращает состояние «окна не было» —
-- размытие 0, угол камеры 70, спрятанные слои на месте, отложенных шагов закрытия нет, следующее открытие работает;
-- окон не открывали — ничего не меняется. Движок — подмена: свойства, твины и task.delay идут по своим часам.
-- Запуск: lune run scripts/lune/check_windows.luau

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")

local UDim2, Vector2 = roblox.UDim2, roblox.Vector2

local passed, failed = 0, 0
local function check(ok: boolean, text: string)
	if ok then
		passed += 1
	else
		failed += 1
	end
	print((if ok then "  ок   " else "  НЕТ  ") .. text)
end

-- ── подмена движка ──────────────────────────────────────────────────────────────────────────────────────────────────
local function signal()
	local list = {}
	return {
		Connect = function(_, fn)
			list[fn] = true
			return {
				Disconnect = function()
					list[fn] = nil
				end,
			}
		end,
		Fire = function(...)
			for fn in table.clone(list) do
				fn(...)
			end
		end,
	}
end

local writes = 0 -- сколько раз свойство стало другим
local function fake(class: string, props: { [string]: any }): any
	local values, children, changed = props, {}, signal()
	values.ClassName = class
	local object = {}
	local methods = {
		IsA = function(_, name)
			return name == class
		end,
		FindFirstChild = function(_, name)
			for _, child in children do
				if child.Name == name then
					return child
				end
			end
			return nil
		end,
		GetChildren = function()
			return children
		end,
		GetPropertyChangedSignal = function()
			return signal()
		end,
	}
	methods.WaitForChild = methods.FindFirstChild
	return setmetatable(object, {
		__index = function(_, key)
			if key == "Changed" then
				return changed
			elseif key == "Add" then
				return function(child)
					table.insert(children, child)
					child.Parent = object
					return child
				end
			end
			return methods[key] or values[key]
		end,
		__newindex = function(_, key, value)
			if values[key] ~= value then
				values[key] = value
				writes += 1
				changed.Fire(value)
			end
		end,
	})
end

local now = 0
local delayed, playing = {}, {}
local function mix(a: any, b: any, share: number): any
	if type(a) == "number" then
		return a + (b - a) * share
	end
	return a:Lerp(b, share)
end
-- Кадр за кадром до now + seconds: сперва твины, потом отложенные вызовы.
local function pass(seconds: number)
	local till = now + seconds
	while now < till - 1e-9 do
		now = math.min(now + 1 / 60, till)
		for tween in table.clone(playing) do
			tween.Step()
		end
		for _, item in table.clone(delayed) do
			if not item.done and now >= item.at - 1e-9 then
				item.done = true
				item.fn()
			end
		end
	end
end

local player = fake("Player", { CharacterAdded = signal() })
local screens = player.Add(fake("PlayerGui", { Name = "PlayerGui" }))
local camera = fake("Camera", { FieldOfView = 70, ViewportSize = Vector2.new(1050, 620) })
local lighting = fake("Lighting", {})
local core = { on = {} }
local services = {
	Players = { LocalPlayer = player },
	Lighting = lighting,
	RunService = {},
	UserInputService = { InputBegan = signal() },
	StarterGui = {
		GetCoreGuiEnabled = function(_, kind)
			return core.on[kind] ~= false
		end,
		SetCoreGuiEnabled = function(_, kind, on)
			core.on[kind] = on
		end,
	},
	TweenService = {
		Create = function(_, object, info, goal)
			local tween = {}
			local from, started = {}, 0
			function tween.Play()
				for key in goal do
					from[key] = object[key]
				end
				started = now
				playing[tween] = true
			end
			function tween.Step()
				local share = math.min((now - started) / info.time, 1)
				for key, value in goal do
					object[key] = mix(from[key], value, share)
				end
				if share >= 1 then
					playing[tween] = nil
				end
			end
			function tween.Cancel()
				playing[tween] = nil
			end
			return tween
		end,
	},
}
local world = {
	game = {
		GetService = function(_, name)
			return services[name]
		end,
	},
	workspace = { CurrentCamera = camera },
	Enum = roblox.Enum,
	UDim2 = UDim2,
	Vector2 = Vector2,
	Color3 = roblox.Color3,
	Instance = {
		new = function(class, parent)
			local made = fake(class, { Name = class })
			if parent then
				parent.Add(made)
			end
			if class == "BlurEffect" then
				lighting.Add(made)
			end
			return made
		end,
	},
	TweenInfo = {
		new = function(time)
			return { time = time }
		end,
	},
	task = {
		delay = function(seconds, fn)
			table.insert(delayed, { at = now + seconds, fn = fn })
		end,
		spawn = function(fn)
			fn()
		end,
	},
}
local Motion =
	luau.load(fs.readFile("src/shared/StudUI/StudMotion.luau"), { debugName = "StudMotion", environment = world })()

-- Слой, который окна прячут, и слой, который и до окна был выключен.
local hud = screens.Add(fake("ScreenGui", { Name = "MenuHud", Enabled = true }))
local throwHud = screens.Add(fake("ScreenGui", { Name = "ThrowHud", Enabled = false }))
local HOME = UDim2.new(0.5, 0, 0.5, 18)
local function window(name: string): any
	local gui = screens.Add(fake("ScreenGui", { Name = name, Enabled = false }))
	local frame = gui.Add(fake("Frame", { Name = "Fenetre", Position = HOME, Visible = true }))
	return Motion.Window(gui, frame, { Keep = { [name] = true } }), frame
end

local names = { "Magasin", "Inventaire", "MuseeNiveau", "Defense", "Reglages" }
local menus, frames = {}, {}
for i, name in names do
	menus[i], frames[i] = window(name)
end
local blur = lighting:FindFirstChild("Flou_Menu")

-- Как будто окна не было.
local function clean(i: number): boolean
	local open = false
	for _, menu in menus do
		open = open or menu.IsOpen
	end
	for _, on in core.on do
		open = open or not on
	end
	return not open
		and not frames[i].Visible
		and frames[i].Position == HOME
		and frames[i]:FindFirstChild("WindowScale").Scale == 1
		and blur.Size == 0
		and camera.FieldOfView == 70
		and hud.Enabled
		and not throwHud.Enabled
end

print("CloseNow: окон не открывали")
writes = 0
Motion.CloseNow()
check(writes == 0, "ни одно свойство не изменилось")
camera.FieldOfView = 64
Motion.CloseNow()
check(camera.FieldOfView == 64, "угол камеры не наш — не тронут")
camera.FieldOfView = 70

print("CloseNow: окно открыто")
for i, name in names do
	menus[i].Open()
	pass(1)
	check(
		blur.Size == 18 and camera.FieldOfView == 78 and not hud.Enabled and frames[i].Visible,
		name .. " — открылось: размытие, угол, слой спрятан"
	)
	Motion.CloseNow()
	check(clean(i), name .. " — в том же кадре всё на месте")
	hud.Enabled = false -- сцена броска прячет слои сразу после CloseNow
	camera.FieldOfView = 80
	pass(1)
	check(
		not hud.Enabled and camera.FieldOfView == 80 and blur.Size == 0,
		name .. " — посреди сцены ничего не вернулось"
	)
	writes = 0
	Motion.CloseNow() -- следующий выстрел
	check(writes == 0, name .. " — второй раз ничего не меняет")
	hud.Enabled = true
	camera.FieldOfView = 70
end

print("CloseNow: окно открывается или закрывается")
menus[1].Open()
pass(0.1)
Motion.CloseNow()
check(clean(1), "на середине открытия")
pass(1)
check(clean(1), "и через секунду")
for _, at in { 0.05, 0.2, 0.35 } do
	menus[2].Open()
	pass(1)
	menus[2].Close()
	pass(at)
	Motion.CloseNow()
	check(clean(2), ("через %.2f с после крестика"):format(at))
	hud.Enabled = false
	camera.FieldOfView = 80
	pass(1)
	check(not hud.Enabled and camera.FieldOfView == 80, "отложенные шаги сцену не трогают")
	hud.Enabled = true
	camera.FieldOfView = 70
end

print("CloseNow: одно окно сменило другое")
menus[3].Open()
pass(1)
menus[4].Open()
pass(0.1)
menus[1].CloseNow()
check(menus[4].IsOpen and not hud.Enabled and camera.FieldOfView > 70, "CloseNow чужого окна открытое не трогает")
Motion.CloseNow()
check(clean(3) and clean(4), "закрыты оба")
pass(1)
check(clean(3) and clean(4), "и через секунду")

print("После CloseNow")
menus[4].Open()
pass(1)
check(
	menus[4].IsOpen and frames[4].Visible and frames[4].Position == HOME and camera.FieldOfView == 78,
	"окно открывается снова"
)
check(math.abs(frames[4]:FindFirstChild("WindowScale").Scale - 1) < 1e-6, "в полный размер")
menus[4].Close()
pass(1)
check(blur.Size == 0 and camera.FieldOfView == 70 and hud.Enabled and not frames[4].Visible, "и закрывается как раньше")
menus[5].Destroy()
menus[5], frames[5] = window("Reglages")
menus[5].Open()
Motion.CloseNow()
check(clean(5), "пересобранное окно — тоже")

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
