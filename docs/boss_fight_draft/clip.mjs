// Выгрузка боя для игры → clip.json, замер расхода эффектов → budget.json. Запуск: node events.mjs && node clip.mjs
// Пересобирать после любой правки темпа, движений, камер и эффектов. Формат описан в ROBLOX_PLAN.md, раздел 2.
//  • Время — кадры 1/60 с показа. Ключи каждые 1/30 с, у склейки — оба кадра (последний старый и первый новый), а там,
//    где между соседними ключами движение не прямое, — и промежуточный кадр: ошибка перехода не больше TOL.
//  • Движение и камера считаются здесь (fight.js, shots.js); место Ловибума, свет и дорожки эффектов снимаются с самой
//    сцены (scene.js в браузере, рисование отключено) — второй копии формул нет.
import * as THREE from './node_modules/three/build/three.module.js'
import fs from 'fs'
import crypto from 'crypto'
import { openScene } from './page.mjs'
import { bake, S, beams, RZ, RP } from './fight.js'
import { cameras, HITS } from './shots.js'
import { Tof, Wof, Sof, Sp, ENDT, HOLD } from './tempo.js'
const FPS = 60,
  STEP = 2,
  TOL = { angle: 2, move: 0.12, eye: 0.12, fov: 0.35 } // градусы, стады, стады, градусы
const rig = JSON.parse(fs.readFileSync('data/dog.json')).rig,
  F = bake(rig, FPS),
  C = cameras(F),
  N = F.length,
  r = (x, n = 3) => +(+x).toFixed(n) + 0
const V3 = (v, n = 3) => [r(v.x, n), r(v.y, n), r(v.z, n)],
  dec = (m) => {
    const p = new THREE.Vector3(),
      q = new THREE.Quaternion(),
      s = new THREE.Vector3()
    m.decompose(p, q, s)
    if (q.w < 0) q.set(-q.x, -q.y, -q.z, -q.w)
    return { p, q, s }
  },
  Q4 = (q) => [r(q.x, 5), r(q.y, 5), r(q.z, 5), r(q.w, 5)]
// ── суставы: имя → родитель
const DP = { Head: 'Torso', Jaw: 'Head', EarL: 'Head', EarR: 'Head', Tail: 'Torso' }
for (const s of 'LR')
  for (const k of 'FB') {
    DP[k + 'Upper' + s] = 'Torso'
    DP[k + 'Lower' + s] = k + 'Upper' + s
  }
const PP = { Torso: 'Hips', Head: 'Torso' },
  R15 = { Hips: 'LowerTorso (от HumanoidRootPart, сустав Root)', Torso: 'Waist', Head: 'Neck' }
for (const s of 'LR') {
  const side = s === 'L' ? 'Left' : 'Right'
  for (const [n, p, j] of [
    ['UArm', 'Torso', 'Shoulder'],
    ['FArm', 'UArm' + s, 'Elbow'],
    ['ULeg', 'Hips', 'Hip'],
    ['LLeg', 'ULeg' + s, 'Knee'],
  ]) {
    PP[n + s] = p
    R15[n + s] = side + j
  }
}
const rel = (a, b) => dec(a.clone().invert().multiply(b)).q
const pose = F.map((f, i) => {
  const d = dec(f.J.Torso),
    h = dec(f.Q.Hips),
    o = { torso: d, hips: h, dog: {}, pl: {}, cam: C[i] }
  for (const n in DP) o.dog[n] = rel(f.J[DP[n]], f.J[n])
  for (const n in PP) o.pl[n] = rel(f.Q[PP[n]], f.Q[n])
  return o
})
// ── сцена в браузере: место Ловибума, свет, дорожки эффектов, расход
const { page: pg, close } = await openScene(320)
await pg.evaluate(() => {
  const { ren, X, sc, VT } = G
  ren.render = () => {}
  X.drawImage = X.fill = X.stroke = X.fillRect = X.fillText = X.strokeText = () => {}
  // чья картинка у материала
  const names = new Map()
  for (const n in VT) names.set(VT[n].source.uuid, n)
  const nm = (m) => (m.map ? names.get(m.map.source.uuid) || (m.map.image?.src || '').split('/').pop().replace('.png', '') || 'мягкое пятно' : 'без картинки')
  let lines = 0
  const L = G._lenta,
    put = L.put
  L.put = (...a) => {
    lines++
    return put(...a)
  }
  const [lovL, la, lb, sv] = sc.children.filter((o) => o.isPointLight),
    hex = (c) => '#' + c.getHexString(),
    li = (l) => [l.position.x, l.position.y, l.position.z, l.intensity, hex(l.color)],
    aim = (l) => [...li(l), l.target.position.x, l.target.position.y, l.target.position.z]
  // глубина бойцов вдоль взгляда и самый дальний щит, который ещё не режет пол (для комикса)
  const depth = () => {
    const { THREE, dogG, PG, lovi, cam } = G,
      f = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion),
      v = new THREE.Vector3(),
      range = (gs) => {
        let a = 1e9,
          b = -1e9
        for (const g of gs) {
          g.updateMatrixWorld(true)
          g.traverse((m) => {
            const p = m.isMesh && m.geometry.attributes.position
            if (!p || p.count < 20) return
            for (let i = 0; i < p.count; i += 2) {
              const d = v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld).sub(cam.position).dot(f)
              a = Math.min(a, d)
              b = Math.max(b, d)
            }
          })
        }
        return [a, b]
      },
      floor = (asp) => {
        const h = Math.tan((cam.fov * Math.PI) / 360)
        for (let D = 5; D < 90; D += 0.5)
          for (const x of [-1, 1]) for (const y of [-1, 1]) if (v.set(x * h * asp * D, y * h * D, -D).applyMatrix4(cam.matrixWorld).y < 0.3) return D - 0.5
        return 90
      }
    return [range([dogG.Head, dogG.Jaw])[0], range(Object.values(dogG))[1], range([...Object.values(PG), lovi])[1], floor(16 / 9), floor(19.5 / 9)]
  }
  window.take = (T) => {
    lines = 0
    draw(T)
    const lay = G.mir.layers,
      vor = lay[0].parent,
      sky = vor.parent,
      disc = vor.children,
      pic = {},
      add = (k, n = 1) => n && (pic[k] = (pic[k] || 0) + n)
    let belts = 0,
      cards = 0
    sc.traverse((o) => {
      if (!o.visible || !o.isMesh) return
      for (let p = o.parent; p; p = p.parent) if (!p.visible || p === sky) return
      if (o.isInstancedMesh) {
        if (o.material.map && o.material.blending === 2) add('частицы ' + nm(o.material), o.count)
        return
      }
      const m = o.material
      if (!m.transparent || !(m.opacity > 0.01) || m === L.m.material) return
      const v = o.geometry.attributes.position.count
      if (v === 4 && m.map) (cards++, add('картинка ' + nm(m)))
      else if (v === 96 && m.map) (belts++, add('лента ' + nm(m)))
      else if (v === 80) (belts++, add('лента без картинки'))
      else if (v === 130) add('кольцо (сетка)')
    })
    const lights = { lovibum: li(lovL), dog: li(la), player: li(lb), hit: li(sv), key: aim(G.key), rimDog: aim(G.rim), rimPlayer: aim(G.mir.rimP) }
    const y = G.yar
    return {
      lovi: G.lovi.matrix.elements.slice(),
      lights,
      sky: [hex(sc.fog.color), sc.fog.density, G.hemi.intensity, hex(G.hemi.color), G.sun.intensity, hex(G.sun.color), ...G.sun.position.clone().sub(G.sun.target.position).normalize().toArray(), G.mir.tint, G.bloom ?? 1],
      vortex: [
        ...vor.position.toArray(),
        ...vor.quaternion.toArray(),
        vor.scale.x,
        vor.scale.y,
        ...lay.map((q) => q.rotation.y),
        ...lay.map((q) => q.scale.x),
        ...lay.map((q) => q.material.opacity),
        lay[0].scale.y,
        G.mir.core.scale.x,
        G.mir.core.material.opacity,
        disc[0].material.opacity,
        disc.find((q) => q.material.map && nm(q.material) === 'shock_ring').scale.x,
        disc.find((q) => q.material.map && nm(q.material) === 'shock_ring').material.opacity,
      ],
      depth: T >= 30.4 && T < 36 ? depth() : null,
      power: y.C ? [y.A, y.B, y.E, y.near, ...y.C.toArray(), ...y.mouth.toArray()] : null,
      use: { cubes: G.cubes.count, puffs: G.puffs.i, spots: G.glow.i, strokes: lines, belts, cards, lights: sc.children.filter((o) => (o.isPointLight || o.isSpotLight) && o.intensity > 0.05).length, pic },
    }
  }
})
const live = []
const t0 = Date.now()
for (let a = 0; a < N; a += 120) live.push(...(await pg.evaluate(([a, b]) => Array.from({ length: b - a }, (_, i) => take((a + i) / 60)), [a, Math.min(N, a + 120)])))
await close()
console.log('сцена пройдена:', live.length, 'кадров за', ((Date.now() - t0) / 1000).toFixed(0), 'с')
for (let i = 0; i < N; i++) {
  const m = new THREE.Matrix4().fromArray(live[i].lovi),
    d = dec(m)
  pose[i].lovi = d
}
// ── склейки и ключи
const cuts = [],
  jumps = []
for (let i = 1; i < N; i++) {
  if (C[i].id !== C[i - 1].id) cuts.push(i)
  if (F[i].pl.distanceTo(F[i - 1].pl) > 2.5) jumps.push(i)
}
const hard = new Set([...cuts, ...jumps]),
  keep = new Set([0, N - 1])
for (let i = 0; i < N; i += STEP) keep.add(i)
for (const i of hard) {
  keep.add(i)
  keep.add(i - 1)
}
const deg = (a, b) => a.angleTo(b) * 57.2958
function miss(i, a, b) {
  // насколько прямой переход a→b не попадает в кадр i (в долях TOL)
  const u = (i - a) / (b - a),
    [p, x, y] = [pose[i], pose[a], pose[b]],
    P = (f, tol) => f(p).distanceTo(f(x).clone().lerp(f(y), u)) / tol,
    W = (f) => deg(f(p), f(x).clone().slerp(f(y), u)) / TOL.angle
  let m = Math.max(P((o) => o.torso.p, TOL.move), P((o) => o.hips.p, TOL.move), P((o) => o.lovi.p, TOL.move), W((o) => o.torso.q), W((o) => o.hips.q), W((o) => o.lovi.q) / 2)
  for (const n in DP) m = Math.max(m, W((o) => o.dog[n]))
  for (const n in PP) m = Math.max(m, W((o) => o.pl[n]))
  return Math.max(m, P((o) => o.cam.eye, TOL.eye), P((o) => o.cam.look, TOL.eye * 2), Math.abs(p.cam.fov - x.cam.fov - (y.cam.fov - x.cam.fov) * u) / TOL.fov)
}
let extra = 0,
  worst = 0
for (let i = 1; i < N - 1; i++)
  if (!keep.has(i) && !hard.has(i + 1)) {
    const m = miss(i, i - 1, i + 1)
    if (m > 1) (keep.add(i), extra++)
    else worst = Math.max(worst, m)
  }
const K = [...keep].sort((a, b) => a - b),
  at = (f) => K.map(f)
// ── дорожки эффектов: 30 в секунду, у склеек — тот же порядок ключей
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
  ],
  flash = (i) => {
    const T = i / FPS,
      t = Sof(T)
    let f = 0
    for (const [a, p] of FL) if (t >= a) f += p * (T - Tof(a) < 0.12 ? 1 : Math.exp(-(T - Tof(a) - 0.12) / 0.2))
    return r(t >= 11.46 && t < 11.76 ? Math.max(f, 0.3) : f, 2)
  },
  num = (a, n) => a.map((x) => (typeof x === 'number' ? r(x, n) : x)),
  E30 = [...new Set([...Array.from({ length: Math.ceil(N / 2) }, (_, i) => i * 2), ...K.filter((i) => hard.has(i) || hard.has(i + 1))])].sort((a, b) => a - b),
  fx = (f) => E30.map(f),
  only = (f, on) => {
    // дорожка нужна не всё время: берём отрезок, где она не нулевая
    const g = E30.filter((i, k) => on(i) || (k > 0 && on(E30[k - 1])) || (k < E30.length - 1 && on(E30[k + 1]))) // и нули по краям
    return { from: g[0], to: g[g.length - 1], keys: g.map((i) => f(i)), t: g }
  }
const ev = JSON.parse(fs.readFileSync('events.json')),
  src = ['tempo.js', 'fight.js', 'shots.js', 'scene.js', 'fx_mir.js', 'fx_yarost.js', 'fx_udary.js', 'fx_komiks.js'],
  mark = (s) => r(Tof(s)),
  Wn = (i) => Wof(Sof(i / FPS))
const o = {
  note: 'Бой с Junkyard Dog. Время ключей — кадры 1/60 с показа. Оси: X вправо, Y вверх, -Z вперёд по трассе (к псу); начало — ступни игрока при старте сцены; единица — стад. Кватернионы x, y, z, w, у родителя; w >= 0.',
  source: crypto
    .createHash('md5')
    .update(src.map((f) => fs.readFileSync(f)).join(''))
    .digest('hex')
    .slice(0, 12),
  fps: FPS,
  duration: r(ENDT),
  dogScale: r(S, 4),
  t: K,
  cuts, // кадр, с которого идёт новый план; за один кадр до него — последний ключ старого
  jumps, // игрок переставлен вне кадра
  marks: {
    dogShown: [mark(1.5), mark(11.757)], // раньше и позже пёс спрятан
    silhouette: [mark(1.5), mark(2.36), mark(2.48)], // чёрный силуэт с глазами: начало, начало и конец проявления
    ink: [mark(11.075), mark(11.25), mark(11.3), mark(11.335), mark(11.46)], // рисунок 1, 2, касание, 3, конец
    caught: mark(11.76),
    sun: mark(12.74),
    card: mark(13.76),
    finish: r(ENDT),
  },
  holds: HOLD.map(([s, h]) => [mark(s), h]),
  shakes: HITS.map(([s, p, d]) => [mark(s), p, r(d * 1.5)]), // уже запечены в камеру; числа — для вибрации и звука
  flashes: FL.map(([s, p]) => [mark(s), p]),
  beams: beams.map((b) => ({ a: mark(b.a), b: mark(b.b), n: b.n, to: b.to })),
  events: ev.events,
  dog: { parents: DP, torso: at((i) => [...V3(pose[i].torso.p), ...Q4(pose[i].torso.q)]), size: at((i) => r(F[i].size)), lids: at((i) => r(F[i].J.EyelidL.lid ?? 0, 2)), joints: {} },
  player: { parents: PP, r15: R15, hips: at((i) => [...V3(pose[i].hips.p), ...Q4(pose[i].hips.q)]), joints: {} },
  lovibum: at((i) => [...V3(pose[i].lovi.p), ...Q4(pose[i].lovi.q), r(pose[i].lovi.s.x), r(F[i].open, 2)]), // низ модели, поворот, масштаб, раскрытие 0…1
  camera: at((i) => [...V3(C[i].eye), ...V3(C[i].look), r(C[i].fov, 2), r(C[i].roll, 2)]),
  fx: {
    t: E30,
    storm: fx((i) => live[i] && r(Math.min(1, live[i].lights.key[3] >= 0 ? stormAt(i) : 0), 3)),
    flash: fx(flash),
    clock: fx((i) => r(Wn(i))), // часы мира: дождь, мерцание, языки, камешки
    speed: fx((i) => r((Wn(Math.min(N - 1, i + 1)) - Wn(Math.max(0, i - 1))) * (FPS / (Math.min(N - 1, i + 1) - Math.max(0, i - 1))))), // их скорость = ParticleEmitter.TimeScale
    skyNames: ['fog', 'fogDensity', 'hemi', 'hemiColor', 'sun', 'sunColor', 'sunX', 'sunY', 'sunZ', 'tint', 'bloom'],
    sky: fx((i) => live[i].sky.map((x, k) => (typeof x === 'number' ? r(x, k === 1 ? 5 : 3) : x))),
    vortexNames: ['x', 'y', 'z', 'qx', 'qy', 'qz', 'qw', 'scale', 'scaleY', 'turn1', 'turn2', 'turn3', 'size1', 'size2', 'size3', 'show1', 'show2', 'show3', 'height', 'core', 'coreShow', 'windowShow', 'ring', 'ringShow'],
    vortex: only((i) => num(live[i].vortex, 3), (i) => live[i].vortex[16] > 0.004 || live[i].vortex[17] > 0.004),
    powerNames: ['dog', 'player', 'eyes', 'near', 'cx', 'cy', 'cz', 'mx', 'my', 'mz'],
    power: only((i) => num(live[i].power, 3), (i) => live[i].power && (live[i].power[0] > 0 || live[i].power[1] > 0 || live[i].power[2] > 0)),
    // комикс: пёс отодвинут от камеры в push раз (и во столько же больше — картинка та же), щит фона на board стадов,
    // щит между псом и героем на middle; floor — дальше щит режет пол (экран 16:9 и 19.5:9)
    comicNames: ['push', 'board', 'middle', 'floor', 'floorWide'],
    comic: only((i) => {
      const [head, dogFar, heroFar, f1, f2] = live[i].depth,
        push = i / FPS < mark(11.335) ? 1.3 : 1
      return num([push, dogFar * push + 1.5, Math.min(heroFar + 0.4, head * push - 0.2), f1, f2], 2)
    }, (i) => i / FPS >= mark(11.075) && i / FPS < mark(11.46) + 0.42),
    hitPoint: V3(new THREE.Vector3(0, -2.6, 0).applyMatrix4(F[Math.min(N - 1, Math.round(Tof(11.298) * FPS))].Q.FArmR)), // точка касания: центр рисунков 2 и 3
    lightNames: ['x', 'y', 'z', 'power', 'color', 'toX', 'toY', 'toZ'],
    lights: Object.fromEntries(Object.keys(live[0].lights).map((k) => [k, only((i) => num(live[i].lights[k], 2), (i) => live[i].lights[k][3] > 0.05)])),
  },
}
function stormAt(i) {
  const t = Sof(i / FPS),
    sm = (u) => ((u = Math.min(1, Math.max(0, u))), u * u * (3 - 2 * u))
  return t < 7 ? sm((t - 0.1) / 1.25) : 1 - sm((t - 12.74) / 0.51)
}
for (const n in DP) o.dog.joints[n] = at((i) => Q4(pose[i].dog[n]))
for (const n in PP) o.player.joints[n] = at((i) => Q4(pose[i].pl[n]))
if (Math.abs(ev.duration - ENDT) > 0.002) throw new Error('events.json от другого темпа: сначала node events.mjs')
fs.writeFileSync('clip.json', JSON.stringify(o))
// ── расход по отрезкам
const SEG = [
    ['0–6 гроза, бег, прыжок', 0, Tof(2.985)],
    ['удар о землю, рёв, лапа', Tof(2.985), Tof(5.06)],
    ['удар двумя, луч, рывок', Tof(5.06), Tof(6.35)],
    ['галоп, под брюхом, аркан, падение', Tof(6.35), Tof(Sp('rage', 0))],
    ['ярость и ответ', Tof(Sp('rage', 0)), Tof(9.57)],
    ['прыжок и столкновение', Tof(9.57), Tof(10.65)],
    ['нос к носу', Tof(10.65), Tof(11.075)],
    ['комикс', Tof(11.075), Tof(11.46)],
    ['втягивание и столб света', Tof(11.46), Tof(12.74)],
    ['солнце, показ, карточка', Tof(12.74), ENDT],
  ],
  bud = SEG.map(([name, a, b]) => {
    const q = live.slice(Math.ceil(a * FPS), Math.floor(b * FPS)).map((x) => x.use),
      top = (k) => Math.max(...q.map((u) => u[k])),
      avg = (k) => Math.round(q.reduce((s, u) => s + u[k], 0) / q.length),
      pic = {}
    for (const u of q) for (const k in u.pic) pic[k] = Math.max(pic[k] || 0, u.pic[k])
    return {
      name,
      from: r(a, 2),
      to: r(b, 2),
      ...Object.fromEntries(['cubes', 'puffs', 'spots', 'strokes', 'belts', 'cards', 'lights'].map((k) => [k, [top(k), avg(k)]])),
      pic,
    }
  })
// ── отчёт: он же — числа для ROBLOX_PLAN.md (размах движения, склейки, обрыв, бюджет)
const mm = (a, k) => [Math.min(...a.map(k)), Math.max(...a.map(k))].map((x) => x.toFixed(1)).join('…'),
  sec = (i) => (i / FPS).toFixed(2),
  spans = (on) => {
    const q = []
    for (let i = 0; i < N; i++) if (on(i)) q.length && q[q.length - 1][1] === i - 1 ? (q[q.length - 1][1] = i) : q.push([i, i])
    return q.map(([a, b]) => sec(a) + '–' + sec(b)).join(' ')
  },
  itog = {
    source: o.source,
    duration: r(ENDT),
    keys: K.length,
    cuts: cuts.map((i) => r(i / FPS, 2)),
    jumps: jumps.map((i) => r(i / FPS, 2)),
    dog: { x: mm(pose, (p) => p.torso.p.x), y: mm(pose, (p) => p.torso.p.y), z: mm(pose, (p) => p.torso.p.z) },
    player: { x: mm(F, (f) => f.pl.x), y: mm(F, (f) => f.pl.y), z: mm(F, (f) => f.pl.z) },
    camera: { x: mm(C, (c) => c.eye.x), y: mm(C, (c) => c.eye.y), z: mm(C, (c) => c.eye.z), fov: mm(C, (c) => c.fov), roll: mm(C, (c) => c.roll) },
    'камера |x| > 22': spans((i) => Math.abs(C[i].eye.x) > 22),
    'камера z > 40': spans((i) => C[i].eye.z > 40),
    'камера y < 1': spans((i) => C[i].eye.y < 1),
    'пёс z > 40': spans((i) => pose[i].torso.p.z > 40),
    'игрок z > 40': spans((i) => F[i].pl.z > 40),
    segments: bud,
  }
fs.writeFileSync('budget.json', JSON.stringify(itog, null, 1).replace(/\[\s+([-\d.]+),\s+([-\d.]+)\s+\]/g, '[$1, $2]'))
console.log(`кадров ${N}, ключей ${K.length} (из них добавлено по точности ${extra}, худшая ошибка ${(worst * 100).toFixed(0)}% допуска), длина ${r(ENDT)} с, clip.json ${(fs.statSync('clip.json').size / 1e6).toFixed(2)} МБ, метка ${o.source}`)
console.log('склейки', cuts.map(sec).join(' '), '| игрок переставлен', jumps.map(sec).join(' '))
console.log('камера', JSON.stringify(itog.camera), '| |x|>22:', itog['камера |x| > 22'], '| z>40:', itog['камера z > 40'], '| y<1:', itog['камера y < 1'], '| пёс z>40:', itog['пёс z > 40'], '| игрок z>40:', itog['игрок z > 40'])
console.log('пёс x', mm(pose, (p) => p.torso.p.x), 'y', mm(pose, (p) => p.torso.p.y), 'z', mm(pose, (p) => p.torso.p.z), '| игрок x', mm(F, (f) => f.pl.x), 'y', mm(F, (f) => f.pl.y), 'z', mm(F, (f) => f.pl.z), '| камера x', mm(C, (c) => c.eye.x), 'y', mm(C, (c) => c.eye.y), 'z', mm(C, (c) => c.eye.z))
for (const b of bud) console.log(`${b.name} [${b.from}–${b.to}]: кубики ${b.cubes}, клубы ${b.puffs}, пятна ${b.spots}, штрихи ${b.strokes}, ленты ${b.belts}, картинки ${b.cards}, источники ${b.lights}`)
