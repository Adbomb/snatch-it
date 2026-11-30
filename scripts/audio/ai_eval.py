"""Оценка звуков нейросетями: качество (Audiobox Aesthetics) и близость (LAION-CLAP).

Запуск — из окружения инструментов (вне репозитория, docs/memory/ARCHITECTURE.md «Инструменты вне репозитория»):
  C:\\Users\\uzhgb\\snatch-it-tools\\venv\\Scripts\\python.exe scripts/audio/ai_eval.py --out <отчёт.json>
      [--music] [--text "описание" ...] [--ref <эталон> ...] <файлы ...>

Что считает для каждого файла:
  - Audiobox Aesthetics (Meta, 2025): PQ — техническое качество, CE — «нравится слушать», CU — полезность звука,
    PC — сложность (0…10);
  - CLAP: близость к каждому текстовому описанию (--text) и к каждому эталону (--ref, «звук к звуку»), косинус −1…1.
    --music — модель CLAP для музыки (для треков), без него — общая (звуковые эффекты).
Модели и кэш — в C:\\Users\\uzhgb\\snatch-it-tools\\models (HF_HOME). Видеокарта — если есть (CUDA).
Звук читается soundfile (wav, ogg, mp3, flac). Ни от чего в игре не зависит.
"""

import argparse
import json
import os
import sys

MODELS = r"C:\Users\uzhgb\snatch-it-tools\models"
os.environ.setdefault("HF_HOME", os.path.join(MODELS, "hf"))
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # старые имена моделей (roberta-base) через xet дают 404
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402

# Предел памяти (правило владельца 2026-11-30 после зависания ПК): в модели — порциями не больше BATCH, процесс больше
# MEM_LIMIT_GB — остановить.
BATCH = 32
MEM_LIMIT_GB = 4.0


def rss_gb() -> float:
    """Память этого процесса (рабочий набор Windows), ГБ."""
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
    c = Counters()
    c.cb = ctypes.sizeof(c)
    if not k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise OSError(ctypes.get_last_error(), "K32GetProcessMemoryInfo")
    return c.WorkingSetSize / 1024**3


def guard(where: str = ""):
    """Процесс разросся больше MEM_LIMIT_GB — остановиться (не доводить ПК владельца до зависания)."""
    used = rss_gb()
    if used > MEM_LIMIT_GB:
        raise SystemExit(f"СТОП: процесс занял {used:.1f} ГБ (> {MEM_LIMIT_GB}) {where}")


def text_embed(model, texts):
    """Тексты в CLAP порциями по BATCH, без истории вычислений; нормированные векторы."""
    import contextlib

    out = []
    for i in range(0, len(texts), BATCH):
        part = texts[i : i + BATCH]
        if len(part) == 1:  # CLAP не любит порцию из одного текста
            part = part + part
        with torch.no_grad(), open(os.devnull, "w") as q, contextlib.redirect_stdout(q):
            e = model.get_text_embedding(part, use_tensor=False)
        out.append(e[: len(texts[i : i + BATCH])])
        guard("(CLAP, тексты)")
    e = np.concatenate(out)
    return e / np.linalg.norm(e, axis=1, keepdims=True)


def load(path, sr=None):
    wav, rate = sf.read(path, dtype="float32", always_2d=True)
    wav = wav.T  # каналы × сэмплы
    if sr and rate != sr:
        import librosa

        wav = np.stack([librosa.resample(ch, orig_sr=rate, target_sr=sr) for ch in wav])
        rate = sr
    return wav, rate


def aesthetics(files):
    from audiobox_aesthetics.infer import initialize_predictor

    predictor = initialize_predictor()
    out = []
    for f in files:
        wav, rate = load(f)
        res = predictor.forward([{"path": torch.from_numpy(wav), "sample_rate": rate}])[0]
        out.append({k: round(float(v), 2) for k, v in res.items()})
    return out


def clap_model(music):
    import contextlib

    with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet):  # CLAP печатает каждый слой
        return _clap_model(music)


def _clap_model(music):
    import laion_clap

    if music:
        model = laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base")
        model.load_ckpt(os.path.join(MODELS, "clap", "music_audioset_epoch_15_esc_90.14.pt"))
    else:
        model = laion_clap.CLAP_Module(enable_fusion=False)
        model.load_ckpt(os.path.join(MODELS, "clap", "630k-audioset-best.pt"))
    return model


def audio_embed(model, files):
    embs = []
    for f in files:
        wav, _ = load(f, 48000)
        mono = wav.mean(axis=0)[None, :]
        # CLAP берёт 10 с: короткий звук дополняется тишиной внутри модели
        with torch.no_grad():
            e = model.get_audio_embedding_from_data(x=mono, use_tensor=False)[0]
        embs.append(e / np.linalg.norm(e))
        guard("(CLAP, звук)")
    return np.stack(embs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--text", action="append", default=[])
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--music", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    report = {"files": [os.path.basename(f) for f in a.files], "text": a.text, "ref": [os.path.basename(r) for r in a.ref]}
    report["aesthetics"] = aesthetics(a.files + a.ref)
    model = clap_model(a.music)
    emb = audio_embed(model, a.files)
    if a.text:
        t = model.get_text_embedding(a.text, use_tensor=False)
        t = t / np.linalg.norm(t, axis=1, keepdims=True)
        report["clap_text"] = np.round(emb @ t.T, 3).tolist()
    if a.ref:
        r = audio_embed(model, a.ref)
        report["clap_ref"] = np.round(emb @ r.T, 3).tolist()
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
