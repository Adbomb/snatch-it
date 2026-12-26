// Мир: небо с воронкой туч, дождь, свет, ночная окраска, дымка, просвет в тучах и солнце в конце.
// В Roblox: купол — Skybox + Atmosphere; облака и воронка — далёкие MeshPart/Decal с картинками new_*.png, крутятся CFrame;
// ночь — Part.Color деталей; дымка, дождь, брызги, искры — ParticleEmitter; лучи и столб — Beam; солнце — SunRays;
// контур героев — Highlight; контровой, ключ, заполнение — SpotLight/PointLight на невидимых деталях.
import * as THREE from './node_modules/three/build/three.module.js'
import { V, D, clamp, lerp, sm, ramp, track } from './kit.js'
import { Sof, Tof, Wof, Sp, ENDT, rate } from './tempo.js'
import { S } from './fight.js'
const load = (n) =>
    new Promise((r) =>
      new THREE.TextureLoader().load(`vfx/${n}.png`, (t) => {
        t.colorSpace = THREE.SRGBColorSpace
        t.anisotropy = 8
        t.wrapS = THREE.RepeatWrapping
        r(t)
      }),
    ),
  [vorT, cloT, rainT] = await Promise.all(['new_voronka', 'new_oblaka', 'new_dozhd'].map(load))
const C3 = (h) => new THREE.Color(h),
  mixC = (a, b, k) => a.clone().lerp(b, k)
// время показа важных событий
const T0 = { hit: Tof(10.0), win: Tof(11.76), free: Tof(12.74), rage: Tof(Sp('rage', 0)) }
// куда смотрит воронка в каждом плане: [азимут, высота над землёй в градусах, размер — меньше в планах с узким углом] — в игре модель неба переставляется на склейке
const EYE = {
  0: [3, 24],
  1.5: [8, 15, 0.5],
  2.34: [6, 34],
  2.985: [-12, 27],
  3.62: [4, 34],
  4.34: [-22, 30],
  5.06: [-8, 38],
  5.46: [-18, 29],
  5.88: [-2, 27],
  6.46: [-18, 20, 0.75],
  7.36: [-62, 38],
  7.88: [-88, 30],
  8.22: [-40, 27],
  8.78: [-164, 33],
  9.36: [-174, 17, 0.5],
  [Sp('rage', 0)]: [-170, 30],
  [Sp('rage', 0.98)]: [150, 40],
  [Sp('rage', 1.92)]: [174, 12.5, 0.4],
  [Sp('rage', 2.95)]: [-30, 36],
  9.74: [-96, 42],
  9.985: [-140, 36],
  10.65: [-150, 30],
  11.46: [-160, 34],
  11.76: [-12, 40],
  11.87: [-24, 47],
  14.95: [10, 26],
  16: [-4, 27],
  12.76: [-14, 27],
}
const PAL = {
  day: ['#bfe6ff', '#5fb4ff', '#1c6fe0'].map(C3),
  gold: ['#ffe9c0', '#6cc6ff', '#1f7cf0'].map(C3),
  night: ['#2f7d8e', '#0f3a52', '#061628'].map(C3),
}
export function make(G) {
  const { sc, cam, VT, sun, hemi, rim, key } = G
  // ── небо: рисуется первым, без глубины (в Roblox — далёкие детали и Skybox)
  const mat = (o) =>
      new THREE.MeshBasicMaterial({
        side: THREE.DoubleSide,
        depthTest: false,
        depthWrite: false,
        fog: false,
        blending: THREE.CustomBlending,
        blendSrcAlpha: THREE.ZeroFactor,
        blendDstAlpha: THREE.OneFactor,
        ...o,
      }),
    ADD = { blendDst: THREE.OneFactor },
    sky = new THREE.Group(),
    vor = new THREE.Group()
  sc.add(sky)
  sky.add(vor)
  const put = (g, m, o, par = sky) => {
    const q = new THREE.Mesh(g, m)
    q.renderOrder = -100 + o
    q.frustumCulled = false
    par.add(q)
    return q
  }
  const domeG = new THREE.SphereGeometry(600, 40, 40)
  domeG.setAttribute('color', new THREE.BufferAttribute(new Float32Array(domeG.attributes.position.count * 3), 3))
  put(domeG, mat({ vertexColors: true }), 0)
  // пояса облаков: дневной и грозовой; у горизонта — дымка
  const belt = (h, r, rep, y) => {
      const g = new THREE.CylinderGeometry(r, r, h, 64, 1, true)
      g.translate(0, y, 0)
      const u = g.attributes.uv
      for (let i = 0; i < u.count; i++) u.setX(i, u.getX(i) * rep)
      return g
    },
    dayB = [
      [230, 3, 92, 0.004],
      [150, 5, 44, 0.008],
    ].map(([h, n, y, v], i) => {
      const map = cloT.clone()
      map.needsUpdate = true
      const q = put(belt(h, 500, n, y), mat({ map }), 12 + i)
      q.userData.v = v
      return q
    }),
    nightB = [
      [260, 3, 84, 0.006],
      [150, 4, 30, 0.012],
    ].map(([h, n, y, v], i) => {
      const map = cloT.clone()
      map.needsUpdate = true
      const q = put(belt(h, 480, n, y), mat({ map }), 40 + i)
      q.userData.v = v
      return q
    })
  const hazeG = belt(190, 470, 1, 60)
  {
    const p = hazeG.attributes.position,
      c = new Float32Array(p.count * 4)
    for (let i = 0; i < p.count; i++) c.set([1, 1, 1, p.getY(i) > 60 ? 0 : 1], i * 4)
    hazeG.setAttribute('color', new THREE.BufferAttribute(c, 4))
  }
  const haze = put(hazeG, mat({ vertexColors: true }), 50)
  // воронка: чаша — края у горизонта, середина поднята в «окно»; три слоя крутятся с разной скоростью
  const bowl = (lift) => {
    const g = new THREE.RingGeometry(0.05, 1, 72, 14),
      p = g.attributes.position
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i),
        z = p.getY(i),
        r = Math.hypot(x, z)
      g.attributes.uv.setXY(i, x * 0.5 + 0.5, z * 0.5 + 0.5)
      p.setXYZ(i, x, lift * Math.exp(-r * r * 9), z)
    }
    return g
  }
  const disc = (map, o, extra = {}) => put(new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), mat({ map, ...extra }), o, vor),
    window_ = disc(VT.glow, 20),
    inner = [0, 1, 2, 3, 4, 5].map((i) => disc(VT.glow, 24, ADD)),
    lay = [
      [1.6, 0.1, 22, -0.55],
      [1.2, 0.17, 26, 1],
      [0.78, 0.26, 28, 1.7],
    ].map(([s, l, o, v]) => {
      const q = put(bowl(l), mat({ map: vorT }), o, vor)
      q.userData = { s, k: v }
      return q
    }),
    blast = disc(VT.shock_ring, 30, ADD),
    core = disc(VT.glow, 21, ADD),
    halo = disc(VT.glow, 32, ADD)
  // угол воронки: копится по часам мира, к «ярости» разгоняется
  const ANG = [0]
  {
    const sp = track([
      [0, 0.5],
      [2.5, 0.22],
      [T0.rage - 1.5, 0.2],
      [T0.rage + 1.2, 0.85],
      [T0.rage + 4.2, 0.6],
      [T0.hit, 0.9],
      [T0.hit + 1.5, 0.25],
      [ENDT, 0.12],
    ])
    for (let i = 1; i <= ENDT * 60 + 2; i++) ANG.push(ANG[i - 1] + sp(i / 60) * (Wof(Sof(i / 60)) - Wof(Sof((i - 1) / 60))))
  }
  // ── солнце финала и лучи
  const sunS = [1, 2].map((i) => put(new THREE.PlaneGeometry(1, 1), mat({ map: VT.glow, ...ADD }), 8 + i))
  // ── ночная окраска деталей: «тень» и «свет» идут по миру волной (в игре — Part.Color с задержкой по расстоянию)
  const U = { uC: { value: new THREE.Vector2() }, uR: { value: new THREE.Vector2(0, 1) }, uI: { value: 0 }, uF: { value: 0 }, uG: { value: 0 } }
  // DAY — поправка дневной травы: пол в кадре сочно-зелёный, а не лимонный (в игре — Part.Color пола на время сцены)
  const paint = (m) => {
    const day = m === G.canM.LegoSquaresCanyon ? 'mix(vec3(.54,.83,1.6),vec3(.34,.70,1.5),uG)' : 'vec3(1.)'
    m.customProgramCacheKey = () => 'mir' + day
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, U)
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;').replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
 vec4 q0=vec4(position,1.);
 #ifdef USE_INSTANCING
 q0=instanceMatrix*q0;
 #endif
 vWp=(modelMatrix*q0).xyz;`,
      )
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWp;uniform vec2 uC,uR;uniform float uI,uF,uG;')
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
 {vec3 c0=diffuseColor.rgb;float g0=clamp((c0.g-max(c0.r*.92,c0.b))/max(c0.g,.002)*4.,0.,1.),l0=pow(dot(c0,vec3(.3,.6,.1)),.6);
 float d0=distance(floor(vWp.xz/4.)*4.+2.,uC),k0=mix(1.,0.,uI)+(uI*2.-1.)*smoothstep(uR.x-uR.y,uR.x+uR.y,d0);
 vec3 n0=mix(c0*vec3(.36,.5,.8)+l0*vec3(.026,.08,.12),l0*vec3(.036,.165,.25)+c0*vec3(.02,.03,.0),g0);
 diffuseColor.rgb=mix(c0*${day},n0*(1.+uF),k0);}`,
        )
    }
    m.needsUpdate = true
  }
  for (const k in G.canM) paint(G.canM[k])
  const canS = {}
  sc.traverse((o) => {
    for (const k in G.canM) if (o.material === G.canM[k]) canS[k] = o
  })
  sc.traverse((o) => o.isInstancedMesh && o.material !== G.blk && paint(o.material))
  // ── светлый контур героев по силуэту (в игре — Highlight, OutlineColor)
  const hlD = new THREE.MeshBasicMaterial({ side: THREE.BackSide, depthWrite: false, fog: false }),
    hlP = hlD.clone()
  sc.children.forEach((o) => o.isMesh && !o.isInstancedMesh && !o.material.transparent && o.material.map && (o.renderOrder = -3))
  const cont = []
  for (const [grp, m] of [
    [G.dogG, hlD],
    [G.PG, hlP],
  ])
    for (const n in grp)
      for (const h of [...grp[n].children])
        if (h.material === G.blk) {
          const q = new THREE.Mesh(h.geometry, m)
          h.geometry.computeBoundingBox()
          const b = h.geometry.boundingBox
          q.renderOrder = -2
          q.userData = { z: b.getSize(V(0, 0, 0)), o: b.getCenter(V(0, 0, 0)), p: h.position, g: grp[n], k: grp === G.dogG ? S : 1 }
          grp[n].add(q)
          cont.push(q)
        }
  // верхние плоскости, по которым бьёт дождь: голова и корпус пса, голова игрока
  const tops = [G.dogG.Head, G.dogG.Torso, G.PG.Head].map((g) => {
    const b = new THREE.Box3()
    g.children.forEach(
      (q) => q.material === G.blk && b.union(new THREE.Box3().setFromBufferAttribute(q.geometry.attributes.position).translate(q.position)),
    )
    return [g, b]
  })
  // второй контровой фонарь — для игрока
  const rimP = new THREE.SpotLight(0xffffff, 0, 90, 0.42, 0.8, 0)
  const fill = new THREE.SpotLight(0xffffff, 0, 90, 0.5, 1, 0)
  sc.add(rimP, rimP.target, key.target, fill, fill.target)
  // ── пачки одинаковых светящихся картинок (в игре — ParticleEmitter): цвет = яркость
  class Sheet {
    constructor(map, n, o = {}) {
      this.m = new THREE.InstancedMesh(
        new THREE.PlaneGeometry(1, 1),
        new THREE.MeshBasicMaterial({
          map,
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          side: THREE.DoubleSide,
          fog: false,
          ...o,
        }),
        n,
      )
      this.m.frustumCulled = false
      this.n = n
      this.i = 0
      for (let i = 0; i < n; i++) this.m.setColorAt(i, C3('#000'))
      sc.add(this.m)
    }
    // центр, ось вверх (длина) и вправо (ширина), цвет, яркость
    put(p, up, h, right, w, c, k) {
      if (this.i >= this.n || k <= 0.004) return
      const n = nV.copy(right).cross(up).normalize(),
        M = M4.makeBasis(aV.copy(right).multiplyScalar(w), bV.copy(up).multiplyScalar(h), n).setPosition(p)
      this.m.setMatrixAt(this.i, M)
      this.m.setColorAt(this.i++, cC.copy(c).multiplyScalar(k))
    }
    end() {
      this.m.count = this.i
      this.i = 0
      this.m.instanceMatrix.needsUpdate = this.m.instanceColor.needsUpdate = true
    }
  }
  const M4 = new THREE.Matrix4(),
    nV = V(0, 0, 0),
    aV = V(0, 0, 0),
    bV = V(0, 0, 0),
    cC = C3('#fff')
  const rainF = new Sheet(rainT, 300),
    rainN = new Sheet(VT.aura_streak, 110),
    splash = new Sheet(VT.shock_ring, 90),
    crown = new Sheet(VT.glow, 420),
    spark = new Sheet(VT.aura_spark, 110),
    glowS = new Sheet(VT.glow, 100),
    mist = new Sheet(VT.aura_smoke, 60),
    shaft = new Sheet(VT.aura_streak, 24)
  const all = [rainF, rainN, splash, crown, spark, glowS, mist, shaft]
  const LAMP = [-184.6, -151, -136.6, -103, -88.6, -55, -40.6, -7, 7.4, 41, 55.4, 89, 103.4, 137]
  const hash = (a, b = 0) => {
      const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453
      return x - Math.floor(x)
    },
    up = V(0, 1, 0),
    ex = V(1, 0, 0),
    ez = V(0, 0, 1),
    wrap = (x, c, L) => c + ((((x - c + L / 2) % L) + L) % L) - L / 2
  // общие числа кадра: гроза, волна света, окно
  const state = ({ T }) => {
    const dw = T - T0.win,
      df = T - T0.free,
      win = clamp(dw / 0.5) * (1 - ramp(T, T0.free + 0.2, T0.free + 1.6)),
      gold = ramp(T, T0.free, T0.free + 0.9)
    return { dw, df, win, gold, hitD: T - T0.hit }
  }
  const eyeP = V(0, 0, 0)
  G.mir = { tint: '#fff', eye: eyeP, layers: lay, core, hlDog: hlD, hlPl: hlP, rimP }
  return {
    light(o) {
      const { t, T, w0, st, fl, c, sil } = o,
        s = state(o),
        a0 = clamp(T / 3.3),
        fwd = c.look.clone().sub(c.eye).setY(0).normalize(),
        side = V(-fwd.z, 0, fwd.x)
      // волна: сначала тень туч наползает издалека, в конце свет бежит от героя
      if (T < 10) {
        U.uC.value.set(0, -420)
        U.uR.value.set(lerp(212, 640, sm(a0)), 30)
        U.uI.value = 0
      } else {
        U.uC.value.set(c.c.pl.x, c.c.pl.z)
        U.uR.value.set(s.df < 0 ? -40 : -8 + 90 * s.df + 60 * s.df * s.df, 7)
        U.uI.value = 1
      }
      U.uF.value = fl * 0.65
      G.canM.LegoSquaresCanyon.roughness = lerp(0.85, 0.42, st)
      // купол
      const N = st,
        gd = s.gold,
        A = PAL.day.map((q, i) => mixC(q, PAL.gold[i], T > 20 ? 1 : 0)).map((q, i) => mixC(q, PAL.night[i], N)),
        eye = EYE[c.cut] || EYE[0],
        az = eye.map((q) => q * D),
        P = domeG.attributes.position,
        Q = domeG.attributes.color,
        sd = V(Math.sin(sunAz), Math.tan(sunEl), -Math.cos(sunAz)).normalize(),
        d = V(0, 0, 0)
      for (let i = 0; i < P.count; i++) {
        d.fromBufferAttribute(P, i).normalize()
        const e = clamp(d.y),
          eb = lerp(0.3, 0.08, gd),
          k = e < eb ? sm(e / eb) : 1 + sm((e - eb) / 0.6)
        cC.copy(A[0])
          .lerp(A[1], Math.min(1, k))
          .lerp(A[2], Math.max(0, k - 1))
        cC.multiplyScalar(1 + fl * 0.35 * N)
        const g = gd * Math.pow(Math.max(0, d.dot(sd)), 24)
        cC.lerp(aC, g * 0.42)
        Q.setXYZ(i, cC.r, cC.g, cC.b)
      }
      Q.needsUpdate = true
      sky.position.copy(cam.position)
      dayB.forEach((q, i) => {
        q.material.opacity = 1 - N
        q.material.map.offset.x = gd > 0 ? [0.76, 0.13][i] + (T - T0.free) * q.userData.v : w0 * q.userData.v + i * 0.31
        q.material.color.set(gd > 0 ? '#ffeccc' : '#ffffff')
      })
      nightB.forEach((q, i) => {
        q.material.opacity = N * [0.75, 0.9][i]
        q.material.map.offset.x = w0 * q.userData.v + i * 0.4
        q.material.color.set(['#1d5a6e', '#123f54'][i]).multiplyScalar(1 + fl * [2.2, 1][i])
      })
      const fogC = mixC(mixC(C3('#a9dcf5'), C3('#ffe3b0'), gd), C3('#1d5566'), N)
      fogC.multiplyScalar(1 + fl * 0.55 * N)
      sc.fog.color.copy(fogC)
      sc.fog.density = lerp(0.0021, 0.0078 * clamp(46 / cam.position.distanceTo(c.c.dog), 0.5, 1), N)
      haze.material.color.copy(fogC)
      haze.material.opacity = lerp(gd > 0 ? 0.12 : 0.45, 0.95, N)
      // воронка: место в плане, вращение, разлёт кольцом, окно
      const B = 430,
        R0 = 330,
        H = Math.tan(az[1]) * R0,
        bd = s.hitD,
        kick = bd > 0 ? (1 - Math.exp(-bd * 2.6)) * (1 - 0.55 * ramp(T, T0.hit + 3, T0.win - 0.6)) : 0,
        open = s.dw > 0 ? 1 - Math.exp(-s.dw * 2.4) : 0,
        fr = T > T0.free ? ramp(T, T0.free, T0.free + 1.5) : 0,
        grow = lerp(1.9, 1, sm(clamp(T / 3))),
        ang = ANG[Math.min(ANG.length - 1, Math.round(T * 60))],
        rg = ramp(T, T0.rage - 0.6, T0.rage + 1.2) * (1 - ramp(T, T0.hit, T0.hit + 1))
      const vk = eye[2] || 1
      vor.position.set(Math.sin(az[0]) * R0, H, -Math.cos(az[0]) * R0)
      eyeP.copy(vor.position).add(cam.position)
      // узкий план: чаша плоская и наклонена к камере, чтобы «окно» раскрывалось
      const flat = vk < 1 ? 0.3 : 1
      vor.scale.set(vk, vk * flat, vk)
      vor.position.y -= 0.22 * B * vk * flat
      vor.quaternion.setFromAxisAngle(V(Math.cos(az[0]), 0, Math.sin(az[0])), -(vk < 1 ? 19 : 5) * D)
      lay.forEach((q, i) => {
        const z = B * q.userData.s * grow * (1 + kick * [0.25, 0.6, 1.0][i]) * (1 + open * [0.1, 0.35, 0.9][i]) * (1 + fr * [0.6, 1.2, 2][i])
        q.scale.set(z, B * (1 + 0.25 * rg), z)
        q.rotation.y = ang * q.userData.k + i * 2.1
        q.material.opacity = N * [1, 0.95, 0.95 - 0.35 * kick][i] * (1 - fr) * sm(clamp((T - 0.35 * i) / 1.6))
        q.material.color.set(['#1f5a74', '#2f7f98', '#6cc6d6'][i]).multiplyScalar(0.95 * (1 + fl * [1.5, 1.1, 0.8][i] + rg * 0.12))
      })
      const eyeR = B * (0.16 + 0.1 * kick + 0.17 * open)
      core.position.y = B * 0.24
      core.scale.setScalar(eyeR * 2.5)
      core.scale.y = 1
      core.material.color.set('#7fe6f2').lerp(C3('#ffe0a0'), open)
      core.material.opacity = N * (0.6 + 0.3 * rg + 0.4 * fl + 0.3 * open) * (1 - fr)
      halo.position.y = B * 0.2
      halo.scale.set(eyeR * 4, 1, eyeR * 4)
      halo.material.color.copy(core.material.color)
      halo.material.opacity = core.material.opacity * 0.2
      window_.position.y = B * 0.25
      window_.scale.set(eyeR * 2.1, 1, eyeR * 2.1)
      window_.material.color.set('#8fd4ff').lerp(C3('#fff0c8'), 0.55)
      window_.material.opacity = open * (1 - fr)
      blast.position.y = -6
      {
        const u = bd > 0 ? 1 - Math.exp(-bd * 1.5) : 0
        blast.scale.set(B * (0.1 + 1.5 * u), 1, B * (0.1 + 1.5 * u))
        blast.material.color.set('#bff3ff')
        blast.material.opacity = bd > 0 && bd < 3 ? 0.85 * Math.exp(-bd * 1.3) : 0
      }
      // молнии светят изнутри туч: пятна между слоями
      inner.forEach((q, i) => {
        const k = Math.floor(w0 * 0.8 + i * 0.37),
          u = w0 * 0.8 + i * 0.37 - k,
          a = hash(i, k) * 6.283,
          r = B * (0.3 + 0.55 * hash(i + 9, k)),
          on = hash(i + 3, k) > 0.45 ? 1 : 0
        q.position.set(Math.cos(a) * r, 8, Math.sin(a) * r)
        q.scale.setScalar(B * (0.22 + 0.3 * hash(i + 5, k)))
        q.material.color.set(i % 2 ? '#8feaff' : '#6fc4e8')
        q.material.opacity = N * (1 - fr) * clamp(on * 0.5 * Math.sin(u * 3.14) ** 2 * (0.75 + 0.25 * Math.sin(w0 * 31 + i)) + fl * 0.55)
      })
      // солнце
      sunS.forEach((q, i) => {
        q.position.copy(sd).multiplyScalar(450)
        q.lookAt(cam.position)
        q.scale.setScalar([330, 86][i])
        q.material.color.set(['#ffa93a', '#fff6d8'][i])
        q.material.opacity = [0.2, 1][i] * gd
      })
      G.mir.tint = '#' + mixC(C3('#ffffff'), C3('#fff6e6'), gd).getHexString()
      // ── свет
      const mid = c.c.dog.clone().lerp(c.c.pl, 0.5)
      // первый план: тени стен, деревьев и героя на траве — солнце слева, карта теней шире
      const dawn = c.cut === 0
      if (dawn) mid.copy(c.c.pl).add(V(0, 0, -40))
      for (const k in G.canM) if (k !== 'LegoSquaresCanyon') canS[k].castShadow = dawn
      const sc_ = sun.shadow.camera,
        half = dawn ? 62 : 36
      if (sc_.right !== half) {
        sc_.left = sc_.bottom = -half
        sc_.right = sc_.top = half
        sc_.updateProjectionMatrix()
      }
      U.uG.value = gd > 0 ? 1 : 0 // в победе солнце тёплое: трава ещё зеленее, чтобы не желтила
      hemi.color.set(gd > 0 ? '#fff6ea' : '#ffffff').lerp(C3('#8fb4e8'), N)
      hemi.groundColor.set('#8a9a5a').lerp(C3('#173a52'), N)
      hemi.intensity = lerp(gd > 0 ? 2.3 : 1.5, 1.15, N) + fl * 1.6
      sun.color.set(gd > 0 ? '#ffe2b4' : '#fff0d0').lerp(C3('#c2d6ff'), N)
      sun.intensity = lerp(gd > 0 ? 2.15 : 2.7, 1.15, N) + fl * 1.6
      sun.target.position.copy(mid)
      sun.position.copy(mid)
      // в планах справа от трассы луна светит от камеры — бок пса не проваливается в черноту
      const dayP = V(lerp(-40, c.cut === 7.36 || c.cut === 7.88 ? 34 : -22, N), lerp(70, 62, N), lerp(34, 30, N))
      sun.position.add(dayP.lerp(V(Math.sin(sunAz) * 62, 46, -Math.cos(sunAz) * 62), gd))
      const spot = (l, p, h, k) => {
        l.target.position.copy(p)
        l.position
          .copy(p)
          .addScaledVector(fwd, h * 1.5)
          .addScaledVector(side, h * 0.55)
          .add(V(0, h * 1.15, 0))
        l.color.set('#8fe4ff')
        l.intensity = k
      }
      spot(rim, c.c.head, 24, t > 11.762 ? 0 : N * 4 * (1 - sil))
      spot(rimP, c.c.chest, 15, N * lerp(3, 1.3, s.win))
      // тёплый ключ на морду: прожектор от камеры на уровне головы, чтобы не засвечивать пол
      const hd = t > 11.762 ? c.c.chest.clone().add(V(0, 1.4, 0)) : c.c.head,
        toC = cam.position.clone().sub(hd).setY(0),
        near = Math.min(17, toC.length() * 0.85)
      key.color.set('#ffdcae')
      key.intensity = (1 - sil) * N * lerp(2.1, 1.3, s.win) * lerp(0.7, 1, clamp((hd.y - 4) / 4))
      key.target.position.copy(hd).add(V(0, -1, 0))
      key.position
        .copy(hd)
        .add(toC.setLength(near))
        .addScaledVector(side, -7)
        .add(V(0, 3.5, 0))
      // слабый свет у камеры — чтобы игрок со спины не чернел
      fill.color.set('#fff0dc')
      fill.position
        .copy(cam.position)
        .addScaledVector(side, -3)
        .add(V(0, 5, 0))
      fill.target.position.copy(c.c.chest)
      fill.intensity = N * 1.1 * (c.cut === 2.34 ? 1.3 : lerp(0.35, 1, clamp(cam.position.y / 5))) // низкая камера — слабее, иначе белеет пол
      // свет Ловибума — бледно-голубой: чистый голубой делал рыжего пса зелёным
      G.lovL.color.set('#b4e2ff')
      if (gd > 0) {
        // герой против солнца: тёплое заполнение от камеры и золотой край сзади
        fill.color.set('#ffe9c8')
        fill.intensity = Math.max(fill.intensity, 1.8 * gd)
        rimP.color.set('#ffcf7a')
        rimP.intensity = Math.max(rimP.intensity, 3.2 * gd)
      }
      hlD.color.set('#49c3e6').multiplyScalar(N * 0.55)
      hlP.color.set('#6fd8f5').multiplyScalar(N * 0.6)
      hlD.visible = hlP.visible = N > 0.05 && !o.ink
      const px = (4 * Math.tan((cam.fov * D) / 2)) / 360 // толщина контура ≈ 1,3 точки при высоте 360
      for (const q of cont) {
        const { z, o: m, p, g, k } = q.userData,
          w = (1.3 * px * nV.setFromMatrixPosition(g.matrix).distanceTo(cam.position)) / k
        q.scale.set(1 + w / z.x, 1 + w / z.y, 1 + w / z.z)
        q.position.copy(p).add(aV.copy(m).multiply(bV.set(-w / z.x, -w / z.y, -w / z.z)))
      }
    },
    world(o) {
      const { t, T, w0, st, fl, c } = o,
        s = state(o),
        cp = cam.position,
        fw = V(0, 0, -1).applyQuaternion(cam.quaternion),
        rt = V(1, 0, 0).applyQuaternion(cam.quaternion),
        cu = V(0, 1, 0).applyQuaternion(cam.quaternion),
        slow = clamp(rate(t) / 0.42),
        wet = ramp(T, 1.0, 3.0) * (1 - ramp(T, T0.free, T0.free + 0.5))
      // дождь: дальние пучки и ближние струи; в слоу-мо капли короткие и висят
      const vel = V(17, -64, 7),
        vd = vel.clone().normalize().negate(),
        flw = V(fw.x, 0, fw.z).normalize()
      // брызги: столбик и две капли в стороны
      const jet = (p, z, u, b) => {
        if (u > 0.6) return
        const k = b * (1 - u / 0.6)
        crown.put(p.clone().addScaledVector(up, z * 0.3), up, z * (0.35 + u), rt, 0.2 * z, C3('#dff8ff'), 0.75 * k)
        for (const x of [-1, 1])
          crown.put(
            p
              .clone()
              .addScaledVector(rt, x * z * 1.3 * u)
              .addScaledVector(up, z * (0.15 + 2.6 * u - 3.6 * u * u)),
            up,
            0.3 * z,
            rt,
            0.24 * z,
            C3('#dff8ff'),
            k,
          )
      }
      const rain = (sh, n, L, ahead, len, wid, col, k0, near) => {
        const cc = cp.clone().addScaledVector(fw, ahead)
        for (let i = 0; i < n * lerp(0.3, 1, wet); i++) {
          const v = 0.8 + 0.4 * hash(i, 4),
            p = V(
              wrap(hash(i, 1) * L + vel.x * v * w0, cc.x, L),
              wrap(hash(i, 2) * L + vel.y * v * w0, cc.y, L),
              wrap(hash(i, 3) * L + vel.z * v * w0, cc.z, L),
            ),
            to = p.clone().sub(cp),
            ds = to.dot(fw)
          if (p.y < 0 || ds < near) continue
          const e = Math.max(Math.abs(p.x - cc.x), Math.abs(p.y - cc.y), Math.abs(p.z - cc.z)) / (L / 2),
            r = aV.copy(vd).cross(to).normalize().clone()
          sh.put(
            p,
            vd,
            len * lerp(0.1, 1, slow) * (0.7 + 0.6 * hash(i, 5)),
            r,
            wid * lerp(1.5, 1, slow),
            col,
            k0 * wet * clamp(cam.fov / 50, 0.45, 1) * sm((1 - e) * 5) * sm((ds - near) / 3) * (1 + fl),
          )
        }
      }
      rain(rainF, 300, 84, 34, 11, 5.5, C3('#a8e2f0'), 0.42, 9)
      rain(rainN, 110, 26, 12, 3.4, 0.17, C3('#c8eefa'), 0.42, 4)
      // брызги на полу рядом с камерой
      const fc = cp.clone().addScaledVector(flw, 13)
      for (let i = 0; i < 90; i++) {
        const q = w0 * 2.1 + hash(i, 6),
          k = Math.floor(q),
          u = q - k,
          p = V(wrap(hash(i, k) * 40, fc.x, 40), 0.1, wrap(hash(i + 50, k) * 40, fc.z, 40)),
          b = wet * sm((p.distanceTo(cp) - 6) / 6) * (cp.y < 9 ? 1 : 0)
        if (Math.abs(p.x) > 30) continue
        splash.put(p, ez, 0.3 + 1.3 * u, ex, 0.3 + 1.3 * u, C3('#bff0ff'), 0.6 * b * (1 - u))
        jet(p, 1, u, b)
      }
      // капли отскакивают от голов и спины
      for (let i = 0; i < 46 && !o.sil; i++) {
        const [g, b] = tops[i < 18 ? 0 : i < 36 ? 1 : 2],
          q = w0 * 3 + hash(i, 61),
          k = Math.floor(q),
          p = V(lerp(b.min.x, b.max.x, hash(i, k)), b.max.y, lerp(b.min.z, b.max.z, hash(i + 77, k))).applyMatrix4(g.matrix)
        if (g.visible) jet(p, i < 36 ? 0.8 : 0.45, q - k, wet)
      }
      // фонари трассы загораются, когда темнеет; отсвет на мокром полу
      LAMP.forEach((z, i) => {
        for (const x of [-31.4, 31.4]) {
          const p = V(x, 6.4, z),
            ds = p.distanceTo(cp),
            on = st * ramp(T, 1.5 + i * 0.07, 1.7 + i * 0.07) * (0.92 + 0.08 * Math.sin(w0 * 9 + i * 4 + x))
          if (on < 0.02 || p.clone().sub(cp).dot(fw) < 0) continue
          const h = Math.exp(-ds * 0.006) * on
          glowS.put(p, cu, 6, rt, 6, C3('#7fe3f0'), 0.55 * h)
          const g = aV
            .set(p.x - cp.x, 0, p.z - cp.z)
            .normalize()
            .clone()
          glowS.put(V(x * 0.93, 0.07, z), g, 13, V(-g.z, 0, g.x), 4.5, C3('#4fc4d8'), 0.3 * h)
        }
      })
      // дымка слоями поперёк трассы; перед псом она тоньше — иначе он бледнеет, за псом — отделяет его от фона
      const dogD = c.c.dog.clone().sub(cp).dot(fw)
      for (let i = 0; i < 26; i++) {
        const z = -185 + i * 13,
          p = V(Math.sin(i * 2.4) * 16 + Math.sin(w0 * 0.25 + i) * 5, 5 + 3 * hash(i, 8), z),
          ds = p.clone().sub(cp).dot(fw)
        if (ds < 16) continue
        const nrm = T > T0.rage && cam.fov < 45 && ds < c.c.dog.clone().sub(cp).dot(fw) + 6 ? 0.25 : 1 // длинный объектив: дымка остаётся за псом
        mist.put(p, up, 15 + 8 * hash(i, 9), rt, 58, C3('#2f8296'), 0.2 * nrm * st * sm((ds - 16) / 20) * (1 + 0.7 * fl) * (T < T0.rage ? lerp(0.2, 1, sm((ds - dogD - 4) / 8)) : 1))
      }
      // до молнии: в дальней дымке открываются два янтарных глаза и моргают (в игре — два ParticleEmitter glow)
      if (T > 2.1 && t < 1.5) {
        const M = G.dogG.Head.matrix,
          a = V(0, 1.05, 2.62).applyMatrix4(M),
          op = ramp(T, 2.15, 2.4) * (1 - Math.max(0, 1 - Math.abs(T - 2.68) / 0.09))
        G.quad(VT.glow, { p: a.clone().add(V(0, -2, -1)), w: 34, h: 30, c: '#020a12', o: 0.9 * ramp(T, 2.0, 2.5), order: -1 })
        for (const q of [-1, 1]) {
          // внутренние углы ниже — взгляд сердитый
          const p = a.clone().add(V(q * 3.2, 0, 1)),
            ex_ = rt.clone().addScaledVector(cu, q * 0.32).normalize(),
            ey_ = cu.clone().addScaledVector(rt, -q * 0.32).normalize()
          glowS.put(p, cu, 13 * op, rt, 16, C3('#ff8a1e'), 0.6 * op)
          for (const n of [0, 1, 2]) glowS.put(p, ey_, 3.6 * op, ex_, 6.8, C3('#ffc84a'), op)
        }
      }
      // ветер: редкие листья
      const wind = ramp(T, 0.5, 1.4) * (1 - ramp(T, T0.free, T0.free + 1))
      for (let i = 0; i < 9 && wind > 0; i++) {
        const L = 40,
          cc = cp.clone().addScaledVector(fw, 18),
          p = V(
            wrap(hash(i, 21) * L + 26 * w0 * (0.8 + hash(i, 22) * 0.5), cc.x, L),
            1.5 + 9 * hash(i, 23) + Math.sin(w0 * 3 + i * 2) * 1.2,
            wrap(hash(i, 24) * L + 6 * w0, cc.z, L),
          )
        G.cube(p, [0.42 * wind, 0.06, 0.26 * wind], [w0 * 5 + i, w0 * 3, w0 * 4 + i], '#8fbf3a')
      }
      // окно в тучах: столб света на герое
      const pl = c.c.pl.clone().setY(0)
      if (s.dw > 0 && s.win > 0) {
        const top = (c.cut === 11.46 ? V(-0.2, 1, 0.12) : eyeP.clone().sub(pl)).normalize()
        for (let q = 0; q < 5; q++) {
          const w = [26, 15, 9, 11, 7][q],
            p = pl
              .clone()
              .add(V((q - 2) * 2.4, 0, 0))
              .addScaledVector(top, 74),
            r = top.clone().cross(p.clone().sub(cp)).normalize()
          shaft.put(
            p,
            top,
            170,
            r,
            w,
            C3('#ffe7b0'),
            s.win * (c.cut === 11.46 ? 0.35 : 1) * [0.07, 0.1, 0.09, 0.08, 0.08][q] * (0.85 + 0.15 * Math.sin(w0 * 1.3 + q * 2)),
          )
        }
        glowS.put(pl.clone().setY(0.1), ez, 26, ex, 26, C3('#ffb44a'), 0.3 * s.win)
      }
      // свет бежит кольцом; искрящиеся последние капли; лучи солнца
      if (s.df > 0) {
        const R = U.uR.value.x + 4,
          a = Math.exp(-s.df * 1.5)
        splash.put(pl.clone().setY(0.15), ez, 2.15 * R, ex, 2.15 * R, C3('#ffe08a'), 1.4 * a)
        glowS.put(pl.clone().setY(0.12), ez, 2.4 * R, ex, 2.4 * R, C3('#ffc860'), 0.1 * a)
        for (let i = 0; i < 90; i++) {
          const L = 30,
            cc = cp.clone().addScaledVector(fw, 15),
            v = 5 + 5 * hash(i, 31),
            p = V(wrap(hash(i, 32) * L, cc.x, L), wrap(hash(i, 33) * L - v * s.df, cc.y, L), wrap(hash(i, 34) * L, cc.z, L)),
            tw = Math.max(0, Math.sin(w0 * (5 + 4 * hash(i, 35)) + i * 1.7)) ** 3,
            z = 0.35 + 0.55 * hash(i, 36)
          if (p.y > 0.2 && p.distanceTo(cp) > 4) spark.put(p, cu, z, rt, z, C3(i % 3 ? '#fff0b8' : '#c8f6ff'), 1.5 * tw * (1 - ramp(s.df, 2.2, 4.4)))
        }
        const sd = V(Math.sin(sunAz), Math.tan(sunEl), -Math.cos(sunAz)).normalize(),
          sp = cp.clone().addScaledVector(sd, 150)
        for (let q = 0; q < 11; q++) {
          const a1 = (q / 11) * 6.283 + 0.12 * w0 * (q % 2 ? 0.5 : -0.3) + hash(q, 41),
            dr = rt.clone().multiplyScalar(Math.cos(a1)).addScaledVector(cu, Math.sin(a1)),
            l = 130 + 90 * hash(q, 42),
            p = sp.clone().addScaledVector(dr, l * 0.45)
          glowS.put(
            p,
            dr,
            l * 1.3,
            dr.clone().cross(sd).normalize(),
            13 + 15 * hash(q, 43),
            C3('#ffae40'),
            s.gold * 0.15 * (0.7 + 0.3 * Math.sin(w0 * 0.9 + q * 1.9)),
          )
        }
      }
      if (st > 0.5) for (let i = 0; i < G.puffs.i; i++) G.puffs.a[i].material.color.multiply(DUST)
      all.forEach((q) => q.end())
    },
  }
}
// солнце финала: справа впереди, невысоко
const DUST = C3('#a9e2ee')
const sunAz = -4 * D,
  sunEl = 23 * D,
  aC = C3('#ffcf80')
