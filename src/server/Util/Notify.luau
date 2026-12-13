-- Короткие сообщения игроку («This isn't your museum», «Your hands are full»).
-- Отправляет текст и вид уведомления через RemoteEvent Notify. Текст — английская строка (клиент переводит её
-- AutoLocalize) или сообщение Loc.Msg со вставками (D105). Зависит от Shared/Remotes, Shared/Loc.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Loc = require(ReplicatedStorage.Shared.Loc)
local Remotes = require(ReplicatedStorage.Shared.Remotes)

local Notify = {}

-- kind — цвет уведомления на клиенте: "Info" (по умолчанию), "Stop" (отказ), "Go" (успех).
function Notify.Send(player: Player, text: Loc.Text, kind: string?)
	Remotes.FireClient(Remotes.Names.Notify, player, text, kind or "Info")
end

return Notify
