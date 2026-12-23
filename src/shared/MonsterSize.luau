--!strict
-- Рост и лицо нового монстра зоны по редкости особи (D100, D108, D110, D111): спокойное лицо — Обычный и Редкий,
-- суровое — Эпический и Легендарный (у Легендарного — золото); рост — GameConfig.MonsterSize.Height по всей высоте
-- модели и зависит от места: в руках (Hand) — не выше HandMax своей редкости, на постаменте двора (Pedestal) — свой, на крыше (Roof) —
-- свой, но не шире и не глубже места (RoofWidth, RoofDepth). В руках монстр шире HandWidth, на постаменте — шире MaxWidth
-- уменьшается целиком. Действует только на виды с полем stage
-- (Config/Items): прежние монстры стоят в своём размере и с одним лицом. В проходе под пандусом и в хранилище (Vault,
-- D112) ноша любого вида — не выше VaultHeight и не шире VaultWidth, но не больше, чем в руках. Сервер и клиент считают одинаково.
--   Has(itemId)               — новый ли это вид;
--   Face(itemId, rarity)      — имя модели лица: части — ItemModels.Creatures, карты — Server/Looks;
--   Scale / Size              — множитель к размеру модели в Config/Items и готовый размер для места (пусто — Hand);
--   Fit(size, rarity, place)  — тот же множитель по размеру модели (виды, которых ещё нет в Config/Items);
--   Preview(itemId, rarity)   — имя копии в ReplicatedStorage.ItemPreviews (своя на каждое лицо и на золото);
--   Pedestal(itemId, rarity)  — можно ли поставить особь на постамент двора (Легендарный — только на крыше, D108 п. 4).
-- Зависит от Config/GameConfig, Config/Items, Config/Rarities.

local Config = script.Parent.Config
local GameConfig = require(Config.GameConfig)
local Items = require(Config.Items)
local Rarities = require(Config.Rarities)

local S = GameConfig.MonsterSize
local STERN = "Stern" -- суффикс сурового лица (assets/models/monsters/d107, Looks)
local GOLD = "_Gold" -- золотые карты (Looks)

local MonsterSize = {}

export type Place = "Hand" | "Pedestal" | "Roof" | "Vault"

-- Редкость особи: своя, пусто — вида (как в подписи предмета).
local function keyOf(itemId: string, rarity: any): string
	local def = Items[itemId]
	return Rarities.Normalize(rarity or (def and def.rarity))
end

function MonsterSize.Has(itemId: string?): boolean
	local def: any = if itemId then Items[itemId] else nil
	return def ~= nil and def.stage ~= nil
end

function MonsterSize.Face(itemId: string, rarity: any): string
	if not MonsterSize.Has(itemId) then
		return itemId
	end
	return if S.Stern[keyOf(itemId, rarity)] then itemId .. STERN else itemId
end

-- Множитель, с которым ноша размером size помещается в проход и хранилище (не больше 1).
local function vaultFit(size: Vector3): number
	return math.min(1, S.VaultHeight / size.Y, S.VaultWidth / math.max(size.X, size.Z))
end

function MonsterSize.Fit(size: Vector3, rarity: string, place: Place?): number
	if place == "Vault" then
		local hand = MonsterSize.Fit(size, rarity, "Hand")
		return hand * vaultFit(size * hand)
	end
	local height = S.Height[rarity]
	if place == "Roof" then
		return math.min(height / size.Y, S.RoofWidth / size.X, S.RoofDepth / size.Z)
	end
	if place ~= "Pedestal" then
		height = math.min(height, S.HandMax[rarity])
	end
	local width = if place == "Pedestal" then S.MaxWidth else S.HandWidth
	return math.min(height / size.Y, width / math.max(size.X, size.Z))
end

function MonsterSize.Scale(itemId: string, rarity: any, place: Place?): number
	if not MonsterSize.Has(itemId) then
		local def = Items[itemId]
		return if place == "Vault" and def then vaultFit(def.size) else 1
	end
	return MonsterSize.Fit(Items[itemId].size, keyOf(itemId, rarity), place)
end

function MonsterSize.Size(itemId: string, rarity: any, place: Place?): Vector3
	return Items[itemId].size * MonsterSize.Scale(itemId, rarity, place)
end

function MonsterSize.Preview(itemId: string, rarity: any): string
	local face = MonsterSize.Face(itemId, rarity)
	local gold = MonsterSize.Has(itemId) and keyOf(itemId, rarity) == "Legendary"
	return if gold then face .. GOLD else face
end

function MonsterSize.Pedestal(itemId: string, rarity: any): boolean
	return not (MonsterSize.Has(itemId) and S.RoofOnly[keyOf(itemId, rarity)])
end

return MonsterSize
