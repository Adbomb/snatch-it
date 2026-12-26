import * as THREE from './node_modules/three/build/three.module.js'
import { V, D, clamp, lerp, sm, ramp, pt, track, mul, Tr } from './kit.js'
import { bake, END, S, beams, NAME, RZ } from './fight.js'
import { cameras } from './shots.js'
import { Sof, Tof, Wof, ENDT, Pof, Sp } from './tempo.js'
import * as MIR from './fx_mir.js'
import * as YAR from './fx_yarost.js'
import * as UDR from './fx_udary.js'
import * as KOM from './fx_komiks.js'
const Wd = +(new URLSearchParams(location.search).get('w') || 960),
  Hd = Math.round((Wd * 9) / 16),
  K = Wd / 960
const f32 = (s) => {
  const b = atob(s),
    u = new Uint8Array(b.length)
  for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i)
  return new Float32Array(u.buffer)
}
const J = async (p) => (await fetch(p)).json()
const tl = new THREE.TextureLoader(),
  tx = (p, rep) =>
    new Promise((r) =>
      tl.load(p, (t) => {
        t.colorSpace = THREE.SRGBColorSpace
        t.anisotropy = 4
        if (rep) {
          t.wrapS = t.wrapT = THREE.RepeatWrapping
        }
        r(t)
      }),
    )
const geo = (o, c) => {
  const g = new THREE.BufferGeometry()
  g.setAttribute('position', new THREE.BufferAttribute(f32(o.p), 3))
  g.setAttribute('normal', new THREE.BufferAttribute(f32(o.n), 3))
  g.setAttribute('uv', new THREE.BufferAttribute(f32(o.uv), 2))
  if (o.c) g.setAttribute('color', new THREE.BufferAttribute(f32(o.c), 3))
  return g
}
const hull = (g, w) => {
  const p = g.attributes.position,
    n = g.attributes.normal,
    m = new Map(),
    k = (i) => `${p.getX(i).toFixed(2)},${p.getY(i).toFixed(2)},${p.getZ(i).toFixed(2)}`
  for (let i = 0; i < p.count; i++) {
    const q = k(i),
      v = m.get(q) || V(0, 0, 0)
    v.x += n.getX(i)
    v.y += n.getY(i)
    v.z += n.getZ(i)
    m.set(q, v)
  }
  const o = new Float32Array(p.count * 3)
  for (let i = 0; i < p.count; i++) {
    const v = m.get(k(i)).clone().normalize()
    o[i * 3] = p.getX(i) + v.x * w
    o[i * 3 + 1] = p.getY(i) + v.y * w
    o[i * 3 + 2] = p.getZ(i) + v.z * w
  }
  const h = new THREE.BufferGeometry()
  h.setAttribute('position', new THREE.BufferAttribute(o, 3))
  return h
}
const ren = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
ren.setSize(Wd, Hd, false)
ren.shadowMap.enabled = true
ren.shadowMap.type = THREE.PCFShadowMap
ren.toneMapping = THREE.NoToneMapping
const sc = new THREE.Scene(),
  cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.2, 900)
const [dogD, loviD, can] = await Promise.all([J('data/dog.json'), J('data/lovi.json'), J('data/canyon.json')])
const T = {
  Boss1_DogBody: await tx('tex/Boss1_DogBody.jpg'),
  Boss1_DogHead: await tx('tex/Boss1_DogHead.jpg'),
  lovi: await tx('tex/lovi.jpg'),
  '': await tx('tex/lego_squares.jpg', 1),
  LegoSquaresDeep: await tx('tex/lego_squares_deep.jpg', 1),
  LegoSquaresCanyon: await tx('tex/lego_squares_item.jpg', 1),
}
// ── мир
const canM = {}
for (const k in can) {
  // пол — с бликом: ночью он мокрый (в Roblox — вариант материала с меньшей шероховатостью)
  canM[k] =
    k === 'LegoSquaresCanyon'
      ? new THREE.MeshStandardMaterial({ map: T[k], bumpMap: T[k], bumpScale: 1.5, vertexColors: true })
      : new THREE.MeshLambertMaterial({ map: T[k], vertexColors: true })
  const m = new THREE.Mesh(geo(can[k], 1), canM[k])
  m.receiveShadow = true
  sc.add(m)
}
sc.fog = new THREE.FogExp2(0x9fd0ee, 0.0025)
const hemi = new THREE.HemisphereLight(0xffffff, 0x6a7a4a, 1.6),
  sun = new THREE.DirectionalLight(0xfff2d8, 2.4),
  rim = new THREE.SpotLight(0x8fe4ff, 0, 110, 0.5, 0.8, 0), // контровой фонарь за псом
  key = new THREE.SpotLight(0xffe4c0, 0, 60, 0.62, 0.9, 0),
  lovL = new THREE.PointLight(0x46f0ff, 0, 26, 1.5)
sun.castShadow = true
sun.shadow.mapSize.set(1536, 1536)
const sh = sun.shadow.camera
sh.left = -36
sh.right = 36
sh.top = 36
sh.bottom = -36
sh.near = 1
sh.far = 170
sun.shadow.bias = -0.0012
sun.shadow.normalBias = 0.12
sc.add(hemi, sun, sun.target, rim, rim.target, key, lovL)
// ── пёс
const blk = new THREE.MeshBasicMaterial({ color: 0x05060c, side: THREE.BackSide }),
  dogG = {},
  dogMats = []
for (const p of dogD.parts) {
  const g = geo(p),
    mt = new THREE.MeshStandardMaterial({ map: T[p.mat], roughness: 0.62 })
  dogMats.push(mt)
  const m = new THREE.Mesh(g, mt),
    h = new THREE.Mesh(hull(g, 0.045), blk)
  m.castShadow = m.receiveShadow = true
  const G = dogG[p.joint] || (dogG[p.joint] = new THREE.Group())
  G.matrixAutoUpdate = false
  G.add(m, h)
  sc.add(G)
}
const eyeM = new THREE.MeshBasicMaterial({ color: 0xffc24a, transparent: true, depthTest: true }),
  eyes = [1, -1].map((s) => {
    const e = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.5), eyeM)
    e.position.set(s * 0.735, 1.05, 2.62)
    dogG.Head.add(e)
    return e
  })
// ── игрок
const col = { skin: 0xf5cd30, shirt: 0x1f74d8, pants: 0x3f8f4a, shoe: 0x2b2f3a },
  mat = (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6 }),
  PG = {}
const box = (n, sz, off, c) => {
  const g = new THREE.BoxGeometry(...sz),
    m = new THREE.Mesh(g, mat(col[c])),
    h = new THREE.Mesh(new THREE.BoxGeometry(sz[0] + 0.12, sz[1] + 0.12, sz[2] + 0.12), blk)
  m.position.set(...off)
  h.position.set(...off)
  m.castShadow = m.receiveShadow = true
  const G = PG[n] || (PG[n] = new THREE.Group())
  G.matrixAutoUpdate = false
  G.add(m, h)
  sc.add(G)
}
box('Hips', [2, 0.6, 1], [0, -0.05, 0], 'pants')
box('Torso', [2, 1.75, 1], [0, 1.05, 0], 'shirt')
box('Head', [1.25, 1.25, 1.25], [0, 0.66, 0], 'skin')
for (const s of 'LR') {
  box('UArm' + s, [0.96, 1.2, 0.96], [0, -0.35, 0], 'shirt')
  box('FArm' + s, [0.92, 1.15, 0.92], [0, -0.5, 0], 'skin')
  box('ULeg' + s, [0.96, 1.25, 0.96], [0, -0.55, 0], 'pants')
  box('LLeg' + s, [0.92, 1.0, 0.92], [0, -0.45, 0], 'pants')
  box('LLeg' + s, [0.98, 0.36, 1.12], [0, -1.12, -0.06], 'shoe')
}
{
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const x = c.getContext('2d')
  x.fillStyle = '#111'
  x.fillRect(34, 38, 14, 24)
  x.fillRect(80, 38, 14, 24)
  x.lineWidth = 8
  x.lineCap = 'round'
  x.beginPath()
  x.moveTo(36, 86)
  x.quadraticCurveTo(64, 104, 92, 86)
  x.stroke()
  const f = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 1.2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true }))
  f.position.set(0, 0.66, -0.64)
  f.rotation.y = Math.PI
  PG.Head.add(f)
}
// ── Ловибум
const lovi = new THREE.Group(),
  lp = {}
lovi.matrixAutoUpdate = false
for (const p of loviD.parts) {
  const cr = p.part === 'Crystal',
    ne = loviD.rig.neon.includes(p.part),
    m = new THREE.Mesh(
      geo(p),
      cr || ne ? new THREE.MeshBasicMaterial({ color: cr ? 0x5ff2ff : 0xa8fbff }) : new THREE.MeshStandardMaterial({ map: T.lovi, roughness: 0.45 }),
    )
  const G = new THREE.Group()
  G.add(m)
  G.matrixAutoUpdate = false
  lp[p.part] = G
  lovi.add(G)
  m.castShadow = true
}
sc.add(lovi)
// ── эффекты: мягкие спрайты, ленты, кубики
const soft = (() => {
  const c = document.createElement('canvas')
  c.width = c.height = 64
  const x = c.getContext('2d'),
    g = x.createRadialGradient(32, 32, 0, 32, 32, 32)
  g.addColorStop(0, 'rgba(255,255,255,1)')
  g.addColorStop(0.35, 'rgba(255,255,255,.55)')
  g.addColorStop(1, 'rgba(255,255,255,0)')
  x.fillStyle = g
  x.fillRect(0, 0, 64, 64)
  return new THREE.CanvasTexture(c)
})()
const puffT = (() => {
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const x = c.getContext('2d')
  let r = 1
  const R = () => (r = (r * 16807) % 2147483647) / 2147483647
  for (let i = 0; i < 46; i++) {
    const a = R() * 6.28,
      d = R() * 34,
      s = 12 + R() * 18,
      g = x.createRadialGradient(64 + Math.cos(a) * d, 64 + Math.sin(a) * d, 0, 64 + Math.cos(a) * d, 64 + Math.sin(a) * d, s)
    g.addColorStop(0, 'rgba(255,255,255,.30)')
    g.addColorStop(1, 'rgba(255,255,255,0)')
    x.fillStyle = g
    x.fillRect(0, 0, 128, 128)
  }
  return new THREE.CanvasTexture(c)
})()
class Pool {
  constructor(n, map, add) {
    this.i = 0
    this.a = []
    for (let i = 0; i < n; i++) {
      const s = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map,
          transparent: true,
          depthWrite: false,
          blending: add ? THREE.AdditiveBlending : THREE.NormalBlending,
          fog: !add,
        }),
      )
      s.visible = false
      sc.add(s)
      this.a.push(s)
    }
  }
  begin() {
    this.i = 0
  }
  put(p, s, c, o, r = 0) {
    if (this.i >= this.a.length || o <= 0.01) return
    const q = this.a[this.i++]
    q.visible = true
    q.position.copy(p)
    q.scale.set(s, s, 1)
    q.material.color.set(c)
    q.material.opacity = o
    q.material.rotation = r
  }
  end() {
    for (let i = this.i; i < this.a.length; i++) this.a[i].visible = false
  }
}
const puffs = new Pool(420, puffT, false),
  glow = new Pool(260, soft, true)
const rnd = (s) => {
  let a = s * 9301 + 49297
  return () => {
    a = (a * 1103515245 + 12345) & 0x7fffffff
    return a / 0x7fffffff
  }
}
const cubeG = new THREE.BoxGeometry(1, 1, 1),
  cubes = new THREE.InstancedMesh(cubeG, new THREE.MeshLambertMaterial({ map: null }), 900)
cubes.castShadow = true
cubes.receiveShadow = true
cubes.frustumCulled = false
sc.add(cubes)
const cubesO = new THREE.InstancedMesh(cubeG, blk, 900)
cubesO.frustumCulled = false
sc.add(cubesO)
let ci = 0,
  dim = 1,
  guard = []
const vG = V(0, 0, 0)
const M4 = new THREE.Matrix4(),
  Qt = new THREE.Quaternion(),
  Eu = new THREE.Euler(),
  Cc = new THREE.Color()
const cube = (p, s, e, c) => {
  if (ci >= 900) return
  const dc = p.distanceTo(cam.position),
    nr = sm((dc - 6) / 6)
  if (nr <= 0.02) return
  if (!Array.isArray(s))
    for (const [v, d, z] of guard)
      if (dc < d - 1) {
        vG.copy(p).project(cam)
        s *= sm(Math.hypot((vG.x - v.x) * 1.78, vG.y - v.y) / z - 0.7)
      }
  if (!Array.isArray(s) && s < 0.12) return
  s = Array.isArray(s) ? s.map((v) => v * nr) : s * nr
  Eu.set(...e)
  Qt.setFromEuler(Eu)
  const v = Array.isArray(s) ? V(...s) : V(s, s, s)
  M4.compose(p, Qt, v)
  cubes.setMatrixAt(ci, M4)
  cubes.setColorAt(ci, Cc.set(c).multiplyScalar(dim))
  M4.compose(p, Qt, v.clone().addScalar(0.1))
  cubesO.setMatrixAt(ci, M4)
  ci++
}
class Ribbon {
  constructor(add = true) {
    this.g = new THREE.BufferGeometry()
    this.p = new Float32Array(40 * 2 * 3)
    this.c = new Float32Array(40 * 2 * 4)
    this.g.setAttribute('position', new THREE.BufferAttribute(this.p, 3))
    this.g.setAttribute('color', new THREE.BufferAttribute(this.c, 4))
    const ix = []
    for (let i = 0; i < 39; i++) {
      const a = i * 2
      ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2)
    }
    this.g.setIndex(ix)
    this.m = new THREE.Mesh(
      this.g,
      new THREE.MeshBasicMaterial({
        vertexColors: true,
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: add ? THREE.AdditiveBlending : THREE.NormalBlending,
        fog: false,
      }),
    )
    this.m.frustumCulled = false
    sc.add(this.m)
  }
  set(pts, wf, color, of) {
    const n = pts.length,
      c = new THREE.Color(color)
    this.m.visible = true
    for (let i = 0; i < 40; i++) {
      const j = Math.min(i, n - 1),
        a = pts[Math.max(0, j - 1)],
        b = pts[Math.min(n - 1, j + 1)],
        d = b.clone().sub(a),
        v = cam.position.clone().sub(pts[j]),
        s = d.cross(v).normalize(),
        u = j / (n - 1),
        w = wf(u) / 2,
        o = i < n ? of(u) : 0
      for (let k = 0; k < 2; k++) {
        const q = (i * 2 + k) * 3,
          x = k ? 1 : -1
        this.p[q] = pts[j].x + s.x * w * x
        this.p[q + 1] = pts[j].y + s.y * w * x
        this.p[q + 2] = pts[j].z + s.z * w * x
        const r = (i * 2 + k) * 4
        this.c[r] = c.r
        this.c[r + 1] = c.g
        this.c[r + 2] = c.b
        this.c[r + 3] = o
      }
    }
    this.g.attributes.position.needsUpdate = this.g.attributes.color.needsUpdate = true
  }
  hide() {
    this.m.visible = false
  }
}
const rib = Array.from({ length: 90 }, () => new Ribbon())
let ri = 0
const ribbon = (...a) => {
  if (ri < rib.length) rib[ri++].set(...a)
}
const ringG = new THREE.RingGeometry(0.82, 1, 64)
ringG.rotateX(-Math.PI / 2)
const rings = Array.from({ length: 10 }, () => {
  const m = new THREE.Mesh(
    ringG,
    new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, fog: false }),
  )
  sc.add(m)
  return m
})
let rgi = 0
const ring = (p, r, c, o, rot) => {
  if (o <= 0.01) return
  const m = rings[rgi++]
  m.visible = true
  m.position.copy(p)
  m.scale.set(r, r, r)
  m.material.color.set(c)
  m.material.opacity = o
  m.rotation.set(...(rot || [0, 0, 0]))
}
const shd = new THREE.Mesh(
  new THREE.CircleGeometry(1, 32).rotateX(-Math.PI / 2),
  new THREE.MeshBasicMaterial({ map: soft, color: 0, transparent: true, depthWrite: false }),
)
sc.add(shd)
// ── прогон движения
const F = bake(dogD.rig, 60),
  C = cameras(F)
window.F = F
window.C = C
window.ENDT = ENDT
const frameAt = (t) => Math.min(F.length - 1, Math.round(Tof(clamp(t, 0, END)) * F.fps)),
  pw = (t, l) => F[frameAt(t)].paws[l].clone()
const floorC = ['#7fb52e', '#a8cf3a'],
  dirt = ['#8a6a3c', '#6d5230', '#9b7a48']
const FL = [
  [1.6, 1],
  [2.99, 0.7],
  [3.92, 0.3],
  [5.12, 0.3],
  [5.38, 0.45],
  [6.86, 0.35],
  [8.39, 0.7],
  [8.72, 0.35],
  [Sp('rage', RZ), 0.9],
  [10.0, 1.0],
  [11.76, 1.0],
]
const storm = track([
  [0, 0],
  [0.1, 0],
  [1.35, 1],
  [12.74, 1],
  [13.25, 0],
  [END, 0],
])
const out = document.getElementById('o')
out.width = Wd
out.height = Hd
const X = out.getContext('2d'),
  bl = document.createElement('canvas')
bl.width = Wd / 4
bl.height = Hd / 4
const B = bl.getContext('2d')
const FONT = '900 {}px "Montserrat","DejaVu Sans","Liberation Sans",sans-serif'
function text(s, x, y, z, c, a = 1, al = 'center') {
  if (a <= 0) return
  X.save()
  X.globalAlpha = a
  X.font = FONT.replace('{}', Math.round(z * K))
  X.textAlign = al
  X.lineJoin = 'round'
  X.lineWidth = z * 0.24 * K
  X.strokeStyle = '#2a0f1c'
  X.strokeText(s, x * K, y * K)
  X.fillStyle = c
  X.fillText(s, x * K, y * K)
  X.restore()
}
// ── плоскости с картинками игры (в Roblox это ParticleEmitter, Beam, Decal на прозрачной детали)
const VT = {}
for (const n of [
  'beam_strip',
  'cracks_3x1',
  'dust_4x4',
  'glow',
  'plate_glint',
  'shock_ring',
  'spark',
  'speed_lines',
  'swirl_4x4',
  'aura_glow',
  'aura_smoke',
  'aura_spark',
  'aura_streak',
  'aura_wisp',
  'new_treshiny',
  'new_yazyk_4x4',
])
  VT[n] = await tx('vfx/' + n + '.png', 1)
const quadG = new THREE.PlaneGeometry(1, 1),
  quads = Array.from({ length: 420 }, () => {
    const m = new THREE.Mesh(quadG, new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false }))
    m.visible = false
    m.frustumCulled = false
    sc.add(m)
    return m
  })
let qi = 0
const texC = new Map()
// quad(картинка, {p, w, h, c, o, add, face, rot, n, roll, cell, grid, uv, depth, order})
//  p — центр; w,h — стады; c — цвет; o — непрозрачность; add — сложение света
//  положение: ничего — лицом к камере (roll — поворот в плоскости); n — вектор нормали (лежит на земле: n=V(0,1,0)); q — кватернион
//  cell/grid — кадр флипбука и сетка [столбцы, строки]; uv — [сдвиг u, сдвиг v, повтор u, повтор v]; depth:false — поверх всего
const quad = (tex, a) => {
  if (qi >= quads.length || (a.o ?? 1) <= 0.01) return
  const m = quads[qi++],
    M = m.material,
    g = a.grid || [1, 1],
    cell = Math.floor(a.cell || 0) % (g[0] * g[1])
  const uv = a.uv || [(cell % g[0]) / g[0], 1 - (Math.floor(cell / g[0]) + 1) / g[1], 1 / g[0], 1 / g[1]]
  const key = tex.uuid + '|' + qi
  let t = texC.get(key)
  if (!t) {
    t = tex.clone()
    t.needsUpdate = true
    texC.set(key, t)
  }
  t.offset.set(uv[0], uv[1])
  t.repeat.set(uv[2], uv[3])
  if (M.map !== t) {
    M.map = t
    M.needsUpdate = true
  }
  M.color.set(a.c || '#fff')
  M.opacity = a.o ?? 1
  M.blending = a.add ? THREE.AdditiveBlending : THREE.NormalBlending
  M.depthTest = a.depth !== false
  m.renderOrder = a.order || 0
  m.visible = true
  m.position.copy(a.p)
  m.scale.set(a.w, a.h ?? a.w, 1)
  if (a.q) m.quaternion.copy(a.q)
  else if (a.n) m.quaternion.setFromUnitVectors(V(0, 0, 1), a.n)
  else m.quaternion.copy(cam.quaternion)
  if (a.roll) m.rotateZ(a.roll)
}
const muzzle = (f) => V(0, 1.6, 0).applyMatrix4(lovi.matrix)
// ── общее для модулей эффектов: всё, чем рисует сцена
const G = {
  THREE,
  Wd,
  Hd,
  K,
  sc,
  cam,
  ren,
  S,
  X,
  canM,
  hemi,
  sun,
  rim,
  key,
  lovL,
  dogG,
  dogMats,
  PG,
  lovi,
  lp,
  eyeM,
  eyes,
  puffs,
  glow,
  quad,
  VT,
  rnd,
  soft,
  puffT,
  F,
  C,
  frameAt,
  pw,
  storm,
  FL,
  floorC,
  dirt,
  blk,
  hull,
  cubes,
  cubesO,
  out,
  text,
  cube: (...a) => cube(...a),
  ribbon: (...a) => ribbon(...a),
  ring: (...a) => ring(...a),
}
const mir = MIR.make(G),
  yar = YAR.make(G),
  udr = UDR.make(G),
  kom = KOM.make(G)
window.G = G
function draw(T) {
  const t = Sof(T),
    w0 = Wof(t),
    i = Math.min(F.length - 1, Math.round(T * F.fps)),
    f = F[i],
    c = C[i],
    st = storm(t),
    ink = kom.ink(t)
  puffs.begin()
  glow.begin()
  ci = 0
  dim = lerp(1, 0.72, st)
  ri = 0
  rgi = 0
  qi = 0
  quads.forEach((q) => (q.visible = false))
  rib.forEach((r) => r.hide())
  rings.forEach((r) => (r.visible = false))
  let fl = 0
  for (const [a, p] of FL)
    if (t >= a) {
      const d = T - Tof(a)
      fl += p * (d < 0.12 ? 1 : Math.exp(-(d - 0.12) / 0.2))
    }
  if (t >= 11.46 && t < 11.76) fl = Math.max(fl, 0.3)
  cam.position.copy(c.eye)
  cam.up.set(0, 1, 0)
  cam.fov = c.fov
  cam.lookAt(c.look)
  cam.rotateZ(c.roll * D)
  cam.updateProjectionMatrix()
  cam.updateMatrixWorld()
  guard =
    t > 2.9 && t < 11.8
      ? [
          [c.c.head, 6],
          [c.c.snout, 5],
          [c.c.chest, 3.2],
        ].map(([q, z]) => {
          const d = q.distanceTo(cam.position)
          return [q.clone().project(cam), d, z / d / Math.tan((cam.fov * D) / 2)]
        })
      : []
  // пёс, игрок
  for (const n in dogG) {
    const m = f.J[n]
    dogG[n].matrix.multiplyMatrices(m, M4.makeScale(S, S, S))
    dogG[n].visible = !(n.startsWith('Eyelid') && m.lid < 0.05)
    if (n.startsWith('Eyelid')) dogG[n].matrix.multiply(M4.makeScale(1, Math.max(0.05, m.lid), 1))
  }
  const sil = t < 2.36 ? 1 : clamp(1 - (t - 2.36) / 0.12)
  for (const m of dogMats) {
    m.fog = sil < 0.5
    m.color.setScalar(ink ? 0 : lerp(1, 0.03, sil))
    m.emissive.setHex(0)
  }
  eyeM.opacity = ink ? 1 : Math.max(sil * ramp(t, 1.5, 1.62), 0)
  eyes.forEach((e) => (e.visible = eyeM.opacity > 0.01))
  for (const n in dogG) if (t < 1.5 || t > 11.757) dogG[n].visible = false
  for (const n in PG) PG[n].matrix.copy(f.Q[n])
  // Ловибум: в правой руке; при луче — на цель; на показе — между ладоней
  const hr = V(0, -1.2, 0).applyMatrix4(f.Q.FArmR),
    hl = V(0, -1.2, 0).applyMatrix4(f.Q.FArmL),
    two = ramp(t, 12.2, 12.3) * (1 - ramp(t, 12.8, 12.95)),
    hand = hr.clone().lerp(hl, two * 0.5)
  const tgtOf = (b) =>
    b.to === 'Jaw'
      ? V(0, -0.2 * S, 2.2 * S).applyMatrix4(f.J.Jaw)
      : b.to === 'Head'
        ? V(0, 0.7 * S, 2.9 * S).applyMatrix4(f.J.Head)
        : b.to === 'Torso'
          ? V(0, 0, 0).applyMatrix4(f.J.Torso)
          : b.to === 'Belly'
            ? V(0, -1.3 * S, 0.8 * S).applyMatrix4(f.J.Torso)
            : V(0, -1.6 * S, 0).applyMatrix4(f.J.BLowerR)
  const bm = beams.find((b) => t >= b.a - 0.08 && t < b.b + 0.04)
  let dir = V(0, -1, 0).transformDirection(f.Q.FArmR)
  if (two > 0) dir = dir.lerp(V(0, 1, 0), two).normalize()
  const up = ramp(t, 12.9, 13.05)
  if (up > 0) dir = dir.lerp(V(0, 1, 0), up).normalize()
  if (bm && t < 11.8) {
    const d = tgtOf(bm).sub(hand).normalize()
    dir.lerp(d, clamp((t - bm.a + 0.08) / 0.08) * (1 - ramp(t, 11.765, 11.798))).normalize() // после поимки Ловибум плавно встаёт в руке
  }
  const TS = 14.0 - 0.1,
    TC = 14.6
  if (t > TS && t < TC) {
    const u = (t - TS) / (TC - TS),
      h = (q) => V(0, -1.2, 0).applyMatrix4(F[frameAt(q)].Q.FArmR)
    hand.copy(h(TS).lerp(h(TC), u)).add(V(0, 9.5 * 4 * u * (1 - u) * 0.8, 0))
    dir.set(Math.sin(u * 12.566) * 0.9, Math.cos(u * 12.566), 0.3).normalize()
  }
  const tw = ramp(t, 14.62, 14.78) * (1 - ramp(t, 16.0, 16.14))
  if (tw > 0) {
    hand.lerp(hr.clone().lerp(hl, 0.5), tw)
    dir.lerp(V(0, 1, 0), tw).normalize()
  }
  // последний кадр: Ловибум наклонён кристаллом к камере — видны глаза пса внутри
  const fin = ramp(t, 16.3, 16.44),
    kc = cam.position.clone().sub(hand).setY(0).normalize()
  if (fin > 0) dir.addScaledVector(kc, 0.62 * fin).normalize()
  let wob = t > 15.4 && t < 15.75 ? Math.sin((t - 15.4) * 60) * 0.3 * (1 - (t - 15.4) / 0.35) : 0
  for (const a of [12.32, 12.46, 12.6]) if (t >= a && t < a + 0.14) wob += Math.sin(((t - a) / 0.14) * Math.PI * 3) * 0.38 * (1 - (t - a) / 0.14)
  Qt.setFromUnitVectors(V(0, 1, 0), dir)
  const LS = 1.55 * (1 + 0.25 * Math.max(0, 1 - Math.abs(t - 11.8) / 0.08))
  lovi.matrix
    .compose(hand.clone().addScaledVector(dir, lerp(0.35, -1.15, Math.max(two, tw))), Qt, V(LS, LS, LS))
    .multiply(new THREE.Matrix4().makeRotationZ(wob))
    .multiply(new THREE.Matrix4().makeRotationY(Math.max(tw, fin) * Math.atan2(cam.position.x - hand.x, cam.position.z - hand.z)))
  for (const n in lp) {
    const r = loviD.rig.parts[n]
    let m = Tr(V(...r.pivot))
    if (n === 'Crystal') m = Tr(V(r.pivot[0], r.pivot[1] + loviD.rig.crystal_lift * f.open, r.pivot[2]))
    else if (r.axis) m.multiply(new THREE.Matrix4().makeRotationAxis(V(...r.axis), loviD.rig.open_deg * f.open * D))
    lp[n].matrix.copy(m)
  }
  lovi.updateMatrixWorld(true)
  const mz = V(0, 1.5, 0).applyMatrix4(lovi.matrix)
  glow.put(mz, 2.4 + 2 * f.open, '#36d8ff', 0.35 + 0.35 * f.open * st)
  // свет, небо, туман и цвет мира — fx_mir.js
  let bp = 0
  for (const b of beams) if (t >= b.a && t < b.b) bp = 1
  lovL.position.copy(mz)
  // луч у самого брюха: белее, иначе рыжий пёс зеленеет
  lovL.color.set(bp && t < 9 ? '#b9d2ff' : '#46f0ff')
  lovL.intensity = st * (26 + bp * (t > 9.8 && t < 10.7 ? 150 : 40))
  // модули меняют свет после общих настроек
  const o = { t, T, w0, st, fl, f, c, i, ink, sil, mz, hand, tgtOf }
  G.bloom = 1
  mir.light?.(o)
  yar.light?.(o)
  udr.light?.(o)
  // лучи, молнии и удары — в fx_udary.js и fx_yarost.js
  // тень прыжка
  const dg = c.c.dog
  shd.visible = dg.y > 0.6 && t > 2.3 && t < 11.4 && !ink
  if (shd.visible) {
    shd.position.set(dg.x, 0.12, dg.z)
    const k = lerp(7, 12, clamp(1 - dg.y / 18))
    shd.scale.set(k * 0.75, 1, k)
    shd.material.opacity = 0.75
  }
  // парящие глыбы у столкновения (и в комиксе)
  yar.debris(o)
  // модули добавляют свои эффекты в мир
  if (!ink || kom.opening(T)) {
    mir.world?.(o)
    yar.world?.(o)
    udr.world?.(o)
  }
  kom.world(o)
  puffs.end()
  glow.end()
  cubes.count = cubesO.count = ci
  cubes.instanceMatrix.needsUpdate = cubesO.instanceMatrix.needsUpdate = true
  if (cubes.instanceColor) cubes.instanceColor.needsUpdate = true
  // ── кадр
  if (ink) kom.page(o)
  else {
    kom.board(o)
    ren.setClearColor(0, 1)
    ren.render(sc, cam)
    X.globalAlpha = 1
    X.globalCompositeOperation = 'source-over'
    // ColorCorrection: чуть контраста и насыщенности
    X.filter = `contrast(${lerp(1.04, 1.1, st)}) saturate(${lerp(1.06, 1.1, st)})`
    X.drawImage(ren.domElement, 0, 0, Wd, Hd)
    // Bloom: светится только яркое — узкий и широкий ореол
    B.filter = 'brightness(0.86) contrast(2.1)'
    B.drawImage(ren.domElement, 0, 0, bl.width, bl.height)
    X.globalCompositeOperation = 'screen'
    for (const [r, a] of [
      [5, 0.34],
      [20, 0.4],
    ]) {
      X.filter = `blur(${r * K}px)`
      X.globalAlpha = a * lerp(0.75, 1, st) * G.bloom // Bloom.Intensity: в крупных планах огня — слабее, чтобы морда не тонула
      X.drawImage(bl, 0, 0, Wd, Hd)
    }
    X.filter = 'none'
    X.globalAlpha = 1
    X.globalCompositeOperation = 'multiply'
    X.fillStyle = G.mir.tint // ColorCorrection.TintColor
    X.fillRect(0, 0, Wd, Hd)
    X.globalCompositeOperation = 'source-over'
    const g = X.createRadialGradient(Wd / 2, Hd / 2, Hd * 0.45, Wd / 2, Hd / 2, Wd * 0.62)
    g.addColorStop(0, 'rgba(2,12,22,0)')
    g.addColorStop(1, `rgba(2,12,22,${0.12 + 0.42 * st})`)
    X.fillStyle = g
    X.fillRect(0, 0, Wd, Hd)
    // линии скорости
    const sl = [
      [2.4, 2.95],
      [3.7, 4.2],
      [5.84, 6.3],
      [6.9, 7.34],
      [9.6, 10.0],
      [11.46, 11.8],
    ].reduce((m, [a, b]) => Math.max(m, t > a && t < b ? Math.min(1, (t - a) / 0.06, (b - t) / 0.08) : 0), 0)
    if (sl > 0) {
      const tgt = (t > 3.6 && t < 4.3 ? c.c.snout : t > 11.4 ? mz : c.look).clone().project(cam),
        x0 = (tgt.x * 0.5 + 0.5) * Wd,
        y0 = (-0.5 * tgt.y + 0.5) * Hd,
        R = rnd(Math.floor(w0 * 13))
      X.fillStyle = '#fff'
      for (let q = 0; q < 54; q++) {
        const a = R() * 6.283,
          r = (330 + R() * 230) * K,
          w = 0.003 + R() * 0.007
        X.globalAlpha = sl * (0.12 + R() * 0.32)
        X.beginPath()
        X.moveTo(x0 + Math.cos(a) * r, y0 + Math.sin(a) * r)
        X.lineTo(x0 + Math.cos(a - w) * Wd * 1.3, y0 + Math.sin(a - w) * Wd * 1.3)
        X.lineTo(x0 + Math.cos(a + w) * Wd * 1.3, y0 + Math.sin(a + w) * Wd * 1.3)
        X.fill()
      }
      X.globalAlpha = 1
    }
  }
  if (t > 14.95) {
    const pw0 = V(0, 0.52, 0.62).applyMatrix4(lovi.matrix),
      p = pw0.clone().project(cam),
      x = (p.x * 0.5 + 0.5) * Wd,
      y = (-0.5 * p.y + 0.5) * Hd,
      K = (0.0205 * Hd) / (2 * Math.tan((cam.fov * D) / 2) * pw0.distanceTo(cam.position)),
      bk = [15.15, 15.27, 15.8, 16.5].reduce((m, a) => Math.max(m, 1 - Math.abs(t - a) / 0.05), 0),
      a = ramp(t, 14.95, 15.05) * (1 - ramp(t, 15.92, 16.02)) + ramp(t, 16.34, 16.4) // глаза пса видны и в последнем кадре
    X.globalAlpha = a
    for (const q of [-1, 1]) {
      X.save()
      X.translate(x + q * 10 * K, y)
      X.rotate(q * 0.22)
      X.fillStyle = '#3a1c08'
      X.fillRect(-9 * K, -6 * K, 18 * K, 12 * K)
      X.fillStyle = '#ffb52e'
      const h = 9 * K * Math.max(0.12, 1 - bk)
      X.fillRect(-7 * K, -h / 2, 14 * K, h)
      X.restore()
    }
    X.globalAlpha = 1
  }
  // модули рисуют поверх кадра (в Roblox — ScreenGui): X, размер Wd × Hd, K = Wd/960
  if (!ink) {
    mir.post?.(o)
    yar.post?.(o)
    udr.post?.(o)
  }
  // надписи
  text('SOMETHING ELSE…', 480, 486, 24, '#ff8f9d', ramp(t, 0.7, 0.85) * (1 - ramp(t, 2.0, 2.15)))
  const nm = ramp(t, 3.7, 3.8) * (1 - ramp(t, 4.4, 4.5))
  if (nm > 0) {
    const z = 1 + 0.5 * Math.max(0, 1 - (t - 3.7) / 0.14)
    text('ZONE BOSS', 34, 74, 15, '#ffd36a', nm, 'left')
    text(NAME.toUpperCase(), 34, 112, 34 * z, '#ff8a5c', nm, 'left')
    text('1 in 250', 34, 144, 22, '#ffd23e', nm, 'left')
  }
  const ct = (t >= 12.74 ? 1 : 0) * (1 - ramp(t, 13.62, 13.74))
  if (ct > 0) {
    // золотая надпись ударяет: влетает крупной, проскакивает и встаёт на место
    const q = T - Tof(12.74)
    text('CAUGHT!', 480, 482, 72 * (1 + 0.8 * Math.exp(-q * 13) - 0.16 * Math.exp(-q * 8) * Math.sin(q * 26)), '#ffd23e', ct)
  }
  const w = ramp(t, 13.76, 13.9)
  if (w > 0) {
    // мягкая тень под текстом (Frame + UIGradient): конфетти и яркая трава не спорят с буквами
    const g = X.createRadialGradient(0, 0, 0, 0, 0, 1)
    g.addColorStop(0, `rgba(24,14,40,${0.5 * w})`)
    g.addColorStop(0.55, `rgba(24,14,40,${0.34 * w})`)
    g.addColorStop(1, 'rgba(24,14,40,0)')
    X.save()
    X.setTransform((330 * Wd) / 960, 0, 0, (95 * Wd) / 960, (820 * Wd) / 960, (430 * Wd) / 960)
    X.fillStyle = g
    X.fillRect(-1, -1, 2, 2)
    X.restore()
    text(NAME.toUpperCase(), 930, 404, 40, '#ff8a5c', w, 'right')
    text('ZONE BOSS · 1 in 250', 930, 438, 20, '#ffd23e', w, 'right')
    text('→ to the museum roof', 930, 468, 18, '#ffffff', w, 'right')
  }
}
window.draw = draw
window.shot = (t, q = 0.86) => {
  draw(t)
  return out.toDataURL('image/jpeg', q)
}
window.ready = true
