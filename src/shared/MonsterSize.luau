--!strict
-- Рост и лицо нового монстра зоны по редкости особи (D100, D108, D110): спокойное лицо — Обычный и Редкий, суровое —
-- Эпический и Легендарный (у Легендарного — золото); рост — GameConfig.MonsterSize.Height по всей высоте модели, а если
-- при нём монстр шире MaxWidth — уменьшается целиком. Действует только на виды с полем stage (Config/Items): прежние
-- монстры стоят в своём размере и с одним лицом. Сервер и клиент считают одинаково.
--   Has(itemId)               — новый ли это вид;
--   Face(itemId, rarity)      — имя модели лица: части — ItemModels.Creatures, карты — Server/Looks;
--   Scale / Size              — множитель к размеру модели в Config/Items и готовый размер; onRoof — рост на крыше
--                               (GameConfig.MonsterSize.Roof: Легендарный в руках 6.5, на крыше 12, D110);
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

function MonsterSize.Scale(itemId: string, rarity: any, onRoof: boolean?): number
	if not MonsterSize.Has(itemId) then
		return 1
	end
	local size, key = Items[itemId].size, keyOf(itemId, rarity)
	local height = (onRoof and S.Roof[key]) or S.Height[key]
	return math.min(height / size.Y, S.MaxWidth / math.max(size.X, size.Z))
end

function MonsterSize.Size(itemId: string, rarity: any, onRoof: boolean?): Vector3
	return Items[itemId].size * MonsterSize.Scale(itemId, rarity, onRoof)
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
