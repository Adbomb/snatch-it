-- Настройки игрока (D80): переключатели окна «Настройки» — Music, Sounds, LessFlashes, LessShake. Клиент просит
-- поставить одну настройку (Remotes SettingsAction: ключ, значение); сервер проверяет частоту
-- (GameConfig.RateLimits.Settings), ключ (только из ProfileTemplate.Settings) и тип значения (boolean), пишет профиль (DataService.SetSetting) и отвечает
-- атрибутами игрока с теми же именами — по ним клиент включает музыку, звуки и CaptureGrade.SetComfort. При входе
-- (PlayerSession.Join) атрибуты ставит Sync из профиля.
-- Зависит от DataService, Config/ProfileTemplate, GameConfig, Remotes, Util/RateLimiter, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local ProfileTemplate = require(ReplicatedStorage.Shared.Config.ProfileTemplate)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local Log = require(Server.Util.Log)
local RateLimiter = require(Server.Util.RateLimiter)

local limiter = RateLimiter.new(GameConfig.RateLimits.Settings)

local SettingsService = {}

-- Атрибуты игрока по профилю (вход и после каждой записи). false — профиль не загружен.
function SettingsService.Sync(player: any): boolean
	local settings = DataService.Settings(player)
	if not settings then
		return false
	end
	for key in ProfileTemplate.Settings do
		player:SetAttribute(key, settings[key])
	end
	return true
end

-- Просьба клиента: поставить настройку key в value. true — записано (атрибуты обновлены).
local function onAction(player: any, key: any, value: any): boolean
	if not limiter:Allow(player) then
		return false
	end
	if type(key) ~= "string" or ProfileTemplate.Settings[key] == nil or type(value) ~= "boolean" then
		Log.Warn(
			"SettingsService",
			("%s: настройка %s = %s отклонена"):format(
				tostring(player.Name),
				tostring(key),
				tostring(value)
			)
		)
		return false
	end
	if not DataService.SetSetting(player, key, value) then
		return false
	end
	SettingsService.Sync(player)
	DataService.RequestSave(player)
	return true
end

function SettingsService.Init()
	Remotes.Get(Remotes.Names.SettingsAction).OnServerEvent:Connect(onAction)
end

-- Для серверных тестов.
SettingsService.Handlers = {
	Action = onAction,
}

return SettingsService
