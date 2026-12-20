-- Болванка крыши музея (D112 п. 5) — только для приёмки в Studio: команда DevTools «RoofDraft <участок 1…5> [биом
-- босса] [id1 id2 id3 id4]» ставит на музей площадки с выступом, босса ростом до 25 и четырёх Легендарных; «RoofDraft
-- <участок> off» убирает. Настоящую крышу, профиль и реестр не меняет: верх прежней крыши (RoofStone, RoofGold,
-- парапеты, подиум босса) только прячется. Числа площадок и правило роста — здесь (Roof), после «ок» дизайнера они
-- переедут в Config/MuseumLayoutB; таблицу ростов считает scripts/lune/roof_heights.luau по ним же.
-- Зависит от BossService, PlotService, Util/ItemFactory, Util/RoofDraftRules, Shared/MonsterSize, Config/MuseumLayoutB.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Server = ServerScriptService.Server
local Items = require(ReplicatedStorage.Shared.Config.Items)
local MuseumLayoutB = require(ReplicatedStorage.Shared.Config.MuseumLayoutB)
local BossService = require(Server.Services.BossService)
local PlotService = require(Server.Services.PlotService)
local ItemFactory = require(Server.Util.ItemFactory)
local Rules = require(Server.Util.RoofDraftRules)

local NAME = "RoofDraft"
local HIDE = { RoofStone = true, RoofGold = true, Parapet = true, BossPodium = true }
local STONE = Color3.fromHex("D8BC8C")
local PAD = Color3.fromHex("EBDAB6")
local BRACKET = Color3.fromHex("BB966B")
local DEFAULT = { "Z8CloudWhale", "Z12GeodeBasilisk", "Z1DaisywingDragonfly", "Z3PagodaCeratops" }

local DevRoofDraft = {}

local function block(parent: Instance, origin: CFrame, lo: Vector3, hi: Vector3, color: Color3, name: string)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = hi - lo
	p.CFrame = origin * CFrame.new((lo + hi) / 2)
	p.Color = color
	p.Material = Enum.Material.Plastic
	p.MaterialVariant = "LegoSquaresSoft"
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
end

-- Прежний верх крыши: спрятать или вернуть.
local function hideOld(plot: Model, hidden: boolean)
	for _, d in plot:GetDescendants() do
		if d:IsA("BasePart") and HIDE[d.Name] then
			d.Transparency = if hidden then 1 else 0
			d.CanCollide = not hidden and d:IsA("Part")
		end
	end
	local boss = plot:FindFirstChild("RoofBoss")
	if boss and hidden then
		boss:Destroy()
	end
end

local function slabs(folder: Instance, origin: CFrame)
	for _, box in Rules.Slabs() do
		block(folder, origin, box.lo, box.hi, STONE, "Slab")
	end
	for _, box in Rules.Brackets() do
		block(folder, origin, box.lo, box.hi, BRACKET, "Bracket")
	end
	for _, place in Rules.Places do
		local half = Vector3.new(place.width / 2, 0, place.depth / 2)
		local at = Vector3.new(place.x, Rules.Top, place.z)
		block(folder, origin, at - half, at + half + Vector3.new(0, 0.15, 0), PAD, "Place")
	end
end

local function monster(folder: Instance, origin: CFrame, place: Rules.Place, itemId: string): string
	local def = Items[itemId]
	assert(def, "нет вида " .. itemId)
	local want = Rules.Scale(def.size, place, 22.5)
	local part = ItemFactory.Create(itemId, "Legendary", "Roof")
	ItemFactory.ScaleTo(part, want)
	part.Anchored = true
	part.CanCollide = false
	part.CFrame = origin * CFrame.new(place.x, Rules.Top + 0.15 + part.Size.Y / 2, place.z)
	part.Parent = folder
	return ("%s %.1f × %.1f × %.1f"):format(itemId, part.Size.X, part.Size.Y, part.Size.Z)
end

local function boss(folder: Instance, origin: CFrame, zone: number): string
	local source = BossService.Preview(zone)
	if not source then
		return "босса биома " .. zone .. " нет"
	end
	local model = source:Clone()
	local _, size = model:GetBoundingBox()
	local place = Rules.Boss
	model:ScaleTo(Rules.Scale(size, place, 25))
	local box, scaled = model:GetBoundingBox()
	local offset = model:GetPivot():ToObjectSpace(box)
	local at = CFrame.new(place.x, Rules.Top + 0.15 + scaled.Y / 2, place.z) * CFrame.Angles(0, math.pi, 0)
	model:PivotTo(origin * at * offset:Inverse())
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
		end
	end
	model.Parent = folder
	return ("%s %.1f × %.1f × %.1f"):format(model.Name, scaled.X, scaled.Y, scaled.Z)
end

function DevRoofDraft.Run(words: { string }): string
	local plot = PlotService.GetPlots()[tonumber(words[2]) or 0]
	if not plot then
		return "нет участка " .. tostring(words[2])
	end
	local old = plot.model:FindFirstChild(NAME)
	if old then
		old:Destroy()
	end
	if words[3] == "off" then
		hideOld(plot.model, false)
		return "болванка убрана"
	end
	hideOld(plot.model, true)
	local origin = plot.floorOrigin * CFrame.new(0, -MuseumLayoutB.Size.Floor, 0)
	local folder = Instance.new("Folder")
	folder.Name = NAME
	slabs(folder, origin)
	local out = { "частей болванки " .. #folder:GetChildren() }
	for i, place in Rules.Places do
		if i <= 4 then
			table.insert(out, monster(folder, origin, place, words[3 + i] or DEFAULT[i]))
		end
	end
	table.insert(out, boss(folder, origin, tonumber(words[3]) or 5))
	folder.Parent = plot.model
	return table.concat(out, "; ")
end

return DevRoofDraft
