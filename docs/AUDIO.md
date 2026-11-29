# Звуки игры — журнал и лицензия

Звуки показа броска (D75) — свои, сгенерированы ElevenLabs Sound Effects API (решение владельца 2026-11-29).
Тариф владельца — **Creator** (коммерческая лицензия на сгенерированное). Только инструментал и шумы, без имён
исполнителей в запросах. Файлы — `assets/audio/sfx/*.ogg` (выровнены: −18 dBFS RMS, пик ≤ −1 dBFS), все
варианты — `assets/audio/sfx_variants/`. Выбор варианта — по замерам (`scripts/audio/process_sfx.py`): длина,
начало без тишины, шов у петель; на слух — владелец. ID — в `Config/GameConfig.Sounds.Capture`.
Генерация: `scripts/audio/eleven_sfx.py` (ключ — переменная среды ELEVENLABS_API_KEY, нигде не хранится).

| Звук (ключ) | файл | вариант | запрос | дата | тариф | Asset ID |
|---|---|---|---|---|---|---|
| Throw | `assets/audio/sfx/Throw.ogg` | Throw_v1.mp3 | cartoon whoosh of a small ball thrown hard by hand, quick airy swoosh, punchy start, bright game sound effect (1.0 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Flight (петля) | `assets/audio/sfx/Flight.ogg` | Flight_v4.mp3 | steady airy whistle of a small object flying fast through the air, smooth wind rush, no voice, seamless loop (3.0 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Land | `assets/audio/sfx/Land.ogg` | Land_v1.mp3 | heavy cartoon thud of a ball landing hard on the ground with a short dusty puff and a tiny bounce, punchy game impact (1.2 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Reveal | `assets/audio/sfx/Reveal.ogg` | Reveal_v1.mp3 | magical shimmering reveal sting, rising sparkly chimes and a soft whoosh, short bright game reward reveal (1.6 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Beam (петля) | `assets/audio/sfx/Beam.ogg` | Beam_v2.mp3 | warm sci-fi tractor beam hum, pulsing energy beam pulling something, soft electric shimmer, seamless loop (2.0 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Pop | `assets/audio/sfx/Pop.ogg` | Pop_v4.mp3 | cartoon suction whoosh ending in a loud cork pop as a creature is sucked into a small capsule, playful game sound (1.2 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Wobble | `assets/audio/sfx/Wobble.ogg` | Wobble_v3.mp3 | small plastic toy capsule wobbling and rocking on the ground, soft rattle and thump, cute game sound (0.6 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Click | `assets/audio/sfx/Click.ogg` | Click_v2.mp3 | satisfying mechanical latch click with a tiny bright sparkle chime, capsule locks shut, game sound (0.7 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Roar | `assets/audio/sfx/Roar.ogg` | Roar_v1.mp3 | big friendly cartoon monster roar, comedic and playful, not scary, deep growl, game boss sound (2.0 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Caught | `assets/audio/sfx/Caught.ogg` | Caught_v2.mp3 | triumphant short orchestral brass hit with cymbal and sparkle, victory sting for catching a boss, game (2.0 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| FanfareCommon | `assets/audio/sfx/FanfareCommon.ogg` | FanfareCommon_v4.mp3 | short cheerful pickup jingle with light bells and marimba, small game reward, instrumental (1.5 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| FanfareGold | `assets/audio/sfx/FanfareGold.ogg` | FanfareGold_v2.mp3 | bright golden fanfare with chimes and trumpets, rare item found, short game reward, instrumental (2.5 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| FanfareMythic | `assets/audio/sfx/FanfareMythic.ogg` | FanfareMythic_v1.mp3 | mystical shimmering fanfare with harp glissando, bells and soft synth pad, epic item found, instrumental (3.0 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| FanfareDiamond | `assets/audio/sfx/FanfareDiamond.ogg` | FanfareDiamond_v4.mp3 | huge sparkling crystal fanfare with full orchestra, chimes and a big cymbal swell, legendary jackpot reveal, instrumental (3.5 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| FanfareBoss | `assets/audio/sfx/FanfareBoss.ogg` | FanfareBoss_v1.mp3 | dramatic boss appearance sting with deep taiko drums, low brass and a rumble, cartoon game, instrumental (3.0 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Crack | `assets/audio/sfx/Crack.ogg` | Crack_v3.mp3 | glowing energy capsule cracking under strain, sharp glassy crackle with a short electric fizz, game sound (0.8 с) | 2026-11-29 | Creator | — (ждёт загрузки) |
| Yank | `assets/audio/sfx/Yank.ogg` | Yank_v4.mp3 | quick strong tug whoosh, something yanked forward hard, short punchy swish, cartoon game sound (0.6 с) | 2026-11-29 | Creator | — (ждёт загрузки) |

## Громкость и пики до/после (обработка v2, `scripts/audio/process_sfx.py`)

LUFS по BS.1770 (K-взвешивание): разовые и фанфары — максимум кратковременной (окно 3 с, короче — весь звук), петли — интегральная. Пик — true peak (×4), потолок −1 dBTP. Шов петли — скачок сигнала на стыке конца и начала (0 — без щелчка).

| Звук | вариант | замер | цель, LUFS | до: LUFS / dBTP / шов / каналы | после: LUFS / dBTP / шов / каналы |
|---|---|---|---|---|---|
| Throw | Throw_v1.mp3 | макс. кратковр. | -14 | -14.6 / 0.6 / стерео | -14.3 / -1.6 / стерео |
| Flight | Flight_v4.mp3 | интегральная | -20 | -12.3 / 0.3 / 0.098 / стерео | -20.2 / -6.4 / 0.025 / стерео |
| Land | Land_v1.mp3 | макс. кратковр. | -12 | -18.9 / -1.7 / стерео | -13.8 / -1.1 / стерео |
| Reveal | Reveal_v1.mp3 | макс. кратковр. | -14 | -12.2 / -0.7 / стерео | -14.1 / -3.1 / стерео |
| Beam | Beam_v2.mp3 | интегральная | -20 | -12.4 / -3.2 / 0.219 / стерео | -20.1 / -8.4 / 0.006 / моно |
| Pop | Pop_v4.mp3 | макс. кратковр. | -14 | -13.2 / -2.3 / стерео | -14.2 / -3.4 / стерео |
| Wobble | Wobble_v3.mp3 | макс. кратковр. | -15 | -22.8 / -1.3 / стерео | -15.2 / -1.2 / моно |
| Click | Click_v2.mp3 | макс. кратковр. | -14 | -16.8 / -0.4 / стерео | -14.3 / -1.5 / стерео |
| Roar | Roar_v1.mp3 | макс. кратковр. | -14 | -15.3 / -5.1 / стерео | -14.0 / -1.3 / моно |
| Caught | Caught_v2.mp3 | макс. кратковр. | -12 | -12.6 / -0.2 / стерео | -12.2 / -1.3 / стерео |
| FanfareCommon | FanfareCommon_v4.mp3 | макс. кратковр. | -12 | -14.3 / -2.5 / стерео | -12.0 / -1.2 / стерео |
| FanfareGold | FanfareGold_v2.mp3 | макс. кратковр. | -12 | -13.3 / -3.4 / стерео | -12.0 / -2.1 / стерео |
| FanfareMythic | FanfareMythic_v1.mp3 | макс. кратковр. | -12 | -14.1 / -1.5 / стерео | -12.2 / -1.1 / стерео |
| FanfareDiamond | FanfareDiamond_v4.mp3 | макс. кратковр. | -12 | -10.9 / 0.2 / стерео | -12.2 / -1.7 / стерео |
| FanfareBoss | FanfareBoss_v1.mp3 | макс. кратковр. | -12 | -15.4 / -0.5 / стерео | -12.2 / -1.2 / стерео |
| Crack | Crack_v3.mp3 | макс. кратковр. | -15 | -27.0 / -1.3 / стерео | -15.3 / -1.2 / моно |
| Yank | Yank_v4.mp3 | макс. кратковр. | -14 | -18.9 / -3.8 / стерео | -15.1 / -1.2 / моно |

## Запросы к ElevenLabs и расход

Всего запросов: 68; расход по заголовкам ответа (`character-cost`): **1336 кредитов** (бюджет шага — 20 000).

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
