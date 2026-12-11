-- Путь Ловибума при броске вдаль (D75) — перенесён в Shared/FlightPath (D101 шаг 8: путь общий для сервера и клиента,
-- по нему сервер ведёт игрока из пушки). Модуль оставлен прежним именем для контроллеров клиента.
-- Зависит от Shared/FlightPath.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

return require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("FlightPath"))
