--!strict
-- Числа эффектов боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, разделы 4–6). Движения, камера и время ударов — в клипе
-- (Shared/BossFightClip), здесь только вид. Точки — {вправо, вперёд, вверх} от ступней игрока при старте, стадов; T — секунды боя.
-- Картинки: старые — ID из CaptureVfx и BossAura; новые, пока не загружены, — файлы Studio (scripts/install-textures.ps1), после
-- загрузки Uploaded = true (тогда локальных адресов быть не должно — scripts/lune/check_boss_fight.luau).
-- Ни от чего не зависит.

local LOCAL = "rbxasset://textures/snatch/"

local Fx = {}

Fx.Uploaded = false
Fx.Textures = {
	Beam = "rbxassetid://139841870542960",
	Swirl = "rbxassetid://88941698650631",
	Spark = "rbxassetid://80397404562262",
	Shock = "rbxassetid://115175338975619",
	Dust = "rbxassetid://125462338350413",
	Glow = "rbxassetid://134301170682817",
	Speed = "rbxassetid://100470853823079",
	Glint = "rbxassetid://120168736017643",
	Streak = "rbxassetid://109734776877204",
	Star = "rbxassetid://79866710951291",
	Smoke = "rbxassetid://88251907710058",
	Aura = "rbxassetid://95333945330440",
	-- новые
	Vortex = LOCAL .. "new_voronka.png",
	Clouds = LOCAL .. "new_oblaka.png",
	Rain = LOCAL .. "new_dozhd.png",
	Cracks = LOCAL .. "new_treshchiny.png",
	Flame = LOCAL .. "new_yazyk_4x4.png",
	InkRush = LOCAL .. "new_mazki_k_centru.png",
	InkBurst = LOCAL .. "new_vzryv_kraski.png",
	InkDots = LOCAL .. "new_rastr.png",
	InkBolts = LOCAL .. "new_molnii.png",
	InkMarks = LOCAL .. "new_tush.png",
	InkBlot = LOCAL .. "new_klyaksa.png",
	InkHole = LOCAL .. "new_dyra.png",
} :: { [string]: string }

-- Перекраски пса в комиксе: рисунок → карты тела и головы.
Fx.Comic = {
	{ Body = LOCAL .. "Boss1_DogBody_1_zamah.png", Head = LOCAL .. "Boss1_DogHead_1_zamah.png" },
	{ Body = LOCAL .. "Boss1_DogBody_2_kasanie.png", Head = LOCAL .. "Boss1_DogHead_2_kasanie.png" },
	{ Body = LOCAL .. "Boss1_DogBody_3_otdacha.png", Head = LOCAL .. "Boss1_DogHead_3_otdacha.png" },
}

-- Запасы: сколько карточек с каждой картинкой, кубиков и частиц живёт сразу (полная и лёгкая версия).
Fx.Pool = {
	Cards = { Glow = 44, Streak = 96, Shock = 16, Spark = 14, Cracks = 12, Aura = 8, Glint = 6, Swirl = 4 },
	CardsLow = { Glow = 18, Streak = 40, Shock = 8, Spark = 6, Cracks = 6, Aura = 4, Glint = 3, Swirl = 2 },
	Cubes = 150,
	CubesLow = 60,
	Gain = 1, -- общий множитель яркости карточек
}

return Fx
