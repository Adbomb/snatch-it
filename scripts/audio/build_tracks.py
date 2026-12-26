"""Дорожки показа (правка дизайнера 2026-11-29: «звук сцены — цельной дорожкой по таймлайну на каждый тип показа;
анимация и камера — на ударах дорожки»).

Таймлайны — замер в движке 2026-11-30 (ThrowController.syncMark: где воспроизведение дорожки в кадр, когда картинка
даёт удар; обычный — 2 броска, полное шоу — Алмазный, босс — 1): время от удара Ловибума о землю (Normal, Full*) или от
начала второго акта (Boss), с учётом замедлений. Прежний замер (журнал звуков 2026-11-29) расходился с картинкой: хлопок
обычного показа −91…−112 мс, второй акт — на +50 мс. Проверка — scripts/audio/autocheck.py --synclog (±50 мс).

Звук берётся из scripts/audio/roblox_pick.json (выбор по эталонам). Звуки библиотеки Roblox в дорожку не вклеиваются
(их нельзя перезаливать) — они перечисляются в tracks.json как отдельные удары по Asset ID, игра играет их в те же
моменты. Каждый звук приводится к своей громкости (RMS), сумма — ограничитель до пика −1 dBFS (с запасом на кодек
−1.5), без цифровой тишины (подложка-ветер — отдельной петлёй в игре).
Выход: assets/audio/tracks/<Дорожка>.ogg и scripts/audio/tracks.json (удары каждой дорожки, длина, пик).
Запуск (окружение инструментов): python scripts/audio/build_tracks.py
"""

import json
import os

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VAR = os.path.join(ROOT, "assets", "audio", "sfx_variants")
OUT = os.path.join(ROOT, "assets", "audio", "tracks")
PICK = json.load(open(os.path.join(ROOT, "scripts", "audio", "roblox_pick.json"), encoding="utf-8"))
SR = 44100
REFS = r"C:\Users\uzhgb\snatch-it-tools\refs"
TRACK_VOLUME = 0.8  # GameConfig.Sounds.TrackVolume
REC_VOLUME = 0.5  # громкость Sound при записи кандидатов библиотеки (pick_library_weak.py)

# громкость звука в дорожке, дБ RMS (по звучащей части)
LEVEL = {"pop": -17, "ding": -18, "whoosh": -20, "boom": -15, "jingle": -15, "sparkle": -19}

# удары: (время, звук, поправка дБ[, обрыв — только звук библиотеки]); ("beam", начало, конец) — петля гула луча; ("endat", время, звук) — звук
# кончается в этот момент (нарастание к раскрытию, втягивание к хлопку)
# Звуки образца из наборов Kenney (CC0, решение владельца 2026-11-30; scripts/audio/kenney_fit.py): удар о землю,
# буква имени, нарастание, удар раскрытия — вместо прежних LandR, RiserR, RevealBoomR и раскрытия обычного показа.
KENNEY = {
    "K16Land": ("assets/audio/tracks/kenney_16_land.ogg", "pop"),
    "K17Letter": ("assets/audio/tracks/kenney_17_ding_letters.ogg", "ding"),
}

# Выбор владельца по пробе ProSoundEffects (2026-12-01): нарастание B, удар раскрытия A (тихий «пуф», через 0.52 с —
# большой с блёстками, как в образце). Звуки библиотеки Roblox — в дорожку не вклеиваются, играют по Asset ID.
# rec_db — RMS звучащей части в записи (Studio 2026-12-01, scripts/audio/pse_trial2.json, громкость Sound REC_VOLUME); класс — уровень, как у наших звуков.
PSE = {
    "PRiser": {"pick": "rbxassetid://9125626602", "class": "sparkle", "rec_db": -25.8,
               "name": "Light Cone Suck: Synth And Reverse Cymbal Build"},
    "PPoof": {"pick": "rbxassetid://9116405618", "class": "boom", "rec_db": -28.0, "name": "Magic Poof Punchy"},
    "PBurst": {"pick": "rbxassetid://9116384485", "class": "boom", "rec_db": -18.4, "name": "Magic Burst 1"},
}

NORMAL = [
    (0.00, "K16Land", 0), (0.555, "PPoof", -3), (1.075, "PBurst", 1), ("beam", 1.35, 2.70), ("endat", 2.70, "PullR"),
    (2.70, "PopR", 0),
]


def full(tada):
    return [
        # «дзынь» последней цифры «1 из N» — на ударе раскрытия (дизайнер 2026-11-30); щелчки смены цифр — в игре
        # буква имени — начало букв (1.79 с); нарастание (9 с в библиотеке) обрывается за 0.1 с до раскрытия, длина
        # 2.37 с — как прежде; «дзынь» ElevenLabs на раскрытии убран (владелец 2026-12-01)
        (0.00, "K16Land", 0), (1.79, "K17Letter", 0), (1.24, "PRiser", 0, 3.61), (3.712, "PPoof", -3),
        (4.232, "PBurst", 1),
        ("beam", 5.81, 9.344),
        (6.208, "YankR", 0), (6.912, "SkidR", 0), (7.595, "ScratchR", 0), ("endat", 9.344, "PullR"),
        (9.344, "PopR", 1), (9.515, tada, 0), (9.771, "WobbleR", -3), (10.517, "WobbleR", -3), (11.264, "WobbleR", -3),
        (11.605, "ClickR", 0),
    ]


# у трещин после разрыва луча (5.97, 8.56) — свой короткий удар, тише разрыва: на картинке там удар, в дорожке был пропуск
BOSS = [
    (0.00, "RumbleR", -2), (0.32, "HeartR", -2), (1.707, "HeartR", -1), (2.987, "BossLandR", 2), (3.179, "GrowlR", 0),
    ("beam", 4.32, 12.181), (5.803, "SnapR", 0), (5.973, "SnapR", -5), (6.123, "GrowlR", -3), (8.384, "SnapR", 0),
    (8.555, "SnapR", -5), (8.704, "GrowlR", -2), (9.323, "SnapR", -3), (11.584, "YankR", 0), ("endat", 12.181, "PullR"),
    (12.181, "PopR", 2), (12.352, "BossTaDaR", 1), (12.373, "WobbleR", -4), (12.693, "WobbleR", -4),
    (13.035, "WobbleR", -4), (13.184, "ClickR", 0),
]

TRACKS = {
    "ShowNormal": (NORMAL, 3.6),
    "ShowGold": (full("TaDaGoldR"), 13.0),
    "ShowMythic": (full("TaDaMythicR"), 13.0),
    "ShowDiamond": (full("TaDaDiamondR"), 13.5),
    "ShowBoss": (BOSS, 14.6),
}


def load(name):
    """Звук выбора: (сэмплы моно, класс, источник); у звука библиотеки сэмплов нет (None)."""
    if name in PSE:
        return None, PSE[name]["class"], PSE[name]
    if name in KENNEY:
        path, cls = KENNEY[name]
        return load_file({"pick": os.path.join(ROOT, path), "class": cls, "source": "Kenney CC0"})
    p = PICK[name]
    if p["source"] != "ElevenLabs":
        return None, p["class"], p
    return load_file(p)


def library_volume(p, gain_db):
    """Громкость Sound для удара библиотеки: чтобы он звучал на уровне своего класса, как наши звуки в дорожке.
    Есть запись кандидата (volume_ref, громкость записи REC_VOLUME) — по её RMS; нет — None (как раньше, TrackVolume)."""
    ref = p.get("volume_ref")
    if "rec_db" in p:
        rms1 = 10 ** (p["rec_db"] / 20) / REC_VOLUME
    elif not ref:
        return None
    else:
        x, _ = sf.read(os.path.join(REFS, ref), always_2d=True, dtype="float32")
        x = x.mean(axis=1)
        loud = x[np.abs(x) > 0.003]
        rms1 = float(np.sqrt(np.mean(loud**2))) / REC_VOLUME if len(loud) else 1.0
    return round(TRACK_VOLUME * 10 ** ((LEVEL[p["class"]] + gain_db) / 20) / max(rms1, 1e-6), 3)


def load_file(p):
    x, sr = sf.read(os.path.join(VAR, p["pick"]), always_2d=True, dtype="float32")
    x = x.mean(axis=1)
    if sr != SR:
        import librosa

        x = librosa.resample(x, orig_sr=sr, target_sr=SR)
    # срез тишины в начале (удар — точно в свой момент)
    idx = int(np.argmax(np.abs(x) > 0.01))
    x = x[idx:]
    loud = x[np.abs(x) > 0.003]
    rms = float(np.sqrt(np.mean(loud**2))) if len(loud) else 1e-6
    x = x * (10 ** (LEVEL[p["class"]] / 20) / max(rms, 1e-6))
    return x, p["class"], p


def place(buf, x, at):
    a = int(round(at * SR))
    b = min(len(buf), a + len(x))
    if b > a:
        buf[a:b] += x[: b - a]


def limiter(x, ceiling):
    peak = float(np.max(np.abs(x)))
    if peak > ceiling:
        # мягкое ограничение: компрессия только верхушек, затем нормировка
        k = ceiling / peak
        x = np.tanh(x / ceiling * 0.9) * ceiling / np.tanh(0.9) if k < 0.7 else x * k
        x = x * min(1.0, ceiling / float(np.max(np.abs(x))))
    return x


def build():
    os.makedirs(OUT, exist_ok=True)
    # готовые дорожки, которых здесь не собирают (ShowBossDog), не терять
    with open(os.path.join(ROOT, "scripts", "audio", "tracks.json"), encoding="utf-8") as f:
        meta = {k: v for k, v in json.load(f).items() if k not in TRACKS}
    cache = {}
    for track, (cues, length) in TRACKS.items():
        buf = np.zeros(int(length * SR), dtype=np.float32)
        hits, library = [], []
        for cue in cues:
            if cue[0] == "beam":
                _, t0, t1 = cue
                x, _, _ = cache.setdefault("BeamR", load("BeamR"))
                if x is not None:
                    seg = np.tile(x, int((t1 - t0) / (len(x) / SR)) + 2)[: int((t1 - t0) * SR)] * 0.6
                    fade = int(0.08 * SR)
                    seg[:fade] *= np.linspace(0, 1, fade)
                    seg[-fade:] *= np.linspace(1, 0, fade)
                    place(buf, seg, t0)
                continue
            if cue[0] == "endat":
                _, t_end, name = cue
                x, cls, p = cache.setdefault(name, load(name))
                if x is not None:
                    place(buf, x, max(0.0, t_end - len(x) / SR))
                continue
            at, name, gain = cue[:3]
            x, cls, p = cache.setdefault(name, load(name))
            hits.append({"t": at, "sound": name})
            if x is None:
                hit = {"t": at, "sound": name, "asset": p["pick"], "gain_db": gain, "volume": library_volume(p, gain)}
                if len(cue) > 3:
                    hit["stop"] = cue[3]  # звук библиотеки обрывается в этот момент дорожки
                library.append(hit)
                continue
            place(buf, x * 10 ** (gain / 20), at)
        buf = limiter(buf, 10 ** (-1.5 / 20))
        path = os.path.join(OUT, f"{track}.ogg")
        # Vorbis в libsndfile падает на длинном блоке — пишем кусками
        with sf.SoundFile(path, "w", SR, 1, format="OGG", subtype="VORBIS") as f:
            for i in range(0, len(buf), 4096):
                f.write(buf[i : i + 4096])
        meta[track] = {"file": os.path.relpath(path, ROOT).replace("\\", "/"), "seconds": length,
                       "peak_dbfs": round(20 * np.log10(float(np.max(np.abs(buf))) + 1e-9), 2),
                       "hits": hits, "library": library}
        print(track, "пик", meta[track]["peak_dbfs"], "дБ, ударов", len(hits), "из библиотеки", len(library))
    with open(os.path.join(ROOT, "scripts", "audio", "tracks.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    build()
