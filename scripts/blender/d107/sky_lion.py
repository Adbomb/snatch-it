"""set9 · 01 Cloud-Mane Sky Lion — небесный лев: серые объёмы на принятый скелет (владелец 2026-12-14).

Что делает: строит массы льва по суставам `set9_skeletons.LION` (суставы и поза не меняются): торс-бочка, грива-ворот
вокруг головы, голова с мордой и подбородком, рог, уши, четыре лапы в шаге (плечо → локоть → запястье, бедро →
колено → скакательный сустав) с подушками и пучками шерсти-облака на локтях и скакательных, хвост с кисточкой-пламенем,
крылья перьями (кость, кроющие, маховые до заднего края). Размеры масс сняты с листа set9 (виды спереди, сбоку,
сзади; 1 пиксель листа = 0.1 стада) — числа в таблицах ниже.
От чего зависит: set9_parts, set9_skeletons; рендер и сверка — set9_volume_blend.py, set9_volume_sheet.py.
"""

from set9_parts import J, V, blob, feather_wing, paw, tube

META = {"num": "set9-01", "id": "Set9SkyLion", "en": "Cloud-Mane Sky Lion", "ru": "Небесный лев",
        "biome": "Замок или небесный биом (решим позже)", "stage": "set9", "body": "четвероногий с крыльями",
        "ref": "set9.png, строка 01", "changes": []}
DARK = {"socket", "pupil", "nose"}
HEAD = ((0.0, -11.6, 10.6), 7.0)

j = J("sky_lion")

# торс по оси y: (y, центр z, полуширина x, полувысота z) — спина z≈9.0, живот 3.2–4.4 (вид сбоку), грудь и таз
# ±3.6–3.8 вместе с лапами (спереди и сзади)
TORSO = ((-8.2, 6.2, 2.4, 2.2), (-6.6, 6.0, 3.1, 2.8), (-4.0, 6.2, 3.2, 2.8), (-1.2, 6.6, 2.8, 2.35),
         (1.4, 6.4, 3.0, 2.65), (3.3, 6.1, 3.25, 2.9), (4.6, 6.3, 2.7, 2.4), (5.4, 6.6, 1.5, 1.4))
# грива по оси z: (z, центр y, полуширина x, полуглубина y) — верх 14.6, перед −11.4, зад −4.5, низ-«манишка» 4.4
MANE = ((4.3, -9.7, 1.3, 0.9), (5.8, -9.1, 2.9, 1.9), (8.0, -8.4, 3.6, 2.9), (10.5, -7.9, 3.9, 3.4),
        (12.6, -7.6, 3.5, 3.2), (14.0, -7.8, 2.4, 2.3), (14.8, -8.0, 1.1, 1.1))
# голова по оси y: (y, центр z, полуширина, полувысота) — лоб 12.3, нос −13.9 на высоте 9.8, морда уже
HEADR = ((-9.6, 10.5, 2.1, 2.0), (-11.2, 10.6, 2.05, 2.0), (-12.3, 10.25, 1.75, 1.75), (-13.2, 9.75, 1.35, 1.05),
         (-13.95, 9.8, 0.85, 0.65))
CHIN = ((-11.4, 8.75, 1.25, 0.65), (-12.6, 8.65, 0.95, 0.5), (-13.3, 8.85, 0.55, 0.35))
# хвост: радиусы по точкам скелета; кисточка-пламя — от tail4 за tail5 к кончику
TAIL_R = (0.62, 0.55, 0.5, 0.46, 0.44, 0.46)
TUFT = ((-6.0, 12.5, 3.7), (-7.6, 13.7, 4.3), (-9.0, 14.7, 5.6), (-10.4, 16.2, 6.8), (-11.0, 17.0, 7.4))
TUFT_R = (0.5, 1.35, 1.55, 1.0, 0.25)


def tuft(b, base, back, up, L, w, n=3, mat="body"):
    """Пучок шерсти-облака: n шипов веером из base назад (back) и вверх (up)."""
    base, back, up = V(*base), V(*back).normalized(), V(*up).normalized()
    for i in range(n):
        k = (i - (n - 1) / 2) / max(n - 1, 1)
        d = (back + up * (0.55 + 0.5 * k)).normalized()
        b.spike(base + up * (k * w * 0.8), base + up * (k * w * 0.8) + d * L * (1.0 - 0.25 * abs(k)), w, w * 0.8,
                mat=mat, uref=up)


def mane_locks(b):
    """Пряди гривы: округлые языки-клочья (как облачная грива листа, не шипы) — кольцо вокруг лица наружу и назад,
    второе кольцо за ним, третье на загривке, «манишка» вниз на груди; ядро гривы — blob MANE × 0.84."""
    import math
    for ring, yb, back, k, n in ((0, -10.0, 1.4, 1.0, 12), (1, -8.0, 2.2, 1.05, 12), (2, -6.0, 2.6, 0.9, 9)):
        for i in range(n):
            a = math.radians(90 + (360 / n) * (i + 0.5 * (ring % 2)))
            ca, sa = math.cos(a), math.sin(a)
            if sa < -0.5 and ring != 1:
                continue  # под подбородком и сзади внизу — манишка и шея
            zc = 10.0 + 0.5 * ring
            rx, rz = 3.0 * k, 3.6 * k
            base = V(ca * rx * 0.5, yb, zc + sa * rz * 0.5)
            tip = V(ca * rx * 1.3, yb + back, zc + sa * rz * 1.3 + 0.35)
            mid = base.lerp(tip, 0.55) + V(0, -0.2, 0.25)
            tube(b, [base, mid, tip], [1.25, 0.95, 0.12], flat=[0.95, 0.75, 0.1], n=6, mat="mane",
                 ref=(0, 1, 0))
    for i, x in enumerate((-1.6, 0.0, 1.6)):
        tube(b, [V(x, -9.6, 7.6), V(x * 1.1, -10.2, 6.0), V(x * 1.2, -10.4 + 0.3 * abs(x), 4.2 - 0.4 * abs(x))],
             [1.2, 0.9, 0.12], flat=[0.9, 0.7, 0.1], n=6, mat="mane")


def leg_front(b, sd):
    t = "L" if sd > 0 else "R"
    S_, E, W, T = j["sh_" + t], j["el_" + t], j["wr_" + t], j["toe_" + t]
    b.seg("UpperF" + t, "Body", S_, "leg", "hip")
    tube(b, [S_ + V(0, 0, 0.6), S_.lerp(E, 0.5), E], [1.7, 1.5, 1.3], n=10, ext=0.3)
    b.seg("LowerF" + t, "UpperF" + t, E, "leg", "knee")
    tube(b, [E, E.lerp(W, 0.5), W], [1.3, 1.2, 1.15], n=10, ext=0.25)
    tuft(b, E + V(0, 0.5, -0.4), (0, 1, 0), (0, 0, 1), 1.6, 0.55)
    b.seg("PawF" + t, "LowerF" + t, W, "paw", "ankle")
    paw(b, T, (W - T), 2.7, 2.9, 1.5)


def leg_hind(b, sd):
    t = "L" if sd > 0 else "R"
    H, K, A, F = j["hip_" + t], j["kn_" + t], j["hk_" + t], j["ft_" + t]
    b.seg("ThighB" + t, "Body", H, "leg", "hip")
    blob(b, [(H + V(0, 0.2, 1.0), 1.6, 1.7), (H.lerp(K, 0.45) + V(0, 0.3, 0), 1.75, 1.95), (K + V(0, 0.15, 0.2), 1.3, 1.25)],
         "body", n=10, p=2.2, axis=tuple(K - H))
    b.seg("ShinB" + t, "ThighB" + t, K, "leg", "knee")
    tube(b, [K, K.lerp(A, 0.5), A], [1.25, 1.05, 0.95], n=10, ext=0.25)
    tuft(b, A + V(0, 0.35, 0.2), (0, 1, 0), (0, 0, 1), 1.5, 0.5)
    b.seg("FootB" + t, "ShinB" + t, A, "paw", "ankle")
    heel = V(F.x, A.y + 0.2, 0.0)
    tube(b, [A, heel + V(0, 0, 1.0)], [0.95, 0.95], n=8, ext=0.2)
    paw(b, F, heel - F, max((heel - F).length, 2.4), 2.8, 1.45)


def build(b):
    b.body_at(j["mid"])
    blob(b, [(V(0, y, zc), a, c) for y, zc, a, c in TORSO], "body", n=14, p=2.3, axis=(0, 1, 0))
    for sd in (1, -1):
        leg_front(b, sd)
        leg_hind(b, sd)
    # хвост
    b.seg("Tail", "Body", j["tail0"], "tail", "tail")
    tube(b, [j["pel"], j["tail0"], j["tail1"], j["tail2"], j["tail3"], j["tail4"]], TAIL_R, n=8)
    b.seg("Tail2", "Tail", j["tail4"], "tail", "tail")
    tube(b, [V(*p) for p in TUFT], TUFT_R, n=10)
    # грива и голова
    b.seg("Neck", "Body", j["neck"], "head", "neck")
    blob(b, [(V(0, yc, z), a * 0.84, c * 0.84) for z, yc, a, c in MANE], "mane", n=16, p=2.0)  # ядро гривы
    mane_locks(b)
    b.seg("Head", "Neck", j["head"], "head", "neck")
    blob(b, [(V(0, y, zc), a, c) for y, zc, a, c in HEADR], "body", n=12, p=2.6, axis=(0, 1, 0))
    b.seg("Jaw", "Head", V(0, -11.2, 8.9), "jaw")
    blob(b, [(V(0, y, zc), a, c) for y, zc, a, c in CHIN], "body", n=10, p=2.0, axis=(0, 1, 0))
    b.seg("Head")
    tube(b, [j["horn0"] + V(0, 0.35, -0.5), j["horn0"].lerp(j["horn1"], 0.45), j["horn1"]], [0.62, 0.36, 0.04],
         n=8, mat="horn")
    for sd in (1, -1):
        e = j["ear_" + ("L" if sd > 0 else "R")]
        tube(b, [e + V(-sd * 0.3, 0.3, -1.0), e + V(0, -0.4, 0.0), e + V(sd * 0.15, -0.6, 0.9)], [0.95, 0.8, 0.15],
             flat=[0.5, 0.42, 0.1], n=8)
    # крылья: кость по суставам, задний край — от корня через f3, f2, f1 к кончику
    for sd in (1, -1):
        t = "L" if sd > 0 else "R"
        b.seg("Wing" + t, "Body", j["w0_" + t], "wing")
        lead = [j["w0_" + t], V(sd * 4.8, -4.0, 13.0), j["w1_" + t], j["w2_" + t], j["w3_" + t]]
        trail = [V(sd * 2.8, -1.5, 9.0), j["f3_" + t], j["f2_" + t], j["f1_" + t], j["w3_" + t]]
        feather_wing(b, lead, trail, n=12, t=0.32, cover=0.45, arm=(0.95, 0.4))
