// Ярость пса, заряд игрока, столкновение: янтарная и голубая сила.
// В Roblox: контур — Highlight; линии, ленты, разряды — Beam/Trail с картинкой aura_streak; языки, искры, вспышки — ParticleEmitter
// (new_yazyk_4x4, glow, spark, plate_glint, dust_4x4); трещины new_treshiny и кольца на земле — Decal на прозрачной детали; свет — PointLight; камни — детали-кубики.
import * as THREE from './node_modules/three/build/three.module.js'
import { V, clamp, lerp, sm, ramp, pt, track } from './kit.js'
import { Tof, Sp } from './tempo.js'
import { S, RZ, RP } from './fight.js'
const AM = '#ff9a1f',
  AM1 = '#ffc65a',
  AM2 = '#fff0c4',
  BL = '#1f9dff',
  BL1 = '#6fd9ff',
  BL2 = '#e2fbff'
const T0 = Tof(Sp('rage', 0)),
  TZ = T0 + RZ, // молния в пса
  TP = T0 + RP, // сила игрока
  TC = Tof(10.003), // столкновение
  UP = V(0, 1, 0)
export function make(G) {
  const { cam, quad, VT, rnd, sc, F } = G
  // ── контур силы (Highlight): вывернутая оболочка, отодвинутая вглубь, — видно только край силуэта
  const contour = (groups, color, push) => {
    const u = { c: { value: new THREE.Color(color) }, o: { value: 0 }, w: { value: 0.006 }, push: { value: push } },
      m = new THREE.ShaderMaterial({
        uniforms: u,
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        vertexShader: `attribute vec3 dir;uniform float w,push;void main(){vec4 v=modelViewMatrix*vec4(position,1.),p=projectionMatrix*v,q=projectionMatrix*(v-vec4(0,0,push,0));
 vec2 n=(projectionMatrix*modelViewMatrix*vec4(dir,0.)).xy*vec2(1.7778,1.);p.xy+=normalize(n+1e-6)*w*p.w*vec2(.5625,1.);gl_Position=vec4(p.xy,q.z/q.w*p.w,p.w);}`,
        fragmentShader: 'uniform vec3 c;uniform float o;void main(){gl_FragColor=vec4(c,o);}',
      }),
      list = []
    for (const n in groups) {
      const k = groups[n].children
      for (let i = 0; i + 1 < k.length; i += 2) {
        const a = k[i],
          h = k[i + 1]
        if (!a.isMesh || !h.isMesh || h.material !== G.blk) continue
        const p = a.geometry.attributes.position,
          q = h.geometry.attributes.position,
          g = new THREE.BufferGeometry(),
          d = new Float32Array(p.count * 3)
        for (let j = 0; j < p.count * 3; j++) d[j] = q.array[j] - p.array[j]
        g.setAttribute('position', q)
        g.setAttribute('dir', new THREE.BufferAttribute(d, 3))
        if (a.geometry.index) g.setIndex(a.geometry.index)
        const x = new THREE.Mesh(g, m)
        x.frustumCulled = false
        x.matrixAutoUpdate = false
        x.userData.at = [groups[n], a.position]
        sc.add(x)
        list.push(x)
      }
    }
    return (o, w) => {
      u.o.value = o
      u.w.value = w
      for (const x of list) {
        const [g, off] = x.userData.at
        x.visible = o > 0.01 && g.visible
        if (x.visible) x.matrix.copy(g.matrix).multiply(new THREE.Matrix4().makeTranslation(off.x, off.y, off.z))
      }
    }
  }
  const dogLine = contour(G.dogG, AM1, 9),
    plLine = contour(G.PG, BL1, 2)
  // ── точки на поверхности: откуда растут языки, искры и разряды
  const points = (groups, list, seed) => {
    const R = rnd(seed),
      o = []
    for (const [n, k] of list) {
      const a = groups[n].children[0],
        p = a.geometry.attributes.position
      for (let i = 0; i < k; i++) {
        const j = Math.floor(R() * p.count)
        o.push([groups[n], V(p.getX(j), p.getY(j), p.getZ(j)).add(a.position)])
      }
    }
    return () => o.map(([g, v]) => v.clone().applyMatrix4(g.matrix))
  }
  const dogPts = points(
      G.dogG,
      [
        ['Torso', 34],
        ['Head', 16],
        ['Tail', 5],
        ['FUpperL', 5],
        ['FUpperR', 5],
        ['BUpperL', 7],
        ['BUpperR', 7],
        ['FLowerL', 4],
        ['FLowerR', 4],
        ['BLowerL', 4],
        ['BLowerR', 4],
      ],
      5,
    ),
    plPts = points(
      G.PG,
      [
        ['Torso', 8],
        ['Head', 4],
        ['UArmL', 3],
        ['UArmR', 4],
        ['FArmR', 6],
        ['ULegL', 3],
        ['ULegR', 3],
        ['LLegL', 3],
        ['LLegR', 3],
      ],
      6,
    )
  // ── мягкая лента по точкам (Beam / Trail: поперёк — свечение, вдоль — ровно); широкая — картинка aura_glow, тонкая — aura_streak
  const strips = Array.from({ length: 150 }, () => {
    const g = new THREE.BufferGeometry(),
      N = 48,
      p = new THREE.BufferAttribute(new Float32Array(N * 6), 3),
      c = new THREE.BufferAttribute(new Float32Array(N * 8), 4),
      uv = new Float32Array(N * 4),
      ix = []
    for (let i = 0; i < N; i++) {
      uv.set([0, 0.5, 1, 0.5], i * 4)
      if (i < N - 1) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2)
    }
    g.setAttribute('position', p)
    g.setAttribute('color', c)
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
    g.setIndex(ix)
    const m = new THREE.Mesh(
      g,
      new THREE.MeshBasicMaterial({
        map: VT.aura_streak,
        vertexColors: true,
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        fog: false,
      }),
    )
    m.frustumCulled = false
    m.visible = false
    sc.add(m)
    return m
  })
  let si = 0
  const col = new THREE.Color(),
    va = V(0, 0, 0),
    vb = V(0, 0, 0)
  const strip = (pts, w, c, o, wide) => {
    if (si >= strips.length) return
    const m = strips[si++],
      P = m.geometry.attributes.position,
      Q = m.geometry.attributes.color,
      n = pts.length
    m.visible = true
    m.material.map = wide ? VT.aura_glow : VT.aura_streak
    col.set(c)
    for (let i = 0; i < n; i++) {
      const u = i / (n - 1)
      va.copy(pts[Math.min(n - 1, i + 1)]).sub(pts[Math.max(0, i - 1)])
      vb.copy(cam.position).sub(pts[i])
      va.cross(vb).normalize().multiplyScalar(w(u) / 2)
      P.setXYZ(i * 2, pts[i].x - va.x, pts[i].y - va.y, pts[i].z - va.z)
      P.setXYZ(i * 2 + 1, pts[i].x + va.x, pts[i].y + va.y, pts[i].z + va.z)
      const a = o(u)
      Q.setXYZW(i * 2, col.r, col.g, col.b, a)
      Q.setXYZW(i * 2 + 1, col.r, col.g, col.b, a)
    }
    m.geometry.setDrawRange(0, (n - 1) * 6)
    P.needsUpdate = Q.needsUpdate = true
  }
  // светлая жила в цветном ореоле
  const line = (pts, w, c, core, o) => {
    strip(pts, (u) => w(u) * 7, c, (u) => o(u) * 0.6, true)
    strip(pts, (u) => w(u) * 3.4, core, o)
  }
  // ломаная молнии: середина каждого куска смещается, и так n раз
  const zig = (a, b, n, amp, R) => {
    let L = [a, b]
    for (let k = 0; k < n; k++) {
      const M = []
      for (let i = 0; i < L.length - 1; i++) {
        const d = L[i].distanceTo(L[i + 1]) * amp
        M.push(L[i], L[i].clone().lerp(L[i + 1], 0.4 + R() * 0.2).add(V(R() - 0.5, R() - 0.5, R() - 0.5).multiplyScalar(d * 2)))
      }
      M.push(b)
      L = M
    }
    return L
  }
  const bolt = (a, b, w, c, core, o, br, R) => {
    const P = zig(a, b, 5, 0.13, R),
      L = a.distanceTo(b),
      d = b.clone().sub(a).normalize()
    line(P, (u) => w * (1 - 0.35 * u), c, core, () => o)
    for (let q = 0; q < br; q++) {
      const s = P[4 + Math.floor(R() * 22)],
        e = s.clone().add(
          d
            .clone()
            .add(V(R() - 0.5, (R() - 0.5) * 0.7, R() - 0.5).multiplyScalar(1.9))
            .normalize()
            .multiplyScalar(L * (0.12 + R() * 0.2)),
        ),
        B = zig(s, e, 3, 0.15, R)
      line(B, (u) => w * 0.55 * (1 - u * 0.85), c, core, (u) => o * (1 - 0.6 * u))
      if (q % 2 == 0) {
        const s2 = B[4],
          e2 = s2.clone().add(e.clone().sub(s).applyAxisAngle(V(R(), R(), R()).normalize(), 0.8 - 1.6 * R()).multiplyScalar(0.5))
        line(zig(s2, e2, 2, 0.24, R), (u) => w * 0.32 * (1 - u * 0.8), c, core, (u) => o * 0.8 * (1 - u))
      }
    }
  }
  // ── кирпичики силы
  const back = (p, k) => p.addScaledVector(va.copy(p).sub(cam.position).normalize(), k)
  // языки силы вокруг тела: рождаются на поверхности и уходят вверх (в полёте — назад) ПОЗАДИ тела
  const flames = (P, c0, w0, { n, size, rise, c, o, push, rate = 1.1, dir = UP, solid = 0 }) => {
    const e = va.copy(dir).transformDirection(cam.matrixWorldInverse),
      turn = -Math.atan2(e.x, e.y),
      flat = Math.max(0.55, Math.hypot(e.x, e.y))
    for (let q = 0; q < n; q++) {
      const s = w0 * rate * (0.8 + 0.4 * ((q * 0.37) % 1)) + q * 0.618,
        u = s % 1,
        R = rnd(Math.floor(s) * 53 + q * 7 + 1),
        p = P[Math.floor(R() * P.length)].clone(),
        out = p.clone().sub(c0).setY(0).normalize(),
        z = size * (0.65 + 0.7 * R())
      p.addScaledVector(out, rise * (0.1 + u * 0.15)).addScaledVector(dir, u * rise + z * 0.35)
      quad(VT.new_yazyk_4x4, {
        p: back(p, push),
        w: z * (R() > 0.5 ? 1 : -1),
        h: z * 1.5 * flat,
        cell: u * 15,
        grid: [4, 4],
        c: solid && q % 2 ? '#ff8a1c' : c,
        add: !(solid && q % 2), // половина языков плотные (LightEmission 0), чтобы янтарь не белел на светлом небе
        o: solid && q % 2 ? solid : o,
        roll: turn + (R() - 0.5) * 0.6,
      })
    }
  }
  // тонкие штрихи вверх и светящиеся крупинки
  const rise = (c0, w0, { n, r0, r1, h, len, w, c, o, rate = 1.3 }) => {
    for (let q = 0; q < n; q++) {
      const s = w0 * rate * (0.7 + 0.6 * ((q * 0.29) % 1)) + q * 0.618,
        u = s % 1,
        R = rnd(Math.floor(s) * 31 + q * 11 + 3),
        a = R() * 6.283,
        r = lerp(r0, r1, R()),
        p = c0.clone().add(V(Math.cos(a) * r, u * h * (0.6 + 0.5 * R()), Math.sin(a) * r)),
        l = len * (0.5 + R())
      strip([p, p.clone().setY(p.y + l * 0.5), p.clone().setY(p.y + l)], () => w, c, (k) => o * Math.sin(Math.PI * k) * Math.sin(Math.PI * u) * 1.2)
    }
  }
  const embers = (c0, w0, { n, r, h, z, c, c2, o, rate = 0.5 }) => {
    for (let q = 0; q < n; q++) {
      const s = w0 * rate * (0.6 + 0.8 * ((q * 0.41) % 1)) + q * 0.618,
        u = s % 1,
        R = rnd(Math.floor(s) * 17 + q * 5 + 9),
        a = R() * 6.283,
        d = r * Math.sqrt(R()),
        p = c0.clone().add(V(Math.cos(a) * d + Math.sin(w0 * 1.7 + q) * 0.5, u * h * (0.5 + R()), Math.sin(a) * d + Math.cos(w0 * 1.3 + q) * 0.5))
      G.glow.put(p, z * (0.5 + R()), R() > 0.4 ? c : c2, o * Math.sin(Math.PI * u))
    }
  }
  // короткие разряды по телу
  const arcs = (P, c0, w0, { n, d0, d1, w, c, core, o, out }) => {
    for (let q = 0; q < n; q++) {
      const R = rnd(Math.floor(w0 * 9 + q * 0.37) * 29 + q * 101 + 2),
        a = P[Math.floor(R() * P.length)]
      let b = null
      for (let k = 0; k < 24 && !b; k++) {
        const e = P[Math.floor(R() * P.length)],
          d = e.distanceTo(a)
        if (d > d0 && d < d1) b = e
      }
      if (!b || R() < 0.25) continue
      const lift = (v) => v.clone().add(v.clone().sub(c0).normalize().multiplyScalar(out)),
        Z = zig(lift(a), lift(b), 3, 0.26, R)
      line(Z, (u) => w * (0.5 + Math.sin(Math.PI * u)), c, core, () => o)
    }
  }
  // камешки, оторвавшиеся от земли
  const dirt = ['#8a6a3c', '#6d5230', '#9b7a48', '#7fb52e']
  const stones = (c0, w0, { n, r0, r1, h, z, rate, k }) => {
    for (let q = 0; q < n; q++) {
      const s = w0 * rate * (0.7 + 0.6 * ((q * 0.33) % 1)) + q * 0.618,
        u = s % 1,
        R = rnd(Math.floor(s) * 13 + q * 17 + 4),
        a = R() * 6.283,
        r = lerp(r0, r1, Math.sqrt(R())),
        zz = z * (0.35 + R()) * k * clamp(u * 8) * clamp((1 - u) * 4)
      G.cube(V(c0.x + Math.cos(a) * r, 0.2 + u * h * (0.4 + 0.9 * R()), c0.z + Math.sin(a) * r), zz, [s * 2 * R(), s * 3 * R(), q], dirt[q % 4])
    }
  }
  const ground = (p, r, c, o, tex = VT.new_treshiny, roll = 0, y = 0.24) =>
    quad(tex, { p: V(p.x, y, p.z), w: r * 2, n: UP, c, o, add: true, roll })
  const gazes = (o, E) => {
    // горящие глаза: звёздочка ближе к камере, чем морда; моргание их гасит
    if (E < 0.02) return
    const H = o.f.J.Head,
      f = V(0, 0, 1).transformDirection(H)
    for (const s of [1, -1]) {
      const p = V(s * 0.735 * S, 1.05 * S, 2.7 * S).applyMatrix4(H),
        d = cam.position.clone().sub(p).normalize(),
        k = ramp(d.dot(f), 0.05, 0.4) * E
      if (k < 0.02) continue
      p.addScaledVector(d, 1.2)
      quad(VT.aura_glow, { p, w: 5.2, c: AM, o: 0.75 * k, add: true })
      quad(VT.plate_glint, { p, w: 6.5, h: 3.2, c: AM1, o: 0.8 * k, add: true })
    }
  }
  // ── свет: янтарь у пса, голубой у игрока
  const mk = (c, dist, dec) => {
    const l = new THREE.PointLight(c, 0, dist, dec)
    sc.add(l)
    return l
  }
  const la = mk(AM, 90, 1.3),
    lb = mk(BL, 60, 1.3)
  const push = track([
    [9.99, 0.5],
    [10.14, 0.5],
    [10.31, 0.24],
    [10.38, 0.25],
    [10.51, 0.74],
    [10.65, 0.5],
    [11.2, 0.5],
  ])
  const st = (G.yar = {}) // сила пса A, сила игрока B, глаза E, центр столкновения C — читает clip.mjs
  const state = (o) => {
    const x = o.T - TZ,
      y = o.T - TP,
      off = 1 - ramp(o.t, 11.5, 11.74),
      hush = 1 - 0.45 * ramp(o.t, 10.6, 10.68)
    st.A = x < 0 ? 0 : (1 + 0.6 * Math.exp(-x / 0.3)) * off * hush * clamp(x / 0.05)
    st.B = y < 0 ? 0 : (sm(y / 0.5) + 0.5 * Math.exp(-Math.pow((y - 0.55) / 0.25, 2))) * off * hush
    st.E = Math.max(0.55 * ramp(o.T, T0 + 0.55, T0 + 0.9) * (x < 0 ? 1 : 0), x < 0 ? 0 : 1 * off) * (1 - 0.6 * ramp(o.t, 10.6, 10.68)) * (1 - (o.f.J.EyelidL.lid || 0) * ramp(o.t, 10.6, 10.68))
    st.mouth = V(0, 0.15 * S, 3.6 * S).applyMatrix4(o.f.J.Head)
    st.near = clamp(st.mouth.distanceTo(o.mz) / 7, 0.3, 1)
    st.C = o.mz.clone().lerp(st.mouth, push(o.t))
    return st
  }
  const vel = (i, k) => {
    // скорость в стадах за секунду показа
    const a = F[Math.max(0, i - 2)][k],
      b = F[Math.min(F.length - 1, i + 2)][k]
    return b.clone().sub(a).multiplyScalar(15)
  }
  return {
    light(o) {
      si = 0
      strips.forEach((m) => (m.visible = false))
      const { A, B, E } = state(o),
        on = !o.ink
      dogLine(on ? clamp(A * 0.95) : 0, 0.008 + 0.002 * Math.sin(o.w0 * 9) * clamp(A))
      plLine(on ? clamp(B * 0.95) : 0, 0.007)
      la.intensity = lb.intensity = 0
      if (!on || (A < 0.01 && E < 0.01)) return
      const clash = ramp(o.t, 9.9, 10.02),
        g = clamp(A),
        soft = lerp(1, st.near * st.near, clash) // Ловибум у самого носа — свет слабее, белая морда не выгорает
      // остальной свет отступает, чтобы два цвета спорили
      G.sun.intensity *= 1 - (0.35 + 0.4 * ramp(o.t, 10.58, 10.7)) * g
      G.hemi.intensity *= 1 - 0.35 * g
      if (o.T > T0 + 1.92 && o.T < T0 + 2.95) G.sc.fog.density *= 0.65 // дальний план: пёс не тонет в дымке
      G.key.intensity *= 1 - (0.45 + 0.25 * ramp(o.t, 10.58, 10.7)) * g
      for (const m of G.dogMats) m.emissive.setRGB(0.05 * A, 0.02 * A, 0.002 * A)
      la.position.copy(o.c.c.dog).add(V(0, 3.5, -9)).lerp(st.mouth.clone().add(V(0, -5, -1)), clash)
      la.intensity = lerp(105, 30, clash) * A * (1 + 0.08 * Math.sin(o.w0 * 17))
      // пёс лицом к камере: сила светит на морду снизу и спереди, лоб в тени — брови, глаза и клыки читаются
      const wow = o.T > T0 + 1.92 && o.T < T0 + 2.95
      if (wow || (o.t >= 9.36 && o.t < 9.74)) {
        for (const m of G.dogMats) m.emissive.setRGB(0.02 * A, 0.006 * A, 0)
        la.position.copy(o.c.c.dog).add(V(0, 4, -17))
        la.intensity *= wow ? 0.35 : 0.27
        G.key.intensity *= 0.35
        G.bloom = 0.4
      }
      if (o.T > T0 + 0.98 && o.T <= T0 + 1.92) {
        la.position.copy(o.c.c.dog).add(V(0, 5, -16))
        la.intensity *= 0.5
        G.bloom = 0.6
      }
      // герой крупно: отсвет пса ложится на него с другой стороны
      if (o.T > T0 + 2.95 && o.t < 9.36) {
        la.position.copy(o.c.c.pl).add(V(9, 3, 9))
        la.intensity = 45
      }
      lb.position.copy(o.mz).add(V(2.4, -1, 2.6))
      lb.intensity = lerp(34, 90, ramp(o.t, 10.58, 10.7)) * soft * B * (1 + 0.08 * Math.sin(o.w0 * 13))
      G.lovL.intensity = Math.min(G.lovL.intensity * (1 + 0.3 * B), 36) * lerp(1, soft, 0.8)
      if (o.T > T0 + 2.95 && o.t < 9.36) {
        // свет Ловибума — из-за его спины: оранжевые лапы не выгорают добела
        G.lovL.position.copy(o.mz).add(V(-1.5, 2.2, -3))
        lb.position.copy(o.c.c.pl).add(V(-3.5, 5, 4))
        lb.intensity *= 0.7
        G.lovL.intensity *= 1 - 0.7 * ramp(o.T, T0 + 3.66, T0 + 3.74)
        G.bloom = 0.7
      }
      // контровой свет — от того, кто дальше
      const v = o.c.look.clone().sub(o.c.eye),
        far = o.c.c.dog.clone().sub(o.c.c.pl).dot(v) > 0
      G.rim.color.set('#7ea2ff').lerp(new THREE.Color(far ? AM : BL1), far ? g : clamp(B))
      G.eyeM.opacity = Math.max(G.eyeM.opacity, clamp(E))
      G.eyes.forEach((e) => (e.visible = G.eyeM.opacity > 0.01))
    },
    world(o) {
      const { t, T, w0, c, i } = o,
        { A, B, E } = st,
        x = T - TZ,
        p = T - T0,
        dog = c.c.dog.clone(),
        body = c.c.dog.clone().add(V(0, 8, 0)),
        pl = c.c.pl.clone()
      if (p < 0 || t > 11.76) return
      const fly = ramp(t, 9.6, 9.74) * (1 - ramp(t, 10.0, 10.08)),
        iv = Math.min(i, Math.round(TC * F.fps) - 6),
        vd = vel(iv, 'root').normalize(),
        vp = vel(iv, 'pl').normalize(),
        lean = (v) => UP.clone().lerp(v.clone().negate(), 0.88 * fly).normalize()
      const DP = dogPts(),
        PP = plPts(),
        air = ramp(t, 9.6, 9.75),
        hush = ramp(t, 10.6, 10.68)
      gazes(o, E)
      // тишина перед молнией: пар из ноздрей, камешки отрываются от земли
      if (p < RZ + 0.1) {
        stones(dog.clone().setZ(dog.z - 13), w0, { n: 30, r0: 2, r1: 10, h: 7, z: 0.6, rate: 0.42, k: ramp(p, 0.1, 0.5) })
        for (let q = 0; q < 10; q++) {
          const u = clamp((p - 0.32 - q * 0.035) / 0.7),
            s = q % 2 ? 1 : -1,
            a = V(s * 0.45 * S, 0.45 * S, 3.5 * S).applyMatrix4(o.f.J.Head)
          if (u > 0 && u < 1) G.puffs.put(a.add(V(s * u * 2.4, -u * 1.6 + u * u, -u * 3.4)), 0.7 + u * 2.6, '#c4d6e6', (1 - u) * 0.38 * clamp(u * 6), q + u)
        }
      }
      // молния из туч в спину пса
      if (x >= 0 && x < 0.95) {
        const hit = V(0, 2.75 * S, 2.6 * S).applyMatrix4(o.f.J.Torso),
          top = V(dog.x + 4, 118, dog.z + 14),
          pow = [1, 0.55, 1, 0.8, 0.5, 0.75, 0.4, 0.3, 0.2, 0.12][Math.floor(x / 0.095)] ?? 0
        bolt(top, hit, (0.55 + 0.45 * pow) * (1 + 0.9 * Math.exp(-x / 0.12)), '#58b8ff', '#ffffff', pow, 9, rnd(Math.floor(x / 0.19) * 7 + 41))
        if (x < 0.6) bolt(top.clone().add(V(4, 0, 0)), dog.clone().add(V(13, 0, 3)), 0.45, '#58b8ff', '#e8f6ff', pow * 0.8, 3, rnd(Math.floor(x / 0.19) * 5 + 19))
        const k = Math.exp(-x / 0.22)
        quad(VT.glow, { p: back(hit.clone(), -2), w: 15 + 6 * k, c: AM1, o: 0.6 * k, add: true })
        quad(VT.spark, { p: back(hit.clone(), -3), w: 26 * (0.5 + 0.5 * k), h: 20 * (0.5 + 0.5 * k), c: '#fff4d6', o: 0.95 * k, add: true })
      }
      if (A > 0.01) {
        const spike = x < 0.7 ? Math.exp(-x / 0.3) : 0,
          sz = clamp(o.f.size, 0.12, 1) // при поимке пёс уменьшается, огонь — вместе с ним
        // земля под псом
        if (air < 1) {
          const r = 27 * (1 - Math.exp(-x * 5)),
            f = (1 - air) * clamp(A)
          ground(dog, r, AM, f * (0.8 + 0.2 * Math.sin(w0 * 5)))
          ground(dog, r, AM2, f * (0.35 + 0.4 * spike), VT.new_treshiny, 0, 0.26)
          ground(dog, 24, AM, f * 0.3, VT.glow, 0, 0.2)
          stones(dog, w0, { n: 30, r0: 5, r1: 17, h: 15, z: 1.25, rate: 0.62, k: f })
        }
        flames(DP, body, w0, { n: hush > 0.5 ? 18 : 50, size: 7.6 * sz, rise: 7.5 * sz * (1 - 0.5 * hush), c: '#ff6a0c', o: 0.62 * clamp(A), push: 4, dir: lean(vd), solid: 0.7 * clamp(A) })
        flames(DP, body, w0 + 3.3, { n: 16, size: 4.6 * sz, rise: 5 * sz, c: '#ffa02a', o: 0.6 * clamp(A), push: 3, rate: 1.4, dir: lean(vd) })
        if (hush < 0.5 && air < 0.5) rise(dog, w0, { n: 16, r0: 8, r1: 15, h: 17, len: 8, w: 0.7, c: AM1, o: 0.6 * clamp(A) })
        embers(dog, w0, { n: 34, r: 14, h: 22, z: 0.6, c: AM, c2: AM1, o: 0.9 * clamp(A), rate: 0.6 })
        quad(VT.glow, { p: back(body.clone().add(V(0, 2, 0)), 10), w: 46 * sz, h: 40 * sz, c: '#ff8410', o: 0.3 * clamp(A) * (1 - 0.5 * hush), add: true })
        arcs(DP, body, w0, { n: hush > 0.5 ? 3 : 7, d0: 3, d1: 9, w: 0.13, c: AM, core: AM2, o: 0.9 * clamp(A), out: 0.55 })
      }
      // кольцо ветра
      if (x > 0.05 && x < 2.2) {
        const d = x - 0.05,
          r = 74 * (1 - Math.exp(-d * 1.15)),
          f = 1 - ramp(d, 0.7, 2.0),
          R = rnd(12)
        ground(dog, r * 1.12, AM1, 0.85 * f, VT.shock_ring, 0, 0.35)
        ground(dog, r * 0.86, AM, 0.35 * f, VT.shock_ring, 0, 0.3)
        for (let q = 0; q < 40; q++) {
          const a = (q / 40) * 6.283 + R() * 0.1,
            rr = r * (0.86 + R() * 0.16)
          const w = V(dog.x + Math.sin(a) * rr, 1 + R() * 1.6 + d * 1.2, dog.z + Math.cos(a) * rr)
          G.puffs.put(w, 3 + R() * 3 + d * 2.4, '#b99b73', f * 0.42 * clamp((w.distanceTo(cam.position) - 6) / 12), q + d)
        }
      }
      // дальние молнии за псом
      for (const [a, X0, Z0] of [
        [0.95, 34, 120],
        [1.42, -30, 135],
      ])
        if (x > a && x < a + 0.42) {
          const u = (x - a) / 0.42
          bolt(V(X0 * 0.8, 120, Z0), V(X0, 0, Z0), 1.1, BL, '#dff2ff', 0.85 * (1 - u) * (u < 0.3 || u > 0.45 ? 1 : 0.3), 5, rnd(Math.floor(u * 3) + a * 90))
        }
      // ветер бьёт в игрока: полосы воздуха от пса к нему
      const wind = ramp(p, 1.75, 2.0) * (1 - ramp(p, 2.9, 3.3))
      if (wind > 0) {
        const R = rnd(31)
        for (let q = 0; q < 22; q++) {
          const u = (R() + w0 * (1.5 + R())) % 1,
            a = V((R() - 0.5) * 26, 0.5 + R() * 9, lerp(dog.z - 14, pl.z - 26, u)),
            l = 5 + R() * 5
          strip([a, a.clone().add(V(0, 0.15, -l / 2)), a.clone().add(V(0, 0, -l))], () => 0.22, '#ffe3b8', (k) => wind * 0.5 * Math.sin(Math.PI * k) * Math.sin(Math.PI * u))
        }
      }
      // ── сила игрока
      if (B > 0.01) {
        const y = T - TP,
          b = clamp(B),
          core = pl.clone().add(V(0, 2.6, 0)),
          g = 1 - air
        if (g > 0) {
          const r = 8.5 * (1 - Math.exp(-y * 3.4))
          ground(pl, r, BL, g * b * (0.85 + 0.15 * Math.sin(w0 * 6)))
          ground(pl, r, BL2, g * b * 0.45, VT.new_treshiny, 0, 0.27)
          ground(pl, 8, BL, g * b * 0.35, VT.glow, 0, 0.21)
          stones(pl, w0, { n: 16, r0: 2.2, r1: 7, h: 6, z: 0.5, rate: 0.7, k: g * b })
          // лента закручивается от земли к Ловибуму
          for (let q = 0; q < 3; q++) {
            const P = []
            for (let k = 0; k <= 30; k++) {
              const u = k / 30,
                a = (q / 3) * 6.283 + u * 5.2 - w0 * 5.5,
                r = lerp(3.6, 0.7, Math.pow(u, 0.8)) * lerp(1.5, 1, b),
                m = pl.clone().setY(0.3).lerp(o.mz, u)
              P.push(m.add(V(Math.cos(a) * r, Math.sin(u * 3.14) * 0.4, Math.sin(a) * r)))
            }
            line(P, (u) => 0.12 + 0.16 * u, BL, BL2, (u) => g * b * Math.min(1, u * 5) * (0.12 + 0.88 * Math.pow(0.5 + 0.5 * Math.sin(u * 7 - w0 * 9 + q * 2), 2)))
          }
          if (y < 0.9) ground(pl, 1 + 22 * (1 - Math.exp(-y * 3)), BL1, 0.8 * Math.exp(-y * 2.6), VT.shock_ring, 0, 0.36)
        }
        flames(PP, core, w0, { n: hush > 0.5 ? 9 : 18, size: 2.5, rise: 3, c: BL, o: 0.62 * b, push: 1.4, rate: 1.4, dir: lean(vp) })
        flames(PP, core, w0 + 2.1, { n: 7, size: 1.6, rise: 2.2, c: BL1, o: 0.6 * b, push: 1.1, rate: 1.7, dir: lean(vp) })
        embers(pl.clone().setY(pl.y), w0, { n: 16, r: 4, h: 8, z: 0.34, c: BL1, c2: BL2, o: 0.95 * b, rate: 0.8 })
        arcs(PP, core, w0, { n: hush > 0.5 ? 1 : 3, d0: 0.9, d1: 3, w: 0.045, c: BL, core: BL2, o: 0.95 * b, out: 0.3 })
        if (g > 0) rise(pl, w0, { n: 9, r0: 2.6, r1: 5, h: 7, len: 3.4, w: 0.28, c: BL1, o: 0.7 * g * b, rate: 1.6 })
        const nc = clamp((o.mz.distanceTo(cam.position) - 2.5) / 5) // у самой камеры звезда не слепит
        if (p > 2.95 && t < 9.36) {
          // крупный план: сияние разгорается ПОЗАДИ Ловибума, спереди — только звёздочка на кристалле, форма видна целиком
          const cr = V(0, 1.06, 0).applyMatrix4(G.lovi.matrix),
            up = ramp(y, 0.3, 1.15), // разгорается, пока герой держит его над головой
            sw = 1 - 0.75 * ramp(p, 3.66, 3.74), // в замахе Ловибум пролетает у камеры — звезда гаснет, видны лапы
            q = sw * nc * (1 + 0.08 * Math.sin(w0 * 21))
          quad(VT.aura_glow, { p: back(cr.clone(), 2.2), w: lerp(5, 9, up) * nc, c: BL, o: 0.75 * b * sw, add: true })
          quad(VT.spark, { p: back(cr.clone(), 1.8), w: lerp(5, 13, up) * q, h: lerp(5, 10, up) * q, c: '#7fe2ff', o: 0.8 * b, add: true, roll: w0 * 0.5 })
          quad(VT.shock_ring, { p: back(cr.clone(), 1.9), w: 2 + 7 * ((y * 1.3) % 1), c: BL1, o: 0.6 * b * sw * nc * (1 - ((y * 1.3) % 1)), add: true })
          quad(VT.plate_glint, { p: back(cr.clone(), -0.7), w: lerp(2.4, 4.6, up) * q, h: lerp(1.6, 3, up) * q, c: '#ffffff', o: 0.9 * b, add: true, roll: 0.5 - w0 * 0.4 })
        } else {
          quad(VT.aura_glow, { p: back(o.mz.clone(), 0.6), w: 6 * b * nc, c: BL, o: 0.8, add: true })
          quad(VT.spark, { p: back(o.mz.clone(), -0.6), w: 4.5 * nc * (0.6 + 0.5 * B), c: BL2, o: 0.75 * b * (1 - 0.5 * hush), add: true, roll: w0 * 0.5 })
        }
      }
      // мягкий след Ловибума
      {
        const Z = []
        let L = 0
        for (let k = 14; k >= 0; k--) {
          Z.push(V(0, -2.6, 0).applyMatrix4(F[Math.max(0, i - k)].Q.FArmR))
          if (Z.length > 1) L += Z[Z.length - 1].distanceTo(Z[Z.length - 2])
        }
        const f = clamp((L - 2.5) / 4) * (1 - fly)
        if (f > 0) {
          strip(Z, (u) => 3.2 * u, BL, (u) => 0.6 * f * u, true)
          strip(Z, (u) => 1.1 * u, BL2, (u) => 0.8 * f * u * u)
        }
      }
      // ── две кометы
      if (fly > 0) {
        const tail = (P, c0, wide, v, n, L, w, c, core, seed) => {
          const d = v.clone().negate(),
            R = rnd(seed),
            H = []
          // мягкое тело кометы
          for (let k = 0; k <= 14; k++) H.push(back(c0.clone().addScaledVector(d, (k / 14 - 0.12) * L * 1.25), wide * 0.4))
          for (const z of [1, 0.5]) strip(H, (u) => wide * z * (1.15 - 0.75 * u), c, (u) => fly * 0.42 * Math.min(1, u * 6) * (1 - u), true)
          for (let q = 0; q < n; q++) {
            const a = P[Math.floor(R() * P.length)],
              l = L * (0.5 + 0.7 * R()),
              ph = R() * 6,
              Z = []
            for (let k = 0; k <= 12; k++) {
              const u = k / 12
              Z.push(a.clone().addScaledVector(d, u * l).add(V(Math.sin(u * 5 - w0 * 22 + ph) * u * w * 0.35, Math.cos(u * 4 - w0 * 19 + ph) * u * w * 0.35, 0)))
            }
            strip(Z, (u) => w * (1 - u), c, (u) => fly * 0.42 * (1 - u) * Math.min(1, u * 5), true)
            if (q % 3 == 0) strip(Z, (u) => w * 0.5 * (1 - u), core, (u) => fly * 0.9 * (1 - u) * Math.min(1, u * 5))
          }
        }
        tail(DP, body.clone().setY(dog.y + 9), 30, vd, 26, 26, 3.4, '#ff8410', AM2, 3)
        tail(PP, pl.clone().add(V(0, 3, 0)), 9, vp, 15, 17, 1.5, BL, BL2, 4)
      }
      // ── столкновение
      if (t > 9.99 && t < 11.07) this.duel(o)
    },
    duel(o) {
      const { t, T, w0, mz } = o,
        { C, mouth } = st,
        y = T - TC,
        hush = ramp(t, 10.58, 10.7),
        f = 1 - hush,
        ax = mouth.clone().sub(mz).normalize(),
        near = st.near,
        deep = lerp(3.5, -1.5, ramp(near, 0.45, 0.8)) // нос вплотную — блеск уходит за морду и не слепит её
      const flow = (a, b, n, amp, w, c, core, sp) => {
        for (let q = 0; q < n; q++) {
          const P = []
          for (let k = 0; k <= 22; k++) {
            const u = k / 22,
              h = Math.sin(Math.PI * Math.pow(u, 0.8)) * amp,
              e = u * 6 - w0 * sp + (q / n) * 6.283
            P.push(a.clone().lerp(b, u).add(V(Math.cos(e) * h, Math.sin(e) * h, Math.sin(e * 0.7) * h * 0.3)))
          }
          strip(P, (u) => w * (1 + 0.3 * Math.sin(u * 9 - w0 * 26 + q)), c, () => 0.42 * f, true)
          strip(P, () => w * 0.42, core, () => 0.75 * f)
        }
      }
      if (f > 0.02) {
        flow(mouth, C, 4, 1.7 * near, 3.6 * near, '#ff6a00', AM, 17)
        flow(mz, C, 4, 1.0 * near, 2.6 * near, '#0a6cff', '#4cc4ff', -21)
        // центр: белое ядро, половины своего цвета, звезда
        const pu = 1 + 0.1 * Math.sin(w0 * 31),
          k0 = Math.exp(-y / 0.18)
        quad(VT.glow, { p: back(C.clone().addScaledVector(ax, 1.8 * near), deep), w: 9 * near + 12 * k0, c: '#ff7208', o: 0.6 * f, add: true })
        quad(VT.glow, { p: back(C.clone().addScaledVector(ax, -1.8 * near), deep), w: 9 * near + 12 * k0, c: '#0a78ff', o: 0.6 * f, add: true })
        quad(VT.glow, { p: back(C.clone(), deep), w: 2.4 * pu * near + 5 * k0, c: '#ffffff', o: 0.8 * f, add: true })
        quad(VT.spark, { p: back(C.clone(), deep), w: 17 * pu * near + 18 * k0, h: 12 * pu * near + 12 * k0, c: '#fffbe8', o: 0.85 * f, add: true, roll: 0.2 * Math.sin(w0 * 3) })
        // разряды-веточки: в сторону пса — янтарь, в сторону игрока — голубые
        for (let q = 0; q < 9; q++) {
          const R = rnd(Math.floor(w0 * 8 + q * 0.31) * 37 + q * 91 + 5),
            side = q % 2 ? 1 : -1,
            d = V(R() - 0.5, R() - 0.5, R() - 0.5)
              .normalize()
              .addScaledVector(ax, side * 0.7)
              .normalize(),
            e = C.clone().addScaledVector(d, 5 + 8 * R()),
            c = side > 0 ? AM : BL,
            Z = zig(C.clone(), e, 4, 0.2, R)
          line(Z, (u) => 0.2 * (1 - 0.8 * u), c, '#ffffff', (u) => f * (1 - 0.5 * u))
          const s = Z[5 + Math.floor(R() * 4)]
          line(zig(s, s.clone().add(e.clone().sub(C).applyAxisAngle(V(R(), R(), R()).normalize(), 1.1 * (R() - 0.5) + 0.4).multiplyScalar(0.45)), 3, 0.22, R), (u) => 0.11 * (1 - 0.8 * u), c, '#ffffff', (u) => f * (1 - u))
        }
        // кольца ветра поперёк потока
        for (let q = 0; q < 3; q++) {
          const u = (y * 0.95 + q / 3) % 1
          if (y * 0.95 + q / 3 < 1 && q) continue
          quad(VT.shock_ring, { p: C, w: 4 + u * 14, n: ax, c: q % 2 ? BL1 : AM1, o: (1 - u) * 0.45 * f, add: true })
        }
      }
      // тишина: звёздочка между носом и Ловибумом, тонкие разряды, тёплые и холодные искры плывут навстречу
      if (hush > 0) {
        const m = mz.clone().lerp(mouth, 0.4),
          q0 = 0.8 + 0.2 * Math.sin(w0 * 23)
        quad(VT.plate_glint, { p: back(m.clone(), -2.5), w: 5.5 * q0, c: '#fff6e0', o: 0.8 * hush, add: true, roll: w0 * 0.25 })
        for (let q = 0; q < 3; q++) {
          const R = rnd(Math.floor(w0 * 7 + q * 0.4) * 19 + q * 71),
            e = m.clone().add(V(-1 - R(), 2.6 * (R() - 0.5), 0).addScaledVector(ax, (q % 2 ? 1 : -1) * (1.5 + 2 * R())))
          line(zig(back(m.clone(), -1), e, 3, 0.2, R), (u) => 0.05 * (1 - 0.7 * u), q % 2 ? AM : BL, '#ffffff', () => hush)
        }
        for (let q = 0; q < 44; q++) {
          const R = rnd(q * 23 + 5),
            s = q % 2 ? 1 : -1,
            u = (R() + w0 * 0.07 * (0.6 + R())) % 1,
            a = m.clone().addScaledVector(ax, s * lerp(13, -1, u)).add(V((R() - 0.7) * 11, (R() - 0.45) * 15 + u * 2 + 0.5 * Math.sin(w0 + q), 0))
          G.glow.put(a, 0.22 + 0.3 * R(), s > 0 ? (R() > 0.5 ? AM : AM1) : R() > 0.5 ? BL1 : BL2, hush * 0.95 * Math.sin(Math.PI * u))
        }
      }
      if (y < 1.4) {
        const e = 1 - Math.exp(-y * 3),
          g = 1 - ramp(y, 0.5, 1.4)
        quad(VT.shock_ring, { p: C, w: 6 + 20 * e, n: ax, c: '#ffffff', o: 0.7 * g, add: true })
        ground(V(C.x, 0, C.z), 4 + 46 * e, AM2, 0.7 * g, VT.shock_ring, 0, 0.4)
      }
      // земля под ними: провал, трещины двух цветов, пыль столбом
      const m = pt(0, -34, 0),
        k = 1 - Math.exp(-y * 4)
      quad(VT.glow, { p: m.clone().setY(0.18), w: 40 * k, n: UP, c: '#02060a', o: 0.9 })
      ground(m.clone().add(V(0, 0, 5)), 30 * k, AM, 0.8 * (1 - 0.4 * hush))
      ground(m.clone().add(V(0, 0, -5)), 26 * k, BL, 0.8 * (1 - 0.4 * hush), VT.new_treshiny, 2)
      const R = rnd(61)
      for (let q = 0; q < 26; q++) {
        const s = w0 * 0.42 * (0.7 + 0.6 * R()) + R(),
          u = s % 1,
          a = R() * 6.283,
          r = 8 + R() * 14
        quad(VT.dust_4x4, { p: V(m.x + Math.cos(a) * r, 1 + u * 11, m.z + Math.sin(a) * r), w: 6 + u * 9, cell: u * 15, grid: [4, 4], c: Math.sin(a) > 0 ? '#c79a62' : '#7fa9c4', o: 0.5 * k * Math.sin(Math.PI * u), roll: q })
      }
    },
    // парящие глыбы у столкновения: рисуются и в комиксе (там — чёрными силуэтами, реже)
    debris(o) {
      const { t, ink, c, mz } = o
      if (t < 9.99 || t > 11.86) return
      const m = pt(0, -34, 0),
        d = t - 9.99,
        y = ink || t > 11.06 ? 2.8 : o.T - TC,
        R = rnd(77),
        blw = t > 11.76 ? 1 + 3.2 * (1 - Math.exp(-(t - 11.76) * 9)) : 1,
        lk = c.look.distanceTo(cam.position)
      for (let q = 0; q < 56; q++) {
        const big = q < 18,
          a = R() * 6.283 + d * (0.25 + R() * 0.5),
          r = (big ? 15 + R() * 12 : 10 + R() * 17) * blw,
          k = 1 - Math.exp(-Math.max(0, y - R() * 0.25) * (big ? 1.5 : 2.4)),
          h = (big ? 1 + R() * 15 : 3 + R() * 27) * k + Math.sin(y * 1.3 + q) * 0.5 - 1,
          p = m.clone().add(V(Math.cos(a) * r, h, Math.sin(a) * r)),
          z = (big ? 2.6 + R() * 2.8 : 0.5 + R() * 1.3) * clamp(k * 3),
          e = [y * (0.1 + R() * (big ? 0.35 : 1.4)) + R(), R() * 6 + y * 0.2, big ? R() - 0.5 : q],
          cl = big ? (R() > 0.5 ? '#7fb52e' : '#8a6a3c') : dirt[q % 4]
        if (ink) {
          const s0 = p.clone().project(cam)
          if (
            q % 3 ||
            p.distanceTo(cam.position) < c.c.chest.distanceTo(cam.position) + 2 ||
            [c.c.chest, c.c.head, c.c.snout, mz].some((v) => ((v = v.clone().project(cam)), Math.hypot((v.x - s0.x) * 1.78, v.y - s0.y) < 0.62))
          )
            continue
        }
        G.cube(p, z * sm((p.distanceTo(cam.position) - lk + lerp(5, -3, ramp(t, 11.47, 11.6))) / 4), e, cl) // в поимке — только позади бойцов
      }
    },
  }
}
