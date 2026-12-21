"""Видео для отчёта дизайнеру (правило владельца 2026-11-29): MP4 H.264, ширина 1280, 30 к/с, CRF 28; звук (AAC 128k)
только если отчёт про звук. Если файл вышел больше 20 МБ — повтор с CRF +3 (до 37). Фоновый Blender (секвенсор).

Запуск: blender -b --factory-startup --python scripts/review/review_video.py -- <вход.mp4> <выход.mp4> [sound]
"""

import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]
SOUND = "sound" in argv[2:]
WIDTH, FPS, CRF, LIMIT_MB = 1280, 30, 28, 20

clip = bpy.data.movieclips.load(src)
w, h = clip.size
src_fps = clip.fps or FPS
total = clip.frame_duration


def render(crf):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = int(round(WIDTH * h / w / 2) * 2)
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.view_settings.view_transform = "Standard"  # иначе Blender накладывает AgX — цвета бледнее, чем в игре
    scene.sequence_editor_create()
    se = scene.sequence_editor
    strips = se.strips if hasattr(se, "strips") else se.sequences
    strip = strips.new_movie("src", src, channel=1, frame_start=1)
    if SOUND:
        strips.new_sound("snd", src, channel=2, frame_start=1)
    try:
        strip.transform.scale_x = scene.render.resolution_x / w
        strip.transform.scale_y = scene.render.resolution_y / h
    except AttributeError:
        pass
    # длина в кадрах 30 к/с (если исходник с другой частотой — секвенсор растягивает по времени)
    frames = int(round(total * FPS / src_fps))
    try:
        strip.frame_final_duration = frames
    except (AttributeError, TypeError):
        pass
    scene.frame_start, scene.frame_end = 1, frames
    st = scene.render.image_settings
    if hasattr(st, "media_type"):
        st.media_type = "VIDEO"
    st.file_format = "FFMPEG"
    ff = scene.render.ffmpeg
    ff.format = "MPEG4"
    ff.codec = "H264"
    ff.constant_rate_factor = "CUSTOM"
    ff.custom_constant_rate_factor = crf
    ff.ffmpeg_preset = "GOOD"
    ff.audio_codec = "AAC" if SOUND else "NONE"
    ff.audio_bitrate = 128
    scene.render.filepath = out
    bpy.ops.render.render(animation=True)


crf = CRF
while True:
    if os.path.exists(out):
        os.remove(out)
    render(crf)
    mb = os.path.getsize(out) / 1e6
    if mb <= LIMIT_MB or crf >= 37:
        break
    crf += 3
print("REVIEW_VIDEO", out, f"{mb:.1f} МБ", "CRF", crf, "звук" if SOUND else "без звука", flush=True)
