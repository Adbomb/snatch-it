-- Звуки эффектов у игрока — все в одной SoundGroup «Sounds»: гантель, новый уровень, показ, Ловибум, пушка, поимка,
-- постановка, шаги и прыжок своего персонажа. Строка «Sounds» окна «Настройки» выключает их разом: громкость группы 0.
-- Музыка — в своей группе (MusicController), выключатель её не трогает.
--   Group()             — группа: в неё — SoundGroup звука или вложенная группа (громкости перемножаются, эффекты и
--                         приглушение вложенной — свои: «Показ» и «Показ: акценты» у ThrowController);
--   New(id, volume?)    — звук на весь экран (без места в мире) в этой группе;
--   PlayOnce(id, volume?) — сыграть один раз и убрать; пустой id — тишина;
--   OwnSteps(player)    — шаги, прыжок и прочие звуки Roblox у персонажа игрока — в эту же группу;
--   SetEnabled(on), IsEnabled() — вкл. или выкл.
-- Ни от чего не зависит.

local Debris = game:GetService("Debris")
local SoundService = game:GetService("SoundService")

local LIFETIME = 10 -- с: через столько разовый звук убирается
local ROOT_WAIT = 10 -- с: сколько ждать корень нового персонажа

local SoundBus = {}

local group: SoundGroup? = nil

function SoundBus.Group(): SoundGroup
	if not group then
		local g = Instance.new("SoundGroup")
		g.Name = "Sounds"
		g.Volume = 1
		g.Parent = SoundService
		group = g
	end
	return group :: SoundGroup
end

function SoundBus.New(id: string, volume: number?): Sound
	local s = Instance.new("Sound")
	s.SoundId = id
	if volume then
		s.Volume = volume
	end
	s.SoundGroup = SoundBus.Group()
	s.Parent = SoundService
	return s
end

function SoundBus.PlayOnce(id: string, volume: number?)
	if id == "" then
		return
	end
	local s = SoundBus.New(id, volume)
	s:Play()
	Debris:AddItem(s, LIFETIME)
end

-- Скрипт Roblox (RbxCharacterSounds) кладёт эти звуки в корень персонажа чуть позже его появления и заново при каждом
-- возрождении.
function SoundBus.OwnSteps(player: Player)
	local function take(character: Model)
		local root = character:WaitForChild("HumanoidRootPart", ROOT_WAIT)
		if not root then
			return
		end
		local function own(object: Instance)
			if object:IsA("Sound") and not object.SoundGroup then
				object.SoundGroup = SoundBus.Group()
			end
		end
		root.ChildAdded:Connect(own)
		for _, child in root:GetChildren() do
			own(child)
		end
	end
	player.CharacterAdded:Connect(take)
	if player.Character then
		task.spawn(take, player.Character)
	end
end

function SoundBus.SetEnabled(on: boolean)
	SoundBus.Group().Volume = if on then 1 else 0
end

function SoundBus.IsEnabled(): boolean
	return SoundBus.Group().Volume > 0
end

return SoundBus
