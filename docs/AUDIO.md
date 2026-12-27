# Звуки игры — журнал и лицензия

Звуки показа броска (D75) — свои, сгенерированы ElevenLabs Sound Effects API (решение владельца 2026-11-29).
Тариф владельца — **Creator** (коммерческая лицензия на сгенерированное). Только инструментал и шумы, без имён
исполнителей в запросах. Файлы — `assets/audio/sfx/*.ogg` (выровнены: −18 dBFS RMS, пик ≤ −1 dBFS), все
варианты — `assets/audio/sfx_variants/`. Выбор варианта — по замерам (`scripts/audio/process_sfx.py`): длина,
начало без тишины, шов у петель; на слух — владелец. ID — в `Config/GameConfig.Sounds.Capture`.
Генерация: `scripts/audio/eleven_sfx.py` (ключ — переменная среды ELEVENLABS_API_KEY, нигде не хранится).

| Звук (ключ) | файл | вариант | запрос | дата | тариф | Asset ID |
|---|---|---|---|---|---|---|
| Throw | `assets/audio/sfx/Throw.ogg` | Throw_v1.mp3 | cartoon whoosh of a small ball thrown hard by hand, quick airy swoosh, punchy start, bright game sound effect (1.0 с) | 2026-11-29 | Creator | 98514840540910 |
| Flight (петля) | `assets/audio/sfx/Flight.ogg` | Flight_v4.mp3 | steady airy whistle of a small object flying fast through the air, smooth wind rush, no voice, seamless loop (3.0 с) | 2026-11-29 | Creator | 71815633409854 |
| Land | `assets/audio/sfx/Land.ogg` | Land_v1.mp3 | heavy cartoon thud of a ball landing hard on the ground with a short dusty puff and a tiny bounce, punchy game impact (1.2 с) | 2026-11-29 | Creator | 96251620594250 |
| Reveal | `assets/audio/sfx/Reveal.ogg` | Reveal_v1.mp3 | magical shimmering reveal sting, rising sparkly chimes and a soft whoosh, short bright game reward reveal (1.6 с) | 2026-11-29 | Creator | — (не используется — не загружен) |
| Beam (петля) | `assets/audio/sfx/Beam.ogg` | Beam_v2.mp3 | warm sci-fi tractor beam hum, pulsing energy beam pulling something, soft electric shimmer, seamless loop (2.0 с) | 2026-11-29 | Creator | 93576266639015 |
| Pop | `assets/audio/sfx/Pop.ogg` | Pop_v4.mp3 | cartoon suction whoosh ending in a loud cork pop as a creature is sucked into a small capsule, playful game sound (1.2 с) | 2026-11-29 | Creator | 111004450447331 |
| Wobble | `assets/audio/sfx/Wobble.ogg` | Wobble_v3.mp3 | small plastic toy capsule wobbling and rocking on the ground, soft rattle and thump, cute game sound (0.6 с) | 2026-11-29 | Creator | 73178639492832 |
| Click | `assets/audio/sfx/Click.ogg` | Click_v2.mp3 | satisfying mechanical latch click with a tiny bright sparkle chime, capsule locks shut, game sound (0.7 с) | 2026-11-29 | Creator | 130060304152882 |
| Roar | `assets/audio/sfx/Roar.ogg` | Roar_v1.mp3 | big friendly cartoon monster roar, comedic and playful, not scary, deep growl, game boss sound (2.0 с) | 2026-11-29 | Creator | 111963075761586 |
| Caught | `assets/audio/sfx/Caught.ogg` | Caught_v2.mp3 | triumphant short orchestral brass hit with cymbal and sparkle, victory sting for catching a boss, game (2.0 с) | 2026-11-29 | Creator | 118399231599809 |
| FanfareCommon | `assets/audio/sfx/FanfareCommon.ogg` | FanfareCommon_v4.mp3 | short cheerful pickup jingle with light bells and marimba, small game reward, instrumental (1.5 с) | 2026-11-29 | Creator | — (не используется — не загружен) |
| FanfareGold | `assets/audio/sfx/FanfareGold.ogg` | FanfareGold_v2.mp3 | bright golden fanfare with chimes and trumpets, rare item found, short game reward, instrumental (2.5 с) | 2026-11-29 | Creator | 99934664272152 |
| FanfareMythic | `assets/audio/sfx/FanfareMythic.ogg` | FanfareMythic_v1.mp3 | mystical shimmering fanfare with harp glissando, bells and soft synth pad, epic item found, instrumental (3.0 с) | 2026-11-29 | Creator | 138677740406887 |
| FanfareDiamond | `assets/audio/sfx/FanfareDiamond.ogg` | FanfareDiamond_v4.mp3 | huge sparkling crystal fanfare with full orchestra, chimes and a big cymbal swell, legendary jackpot reveal, instrumental (3.5 с) | 2026-11-29 | Creator | 140059215624926 |
| FanfareBoss | `assets/audio/sfx/FanfareBoss.ogg` | FanfareBoss_v1.mp3 | dramatic boss appearance sting with deep taiko drums, low brass and a rumble, cartoon game, instrumental (3.0 с) | 2026-11-29 | Creator | 120597073417188 |
| Crack | `assets/audio/sfx/Crack.ogg` | Crack_v3.mp3 | glowing energy capsule cracking under strain, sharp glassy crackle with a short electric fizz, game sound (0.8 с) | 2026-11-29 | Creator | 87416969047604 |
| Yank | `assets/audio/sfx/Yank.ogg` | Yank_v4.mp3 | quick strong tug whoosh, something yanked forward hard, short punchy swish, cartoon game sound (0.6 с) | 2026-11-29 | Creator | 105488869044053 |
| Tick | `assets/audio/sfx/Tick.ogg` | Tick_v4.mp3 | single dry low wooden tock, short muted percussion hit like a slow clock tick, deep body, very short, no reverb, suspense game sound (0.5 с) | 2026-11-29 | Creator | 101581398032234 |
| Riser | `assets/audio/sfx/Riser.ogg` | Riser_v2.mp3 | suspense build-up riser for a reveal: soft drum roll swelling under a rising bright synth tone, steady crescendo, ends abruptly with no tail, cartoon game reveal, instrumental (2.5 с) | 2026-11-29 | Creator | 116655459896534 |
| RevealHit | `assets/audio/sfx/RevealHit.ogg` | RevealHit_v4.mp3 | reward reveal impact: deep soft boom, quick rising sparkly chime arpeggio, then a punchy hit with a shimmering glittery tail that fades out, bright cartoon game, instrumental (2.0 с) | 2026-11-29 | Creator | 78271964618062 |
| LandChime | `assets/audio/sfx/LandChime.ogg` | LandChime_v4.mp3 | short bright sparkle chime cluster with a soft airy swish, magical twinkle transition, very short, game sound (0.5 с) | 2026-11-29 | Creator | 118101712105106 |
| Ambience (петля) | `assets/audio/sfx/Ambience.ogg` | Ambience_v2.mp3 | quiet open-air wind ambience, soft airy breeze with a faint high hiss, calm sunny savanna, no birds, no voices, seamless loop (4.0 с) | 2026-11-29 | Creator | 130770298173656 |
| ~~TrainPop~~ (снят 2026-12-24: щелчок и полсекунды шума; вместо него — «Гантель» ниже) | `assets/audio/sfx/TrainPop.ogg` | TrainPop_v1.mp3 | short bright bubbly pop click, pitched blip, very short and snappy, satisfying game tap (0.5 с) | 2026-11-29 | Creator | 75325620068296 |
| LevelUp | `assets/audio/sfx/LevelUp.ogg` | LevelUp_v2.mp3 | short bright level up ding, sparkling high bell chime, quick shimmer, game reward (0.7 с) | 2026-11-29 | Creator | 77164079651537 |
| Crack2 | `assets/audio/sfx/Crack2.ogg` | Crack2_v1.mp3 | glowing energy capsule cracking under strain, chunky glassy crunch with a short low thump, mid-range, no hiss, no high-pitched fizz, game sound (0.8 с) | 2026-11-29 | Creator | 79178539349196 |
| LandChime2 | `assets/audio/sfx/LandChime2.ogg` | LandChime2_v2.mp3 | soft bright magical landing chime, warm bell cluster in the mid-high register with a gentle airy swish, short, no harsh highs, game sound (0.6 с) | 2026-11-29 | Creator | 132752359166072 |
| Rumble | `assets/audio/sfx/Rumble.ogg` | Rumble_v4.mp3 | low ominous earth rumble swelling over three seconds, deep ground tremor building up tension before a giant monster arrives, cinematic, no music (3.0 с) | 2026-11-29 | Creator | 117242548546559 |
| Heartbeat | `assets/audio/sfx/Heartbeat.ogg` | Heartbeat_v4.mp3 | slow deep tense heartbeat, two heavy thumps, cinematic suspense, clean low end, no music (1.6 с) | 2026-11-29 | Creator | 97375922565472 |
| Skid | `assets/audio/sfx/Skid.ogg` | Skid_v4.mp3 | cartoon creature feet skidding and scraping hard on a stone floor, short gritty slide, game sound (0.6 с) | 2026-11-29 | Creator | 140036255708132 |
| Scratch | `assets/audio/sfx/Scratch.ogg` | Scratch_v1.mp3 | cartoon claws gripping and scratching a stone floor, short desperate scrape, game sound (0.6 с) | 2026-11-29 | Creator | 76252179013798 |
| BeamSnap | `assets/audio/sfx/BeamSnap.ogg` | BeamSnap_v1.mp3 | glowing energy tractor beam snapping apart, sharp electric zap with a crackle and a short whoosh, game sound (0.8 с) | 2026-11-29 | Creator | 89953403809596 |
| SubBoom | `assets/audio/sfx/SubBoom.ogg` | SubBoom_v1.mp3 | deep cinematic sub bass boom impact, short powerful low thud with a soft tail, no high frequencies (1.5 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Shimmer | `assets/audio/sfx/Shimmer.ogg` | Shimmer_v3.mp3 | bright magical sparkle shimmer tail, glittering chimes fading out, short, game reward (1.5 с) | 2026-11-29 | Creator | — (ждёт загрузки) |

## Громкость и пики до/после (обработка v2, `scripts/audio/process_sfx.py`)

LUFS по BS.1770 (K-взвешивание): разовые и фанфары — максимум кратковременной (окно 3 с, короче — весь звук), петли — интегральная. Пик — true peak (×4), потолок −1 dBTP. Шов петли — скачок сигнала на стыке конца и начала (0 — без щелчка).

| Звук | вариант | замер | цель, LUFS | до: LUFS / dBTP / шов / каналы | после: LUFS / dBTP / шов / каналы |
|---|---|---|---|---|---|
| Throw | Throw_v1.mp3 | макс. кратковр. | -14 | -14.3 / -1.6 / стерео | -14.3 / -1.1 / стерео |
| Flight | Flight_v4.mp3 | интегральная | -20 | -20.2 / -6.4 / 0.025 / стерео | -20.2 / -6.4 / 0.025 / стерео |
| Land | Land_v1.mp3 | макс. кратковр. | -12 | -13.8 / -1.1 / стерео | -12.2 / -1.0 / стерео |
| Reveal | Reveal_v1.mp3 | макс. кратковр. | -14 | -14.1 / -3.1 / стерео | -14.1 / -3.0 / стерео |
| Beam | Beam_v2.mp3 | интегральная | -20 | -20.1 / -8.4 / 0.006 / моно | -20.1 / -9.0 / 0.005 / моно |
| Pop | Pop_v4.mp3 | макс. кратковр. | -14 | -14.2 / -3.4 / стерео | -14.2 / -3.5 / стерео |
| Wobble | Wobble_v3.mp3 | макс. кратковр. | -15 | -15.2 / -1.2 / моно | -15.2 / -1.2 / моно |
| Click | Click_v2.mp3 | макс. кратковр. | -14 | -14.3 / -1.5 / стерео | -14.3 / -1.5 / стерео |
| Roar | Roar_v1.mp3 | макс. кратковр. | -14 | -14.0 / -1.3 / моно | -14.0 / -1.2 / моно |
| Caught | Caught_v2.mp3 | макс. кратковр. | -12 | -12.2 / -1.3 / стерео | -12.2 / -1.4 / стерео |
| FanfareCommon | FanfareCommon_v4.mp3 | макс. кратковр. | -12 | -12.0 / -1.2 / стерео | -12.0 / -1.3 / стерео |
| FanfareGold | FanfareGold_v2.mp3 | макс. кратковр. | -12 | -12.0 / -2.1 / стерео | -12.0 / -2.2 / стерео |
| FanfareMythic | FanfareMythic_v1.mp3 | макс. кратковр. | -12 | -12.2 / -1.1 / стерео | -12.2 / -1.2 / стерео |
| FanfareDiamond | FanfareDiamond_v4.mp3 | макс. кратковр. | -12 | -12.2 / -1.7 / стерео | -12.2 / -1.7 / стерео |
| FanfareBoss | FanfareBoss_v1.mp3 | макс. кратковр. | -12 | -12.2 / -1.2 / стерео | -12.2 / -1.3 / стерео |
| Crack | Crack_v3.mp3 | макс. кратковр. | -15 | -15.3 / -1.2 / моно | -15.3 / -1.2 / моно |
| Yank | Yank_v4.mp3 | макс. кратковр. | -14 | -15.1 / -1.2 / моно | -14.2 / -1.2 / моно |
| Tick | Tick_v4.mp3 | макс. кратковр. | -16 | -16.2 / -1.2 / моно | -16.2 / -1.2 / моно |
| Riser | Riser_v2.mp3 | макс. кратковр. | -12 | -12.2 / -1.3 / стерео | -12.2 / -1.3 / стерео |
| RevealHit | RevealHit_v4.mp3 | макс. кратковр. | -12 | -12.2 / -1.0 / стерео | -12.2 / -1.0 / стерео |
| LandChime | LandChime_v4.mp3 | макс. кратковр. | -14 | -14.1 / -2.3 / стерео | -14.1 / -2.2 / стерео |
| Ambience | Ambience_v2.mp3 | интегральная | -32 | -32.0 / -7.5 / 0.018 / стерео | -32.1 / -9.7 / 0.006 / стерео |
| TrainPop | TrainPop_v1.mp3 | макс. кратковр. | -14 | -14.3 / -1.3 / моно | -14.1 / -1.3 / моно |
| LevelUp | LevelUp_v2.mp3 | макс. кратковр. | -14 | -14.3 / -1.5 / стерео | -14.3 / -1.6 / стерео |
| Crack2 | Crack2_v1.mp3 | макс. кратковр. | -15 | — | -15.2 / -1.2 / моно |
| LandChime2 | LandChime2_v2.mp3 | макс. кратковр. | -14 | — | -14.1 / -1.7 / стерео |
| Rumble | Rumble_v4.mp3 | макс. кратковр. | -16 | — | -16.1 / -1.2 / моно |
| Heartbeat | Heartbeat_v4.mp3 | макс. кратковр. | -14 | — | -14.1 / -1.2 / моно |
| Skid | Skid_v4.mp3 | макс. кратковр. | -14 | — | -14.3 / -1.3 / моно |
| Scratch | Scratch_v1.mp3 | макс. кратковр. | -14 | — | -14.1 / -1.1 / моно |
| BeamSnap | BeamSnap_v1.mp3 | макс. кратковр. | -14 | — | -14.3 / -1.1 / моно |

## Звуки по образцу владельца (видео 2026-11-29)

Владелец прислал запись игры-образца и попросил такие же звуки. Сами звуки образца не берутся — по замерам (`scripts/audio/match_ref.py`: форма спектра, огибающая, длина звучащей части) составлен запрос, из 4 вариантов выбран ближайший. Расстояние — меньше лучше.

| Звук | отрезок образца, с | длина в образце, с | выбран | спектр, дБ | огибающая, дБ |
|---|---|---|---|---|---|
| Tick | 54.39-54.50 | 0.1 | Tick_v4.mp3 | 11.4 | 2.8 |
| Riser | 59.35-61.85 | 2.3 | Riser_v2.mp3 | 17.6 | 8.7 |
| RevealHit | 61.90-63.75 | 1.52 | RevealHit_v4.mp3 | 14.3 | 8.3 |
| LandChime | 92.00-92.35 | 0.34 | LandChime_v4.mp3 | 25.2 | 6.2 |
| Ambience | 54.52-54.72 | 0.2 | Ambience_v2.mp3 | 12.4 | 0.0 |
| TrainPop | 7.15-7.25 | 0.08 | TrainPop_v1.mp3 | 6.0 | 7.7 |
| LevelUp | 17.85-18.15 | 0.28 | LevelUp_v2.mp3 | 17.0 | 7.3 |

## Музыка (ElevenLabs Music, тариф Creator)

Музыка по образцу владельца: Lobby — постоянная, Throw — шкала, замах и полёт (обрывается на ударе). Темп и тональность — замер образца, тон — эквалайзером по его спектру, стерео по полосам (бас и мелодия по центру: корреляция 200–2000 Гц ≥ 0.5, потеря в моно ≤ 1.5 дБ), петля — целые такты из ровной середины трека (концы 0.8…1.25 средней громкости), стык — 100 мс (`scripts/audio/process_music.py`). Мелодия своя. Файлы — `assets/audio/music/*.ogg`.

| Музыка | вариант | темп | тактов / петля, с | корреляция 200–2000 Гц до → после | потеря в моно, дБ до → после | громкость 1-й / последней с к средней | отличие спектра от образца, дБ | LUFS / dBTP | Asset ID |
|---|---|---|---|---|---|---|---|---|---|
| Lobby | Lobby_v1.mp3 | 144 | 27 / 45.0 | 0.86 → 0.62 | -0.31 → -0.88 | 1.14 / 1.12 | 11.9 → 7.5 | -22.0 / -2.5 | 79241664907496 |
| Throw | Throw_v2.mp3 (−2 полутона) | 171.1 | 5 / 7.015 | 0.88 → 0.67 | -0.11 → -0.67 | 0.99 / 0.99 | 6.9 → 2.2 | -21.1 / -6.5 | 126238713558123 |

- запрос `Lobby`: cheerful bouncy cartoon adventure game background music for a sunny lobby, 144 BPM, C major, light plucked marimba and pizzicato strings melody, soft ukulele chords, gentle shaker and light claps, warm round bass, very wide stereo, mellow mid-range, no harsh highs, steady energy from start to end with no intro and no ending, instrumental, loopable (48 с)
- запрос `Lobby2`: cheerful bouncy cartoon adventure game background music for a sunny lobby, 144 BPM, C major, bright plucked marimba and xylophone melody in the upper-middle register, light pizzicato strings, airy ukulele strums panned wide left and right, gentle shaker and soft claps, light thin bass, no heavy low end, very wide stereo, clear and bright but not harsh, steady energy from start to end with no intro and no ending, instrumental, loopable (48 с)
- запрос `Throw`: energetic upbeat cartoon game music for charging a power meter and a long throw flight, 172 BPM, A minor, punchy bouncy drums with a snappy snare, driving plucked synth bass, bright plucky lead melody, exciting and playful, steady energy from start to end with no intro and no ending, instrumental, loopable (20 с)
- запрос `StingReveal`: short epic orchestral reveal hit: deep sub boom, big brass and timpani stab with a choir 'ah', sparkling chimes tail, cartoon game, instrumental, no vocals with words, starts immediately with no silence (6 с)
- запрос `StingGold`: short triumphant golden brass fanfare, bright trumpets and horns, timpani roll into a big final chord with a shimmering cymbal, rare item reward, cartoon game, instrumental, no vocals with words, starts immediately with no silence (6 с)
- запрос `StingMythic`: short mystical epic fanfare, heavenly choir and harp glissando, soft brass swell, magical shimmer, epic item reward, cartoon game, instrumental, no vocals with words, starts immediately with no silence (6 с)
- запрос `StingDiamond`: short dazzling legendary fanfare, crystal bells and glass chimes with a big choir and orchestra hit, sparkling tail, jackpot reward, cartoon game, instrumental, no vocals with words, starts immediately with no silence (6 с)
- запрос `StingBoss`: short heavy boss entrance sting, thunderous taiko and timpani hits, ominous choir and low brass, the boss appears, cartoon game, instrumental, no vocals with words, starts immediately with no silence (6 с)
- запрос `StingCaught`: short victorious capture sting, punchy orchestral hit with brass, timpani and choir, bright shimmering tail, the monster is caught, cartoon game, instrumental, no vocals with words, starts immediately with no silence (6 с)

## Стиль симулятора Roblox (правка дизайнера 2026-11-29)

Оркестр, медь и хор отменены: короткие мультяшные хлопки, «дзынь», блёстки, «вжух»; редкое — звон, «бум», «та-да»;
босс — тяжелее, без хора.

**Эталоны и оценка**
- 23 эталона по классам: видео-образец и библиотека Roblox (партнёры ProSoundEffects, APM Music).
  Нарезка — `scripts/audio/cut_refs.py`, файлы — `snatch-it-tools\refs`.
- Классы и пороги — `scripts/audio/roblox_style.json`: PQ ≥ 7.0; CE по классу — pop 3.4, ding 3.9, whoosh 2.6,
  boom 5.0, jingle 6.0, sparkle 3.0.
- Запросы «R» — `sfx_prompts.json`, по 4 варианта.

**Выбор звуков** (`scripts/audio/pick_roblox.py`)
- Близость — CLAP «звук к звуку» к эталонам класса, без эталонов той же записи Studio.
- Звук библиотеки берётся, если он ближе нашего лучшего на 0.02 или больше.

| Роль | класс | выбран | близость нашего | PQ | CE | близость библиотеки |
|---|---|---|---|---|---|---|
| LandR | pop | LandR_v2.mp3 | 0.19 | 6.34 | 3.56 | — |
| DingR | ding | DingR_v3.mp3 | 0.43 | 7.42 | 4.39 | 0.09 |
| PullR | whoosh | PullR_v2.mp3 | 0.25 | 7.68 | 3.95 | — |
| PopR | pop | PopR_v2.mp3 | 0.71 | 8.35 | 4.05 | 0.17 |
| RiserR | sparkle | RiserR_v2.mp3 | 0.03 | 7.99 | 4.53 | — |
| RevealBoomR | boom | библиотека 1841488866 | 0.48 | 8.32 | 5.20 | 0.57 |
| YankR | whoosh | YankR_v1.mp3 | 0.33 | 7.41 | 3.57 | — |
| SkidR | pop | SkidR_v2.mp3 | 0.21 | 7.19 | 4.09 | — |
| ScratchR | pop | ScratchR_v2.mp3 | 0.15 | 6.98 | 3.23 | — |
| WobbleR | pop | WobbleR_v2.mp3 | 0.53 | 7.85 | 4.29 | — |
| ClickR | ding | ClickR_v4.mp3 | 0.35 | 7.81 | 4.00 | 0.09 |
| TaDaGoldR | jingle | TaDaGoldR_v2.mp3 | 0.73 | 7.94 | 5.72 | 0.68 |
| TaDaMythicR | jingle | библиотека 9045294353 | 0.53 | 8.32 | 5.07 | 0.74 |
| TaDaDiamondR | jingle | библиотека 1844278029 | 0.61 | 7.79 | 5.92 | 0.78 |
| BeamR | whoosh | BeamR_v2.mp3 | 0.15 | 6.44 | 3.29 | — |
| RumbleR | boom | RumbleR_v4.mp3 | 0.10 | 5.69 | 3.19 | — |
| HeartR | boom | HeartR_v2.mp3 | −0.09 | 7.18 | 3.63 | — |
| BossLandR | boom | BossLandR_v4.mp3 | −0.03 | 6.96 | 3.44 | — |
| GrowlR | boom | GrowlR_v2.mp3 | 0.15 | 7.25 | 2.93 | — |
| SnapR | pop | SnapR_v1.mp3 | 0.56 | 7.49 | 3.87 | — |
| BossTaDaR | jingle | BossTaDaR_v4.mp3 | 0.72 | 8.32 | 6.17 | 0.67 |

**Слабые роли** (близость < 0.25 или ниже порога)

Правка дизайнера 2026-11-30, отчёт `reports/2026-11-30_1718_slabye-zvuki-schetchik-ramka`:
- сначала искать ближайшие к эталонам звуки библиотеки (только партнёры, `scripts/audio/pick_library_weak.py` →
  `library_weak.json`, 11 кандидатов ProSoundEffects записаны в Studio);
- если ближе нет — по 8 новых вариантов ElevenLabs (v5–v12, запросы ближе к эталонам класса).

| Роль | Было | Стало | Близость к эталонам |
|---|---|---|---|
| BossLandR | v4, −0.03 | библиотека Magic Burst 1 (9116384485) | 0.29 |
| GrowlR | v2, 0.16 | библиотека Giant Crab Monster Roar Growl 1 (9113980319) | 0.19 |
| LandR | v2, 0.19 | библиотека Wood Paddle Impacts 6 (9120931679) | 0.29 |
| SkidR | v2, 0.21 | SkidR_v6 | 0.35 |
| ScratchR | v2, 0.16 | ScratchR_v5 (Brush Scrub из библиотеки: 0.18, но PQ 6.86 ниже порога) | 0.61 |
| BeamR | v2, 0.15 | BeamR_v11 (у партнёров гула нет) | 0.47 |

- Громкость удара библиотеки (`volume` в `Sounds.TrackLibrary`) считает `build_tracks.py` по записи кандидата.
  Запись сделана при громкости 0.5; результат — уровень класса, как у наших звуков в дорожке.
- Ещё слабые, не в списке дизайнера: RiserR (0.03), RumbleR (0.10), HeartR (−0.09).
- Поиск в библиотеке: в выдаче много пользовательских загрузок (рипы игр) — брать только ProSoundEffects и APM.
  Помогают слова «SFX» и «Courtesy of Pro Sound Effects» в запросе.

**Счётчик «1 из N»** (дизайнер 2026-11-30)
- Мягкий щелчок (Tick) на каждую смену видимых цифр (от `Reveal.From`): промежуток 0.16 → 0.05 с, тон ×1.0 → ×1.6
  от первой видимой цифры к раскрытию (`Sounds.CounterClick`, `ThrowController.counterClick`).
- Громкость 0.11 — на 6 дБ тише нарастания в дорожке.
- Щелчки звучат из игры, не из дорожки: смена цифр зависит от N.
- Последняя цифра — «дзынь» (DingR, −2 дБ) на ударе раскрытия в дорожках полного шоу.

**Дорожки показа** (`scripts/audio/build_tracks.py` → `assets/audio/tracks/*.ogg`, удары — `scripts/audio/tracks.json`)
- Цельный звук сцены. Удары — по замеру в движке 2026-11-30 (v2); прежний таймлайн расходился с картинкой:
  хлопок обычного показа на 91–112 мс, второй акт на +50 мс. У трещин второго акта (5.97 и 8.56 с) — свой удар, −5 дБ.
- ShowNormal 3.6 с — от удара Ловибума.
- ShowGold, ShowMythic 13.0 с; ShowDiamond 13.5 с — от удара Ловибума.
- ShowBoss 14.6 с — от начала второго акта.
- ShowBossDog 53.777 с — бой с Junkyard Dog (D139, конец — D140), от начала боя. Собрана дизайнером (`docs/boss_fight_draft/`: `sborka.py`, `svod.py`,
  `zvuk_trek.py`; прежняя музыка — `muzyka.py`, `zvuk.py`). Музыка — трек владельца «Beneath The Crushing Weight», создан на платном тарифе (слова владельца
  2026-12-26). Звуки — прежние: ElevenLabs, Kenney (CC0), свой синтез. −15 LUFS, пик −1.8 дБ; `build_tracks.py` её не собирает, только хранит запись. До 35.2 с — как прежняя, дальше — новый конец.
  Исходный трек в git не лежит: `C:\Users\uzhgb\snatch-it-backups\2026-12-26-boj\trek\trek_vladelca.m4a`.
- BossStorm 120 с — гроза на весь сервер (D140), 0 — начало боя у бросившего. Гром, дождь и ветер внутри, молнии — `BossStorm.json` рядом
  (в игру — `Config/BossStorm`). С 32.943 с музыка совпадает с ShowBossDog секунда в секунду; −15.6 LUFS, пик −1.7 дБ. Играет не сцена, а
  `World/ServerStorm`. Собрана дизайнером (snatch-it-review, `2026-12-26_2355_final-i-groza`).
- Пик −1.5 дБ (ShowNormal −1.8).
- Звуки библиотеки не вклеиваются: игра играет их по Asset ID в те же моменты (`Sounds.TrackLibrary`).
- Пока дорожка играет, отдельные звуки из неё молчат (`TRACK_KEYS` в ThrowController). Пустой ID дорожки — прежние
  отдельные звуки.
- Дорожки и удары библиотеки грузятся заранее (`ThrowController.Init`). Не успела загрузиться — вступает с того
  места, где была бы сейчас.
- Asset ID (v3, 2026-11-30: слабые звуки заменены, «дзынь» последней цифры):

  | Дорожка | Asset ID |
  |---|---|
  | ShowNormal | 74415214791933 |
  | ShowGold | 88866418512115 |
  | ShowMythic | 131441175968836 |
  | ShowDiamond | 74638645873316 |
  | ShowBoss | 89538540664422 |
  | ShowBossDog (2026-12-27, конец D140) | 128118533181433 |
  | BossStorm (2026-12-27, D140) | 83475843345946 |

  Не используются:
  - ShowBossDog с прежним концом, 43.753 с (2026-12-26) — 105513540947299;
  - ShowBossDog до трека владельца (2026-12-26) — 131285792892094;
  - v2 — 136542676108009, 106302337662925, 118140007263815, 73330135963462, 98078058488493;
  - v1 — 82165956971479, 72918739416423, 120534130909176, 107858198545865, 83433734968886.
- Записи со звуком и автопроверкой: `reports/2026-11-30_1633_zvuk-pokaza-zapisi` (v2, синхрон 0…42 мс),
  `reports/2026-11-30_1718_slabye-zvuki-schetchik-ramka` (v3, синхрон 0…43 мс).

**Музыка лобби** (`scripts/audio/pick_music.py` → `scripts/audio/music_pick.json`)
- 12 вариантов Eleven Music (LobbyR1–R12) и 6 треков библиотеки (APM).
- Близость — CLAP (музыкальная модель) к музыке видео-образца: окна 15–50 с и 70–85 с, без звуков показа.
  Плюс 0.03 × CE.
- Места 1–3 — библиотека: Cartoon Time 1 (1836459897), Fun Kidz (1839153331), Crazy Games (1835450912).
  Лучший наш — LobbyR6 (6-е).
- Куски по 20 с — `reports/2026-11-29_1901_muzyka-lobbi-vybor`.
- До выбора владельца в `Sounds.LobbyPlaylist` стоят места 1–3.
- Лобби тише на 6 дБ (0.5 → 0.25), пауза 6 с между треками, кнопка «Музыка: вкл/выкл» (до выхода из игры, не
  сохраняется).
- На время броска трек лобби ставится на паузу и после показа продолжается с того же места. С начала трека он не
  перезапускается: у треков библиотеки в начале 0.4–0.9 с тишины, а одно и то же вступление после каждого броска
  надоедает.

**Автопроверка записи** (`scripts/audio/autocheck.py`, перед каждой записью владельцу)
- Звук: клиппинг, цифровая тишина, PQ ≥ 7, CE ≥ 5.
- Кадры: выпавшие ≤ 2 %, замирания (дыра в pts > 0.1 с).
- Вспышки: ≤ 3 за секунду.
- Дорожка звучит: ищется в записи формой волны. Пик ≥ 0.25 и в 2.5 раза выше любого другого места.
  Своя дорожка даёт ×9–12, обрезанная вторым актом ×3.3, чужая ×1.1.
- Синхрон картинки и звука: ±50 мс по замеру в движке (`--synclog`).
  - При `workspace.ShowSyncLog` = true каждый удар картинки пишет в `workspace.ShowSyncLogData`, где сейчас дорожка
    (`ThrowController.syncMark`).
  - Журнал после броска забирается из клиента через MCP.
  - Замер по кадрам видео — только сведения: камера всё время движется, мелкие вспышки не видны.

## Звуки показа из наборов Kenney (CC0), решение владельца 2026-11-30

Цель — тот же звук, что в видео-образце владельца. В библиотеке Roblox (120 партнёрских звуков) и среди своих подгонок
ElevenLabs совпадений не было. Взяты бесплатные наборы Kenney.

**Наборы.** С kenney.nl, 611 звуков, вне репозитория: `snatch-it-tools\kenney`, `scripts/audio/kenney_fetch.py`.
- Interface Sounds, UI Audio, Digital Audio, Impact Sounds, Casino Audio, RPG Audio, Sci-Fi Sounds, Music Jingles.

**Лицензия каждого набора — Creative Commons CC0** (страница набора и License.txt в архиве).
- License.txt: «License: (Creative Commons Zero, CC0) http://creativecommons.org/publicdomain/zero/1.0/ … free to use
  in personal, educational and commercial projects»; упоминание Kenney — по желанию, не обязательно.
- Загружать к себе в Roblox можно; источник — в описании каждого загруженного звука.

**Сравнение и подгонка.**
- Мерка — `own_fit.mix_score`: звук на музыке образца против отрезка образца по лог-мел, на процессоре
  (`kenney_match.py`). «Тот же» — от 0.85.
- Иначе — ближайший: высота перебором ±7 пт, обрезка по длине, без растяжения (`kenney_fit.py`).
- Лист — `reports/2026-11-30_1953_obrazets-kenney`.

| Событие образца | Звук Kenney | Мерка | Где в игре | Asset ID |
|---|---|---|---|---|
| шаг шкалы | RPG Audio / metalLatch, −7 пт | 0.77 ближайший | `Capture.MeterStep`, смена числа на шкале; высота ×0.80…×1.46 | 90229727480469 |
| «Идеально!» | Sci-Fi / engineCircular_000 | 0.60 ближайший | `Capture.Perfect` | 93216048362976 |
| замах | RPG Audio / handleCoins2, +1 пт | 0.48 ближайший | `Capture.Throw` | 131880038010814 |
| вылет | RPG Audio / metalPot3, −7 пт | 0.65 ближайший | `Capture.Launch`, через `LaunchDelay` 0.2 с | 103333080685457 |
| полёт | Sci-Fi / engineCircular_002 | 0.68 ближайший | `Capture.Flight` (петля) | 101976579641744 |
| подлёт (тиканье) | Interface / scratch_004 | 0.60 ближайший | пары в игре нет — не встроен | — |
| удар о землю | Impact / impactPunch_medium_002 | 0.87 тот же | дорожки (K16Land) | в дорожках v4 |
| буква имени | UI Audio / rollover6 | 0.89 тот же | дорожки полного шоу, 1.79 с (K17Letter) | в дорожках v4 |
| нарастание | Sci-Fi / spaceEngineSmall_001, +7 пт | 0.68 ближайший | дорожки полного шоу (K18Riser) | в дорожках v4 |
| удар раскрытия | Casino / dice-shake-2, +4 пт | 0.20 ближайший | дорожки (K19Reveal) | в дорожках v4 |

**Дорожки v4** (Kenney внутри):
- обычный 104830734067417, Золотой 129513209399739, Мифический 80982635790581, Алмазный 72954419547296;
- босс — v3, 89538540664422.

**Запись броска:** синхрон 11 ударов, до 22 мс; Audiobox CE 4.25 (ниже 5.0) — решает владелец на слух.

## ProSoundEffects по выбору владельца (2026-12-01)

Проба — `reports/2026-11-30_2009_proba-prosoundeffects`: по 3 звука на момент, выбор по названию и смыслу. Владелец
выбрал 5 звуков; они заменили Kenney (монеты, мотор, кости) и «дзынь» ElevenLabs на раскрытии. Звуки библиотеки
играются по Asset ID, к нам не загружаются.

| Момент | Звук ProSoundEffects | Asset ID | Где в игре | Громкость |
|---|---|---|---|---|
| замах | Synth Air Whoosh Cheesy Karate Style Swishes | 9126046496 | `Capture.Throw` | 1.49 |
| вылет | Rising Whoosh Hissing Suck Burst | 9125807267 | `Capture.Launch` | 0.885 |
| полёт | Magic Wind Airy Whooshy Wind 2 (6.6 с, петля) | 9116431856 | `Capture.Flight` | 1.04 |
| нарастание | Light Cone Suck: Synth And Reverse Cymbal Build (9.1 с) | 9125626602 | `TrackLibrary`, 1.24 с, обрыв 3.61 с | 0.875 |
| удар раскрытия | Magic Poof Punchy, через 0.52 с Magic Burst 1 | 9116405618, 9116384485 | `TrackLibrary` | 1.265, 0.664 |

- **Громкость** — по записи в Studio (`scripts/audio/pse_trial2.json`, Sound 0.5) под уровень класса, как у звуков
  дорожки: `0.8 · 10^(L/20) / RMS` (L: вжух −20 дБ, полёт −22, блёстки −19, тихий удар −18, большой −14). Burst
  совпал с прежним замером босса (0.748 при +1 дБ) — замер верный.
- **Обрыв** — поле `stop` в `TrackLibrary`: звук останавливается в этот момент дорожки, `stopTrack` обрывает его тоже.
- **Дорожки v5** (удар и буква — Kenney внутри): обычный 96109738957096, Золотой 88307591726363, Мифический
  119164260319324, Алмазный 89835370761849; босс — v3.
- Шаг шкалы и «Идеально!» — пока Kenney; новая проба по 3 вида — в листе выбора.

## Проба 2026-12-01: шаг шкалы, «Идеально!», треск земли; музыка лобби

Лист выбора — `reports/2026-12-01_1725_vybor-zvukov-tresk-muzyka` (`scripts/audio/choice_sheet.py`), расписание
записи — `scripts/audio/pse_trial2.json` (3 записи Studio, громкость Sound 0.5). Только ProSoundEffects, по названию.

| Звук | A | B | C |
|---|---|---|---|
| шаг шкалы (лестница 12 шагов) | Boink Wet Suction Pop Blip Hollow 3 — 9113537815 | Temple Block Small Wooden Pinging Impacts 10 — 9119982410 | Switch Click On Or Off Toggle Button 2 — 9119717523 |
| «Идеально!» | Graphic Tings Sharp Metallic Hits Tonal Ring — 9125594498 | Mouth Pop 9117020129 + Synth Sparkle Tone Burst 4 9119834248 | Music Box Single Notes 3 ×3 вверх — 9117042092 |
| треск земли | Shale Break Low End Crackling Rock 9 — 9119050286 (в игре до выбора) | Rock Crack Crackling Debris Splattering 1 — 9118582938 | Big Thuds Wall Impact 6 9113437833 + Shale Break 14 9119037886 |

Уровни записи (RMS звучащей части при Sound 0.5): треск A −19.9, B −29.8, C −25.0 дБ; «Идеально!» A −23.4, B −29.5,
C −25.2 дБ. Громкость в игре — по правилу раздела выше.

**Музыка лобби «как в видео».** Разбор образца (`scripts/audio/music_analyze.py` → `music_analysis.json`): ~144 BPM,
мажор (соль/до), ведут пиццикато струнных, бубен и шейкер, хлопки, банджо; бас ~10 %, ударные ~21 % энергии. Поиск
APM — 1 739 треков (`library_search.py M2_music`), 20 записаны в Studio (`music_batches.json`, ~24 мин записи),
ранжирование `music_rank.py` (CLAP к образцу + темп + пиццикато). Топ-5: Woodland Walks 9043323476, Shiny Life A
9046274992, Exploration 9043323481, A Short Interlude 1839965792, Cheeky Housewives A 1847769780. В игру — после выбора
владельца.

## Запросы к ElevenLabs и расход

Всего запросов: 166; расход по заголовкам ответа (`character-cost`): **2312 кредитов** (бюджет шага — 20 000). У музыки стоимость в заголовках ответа не приходит — смотреть в кабинете ElevenLabs.

| Дата | файл | длина, с | петля | кредитов |
|---|---|---|---|---|
| 2026-11-29 | `assets/audio/sfx_variants/Throw_v1.mp3` | 1.0 |  | 11 |
| 2026-11-29 | `assets/audio/sfx_variants/Throw_v2.mp3` | 1.0 |  | 11 |
| 2026-11-29 | `assets/audio/sfx_variants/Throw_v3.mp3` | 1.0 |  | 11 |
| 2026-11-29 | `assets/audio/sfx_variants/Throw_v4.mp3` | 1.0 |  | 11 |
| 2026-11-29 | `assets/audio/sfx_variants/Flight_v1.mp3` | 3.0 | да | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Flight_v2.mp3` | 3.0 | да | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Flight_v3.mp3` | 3.0 | да | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Flight_v4.mp3` | 3.0 | да | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Land_v1.mp3` | 1.2 |  | 13 |
| 2026-11-29 | `assets/audio/sfx_variants/Land_v2.mp3` | 1.2 |  | 13 |
| 2026-11-29 | `assets/audio/sfx_variants/Land_v3.mp3` | 1.2 |  | 13 |
| 2026-11-29 | `assets/audio/sfx_variants/Land_v4.mp3` | 1.2 |  | 13 |
| 2026-11-29 | `assets/audio/sfx_variants/Reveal_v1.mp3` | 1.6 |  | 18 |
| 2026-11-29 | `assets/audio/sfx_variants/Reveal_v2.mp3` | 1.6 |  | 18 |
| 2026-11-29 | `assets/audio/sfx_variants/Reveal_v3.mp3` | 1.6 |  | 18 |
| 2026-11-29 | `assets/audio/sfx_variants/Reveal_v4.mp3` | 1.6 |  | 18 |
| 2026-11-29 | `assets/audio/sfx_variants/Beam_v1.mp3` | 2.0 | да | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Beam_v2.mp3` | 2.0 | да | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Beam_v3.mp3` | 2.0 | да | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Beam_v4.mp3` | 2.0 | да | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Pop_v1.mp3` | 1.2 |  | 13 |
| 2026-11-29 | `assets/audio/sfx_variants/Pop_v2.mp3` | 1.2 |  | 13 |
| 2026-11-29 | `assets/audio/sfx_variants/Pop_v3.mp3` | 1.2 |  | 13 |
| 2026-11-29 | `assets/audio/sfx_variants/Pop_v4.mp3` | 1.2 |  | 13 |
| 2026-11-29 | `assets/audio/sfx_variants/Wobble_v1.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Wobble_v2.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Wobble_v3.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Wobble_v4.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Click_v1.mp3` | 0.7 |  | 8 |
| 2026-11-29 | `assets/audio/sfx_variants/Click_v2.mp3` | 0.7 |  | 8 |
| 2026-11-29 | `assets/audio/sfx_variants/Click_v3.mp3` | 0.7 |  | 8 |
| 2026-11-29 | `assets/audio/sfx_variants/Click_v4.mp3` | 0.7 |  | 8 |
| 2026-11-29 | `assets/audio/sfx_variants/Roar_v1.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Roar_v2.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Roar_v3.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Roar_v4.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Caught_v1.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Caught_v2.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Caught_v3.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/Caught_v4.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareCommon_v1.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareCommon_v2.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareCommon_v3.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareCommon_v4.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareGold_v1.mp3` | 2.5 |  | 28 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareGold_v2.mp3` | 2.5 |  | 28 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareGold_v3.mp3` | 2.5 |  | 28 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareGold_v4.mp3` | 2.5 |  | 28 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareMythic_v1.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareMythic_v2.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareMythic_v3.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareMythic_v4.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareDiamond_v1.mp3` | 3.5 |  | 38 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareDiamond_v2.mp3` | 3.5 |  | 38 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareDiamond_v3.mp3` | 3.5 |  | 38 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareDiamond_v4.mp3` | 3.5 |  | 38 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareBoss_v1.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareBoss_v2.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareBoss_v3.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/FanfareBoss_v4.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Crack_v1.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/Crack_v2.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/Crack_v3.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/Crack_v4.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/Yank_v1.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Yank_v2.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Yank_v3.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Yank_v4.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Tick_v1.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/Tick_v2.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/Tick_v3.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/Tick_v4.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/Riser_v1.mp3` | 2.5 |  | 28 |
| 2026-11-29 | `assets/audio/sfx_variants/Riser_v2.mp3` | 2.5 |  | 28 |
| 2026-11-29 | `assets/audio/sfx_variants/Riser_v3.mp3` | 2.5 |  | 28 |
| 2026-11-29 | `assets/audio/sfx_variants/Riser_v4.mp3` | 2.5 |  | 28 |
| 2026-11-29 | `assets/audio/sfx_variants/RevealHit_v1.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/RevealHit_v2.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/RevealHit_v3.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/RevealHit_v4.mp3` | 2.0 |  | 22 |
| 2026-11-29 | `assets/audio/sfx_variants/LandChime_v1.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/LandChime_v2.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/LandChime_v3.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/LandChime_v4.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/Ambience_v1.mp3` | 4.0 | да | 44 |
| 2026-11-29 | `assets/audio/sfx_variants/Ambience_v2.mp3` | 4.0 | да | 44 |
| 2026-11-29 | `assets/audio/sfx_variants/Ambience_v3.mp3` | 4.0 | да | 44 |
| 2026-11-29 | `assets/audio/sfx_variants/Ambience_v4.mp3` | 4.0 | да | 44 |
| 2026-11-29 | `assets/audio/sfx_variants/TrainPop_v1.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/TrainPop_v2.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/TrainPop_v3.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/TrainPop_v4.mp3` | 0.5 |  | 6 |
| 2026-11-29 | `assets/audio/sfx_variants/LevelUp_v1.mp3` | 0.7 |  | 8 |
| 2026-11-29 | `assets/audio/sfx_variants/LevelUp_v2.mp3` | 0.7 |  | 8 |
| 2026-11-29 | `assets/audio/sfx_variants/LevelUp_v3.mp3` | 0.7 |  | 8 |
| 2026-11-29 | `assets/audio/sfx_variants/LevelUp_v4.mp3` | 0.7 |  | 8 |
| 2026-11-29 | `assets/audio/music_variants/Lobby_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/Lobby2_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/Throw_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/Throw_v2.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/sfx_variants/Crack2_v1.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/Crack2_v2.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/Crack2_v3.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/Crack2_v4.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/LandChime2_v1.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/LandChime2_v2.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/LandChime2_v3.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/LandChime2_v4.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Rumble_v1.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Rumble_v2.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Rumble_v3.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Rumble_v4.mp3` | 3.0 |  | 33 |
| 2026-11-29 | `assets/audio/sfx_variants/Heartbeat_v1.mp3` | 1.6 |  | 18 |
| 2026-11-29 | `assets/audio/sfx_variants/Heartbeat_v2.mp3` | 1.6 |  | 18 |
| 2026-11-29 | `assets/audio/sfx_variants/Heartbeat_v3.mp3` | 1.6 |  | 18 |
| 2026-11-29 | `assets/audio/sfx_variants/Heartbeat_v4.mp3` | 1.6 |  | 18 |
| 2026-11-29 | `assets/audio/music_variants/StingReveal_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingReveal_v2.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingReveal_v3.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingReveal_v4.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingReveal_v5.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingGold_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingGold_v2.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingGold_v3.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingGold_v4.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingGold_v5.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingMythic_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingMythic_v2.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingMythic_v3.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingMythic_v4.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingMythic_v5.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingDiamond_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingDiamond_v2.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingDiamond_v3.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingDiamond_v4.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingDiamond_v5.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingBoss_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingBoss_v2.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingBoss_v3.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingBoss_v4.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingBoss_v5.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingCaught_v1.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingCaught_v2.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingCaught_v3.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingCaught_v4.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/music_variants/StingCaught_v5.mp3` | None |  | ? |
| 2026-11-29 | `assets/audio/sfx_variants/Skid_v1.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Skid_v2.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Skid_v3.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Skid_v4.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Scratch_v1.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Scratch_v2.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Scratch_v3.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/Scratch_v4.mp3` | 0.6 |  | 7 |
| 2026-11-29 | `assets/audio/sfx_variants/BeamSnap_v1.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/BeamSnap_v2.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/BeamSnap_v3.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/BeamSnap_v4.mp3` | 0.8 |  | 9 |
| 2026-11-29 | `assets/audio/sfx_variants/SubBoom_v1.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/SubBoom_v2.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/SubBoom_v3.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/SubBoom_v4.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/Shimmer_v1.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/Shimmer_v2.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/Shimmer_v3.mp3` | 1.5 |  | 17 |
| 2026-11-29 | `assets/audio/sfx_variants/Shimmer_v4.mp3` | 1.5 |  | 17 |

## Гантель (2026-12-24, «Смысл игры», ч. 7)
Готовые звуки из библиотеки Roblox (список кандидатов — `scripts/audio/library_candidates.json`), своих загрузок нет; `PreloadAsync` — Success.
Наборы — `GameConfig.Sounds.Training.Sets`, какой играет — `Set` (пока А, букву выбирает владелец):

| Набор | Asset ID |
|---|---|
| А | 9126266458, 9126266882, 9126265362, 9126266369 |
| Б | 9120917438, 9120917609, 9120917604, 9120917605 |
| В | 9119976006, 9119976691, 9119976843 |

Громкость 0.25, тон ±4 %, без повтора подряд; после 8 подходов тише, к 30-му — треть; 5 с вне поля — снова полная. Все звуки эффектов — в группе
«Sounds» (`Util/SoundBus`), её выключает строка «Sounds» в настройках; музыка — в своей группе.
