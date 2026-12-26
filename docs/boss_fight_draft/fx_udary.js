// Удары, молнии, следы лап, рёв, разрушение, лучи Ловибума, поимка, приземление, победа.
// Время эффектов — часы мира w0 (в слоу-мо замедляются); молнии — секунды показа T.
// В Roblox: ленты — Beam/Trail с мягкой картинкой, G.quad — ParticleEmitter или Decal на прозрачной детали, G.cube — детали.
import * as THREE from './node_modules/three/build/three.module.js'
import { V, D, clamp, lerp, sm, ramp, pt } from './kit.js'
import { Tof, Wof, Sp } from './tempo.js'
import { S, beams } from './fight.js'
// трещины во все стороны от удара (1024, белые на прозрачном)
const TRESH = await new THREE.TextureLoader().loadAsync('vfx/new_treshchiny.png')
TRESH.colorSpace = THREE.SRGBColorSpace
TRESH.anisotropy = 4
const UP = V(0, 1, 0),
  ICE = '#bfeaff',
  BLUE = '#2f9dff',
  GOLD = '#ffc55a'
// ── ленты одним списком: 3 точки поперёк, края прозрачные
const MAX = 14000
function lentaOf(G) {
  if (G._lenta) return G._lenta
  const g = new THREE.BufferGeometry(),
    p = new Float32Array(MAX * 3),
    c = new Float32Array(MAX * 4),
    ix = new Uint32Array(MAX * 4)
  g.setAttribute('position', new THREE.BufferAttribute(p, 3))
  g.setAttribute('color', new THREE.BufferAttribute(c, 4))
  g.setIndex(new THREE.BufferAttribute(ix, 1))
  const m = new THREE.Mesh(
    g,
    new THREE.MeshBasicMaterial({
      vertexColors: true,
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
      fog: false,
    }),
  )
  m.frustumCulled = false
  G.sc.add(m)
  const L = { m, n: 0, k: 0 },
    d = V(0, 0, 0),
    v = V(0, 0, 0),
    C = new THREE.Color()
  L.begin = () => {
    L.n = L.k = 0
    g.setDrawRange(0, 0)
  }
  // pts — точки; w(u), o(u) — ширина и непрозрачность вдоль; c — цвет; up — плоскость ленты (нет — лицом к камере)
  L.put = (pts, w, col, o, up) => {
    const N = pts.length
    if (N < 2 || L.n + N * 3 > MAX) return
    C.set(col)
    for (let i = 0; i < N; i++) {
      const u = i / (N - 1),
        a = pts[Math.max(0, i - 1)],
        b = pts[Math.min(N - 1, i + 1)]
      d.copy(b).sub(a)
      v.copy(up || G.cam.position)
      if (!up) v.sub(pts[i])
      d.cross(v).normalize().multiplyScalar(w(u) / 2)
      const al = clamp(o(u))
      for (let q = -1; q < 2; q++) {
        const j = L.n + i * 3 + q + 1
        p[j * 3] = pts[i].x + d.x * q
        p[j * 3 + 1] = pts[i].y + d.y * q
        p[j * 3 + 2] = pts[i].z + d.z * q
        c[j * 4] = C.r
        c[j * 4 + 1] = C.g
        c[j * 4 + 2] = C.b
        c[j * 4 + 3] = q ? 0 : al
      }
      if (i < N - 1) {
        const j = L.n + i * 3
        for (const e of [0, 1]) for (const z of [0, 3, 1, 1, 3, 4]) ix[L.k++] = j + e + z
      }
    }
    L.n += N * 3
    g.setDrawRange(0, L.k)
    g.attributes.position.needsUpdate = g.attributes.color.needsUpdate = g.index.needsUpdate = true
  }
  return (G._lenta = L)
}
// ломаная: середина каждого отрезка уходит вбок, на каждом шаге вдвое слабее
const lom = (a, b, R, amp, n) => {
  let p = [a, b],
    z = a.distanceTo(b) * amp
  for (let l = 0; l < n; l++, z *= 0.55) {
    const q = [p[0]]
    for (let i = 1; i < p.length; i++)
      q.push(
        p[i - 1]
          .clone()
          .lerp(p[i], 0.42 + R() * 0.16)
          .add(V((R() - 0.5) * z, (R() - 0.5) * z * 0.5, (R() - 0.5) * z)),
        p[i],
      )
    p = q
  }
  return p
}
// Молния a→b. t — секунды показа от удара (нарисует сама себя: прорастает, 3 раза меняет форму, гаснет тонким следом).
// w — толщина (1 = тонкая линия на экране при любой дали), n — ветвей, zhit — сколько живёт, c/halo — цвет, o — яркость.
// В Roblox: цепочка Beam между точками (ствол 16–32 отрезка, ветви по 8), после удара форма меняется 3 раза.
export function molniya(G, { a, b, t, w = 1, n = 7, zhit = 0.75, seed = 1, c = '#f4f9ff', halo = '#4a8dff', o = 1, amp = 0.2 }) {
  if (t < 0 || t > zhit) return 0
  const L = lentaOf(G),
    f = t < 0.1 ? 0 : t < 0.23 ? 1 : t < 0.38 ? 2 : 3,
    t0 = [0, 0.1, 0.23, 0.38][f],
    k = f < 3 ? 1 - 0.45 * clamp((t - t0) / 0.1) : 0.42 * Math.pow(1 - (t - t0) / (zhit - t0), 1.5),
    grow = clamp(t / 0.05 + 0.15),
    R = G.rnd(seed * 17 + Math.min(f, 2) * 5 + 3),
    len = a.distanceTo(b),
    px = (p) => (p.distanceTo(G.cam.position) * Math.tan((G.cam.fov * D) / 2)) / 270,
    // крупный изгиб общий для всех форм, мелкий — свой
    R0 = G.rnd(seed * 31 + 11),
    mid = [a, a.clone().lerp(b, 0.36), a.clone().lerp(b, 0.7), b].map((p, i) =>
      i % 3 ? p.add(V((R0() - 0.5) * len * amp * 1.5, 0, (R0() - 0.5) * len * amp)) : p,
    )
  let st = []
  for (let i = 0; i < 3; i++) st = st.concat(lom(mid[i], mid[i + 1], R, amp * 1.1, 4).slice(i ? 1 : 0))
  st = st.slice(0, Math.max(2, Math.ceil(st.length * grow)))
  const line = (p, z, al) => {
    const e = px(p[0].clone().lerp(p[p.length - 1], 0.5)) * w,
      tp = z < 1 ? (u) => 1 - 0.85 * u : (u) => 1 - 0.25 * u
    L.put(p, (u) => 34 * z * e * tp(u), halo, () => 0.2 * al * k * o)
    L.put(p, (u) => 11 * z * e * tp(u), halo, () => 0.6 * al * k * o)
    L.put(p, (u) => Math.max(1.6, 5 * z * tp(u)) * e * (f < 3 ? 1 : 0.6), c, (u) => al * k * o * (z < 1 ? 1.15 - u : 1))
  }
  line(st, 1, 1)
  const dir = b.clone().sub(a).normalize(),
    vet = (p, l, sgn, z, deep) => {
      const an = (0.45 + R() * 0.6) * sgn,
        d = V(dir.x * Math.cos(an) - dir.y * Math.sin(an), dir.x * Math.sin(an) + dir.y * Math.cos(an), dir.z + (R() - 0.5) * 0.7).normalize(),
        q = lom(p, p.clone().addScaledVector(d, l), R, 0.24, 3)
      line(q, z, 0.9)
      if (deep) for (let i = 0; i < 2; i++) vet(q[2 + i * 3 + Math.floor(R() * 2)], l * (0.35 + R() * 0.25), i ? sgn : -sgn * 0.6, z * 0.62, 0)
    }
  for (let q = 0; q < n; q++) {
    const u = 0.1 + (0.75 * (q + R())) / n,
      i = Math.floor(u * 48)
    if (i < st.length) vet(st[i], len * (0.13 + R() * 0.2) * (1.15 - u), (q + seed) % 2 ? 1 : -1, 0.55, 1)
  }
  return k * o
}
// ── куда бьют молнии: s — время, a — туча, b — место удара (земля: зола и трещины остаются)
export const BOLT = [
  { s: 1.6, a: pt(-10, 150, 115), b: pt(9, 126, 0), n: 9 },
  { s: 3.92, a: pt(26, 60, 100), b: pt(33, 34, 36), n: 6 },
  { s: 5.12, a: pt(-52, 20, 90), b: pt(-34, 9, 20), n: 7 },
  { s: 6.86, a: pt(30, 40, 95), b: pt(15, 16, 0), n: 8 },
  { s: 8.72, a: pt(-34, -120, 95), b: pt(-20, -92, 0), n: 8 },
  { s: 10.0, a: pt(-22, -66, 95), b: pt(-14, -52, 0), n: 8 },
]
// ── удары о землю: r — докуда идёт волна, h — высота плит, tr — размер трещин, n — комьев
const UDAR = [
  { s: 2.99, p: pt(0, 2), r: 25, h: 4.2, tr: 25, n: 44, c: ICE },
  { s: 4.66, p: pt(-12, -9.6), r: 12, h: 1.9, tr: 11, n: 22, c: ICE, dir: V(-1, 0, 0.12) },
  { s: 5.38, p: pt(-5.4, -6.6), r: 27, h: 3.4, tr: 25, n: 36, c: ICE },
  { s: 7.98, p: pt(0, -54), r: 11, h: 1.7, tr: 11, n: 14, c: ICE },
  { s: 8.39, p: pt(-1.5, -67), r: 21, h: 3.0, tr: 21, n: 44, c: ICE, dir: V(0.25, 0, 1) },
  { s: 9.54, p: pt(-0.8, -64), r: 11, h: 2.0, tr: 0, n: 16, c: ICE },
  { s: 12.05, p: pt(0, -23.6), r: 14, h: 1.7, tr: 10, n: 16, c: GOLD, gero: 1 },
]
const HEAL = 12.78, // золотое кольцо бежит по земле: плиты ложатся на место
  VH = 62
export function make(G) {
  const { VT, quad, glow, cube, rnd, F, frameAt, floorC, dirt, cam } = G,
    L = lentaOf(G),
    svet = new THREE.PointLight('#9fdcff', 0, 60, 1.3)
  G.sc.add(svet)
  for (const u of UDAR) {
    u.w = Wof(u.s)
    u.p.y = 0
  }
  const wH = Wof(HEAL),
    healed = (p, w0) => w0 - wH - Math.hypot(p.x, p.z - 23.6) / VH
  // клетки, где потом стоят лапы и игрок: там ничего не лежит
  const STEP = 4,
    key = (x, z) => Math.round(x / STEP) + ',' + Math.round(z / STEP),
    busy = new Map()
  F.forEach((f, i) => {
    if (i % 3) return
    for (const p of [f.pl, ...Object.values(f.paws)]) if (p.y < 1.5) busy.set(key(p.x, p.z), f.t)
    // и перед низкой камерой пусто
    const e = G.C[i].eye
    if (e.y < 4 && f.t < 11.4) for (let a = -3; a < 4; a++) for (let b = -3; b < 4; b++) busy.set(key(e.x + a * STEP, e.z + b * STEP), f.t)
    // длинный объектив: чист весь коридор до бойцов
    if (e.y < 4 && f.t < 11.4 && G.C[i].fov < 45) {
      const n = G.C[i].look.clone().sub(e).setY(0).normalize()
      for (let d = 0; d < 48; d += 3) for (let a = -10; a <= 10; a += 3) busy.set(key(e.x + n.x * d - n.z * a, e.z + n.z * d + n.x * a), f.t)
    }
  })
  // плиты: у каждой клетки список ударов, которые её подняли
  const cells = new Map()
  for (const u of UDAR) {
    const R = rnd(Math.round(u.s * 100)),
      N = Math.ceil(u.r / STEP) + 1
    for (let a = -N; a <= N; a++)
      for (let b = -N; b <= N; b++) {
        const x = (Math.round(u.p.x / STEP) + a) * STEP,
          z = (Math.round(u.p.z / STEP) + b) * STEP,
          dx = x - u.p.x,
          dz = z - u.p.z,
          r = Math.hypot(dx, dz),
          j = R(),
          e = R()
        if (r > u.r || r < (u.gero ? 3.6 : 1.5)) continue
        // у направленных ударов земля встаёт валом впереди
        const al = u.dir ? clamp(0.35 + 0.75 * ((dx * u.dir.x + dz * u.dir.z) / r)) : 1
        if (al < 0.1) continue
        const k = key(x, z),
          q = r / u.r,
          // где лягут борозды от когтей, плит нет
          free = !(busy.get(k) > u.s) && !(x < -9 && x > -29 && Math.abs(z - 9.6) < 5),
          lie = free && q > 0.3 && q < 0.85 && j < (u.gero ? 0.85 : 0.5) ? (0.35 + e * 0.9) * (u.dir ? 0.5 + al * 0.9 : 1) : 0
        if (!cells.has(k)) cells.set(k, { x, z, a: [], c: (Math.round((x + 50) / 12) + Math.round((z + 500) / 12)) % 2 })
        cells.get(k).a.push({ u, r, dx: dx / r, dz: dz / r, h: u.h * al * (1 - q * 0.55) * (0.75 + 0.5 * e), lie, j })
      }
  }
  // у низкой камеры плиты и комья уходят в землю; чем длиннее объектив, тем дальше
  const near = (n) => n * Math.max(1, 62 / cam.fov)
  const plity = (w0) => {
    for (const c of cells.values()) {
      let y = 0,
        tx = 0,
        tz = 0
      for (const q of c.a) {
        const d = w0 - q.u.w - q.r / 52
        if (d < 0) break
        const up = d < 0.1 ? sm(d / 0.1) : 0.5 + 0.5 * Math.cos(Math.PI * clamp((d - 0.1) / 0.5)),
          s0 = d < 0.1 ? 1 : 0,
          h = Math.max(q.h * up + q.lie * (1 - up) * (1 - s0), y * s0 * (1 - up)),
          an = q.h * up * 0.17 + (1 - up) * q.lie * 0.36
        y = Math.max(h, d < 0.1 ? y : 0)
        tx = q.dz * an
        tz = -q.dx * an
      }
      const he = healed(c, w0)
      if (he > 0) y *= 1 - ramp(he, 0, 0.25)
      y *= sm((Math.hypot(c.x - cam.position.x, c.z - cam.position.z) - near(9)) / 6)
      if (y < 0.07) continue
      const j = c.a[0].j - 0.5
      cube(V(c.x, y - 0.1, c.z), [3.7, 0.5, 3.7], [tx, j * 0.3, tz], floorC[c.c])
      cube(V(c.x + tz * 0.8, y - 1.0, c.z - tx * 0.8), [3.5, 1.4, 3.5], [tx, j * 0.3, tz], dirt[1])
    }
  }
  // трещины: растут от точки удара; add — свет в них
  const treshchiny = (p, z, c, o, add, y, roll) =>
    quad(TRESH, { p: V(p.x, y, p.z), w: z * 2.5, c, o, add, n: UP, roll, order: add ? 2 : 1 })
  const pyl = (p, z, k, o, c = '#9db9d2', roll = 0) =>
    k > 0 && k < 1 && quad(VT.dust_4x4, { p, w: z, c, o: o * (1 - k * k) * sm((p.distanceTo(cam.position) - z * 0.7) / 8), cell: 1 + k * 7, grid: [4, 4], roll, order: 3 })
  const kolco = (p, r, c, o, add = false) => quad(VT.shock_ring, { p, w: r * 2.3, c, o, add, n: UP, order: 3 })
  // капли: подпрыгивают и падают
  const kapli = (p, r0, r1, n, d, v, seed, c = ICE) => {
    const R = rnd(seed)
    for (let q = 0; q < n; q++) {
      const a = R() * 6.283,
        r = lerp(r0, r1, Math.sqrt(R())),
        e = d - r / 60 - R() * 0.06,
        vy = v * (0.5 + R() * 0.7),
        x = p.x + Math.cos(a) * r * (1 + clamp(e) * 0.25),
        z = p.z + Math.sin(a) * r * (1 + clamp(e) * 0.25),
        y = vy * e - 34 * e * e
      if (e < 0 || y < 0) continue
      const s = 0.25 + Math.abs(vy - 68 * e) * 0.03
      L.put([V(x, y, z), V(x, y + s * 0.5, z), V(x, y + s, z)], () => 0.13, c, (u) => 0.85 * Math.sin(u * 3.14 + 0.01))
    }
  }
  const iskry = (p, n, d, v, seed, c, up = 0.3, g = 30, zhit = 0.6, w = 0.22) => {
    if (d < 0 || d > zhit) return
    const R = rnd(seed)
    for (let q = 0; q < n; q++) {
      const a = V(R() - 0.5, R() - 0.5 + up, R() - 0.5)
          .normalize()
          .multiplyScalar(v * (0.45 + R() * 0.75)),
        at = (e) => p.clone().addScaledVector(a, (1 - Math.exp(-e * 3)) / 3).add(V(0, -g * 0.5 * e * e, 0)),
        e = d * (0.8 + R() * 0.4)
      L.put([at(Math.max(0, e - 0.07)), at(Math.max(0, e - 0.045)), at(Math.max(0, e - 0.02)), at(e)], (u) => w * (0.15 + 1.7 * u * (1.15 - u)), c, (u) => (0.15 + u) * Math.pow(1 - d / zhit, 0.7) * 1.2)
    }
  }
  const udary = (o) => {
    const { w0, t } = o
    for (const u of UDAR) {
      // +0.035 — на остановке удара комья и кольцо уже видны
      const d = w0 - u.w + 0.035
      if (w0 < u.w) continue
      const he = healed(u.p, w0),
        al = 1 - ramp(he, 0, 0.3)
      if (al <= 0) continue
      const R = rnd(Math.round(u.s * 100) + 7),
        tr = u.tr * (0.3 + 0.7 * clamp(d / 0.14)),
        yy = 0.12 + u.s * 0.008
      // яма и трещины остаются, свет в них гаснет
      quad(VT.glow, { p: u.p.clone().setY(yy), w: u.r * (u.gero ? 1.1 : 1.5), c: '#03050a', o: 0.62 * al, n: UP, order: 1 })
      if (u.tr) {
        treshchiny(u.p, tr, '#02040a', 0.95 * al, false, yy + 0.02, u.s * 10)
        const hot = u.gero ? 0.9 * Math.exp(-Math.max(0, d - 0.07) * 11) + 0.5 * puls(t) : Math.exp(-Math.max(0, d - 0.15) * 2.1)
        if (hot > 0.02) {
          treshchiny(u.p, tr, u.gero ? '#ffc25a' : '#8fdcff', hot * al, true, yy + 0.06, u.s * 10)
          treshchiny(u.p, tr, '#ffffff', hot * hot * al * 0.8, false, yy + 0.07, u.s * 10)
          quad(VT.glow, { p: u.p.clone().setY(yy + 0.1), w: u.tr * 0.9, c: u.gero ? '#ff9d2e' : BLUE, o: 0.75 * hot * al, add: true, n: UP, order: 2 })
        }
      }
      // комья: летят дугой, крупные остаются лежать
      const g = 78
      for (let q = 0; q < u.n; q++) {
        let a = R() * 6.283
        if (u.dir) a = Math.atan2(u.dir.z, u.dir.x) + (R() - 0.5) * 2.6
        const sp = (7 + R() * 21) * (0.5 + u.r / 42),
          vy = (13 + R() * 30) * (0.35 + u.h / 5),
          z = (0.45 + R() * R() * 1.9) * (0.6 + u.h / 7),
          r0 = u.gero ? 4.5 : 2.5,
          land = (2 * vy) / g,
          e = Math.min(d, land),
          rr = r0 + sp * e + (d > land ? 1.6 * (1 - Math.exp(-(d - land) * 5)) : 0),
          x = u.p.x + Math.cos(a) * rr,
          zz = u.p.z + Math.sin(a) * rr,
          c1 = R(),
          c2 = R(),
          c3 = R(),
          stay = z > 0.95 && !(busy.get(key(x, zz)) > u.s)
        let y = vy * e - (g / 2) * e * e
        if (d > land) y = Math.max(0, Math.sin((d - land) * 11) * 0.9 * clamp(1 - (d - land) * 2.8))
        // у самой камеры ком не нужен: закрывает кадр
        const p = V(x, y + z * 0.3, zz),
          k = (stay ? al : 1 - ramp(d - land, 0.1, 0.5)) * sm((p.distanceTo(cam.position) - near(5 * z)) / 8)
        if (k > 0.02) cube(p, z * k, [e * (4 + c1 * 8), c2 * 6, e * c3 * 8], c1 > 0.42 ? dirt[Math.floor(c2 * 3)] : floorC[Math.floor(c2 * 2)])
      }
      if (d > 1.6) continue
      // вспышка под лапами, кольцо ветра и пыль по земле
      quad(VT.glow, { p: u.p.clone().setY(2), w: u.r * 1.9, c: u.gero ? '#ffb95a' : '#3fa9ff', o: (u.gero ? 0.36 : 0.3 + u.r * 0.02) * Math.exp(-d * 9), add: true, order: 3 })
      quad(VT.spark, { p: u.p.clone().setY(1.6), w: u.r * 1.4, c: '#e8f8ff', o: Math.exp(-d * 13), add: true, order: 3 })
      const e = 1 - Math.exp(-d * 4.2)
      kolco(u.p.clone().setY(0.5), 2 + u.r * 1.7 * e, u.c, 0.95 * Math.exp(-d * 4.5))
      kolco(u.p.clone().setY(0.8), 1 + u.r * 1.15 * e, '#ffffff', 0.5 * Math.exp(-d * 6))
      // корона брызг с мокрой земли: струи встают кольцом и ложатся наружу
      const nk = Math.round(u.r * 1.7)
      for (let q = 0; q < nk; q++) {
        const a = ((q + R() * 0.8) / nk) * 6.283
        const hh = (0.6 + R() * 0.8) * u.h * 2.3,
          sp = u.r * (0.35 + R() * 0.3),
          zh = 0.42 + R() * 0.25,
          k = d / zh,
          r0 = u.r * 0.16 + sp * k * 0.8,
          al2 = u.dir ? clamp(0.3 + Math.cos(a) * u.dir.x + Math.sin(a) * u.dir.z) : 1
        if (k >= 1 || al2 <= 0) continue
        const P = []
        for (let i = 0; i <= 8; i++) {
          const m = i / 8,
            up = Math.sin(Math.min(1, k * 1.7) * 1.57) * hh * m * (1 - k * k * 0.7),
            rr = r0 + m * m * sp * (0.5 + k * 1.1)
          P.push(V(u.p.x + Math.cos(a) * rr, Math.max(0.1, up - m * m * k * hh * 0.5), u.p.z + Math.sin(a) * rr))
        }
        const c = u.gero ? '#ffd9a0' : '#7fc6f2',
          f = (1 - k) * al2 * sm((P[4].distanceTo(cam.position) - 3) / 8)
        L.put(P, (m) => (0.7 + 1.5 * m) * (0.5 + u.r / 30), c, (m) => 0.34 * f * (1 - m * 0.8))
        L.put(P, (m) => 0.3 + 0.35 * m, '#ffffff', (m) => 0.75 * f * (1 - m))
      }
      const np = Math.round(6 + u.r * 0.7)
      for (let q = 0; q < np; q++) {
        const a = ((q + R() * 0.7) / np) * 6.283
        const k = clamp(d / (0.75 + R() * 0.55)),
          rr = u.r * (0.22 + 0.95 * (1 - Math.pow(1 - k, 3))) * (0.85 + R() * 0.3),
          z = (0.34 + 0.24 * R()) * u.r * (0.5 + 0.9 * k)
        pyl(V(u.p.x + Math.cos(a) * rr, z * 0.34 + k * 1.5, u.p.z + Math.sin(a) * rr), z, k * 0.96 + 0.01, 0.6, u.gero ? '#c9b89a' : '#9db9d2', R() * 6)
      }
      kapli(u.p, 3, u.r * 1.5, Math.round(u.r * 5), d, 9 + u.h * 3, u.s * 77, u.gero ? '#ffe9bd' : ICE)
      iskry(u.p.clone().setY(1), Math.round(u.r * 1.2), d, 26 + u.r * 1.6, u.s * 55, u.gero ? '#ffd98a' : '#d9f4ff', 0.55)
    }
  }
  // камни со стен каньона
  const KAMNI = [
      [2.99, 2, 14],
      [3.9, -4, 8],
      [5.38, -6, 12],
      [8.39, -66, 14],
    ].map(([s, f, n]) => ({ w: Wof(s), f, n, s })),
    kamni = (w0) => {
      for (const k of KAMNI) {
        const d0 = w0 - k.w
        if (d0 < 0 || d0 > 2.6) continue
        const R = rnd(k.s * 90)
        for (let q = 0; q < k.n; q++) {
          const sd = q % 2 ? 1 : -1,
            d = d0 - 0.12 - R() * 0.5,
            z = 1 + R() * 2.2,
            x = sd * (39 - R() * 4 - clamp(d) * 5),
            y = 37 - 32 * d * d,
            zz = -(k.f + (R() - 0.5) * 64),
            a = R() * 6
          if (d < 0) continue
          if (y > -1) cube(V(x, y, zz), z, [a + d * 5, a, d * 4], dirt[q % 3])
          for (let i = 0; i < 2; i++) pyl(V(sd * 38, 35 - d * 14 * (1 + i), zz + i * 2), 6 + d * 7, d / 2.2, 0.28, '#7f9cbc', a)
        }
      }
    }
  // ── молнии и следы от них
  const molnii = (o) => {
    BOLT.forEach((b, i) => {
      const t = o.T - Tof(b.s)
      if (t < 0 || o.t > 12.9) return
      const k = molniya(G, { ...b, t, seed: i + 2 }),
        gr = b.b.y < 1
      if (gr && o.t < 11) {
        const p = b.b.clone().setY(0.14)
        quad(VT.glow, { p, w: 11, c: '#02030a', o: 0.85, n: UP, order: 1 })
        treshchiny(p, 9, '#02040a', 0.9, false, 0.16, i)
        const hot = Math.exp(-t * 1.6)
        if (hot > 0.03) treshchiny(p, 9, '#8fd8ff', hot, true, 0.2, i)
      }
      if (t > 1.2) return
      const f = Math.exp(-t * 7),
        z = Math.max(5, b.b.distanceTo(cam.position) * Math.tan((cam.fov * D) / 2) * 0.22)
      glow.put(b.b.clone().setY(b.b.y + 0.8), z * 1.7, '#5fb2ff', 0.8 * f)
      quad(VT.spark, { p: b.b.clone().setY(b.b.y + 0.8), w: z * 1.5, c: '#ffffff', o: f, add: true, roll: 0.3 * i, order: 4 })
      iskry(b.b.clone().setY(b.b.y + 0.4), 16, t, 34, i + 70, '#d6ecff', 0.6, 44, 0.8, z * 0.035)
      if (gr) kolco(b.b.clone().setY(0.4), 2 + 16 * (1 - Math.exp(-t * 6)), '#9fd8ff', 0.8 * Math.exp(-t * 5))
    })
  }
  // ── шаги: где и когда лапа коснулась земли
  const SHAG = []
  for (const l of ['FL', 'FR', 'BL', 'BR'])
    for (let i = 2; i < F.length; i++) {
      const a = F[i - 1].paws[l].y,
        b = F[i].paws[l].y
      if (a >= 0.45 && b < 0.45 && F[i].t < 9.3) SHAG.push({ w: Wof(F[i].t), t: F[i].t, p: F[i].paws[l].clone().setY(0) })
    }
  // приземления игрока
  for (const t of [3.48, 4.96, 6.38]) SHAG.push({ w: Wof(t), t, p: F[frameAt(t)].pl.clone().setY(0), k: 1.5 })
  const shagi = (w0) => {
    for (const s of SHAG) {
      const d = w0 - s.w
      if (d < 0 || d > 0.9) continue
      const R = rnd(s.t * 1000),
        z = s.k || 1
      kolco(s.p.clone().setY(0.3), 1.5 + 6 * z * (1 - Math.exp(-d * 8)), ICE, 0.5 * Math.exp(-d * 7))
      kapli(s.p, 0.6, 5 * z, 9 * z * z, d, 13, s.t * 333)
      for (let q = 0; q < 3; q++) {
        const a = R() * 6.28,
          k = d / (0.55 + R() * 0.35)
        pyl(s.p.clone().add(V(Math.cos(a) * (1 + k * 2.6), 1 + k * 1.3, Math.sin(a) * (1 + k * 2.6))), 2.6 + k * 4.4, k, 0.5, '#93b2d0', a)
      }
    }
  }
  // юз игрока: пена капель и пыль из-под ног
  const YUZ = [
    [3.46, 3.7],
    [3.72, 4.2],
    [6.37, 6.74],
    [7.3, 7.92],
  ]
  const yuz = (o) => {
    for (const [a, b] of YUZ)
      for (let s = Math.ceil(Math.max(a, o.t - 0.4) / 0.02) * 0.02; s < Math.min(b, o.t); s += 0.02) {
        const d = o.w0 - Wof(s),
          i = frameAt(s),
          p = F[i].pl,
          v = p.clone().sub(F[Math.max(0, i - 4)].pl),
          R = rnd(Math.round(s * 1000))
        if (d > 0.6 || v.length() < 0.12) continue
        v.normalize()
        const q = V(p.x + (R() - 0.5) * 2, 0, p.z + (R() - 0.5) * 1.4)
        pyl(q.clone().setY(0.5 + d * 2.4), 1.2 + d * 7, d / 0.55, 0.42, '#a9c6e0', R() * 6)
        for (let j = 0; j < 3; j++) {
          const w = V(-v.x * 3 + (R() - 0.5) * 13, 4 + R() * 9, -v.z * 3 + (R() - 0.5) * 13),
            at = (e) => q.clone().addScaledVector(w, e).add(V(0, -17 * e * e, 0)),
            e = at(d)
          if (e.y > 0) L.put([at(Math.max(0, d - 0.04)), e], () => 0.11, ICE, (u) => 0.2 + u * 0.8)
        }
      }
  }
  // ── след лапы: яркая дуга из трёх когтей; после удара — три борозды
  const DUGI = [
      { a: 2.8, b: 2.99, l: ['FL', 'FR'], w: 1.5 },
      { a: 4.53, b: 4.665, l: ['FL'], w: 1.9, big: 1 },
      { a: 5.28, b: 5.385, l: ['FL', 'FR'], w: 1.9 },
    ],
    dugi = (o) => {
      for (const g of DUGI) {
        const d = o.w0 - Wof(g.b),
          f = d < 0 ? 1 : Math.exp(-d * (g.big ? 6 : 10)),
          hv = (u) => u * f * (1 - u * 0.75 * clamp(d * 9))
        if (o.t < g.a || f < 0.03) continue
        for (const l of g.l) {
          const e = Math.min(o.t, g.b),
            s0 = Math.max(g.a, e - (g.big ? 0.12 : 0.08)),
            P = []
          for (let k = 0; k <= 26; k++) P.push(G.pw(lerp(s0, e, k / 26), l).add(V(0, 0.7, 0)))
          const sd = P[26].clone().sub(P[0]).cross(cam.position.clone().sub(P[13])).normalize()
          for (const j of g.big ? [-1, 0, 1] : [0]) {
            const q = P.map((p) => p.clone().addScaledVector(sd, j * 1.9))
            L.put(q, (u) => g.w * 2.2 * Math.sin(u * 3), '#1c7de0', (u) => 0.4 * hv(u))
            L.put(q, (u) => g.w * 0.9 * Math.sin(u * 3), '#6fd0ff', (u) => 0.75 * hv(u))
            L.put(q, (u) => g.w * 0.3 * Math.sin(u * 3), '#ffffff', (u) => 1.1 * hv(u))
          }
        }
      }
      // борозды от когтей рвутся дальше лапы, в сторону игрока
      for (const j of [-1, 0, 1]) borozda(o, 4.655, pt(-9.5, -9.4 - j * 2.3), V(-1, 0, 0.1 + j * 0.08), 17 - Math.abs(j) * 2.5, 1.5, 0.16, j + 60)
      // пёс на боку пропахал трассу
      for (const j of [-1, 1]) borozda(o, 8.36, pt(-1.5 + j * 2.6, -49), V(0.02 * j, 0, 1), 17, 3.4, 0.22, j + 90)
    },
    // первый прыжок: за лапами тянутся струи, с шерсти срывает капли — скорость видна и в замедлении (в игре — Trail на лапах и ParticleEmitter)
    polyot = (o) => {
      const k = ramp(o.t, 2.42, 2.52) * (1 - ramp(o.t, 2.95, 2.99))
      if (k <= 0) return
      const past = (q, l) => G.pw(q, l).add(V(0, 1.2, 0)),
        s0 = Math.max(2.38, o.t - 0.24)
      for (const l of ['BL', 'BR', 'FL', 'FR']) {
        const b = l[0] === 'B' ? 1 : 0.6,
          P = []
        for (let i = 0; i <= 24; i++) P.push(past(lerp(s0, o.t, i / 24), l))
        L.put(P, (u) => 3.6 * b * u, '#1c7de0', (u) => 0.55 * k * b * Math.sqrt(u))
        L.put(P, (u) => 1.7 * b * u, '#7fd4ff', (u) => 0.8 * k * b * Math.sqrt(u))
        L.put(P, (u) => 0.6 * b * u, '#ffffff', (u) => 1.1 * k * b * u)
      }
      // капли: остаются висеть там, где пёс пролетел, и падают
      const R = rnd(47),
        w1 = Wof(o.t)
      for (let q = 0; q < 90; q++) {
        const s = 2.4 + 0.58 * R(),
          e = w1 - Wof(s),
          M = [R(), R(), R(), R()]
        if (e < 0 || e > 0.7) continue
        const f = F[frameAt(s)],
          p = V((M[0] - 0.5) * 5 * S, (M[1] - 0.7) * 3 * S, (M[2] - 0.6) * 7 * S).applyMatrix4(f.J.Torso)
        p.add(V((M[3] - 0.5) * 9 * e, -3 * e - 20 * e * e, 5 * e))
        if (p.y < 0.2) continue
        const z = 1 + M[3] * 1.4
        L.put([p, p.clone().add(V(0, 0.2 * z, -0.55 * z)), p.clone().add(V(0, 0.35 * z, -1.2 * z))], (u) => 0.42 * (1.2 - u), ICE, (u) => 0.95 * k * (1 - e / 0.7) * (1 - u * 0.7))
      }
    },
    // тёмная канава со светом на дне и комьями по краям
    borozda = (o, s, p, v, L0, w, tm, seed) => {
      const d = o.w0 - Wof(s)
      if (d < 0 || o.t > 13.2) return
      v.normalize()
      const n = V(-v.z, 0, v.x),
        hot = Math.exp(-d * 1.8),
        al = 1 - ramp(healed(p, o.w0), 0, 0.3),
        len = L0 * clamp(d / tm),
        c = p.clone().addScaledVector(v, len / 2),
        roll = Math.atan2(-v.z, v.x) - Math.PI / 2,
        R = rnd(seed)
      if (len < 0.3) return
      quad(VT.glow, { p: c.clone().setY(0.24), w: w * 2, h: len * 1.35, c: '#02040a', o: al, n: UP, roll, order: 2 })
      quad(VT.glow, { p: c.clone().setY(0.26), w: w * 1.1, h: len * 1.3, c: '#02040a', o: al, n: UP, roll, order: 2 })
      quad(VT.aura_streak, { p: c.clone().setY(0.3), w: w * 4, h: len * 1.15, c: '#8fdcff', o: hot, add: true, n: UP, roll, order: 2 })
      for (let i = 0; i < 10; i++) {
        const u = (i + 0.3 + R() * 0.5) / 10,
          z = (0.45 + R() * 0.75) * (0.7 + w * 0.2),
          e = d - u * tm,
          y = Math.max(0, 11 * e - 40 * e * e)
        if (e > 0)
          cube(
            p
              .clone()
              .addScaledVector(v, u * L0)
              .addScaledVector(n, (i % 2 ? 1 : -1) * (w * 0.6 + Math.min(e, 0.28) * 2))
              .setY(y + z * 0.25),
            z * al,
            [i + Math.min(e, 0.28) * 9, i * 2, seed],
            dirt[i % 3],
          )
      }
    }
  // ── рёв: кольца сжатого воздуха, ветер с каплями, дорожка плит к игроку
  const ryov = (o) => {
    const { t, w0, f, c } = o
    if (t < 3.69 || t > 4.6) return
    const m = V(0, -0.1 * S, 2.6 * S).applyMatrix4(f.J.Jaw),
      d = c.c.chest.clone().sub(m),
      len = d.length()
    d.normalize()
    const a0 = ramp(t, 3.7, 3.76) * (1 - ramp(t, 4.2, 4.34)),
      w1 = w0 - Wof(3.7)
    // кольца: рождаются каждые 0.2 с, пока пёс ревёт
    for (let q = 0; q < 14; q++) {
      const e = w1 - q * 0.2
      if (e < 0 || e > 0.75 || q * 0.2 > Wof(4.24) - Wof(3.7)) continue
      const u = e / 0.75,
        p = m.clone().addScaledVector(d, 0.6 + u * (len + 6)),
        r = 1.6 + u * 8.5,
        k = Math.sin(Math.min(1, u * 5) * 1.57) * (1 - u)
      quad(VT.shock_ring, { p, w: r * 2.3, c: '#cfeaff', o: 0.55 * k, add: true, n: d, order: 3 })
      quad(VT.shock_ring, { p: p.clone().addScaledVector(d, -0.8), w: r * 2.0, c: '#3f8fe0', o: 0.45 * k, add: true, n: d, order: 3 })
    }
    if (a0 <= 0) return
    // капли и воздух сдувает конусом
    const R = rnd(21),
      sx = V(-d.z, 0, d.x).normalize(),
      sy = sx.clone().cross(d)
    for (let q = 0; q < 70; q++) {
      const u = (R() + w0 * (1.5 + R())) % 1,
        a = R() * 6.283,
        r = (0.5 + u * 8.5) * (0.35 + 0.75 * R()),
        p = m.clone().addScaledVector(d, 1 + u * 30).addScaledVector(sx, Math.cos(a) * r).addScaledVector(sy, Math.sin(a) * r),
        l = 1.6 + R() * 2.6
      if (p.y < 0.25) p.y = 0.25 + R()
      const e = p.clone().addScaledVector(d, l).addScaledVector(sx, (Math.cos(a) * l) / 5)
      L.put([p, p.clone().lerp(e, 0.5), e], () => (q % 3 ? 0.1 : 0.2), q % 3 ? ICE : '#6fb8ff', (w) => a0 * 0.8 * Math.sin(w * 3.13 + 0.01) * (1 - u * 0.6))
    }
    for (let q = 0; q < 9; q++) {
      const u = (R() + w0 * (0.8 + R() * 0.5)) % 1,
        p = m.clone().addScaledVector(d, 5 + u * 26).addScaledVector(sx, (R() - 0.5) * (8 + u * 12))
      pyl(p.setY(1 + u * 2), 4 + u * 5, u * 0.9 + 0.05, 0.4 * a0, '#9db9d2', R() * 6)
    }
    // дорожка: плиты перед псом встают волнами и бегут к игроку, перед ним расступаются
    const g0 = V(c.c.dog.x, 0, c.c.dog.z),
      gd = V(d.x, 0, d.z).normalize(),
      gs = V(-gd.z, 0, gd.x),
      L0 = c.c.pl.clone().sub(g0).setY(0).length()
    for (let i = 0; i < 9; i++)
      for (let j = -2; j <= 2; j++) {
        const x = 5 + i * 2.9,
          side = Math.abs(j) + (x > L0 - 4 ? 1.4 : 0),
          y = 1.7 * Math.pow(Math.max(0, Math.sin(w1 * 9 - x * 0.42)), 2) * a0 * (1 - Math.abs(j) * 0.2) * clamp((w1 * 45 - x) / 6)
        if ((x > L0 - 4 && side < 1.5) || y < 0.1 || x > L0 + 5) continue
        const p = g0.clone().addScaledVector(gd, x).addScaledVector(gs, j * 2.9 * (x > L0 - 4 ? 1.3 : 1)),
          an = Math.cos(w1 * 9 - x * 0.42) * 0.28 * a0,
          yaw = Math.atan2(gd.x, gd.z)
        cube(p.clone().setY(y - 0.1), [2.6, 0.5, 2.6], [an * gd.z, yaw, -an * gd.x], floorC[(i + j + 8) % 2])
        cube(p.clone().setY(y - 0.95), [2.45, 1.25, 2.45], [an * gd.z, yaw, -an * gd.x], dirt[1])
      }
  }
  // ── луч Ловибума: белая жила, две спирали, бусины света, вспышка и мелкие разряды в точке касания
  const luch = (a, b, w0, k, tight, hit) => {
    const d = b.clone().sub(a),
      len = d.length(),
      n = 36
    d.normalize()
    const x = V(0, 1, 0).cross(d).normalize(),
      y = d.clone().cross(x),
      P = [],
      amp = tight ? 0.12 : 0.4
    for (let i = 0; i <= n; i++) {
      const u = i / n,
        e = Math.sin(u * Math.PI)
      P.push(
        a
          .clone()
          .addScaledVector(d, u * len)
          .addScaledVector(x, Math.sin(u * (tight ? 26 : 7) - w0 * (tight ? 70 : 20)) * amp * e)
          .addScaledVector(y, Math.cos(u * (tight ? 21 : 6) - w0 * (tight ? 61 : 17)) * amp * e),
      )
    }
    const z = (u) => 1 + 0.18 * Math.sin(u * 16 - w0 * 38)
    L.put(P, (u) => 3.6 * k * z(u), '#0b63c8', () => 0.42)
    L.put(P, (u) => 1.5 * k * z(u), '#35c4ff', () => 0.85)
    L.put(P, (u) => 0.62 * k * z(u), '#ffffff', () => 1)
    for (const s of [0, 1]) {
      const Q = P.map((p, i) => {
        const u = i / n,
          an = u * len * (tight ? 1.5 : 0.95) - w0 * 17 + s * 3.14,
          r = (0.62 + 0.25 * Math.sin(u * 9 + w0 * 8)) * k * Math.min(1, u * 8, (1 - u) * 6 + 0.3)
        return p.clone().addScaledVector(x, Math.cos(an) * r).addScaledVector(y, Math.sin(an) * r)
      })
      L.put(Q, () => 0.34 * k, s ? '#8ef0ff' : '#4fb6ff', () => 0.95)
    }
    const R = rnd(9)
    for (let q = 0; q < 7; q++) {
      const u = 1 - ((R() + w0 * (1.1 + R() * 0.7)) % 1),
        i = Math.min(n, Math.round(u * n))
      quad(VT.spark, { p: P[i], w: (1.1 + R()) * k, c: '#d8fbff', o: 0.9, add: true, roll: w0 * 6 + q, order: 4 })
    }
    if (hit) kasanie(b, w0, k)
    quad(VT.glow, { p: a, w: 4.2 * k, c: '#2fb4ff', o: 0.6, add: true, order: 3 })
  }
  const kasanie = (p, w0, k) => {
    const e = p.clone().lerp(cam.position, 1.2 / p.distanceTo(cam.position)),
      j = Math.floor(w0 * 16),
      R = rnd(j + 5)
    quad(VT.glow, { p: e, w: (5 + Math.sin(w0 * 47)) * k, c: '#2aa4ff', o: 0.4, add: true, order: 4 })
    quad(VT.spark, { p: e, w: (5 + R() * 2.2) * k, c: '#dff8ff', o: 0.75, add: true, roll: R() * 0.6, order: 5 })
    for (let q = 0; q < 5; q++) {
      const a = (q / 5) * 6.283 + R(),
        r = (2 + R() * 2.4) * k,
        z = V(Math.cos(a) * r, Math.sin(a) * r, 0).applyQuaternion(cam.quaternion),
        l = lom(e, e.clone().add(z), R, 0.5, 3)
      L.put(l, (u) => 0.55 * k * (1 - u * 0.7), '#2f9dff', () => 0.7)
      L.put(l, (u) => 0.2 * k * (1 - u * 0.6), '#f2fdff', () => 1)
    }
    const u = (w0 * 2.6) % 1
    quad(VT.shock_ring, { p: e, w: (1.5 + u * 7) * k, c: '#7fdcff', o: 0.6 * (1 - u), add: true, order: 4 })
  }
  // петля света вокруг лапы или морды: m — система кости, c — середина, ось y кости, r — полуоси
  const petlya = (m, c, rx, rz, n, h, w0, k) => {
    const P = []
    for (let i = 0; i <= n * 20; i++) {
      const a = (i / 20) * 6.283 + w0 * 9
      P.push(V(c.x + Math.cos(a) * rx, c.y + ((i / (n * 20)) * 2 - 1) * h, c.z + Math.sin(a) * rz).applyMatrix4(m))
    }
    L.put(P, () => 1.5 * k, '#1f8cf0', () => 0.55)
    L.put(P, () => 0.42 * k, '#eafcff', () => 1)
  }
  const luchi = (o) => {
    const { t, w0, mz, f } = o
    for (const b of beams) {
      if (b.n > 1 || t < b.a || t >= b.b) continue
      const tg = o.tgtOf(b),
        g = clamp((w0 - Wof(b.a)) / 0.09),
        e = mz.clone().lerp(tg, g)
      luch(mz, e, w0, b.to === 'Paw' ? 1 : 0.8, b.to === 'Paw' ? 1 : 0, g >= 1)
      if (g < 1) continue
      if (b.to === 'Paw') petlya(f.J.BLowerR, V(0, -1.55 * S, 0), 0.95 * S, 0.95 * S, 3, 0.42 * S, w0, 1)
      if (b.to === 'Jaw') petlya(f.J.Head.clone().multiply(new THREE.Matrix4().makeRotationX(Math.PI / 2)), V(0, 2.5 * S, 0.1 * S), 1.35 * S, 1.45 * S, 2, 0.3 * S, w0, 1)
    }
    // пёс рвёт луч: разряды во все стороны
    const d = w0 - Wof(5.79)
    if (d >= 0 && d < 0.8) {
      const q = F[frameAt(5.79)],
        p = V(0, -1.6, 0).applyMatrix4(q.Q.FArmR).lerp(V(0, -0.2 * S, 2.2 * S).applyMatrix4(q.J.Jaw), 0.5)
      vzryv(p, d, 1, 5.79, '#48c8ff')
    }
  }
  const vzryv = (p, d, k, seed, c) => {
    const e = 1 - Math.exp(-d * 7),
      f = Math.exp(-d * 6)
    quad(VT.shock_ring, { p, w: (3 + 30 * e) * k, c, o: f, add: true, order: 4 })
    quad(VT.shock_ring, { p, w: (2 + 19 * e) * k, c: '#ffffff', o: f * 0.8, add: true, order: 4 })
    quad(VT.glow, { p, w: 13 * k * (1 - d * 0.6), c, o: 0.3 * f, add: true, order: 4 })
    quad(VT.spark, { p, w: 17 * k * (0.7 + e * 0.6), c: '#bfeeff', o: 0.6 * Math.exp(-d * 10), add: true, roll: seed, order: 5 })
    iskry(p, 34, d, 46 * k, seed * 10, '#d8f6ff', 0.1, 26, 0.75, 0.3 * k)
    if (d < 0.3) {
      const R = rnd(Math.floor(d / 0.07) + seed * 3)
      for (let q = 0; q < 7; q++) {
        const a = (q / 7) * 6.283 + R() * 0.7,
          z = V(Math.cos(a), Math.sin(a), 0)
            .applyQuaternion(cam.quaternion)
            .multiplyScalar((6 + R() * 6) * k),
          l = lom(p, p.clone().add(z), R, 0.35, 4)
        L.put(l, (u) => 1.1 * k * (1 - u * 0.8), c, () => 0.8 * (1 - d / 0.3))
        L.put(l, (u) => 0.34 * k * (1 - u * 0.7), '#ffffff', () => 1.2 * (1 - d / 0.3))
      }
    }
  }
  // след Ловибума в замахе
  const sled = (o) => {
    // в «ярости» и столкновении след рисует fx_yarost
    if (o.t < 0.5 || o.t > 12.1 || (o.t > Sp('rage', 0) && o.t < 11.07)) return
    const at = (q) => V(0, -1.4, 0).applyMatrix4(F[frameAt(q)].Q.FArmR),
      P = []
    let len = 0
    for (let k = 0; k <= 22; k++) {
      P.push(at(o.t - 0.15 * (1 - k / 22)))
      if (k) len += P[k].distanceTo(P[k - 1])
    }
    const a = clamp((len - 5) / 5)
    if (a <= 0) return
    L.put(P, (u) => 2.4 * u, '#0f6fd0', (u) => 0.45 * u * a)
    L.put(P, (u) => 1.0 * u, '#39c8ff', (u) => 0.7 * u * a)
    L.put(P, (u) => 0.34 * u, '#ffffff', (u) => 0.95 * u * a)
  }
  // ── поимка: янтарная сила и пёс закручиваются в Ловибум
  const TL = 11.76,
    poimka = (o) => {
      const { t, w0, mz } = o
      if (t >= 11.46 && t < TL) {
        const k = ramp(t, 11.46, 11.52),
          tg = V(0, 0, 0).applyMatrix4(o.f.J.Torso),
          ax = tg.clone().sub(mz),
          len = ax.length()
        ax.normalize()
        const x = V(0, 1, 0).cross(ax).normalize(),
          y = ax.clone().cross(x),
          pull = ramp(t, 11.5, 11.74),
          m = clamp(o.f.size * 1.6, 0.16, 1) // пёс уменьшается — сияние вместе с ним, иначе сливается в белое пятно
        for (let q = 0; q < 9; q++) {
          const am = q % 3 !== 0,
            P = []
          for (let i = 0; i <= 40; i++) {
            const u = i / 40,
              an = q * 0.698 * 2 + u * 7.5 + w0 * 11,
              r = (0.3 + 9 * Math.pow(u, 0.75)) * (0.75 + 0.35 * Math.sin(q * 2.1)) * (1 - 0.75 * pull) * Math.max(0.5, m)
            P.push(mz.clone().addScaledVector(ax, u * (len + 7 * (1 - pull))).addScaledVector(x, Math.cos(an) * r).addScaledVector(y, Math.sin(an) * r))
          }
          const fl = (u) => Math.max(0.3, m) * k * (0.55 + 0.45 * Math.sin(u * 14 + w0 * 30 + q)) * Math.min(1, (1 - u) * 3)
          L.put(P, (u) => (0.8 + 2.6 * u) * Math.max(0.35, m), am ? '#ff8a1e' : '#1f8cf0', (u) => 0.42 * fl(u))
          L.put(P, (u) => 0.22 + 0.6 * u, am ? '#ffdf9a' : '#c8f6ff', (u) => 0.95 * fl(u))
        }
        for (let q = 0; q < 3; q++)
          quad(VT.swirl_4x4, { p: mz.clone().addScaledVector(ax, 0.6 + q * 2.4), w: (7 + q * 5) * (1 - 0.3 * pull) * k * Math.max(0.55, m), c: q % 2 ? GOLD : '#9fecff', o: 0.85 * Math.max(0.4, m), add: true, n: ax, roll: -w0 * 14 - q, cell: 5, grid: [4, 4], order: 4 })
        const R = rnd(31)
        for (let q = 0; q < 34; q++) {
          const u = 1 - ((R() + w0 * (1.4 + R())) % 1),
            an = R() * 6.28 + u * 6 + w0 * 11,
            r = 0.4 + 10 * u * (0.5 + 0.6 * R()) * (1 - 0.7 * pull)
          quad(VT.aura_spark, { p: mz.clone().addScaledVector(ax, u * (len + 6 * (1 - pull))).addScaledVector(x, Math.cos(an) * r).addScaledVector(y, Math.sin(an) * r), w: (0.7 + 1.5 * R()) * Math.max(0.5, m), c: q % 3 ? '#ffce73' : '#c8f6ff', o: k * Math.max(0.35, m), add: true, order: 4 })
        }
        // пёс уже почти внутри: янтарная сила собирается в точку
        const sob = ramp(t, 11.66, 11.75)
        quad(VT.glow, { p: mz.clone().addScaledVector(ax, 1.2), w: 13 * sob, c: '#ff8a14', o: 0.75 * sob, add: true, order: 3 })
        quad(VT.spark, { p: mz.clone().addScaledVector(ax, 1.2), w: 15 * sob, h: 8 * sob, c: '#ffc66a', o: 0.8 * sob, add: true, roll: -w0 * 1.5, order: 4 })
        kasanie(mz, w0, 0.75 + 0.25 * pull)
      }
      // щелчок, кольца, столб света в небо
      const d = w0 - Wof(TL)
      if (d < 0 || t > 12.76) return
      const p0 = V(0, -1.2, 0).applyMatrix4(F[frameAt(TL)].Q.FArmR)
      if (d < 0.9) {
        const p = p0
        vzryv(p, d, o.c.cut === 11.76 ? 0.72 : 1, TL, '#5fd4ff')
        const e = 1 - Math.exp(-d * 5)
        const rk = o.c.cut === 11.76 ? 0.3 : 1
        kolco(p, 2 + 24 * e * rk, GOLD, Math.exp(-d * 4.5))
        kolco(p.clone().add(V(0, -1, 0)), 1 + 38 * e * rk, '#7fe0ff', 0.7 * Math.exp(-d * 5))
        iskry(p, 40, d, 40, 88, '#ffd98a', 0.35, 30, 0.9, 0.34)
      }
      const bl = o.c.cut === 11.76, // вблизи столб тоньше и кольца меньше: виден Ловибум, кадр не вспыхивает второй раз
        up = sm(clamp(0.6 + d / 0.12)),
        ck = bl ? 0.5 : 1,
        dn = 1 - ramp(t, 11.98, 12.35)
      if (dn > 0) {
        const z = (0.7 + 0.5 * Math.exp(-d * 5)) * (0.4 + 0.6 * dn) * ck * clamp(0.25 + up),
          p = V(p0.x, p0.y, p0.z).addScaledVector(V(p0.x - cam.position.x, 0, p0.z - cam.position.z).normalize(), 3),
          P = [0, 0.03, 0.25, 0.6, 1].map((u) => p.clone().add(V(0, u * 150 * up, 0)))
        L.put(P, () => 12 * z, '#1f6fd8', (u) => 0.3 * dn * (1 - u * 0.5))
        L.put(P, () => 5 * z, '#ffa63a', (u) => 0.42 * dn * (1 - u * 0.4))
        L.put(P, () => 1.5 * z, '#fff3d6', () => 0.95 * dn)
        for (let q = 0; q < 4; q++) {
          const u = (w0 * 1.6 + q / 4) % 1
          kolco(p.clone().add(V(0, 3 + u * 46, 0)), 3.5 + u * 3, '#ffe2a0', 0.7 * (1 - u) * dn)
        }
        for (const s of [0, 1]) {
          const Q = []
          for (let i = 0; i <= 60; i++) {
            const u = i / 60,
              an = u * 20 - w0 * 12 + s * 3.14
            Q.push(p.clone().add(V(Math.cos(an) * 2.7 * z, u * 70 * up, Math.sin(an) * 2.7 * z)))
          }
          L.put(Q, () => 0.55, s ? '#ffe2a0' : '#9fecff', (u) => 0.85 * dn * (1 - u))
        }
      }
    }
  // ── три покачивания Ловибума: импульс света и кольцо по земле, всё сильнее
  const KACH = [12.32, 12.46, 12.6].map((s, i) => ({ s, w: Wof(s), T: Tof(s), k: 0.55 + i * 0.4 })),
    puls = (t) => KACH.reduce((m, q) => Math.max(m, t >= q.s ? q.k * (1 - ramp(t, q.s, q.s + 0.12)) : 0), 0),
    kach = (o) => {
      for (const q of KACH) {
        const d = o.w0 - q.w
        if (d < 0 || d > 0.8) continue
        const p = o.c.c.pl.clone().setY(0.35),
          f = Math.exp(-d * 5),
          e = 1 - Math.exp(-d * 6)
        kolco(p, 2 + 13 * q.k * e, GOLD, f)
        kolco(p.clone().setY(0.4), 1 + 8 * q.k * e, '#ffffff', 0.7 * f)
        const lb = V(0, 0.2, 0).applyMatrix4(G.lovi.matrix)
        quad(VT.glow, { p: lb, w: 6 * q.k * f + 3, c: '#ffae3c', o: 0.55 * f, add: true, order: 4 })
        quad(VT.spark, { p: lb.clone().lerp(cam.position, 0.2), w: 6.5 * q.k * (0.6 + e * 0.5), c: '#ffe9b8', o: 0.75 * Math.exp(-d * 6), add: true, roll: q.s * 9, order: 5 })
        iskry(lb, Math.round(16 * q.k), d, 17 * q.k + 6, q.s * 70, '#ffdf9a', 0.4, 20, 0.6, 0.12)
        kapli(p, 2, 6 + 9 * q.k, Math.round(34 * q.k), d, 9 + 5 * q.k, q.s * 91, '#ffe6b5')
      }
    }
  // ── победа: золотое кольцо по земле, конфетти из двух хлопушек, искры
  const CV = ['#ffd23e', '#48d4ff', '#ff7bb0', '#8be04e', '#ffffff', '#ff9a3c'],
    konfetti = (p, dir, d, n, seed, v0) => {
      if (d < 0 || d > 5) return
      const R = rnd(seed)
      for (let q = 0; q < n; q++) {
        const w = dir
            .clone()
            .add(V((R() - 0.5) * 1.0, (R() - 0.35) * 0.7, (R() - 0.5) * 1.0))
            .multiplyScalar(v0 * (0.55 + R() * 0.6)),
          e = (1 - Math.exp(-d * 2.1)) / 2.1,
          fall = 5.2 * Math.max(0, d - 0.25 - R() * 0.25),
          x = p.clone().addScaledVector(w, e)
        x.y -= fall
        x.x += Math.sin(d * 3 + q) * 0.5
        const a = 4 + R() * 7,
          z = 0.46 + R() * 0.34
        if (x.y > 0.15) cube(x, [z, z * 1.35, 0.07], [d * a, d * 3 + q, q], CV[q % 6])
      }
    },
    pobeda = (o) => {
      const { t, w0, mz } = o,
        d = w0 - wH
      if (d > 0 && d < 2.2) {
        const p = V(0, 0.5, 23.6)
        kolco(p, 2 + VH * d, GOLD, 1 - ramp(d, 0.7, 2))
        kolco(p.clone().setY(0.6), 1 + VH * d * 0.93, '#fff3cf', 0.7 * (1 - ramp(d, 0.5, 1.6)))
      }
      if (t < HEAL) return
      const pl = o.c.c.pl.clone().setY(0)
      for (const s of [-1, 1]) {
        konfetti(pl.clone().add(V(s * 7.5, 0.5, 2)), V(-s * 0.34, 1, -0.1), d, 46, 3 + s, 21)
        // последний залп — из-за спины: лицо, Ловибум и надписи открыты
        konfetti(pl.clone().add(V(s * 10, 0.5, -3)), V(-s * 0.26, 1, -0.4), w0 - Wof(16.2), 54, 8 + s, 44)
      }
      // подбросил Ловибум — золотой веер под ним
      for (const [s, k] of [
        [13.86, 0.9],
        [16.22, 1.1],
      ]) {
        const e = w0 - Wof(s)
        if (e < 0 || e > 1.3) continue
        const q = V(0, -1.2, 0).applyMatrix4(F[frameAt(s)].Q.FArmR)
        quad(VT.spark, { p: q, w: 12 * k * (0.6 + e), c: '#fff0c0', o: Math.exp(-e * 5), add: true, order: 5 })
        quad(VT.shock_ring, { p: q, w: (2 + 17 * (1 - Math.exp(-e * 5))) * k, c: GOLD, o: 0.9 * Math.exp(-e * 4), add: true, order: 4 })
        kolco(pl.clone().setY(0.4), 1 + 14 * k * (1 - Math.exp(-e * 5)), GOLD, 0.9 * Math.exp(-e * 4))
        iskry(q, 36, e, 24 * k, s, '#ffd36a', 0.5, 20, 1.1, 0.15)
      }
    }
  const UD = UDAR.map((u) => [u.w, u.p.clone().setY(3.5), u.gero ? 150 : u.r * u.r * 0.62, u.gero ? '#ffc070' : '#a8dcff'])
  return {
    light(o) {
      L.begin()
      svet.intensity = 0
      for (const [w, p, k, c] of UD) {
        const d = o.w0 - w
        if (d < 0 || d > 1.2) continue
        svet.position.copy(p)
        svet.color.set(c)
        svet.intensity = k * Math.exp(-d * 4)
      }
      const k = puls(o.t)
      if (o.t > 12.2 && o.t < 12.76) {
        // свет — перед Ловибумом и слабее: рубашка остаётся синей, лицо — жёлтым
        svet.position.copy(o.mz).add(V(-1, 0.5, 2.6))
        svet.color.set('#ffb648')
        svet.intensity = 20 * k
        G.lovL.intensity *= 0.4
      }
      // Ловибум проходит у самого лица — его свет слабее, пока рука не поднята
      if (o.t >= 12.76 && o.t < 13.1) G.lovL.intensity *= 0.4 - 0.32 * Math.max(0, 1 - Math.abs(o.t - 12.86) / 0.12)
      if (o.t >= 11.46 && o.t < 12) {
        svet.position.copy(o.mz)
        svet.color.set('#ffb765')
        svet.intensity = o.t < 11.76 ? 90 * clamp(o.f.size + 0.25) : o.c.cut === 11.76 ? 34 : 45
      }
    },
    world(o) {
      plity(o.w0)
      udary(o)
      kamni(o.w0)
      molnii(o)
      shagi(o.w0)
      yuz(o)
      dugi(o)
      polyot(o)
      ryov(o)
      luchi(o)
      sled(o)
      poimka(o)
      kach(o)
      pobeda(o)
    },
  }
}
