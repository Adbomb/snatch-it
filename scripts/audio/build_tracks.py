"""Дорожки показа (правка дизайнера 2026-11-29: «звук сцены — цельной дорожкой по таймлайну на каждый тип показа;
анимация и камера — на ударах дорожки»).

Таймлайны замерены в игре (журнал звуков ThrowController, 2026-11-29): время от удара Ловибума о землю (Normal, Full*)
или от начала второго акта (Boss), с учётом замедлений. Те же моменты — события показа (вспышки, позы, хлопок, планы
камеры), поэтому удары дорожки и картинка совпадают; проверка — scripts/audio/autocheck.py (±50 мс).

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

# громкость звука в дорожке, дБ RMS (по звучащей части)
LEVEL = {"pop": -17, "ding": -18, "whoosh": -20, "boom": -15, "jingle": -15, "sparkle": -19}

# удары: (время, звук, поправка дБ); ("beam", начало, конец) — петля гула луча; ("endat", время, звук) — звук
# кончается в этот момент (нарастание к раскрытию, втягивание к хлопку)
NORMAL = [
    (0.00, "LandR", 0), (0.58, "DingR", 0), ("beam", 1.40, 2.80), ("endat", 2.80, "PullR"), (2.80, "PopR", 0),
]


def full(tada):
    return [
        (0.00, "LandR", 0), ("endat", 3.62, "RiserR"), (3.73, "RevealBoomR", 0), ("beam", 5.83, 9.37),
        (6.22, "YankR", 0), (6.92, "SkidR", 0), (7.62, "ScratchR", 0), ("endat", 9.37, "PullR"), (9.37, "PopR", 1),
        (9.53, tada, 0), (9.78, "WobbleR", -3), (10.52, "WobbleR", -3), (11.27, "WobbleR", -3), (11.63, "ClickR", 0),
    ]


BOSS = [
    (0.00, "RumbleR", -2), (0.27, "HeartR", -2), (1.67, "HeartR", -1), (2.94, "BossLandR", 2), (3.13, "GrowlR", 0),
    ("beam", 4.27, 12.14), (5.74, "SnapR", 0), (6.05, "GrowlR", -3), (8.33, "SnapR", 0), (8.65, "GrowlR", -2),
    (9.27, "SnapR", -3), (11.53, "YankR", 0), ("endat", 12.14, "PullR"), (12.14, "PopR", 2), (12.30, "BossTaDaR", 1),
    (12.33, "WobbleR", -4), (12.67, "WobbleR", -4), (13.00, "WobbleR", -4), (13.20, "ClickR", 0),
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
    p = PICK[name]
    if p["source"] != "ElevenLabs":
        return None, p["class"], p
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
    meta = {}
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
            at, name, gain = cue
            x, cls, p = cache.setdefault(name, load(name))
            hits.append({"t": at, "sound": name})
            if x is None:
                library.append({"t": at, "sound": name, "asset": p["pick"], "gain_db": gain})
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
