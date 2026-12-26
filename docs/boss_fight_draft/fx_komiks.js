// Комикс: три рисованных кадра удара в слоу-мо и переходы в них и из них.
// В Roblox: фон — щиты-картинки (Decal, без света) позади бойцов, копии бойцов с перекрашенной текстурой, Highlight, ScreenGui поверх.
import * as THREE from './node_modules/three/build/three.module.js'
import { V, D, clamp, lerp, sm, ramp } from './kit.js'
import { Tof } from './tempo.js'
const INK = [11.075, 11.25, 11.335, 11.46],
  HIT = 11.298,
  FPS = 7, // рисунок «дышит» семь раз в секунду
  TIN = 0.36,
  TOUT = 0.42
const IM = {}
for (const n of ['mazki_k_centru', 'vzryv_kraski', 'rastr', 'klyaksa', 'dyra', 'molnii', 'tush']) {
  const m = new Image()
  m.src = 'vfx/new_' + n + '.png'
  await m.decode()
  IM[n] = m
}
// в Roblox это TextLabel со шрифтом Bangers и UIStroke
const font = new FontFace('Bangers', 'url(vfx/Bangers.woff2)')
document.fonts.add(await font.load())
const h1 = (i) => {
  const x = Math.sin(i * 127.1 + 11.7) * 43758.5453
  return x - Math.floor(x)
}
// цвета рисунков: [мех свет, мех тень, белое свет, белое тень, контур бойцов, контур пса]
const PAL = [
  { fur: ['#2b4cc4', '#060a20'], wht: ['#e6f7ff', '#4259a8'], hero: '#8ff0ff', dog: '#ffb52e', q: 0.42 },
  { fur: ['#2f4bb8', '#0a1030'], wht: ['#ffffff', '#9fb2ea'], hero: null, dog: null, q: 0.4 },
  { fur: ['#2a55d8', '#081040'], wht: ['#ffffff', '#86b4ff'], hero: '#ffffff', dog: '#ffffff', q: 0.36 },
]
export function make(G) {
  const { Wd, Hd, K, X, cam, ren, sc, blk, F, frameAt } = G,
    hitP = V(0, -2.6, 0).applyMatrix4(F[frameAt(HIT)].Q.FArmR)
  // ── рисованная краска бойцов: свет от удара рвётся волосками кисти, в тени штрихи тушью
  const U = {
    L: { value: V(0, 0, 0) },
    far: { value: 20 },
    furA: { value: new THREE.Color() },
    furB: { value: new THREE.Color() },
    whtA: { value: new THREE.Color() },
    whtB: { value: new THREE.Color() },
    th: { value: 0.4 },
    seed: { value: 0 },
    grow: { value: 0 },
  }
  const toonMat = (map, color, dog, bits) =>
    new THREE.ShaderMaterial({
      uniforms: { ...U, m: { value: map }, col: { value: new THREE.Color(color) } },
      defines: { DOG: dog ? 1 : 0, MAP: map ? 1 : 0, BITS: bits ? 1 : 0 },
      vertexShader: `varying vec3 n,w,p,pn;varying vec2 u;varying vec3 ic;
 void main(){vec4 q=vec4(position,1.);vec3 nn=normal;ic=vec3(1.);
 #ifdef USE_INSTANCING
 q=instanceMatrix*q;nn=mat3(instanceMatrix)*nn;
 #endif
 #ifdef USE_INSTANCING_COLOR
 ic=instanceColor;
 #endif
 p=position;pn=normal;n=normalize(mat3(modelMatrix)*nn);q=modelMatrix*q;w=q.xyz;u=uv;gl_Position=projectionMatrix*viewMatrix*q;}`,
      fragmentShader: `varying vec3 n,w,p,pn;varying vec2 u;varying vec3 ic;uniform vec3 L,furA,furB,whtA,whtB,col;uniform float far,th;uniform sampler2D m;
 float h(float i){return fract(sin(i*127.1)*43758.5453);}

 #if MAP
 const float P=.0017;float lum(vec2 v){return dot(texture2D(m,v).rgb,vec3(.3,.59,.11));}
 #endif
 float fur(float s){float i=floor(s);return h(i)*(1.-abs(fract(s)*2.-1.));}
 void main(){vec3 N=normalize(n),l=L-w;float d=length(l);
 // веер волосков расходится от точки света по каждой грани
 vec3 a=abs(N.y)>.9?vec3(1,0,0):vec3(0,1,0),A=normalize(cross(N,a)),B=cross(N,A),r=-(l-N*dot(l,N));
 float t=atan(dot(r,A),dot(r,B)),f=fur(t*17.)*.6+fur(t*43.+7.)*.4;
 float q=max(dot(N,l/d)*1.25,0.)*smoothstep(far,far*.25,d)+.30*max(dot(N,normalize(vec3(.55,.75,-.35))),0.);
 q+=(f-.34)*.42;
 float e=fwidth(q)+.004,lit=smoothstep(th-e,th+e,q);
 // штриховка тушью: чем темнее, тем толще линия
 vec3 g=abs(normalize(pn));vec2 c=g.y>.7?p.xz:g.x>.7?p.zy:p.xy;
 float s=(c.x+c.y*.8)*3.2+.25*sin(c.y*3.),z=abs(fract(s)-.5)*2.,k=clamp((th-q)/th*1.15,0.,.62)*(.8+.4*h(floor(s))),ez=fwidth(s)*2.;
 float ink=(1.-lit)*(1.-smoothstep(k-ez,k+ez,z));
 vec3 o=col*ic;
 #if BITS
 if(o.b<.7*o.g&&o.r<.9)o=vec3(.42,.58,1.)*(.12+1.3*dot(o,vec3(.3,.59,.11)));
 #endif
 #if MAP
 vec3 x=texture2D(m,u).rgb;o=x*col;
 #endif
 #if DOG
 float y=dot(o,vec3(.3,.59,.11));
 bool gold=o.r>.5&&o.g>.32&&o.b<.12,red=o.r>.3&&o.g<.08;
 vec3 la=y>.52?whtA:furA,sh=y>.52?whtB:furB;
 if(gold){la=vec3(1.,.55,.05);sh=vec3(.45,.17,.01);}
 if(y<.06&&!red){la=furB*1.6;sh=vec3(.001,.002,.006);}
 o=mix(sh,la,lit);o=mix(o,y>.52?furA*.45:vec3(.001,.002,.008),ink);
 o=mix(o,vec3(.004,.008,.04),smoothstep(.05,.13,abs(lum(u+vec2(P,0.))-lum(u-vec2(P,0.)))+abs(lum(u+vec2(0.,P))-lum(u-vec2(0.,P))))*.8);
 #else
 o=mix(o*vec3(.30,.34,.62),o*1.12+.02,lit);o=mix(o,vec3(.004,.006,.03),ink*.85);
 float hi=smoothstep(th+.78-e,th+.78+e,q);
 #if MAP
 o=mix(o,min(vec3(1.),o*1.5+.06),hi);
 #else
 o=mix(o,min(vec3(1.),o*1.9+.12),hi);
 #endif
 #endif
 gl_FragColor=vec4(o,1.);
 #include <colorspace_fragment>
 }`,
    })
  // контур: вывернутая оболочка, толщина гуляет — линия живая
  const inkM = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    uniforms: U,
    vertexShader: `uniform float seed,grow;void main(){vec4 q=vec4(position,1.);vec3 nn=normal;
 #ifdef USE_INSTANCING
 q=instanceMatrix*q;nn=normalize(mat3(instanceMatrix)*position)*.7;
 #endif
 float k=grow*(1.+.75*sin(dot(q.xyz,vec3(1.9,2.7,2.3))+seed*2.4));q.xyz+=nn*k;gl_Position=projectionMatrix*viewMatrix*modelMatrix*q;}`,
    fragmentShader: 'void main(){gl_FragColor=vec4(.004,.005,.016,1.);}',
  })
  // направление «наружу» для каждой вершины оболочки
  const outward = (g, inner) => {
    const a = g.attributes.position,
      b = inner.attributes.position,
      nn = new Float32Array(a.count * 3),
      v = V(0, 0, 0)
    for (let i = 0; i < a.count; i++) v.set(a.getX(i) - b.getX(i), a.getY(i) - b.getY(i), a.getZ(i) - b.getZ(i)).normalize().toArray(nn, i * 3)
    return g.setAttribute('normal', new THREE.BufferAttribute(nn, 3))
  }
  const SWAP = [], // [сетка, обычный материал, рисованный]
    groups = { dog: [], hero: [G.lovi] }
  const add = (root, dog) =>
    root.traverse((m) => {
      if (!m.isMesh) return
      if (m.material === blk) {
        outward(m.geometry, m.parent.children[m.parent.children.indexOf(m) - 1].geometry)
        SWAP.push([m, blk, inkM])
      } else if (m.material.isMeshStandardMaterial) SWAP.push([m, m.material, toonMat(m.material.map, m.material.map ? '#fff' : m.material.color, dog)])
    })
  for (const n in G.dogG) (add(G.dogG[n], true), groups.dog.push(G.dogG[n]))
  for (const n in G.PG) (add(G.PG[n], false), groups.hero.push(G.PG[n]))
  add(G.lovi, false)
  // у Ловибума своего чёрного контура нет — добавить копию-оболочку, видна только в комиксе
  const lhull = [],
    parts = []
  G.lovi.traverse((m) => m.isMesh && parts.push(m))
  for (const m of parts) {
    const h = new THREE.Mesh(outward(G.hull(m.geometry, 0.02), m.geometry), inkM)
    h.visible = false
    m.parent.add(h)
    lhull.push(h)
  }
  // зажмуренные глаза: по две тонкие детали углом «> <»
  const squint = []
  for (const s of [1, -1])
    for (const k of [1, -1]) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(0.78, 0.17, 0.1), new THREE.MeshBasicMaterial({ color: '#ffb62e' }))
      m.position.set(s * 0.84, 1.05 + k * 0.17, 2.66)
      m.rotation.z = s * k * 0.46
      m.visible = false
      G.dogG.Head.add(m)
      squint.push(m)
    }
  SWAP.push([G.cubes, G.cubes.material, toonMat(null, '#fff', false, true)], [G.cubesO, blk, inkM])
  // ── картинки на холсте
  const tints = new Map()
  const tint = (n, c) => {
    const key = n + c
    let t = tints.get(key)
    if (!t) {
      t = document.createElement('canvas')
      t.width = IM[n].width
      t.height = IM[n].height
      const x = t.getContext('2d')
      x.drawImage(IM[n], 0, 0)
      x.globalCompositeOperation = 'source-in'
      x.fillStyle = c
      x.fillRect(0, 0, t.width, t.height)
      tints.set(key, t)
    }
    return t
  }
  // целая картинка или кадр сетки: центр x,y; w,h — точки кадра 960; roll; from — корень слева (для молний); cut — доля длины
  const img = (c, n, col, x, y, w, h, { roll = 0, cell = 0, grid = [1, 1], from = 0.5, cut = 1, flip = 1, o = 1 } = {}) => {
    if (o <= 0 || cut <= 0) return
    const t = tint(n, col),
      sw = t.width / grid[0],
      sh = t.height / grid[1]
    c.save()
    c.globalAlpha = o
    c.translate(x, y)
    c.rotate(roll)
    c.scale(1, flip)
    c.drawImage(t, (cell % grid[0]) * sw, Math.floor(cell / grid[0]) * sh, sw * cut, sh, -w * from * K, (-h / 2) * K, w * cut * K, h * K)
    c.restore()
  }
  // лучевая картинка из четырёх поворотов четвертинки; side — радиус в точках кадра 960
  const four = (c, n, col, x, y, side, roll = 0, o = 1) => {
    if (o <= 0) return
    const t = tint(n, col)
    c.save()
    c.globalAlpha = o
    c.translate(x, y)
    c.rotate(roll)
    for (let q = 0; q < 4; q++) {
      c.drawImage(t, -0.6, -0.6, side * K + 0.6, side * K + 0.6)
      c.rotate(Math.PI / 2)
    }
    c.restore()
  }
  // молния: цветной контур и сердцевина; g — выросшая доля
  const bolt = (c, x, y, an, len, cell, g, edge, core) => {
    const h = len * 0.5,
      flip = cell & 4 ? -1 : 1,
      k = (cell & 3) * 2
    img(c, 'molnii', edge, x, y, len, h, { roll: an, cell: k, grid: [2, 4], from: 0, cut: g, flip })
    img(c, 'molnii', core, x, y, len, h, { roll: an, cell: k + 1, grid: [2, 4], from: 0, cut: g, flip })
  }
  const TUSH = { grid: [2, 2] }
  const star = (c, x, y, z, roll, col, edge) => {
    if (edge) img(c, 'tush', edge, x, y, z * 1.22, z * 1.22, { ...TUSH, cell: 0, roll })
    img(c, 'tush', col, x, y, z, z, { ...TUSH, cell: 0, roll })
  }
  const scr = (p) => {
    const q = p.clone().project(cam)
    return [(q.x * 0.5 + 0.5) * Wd, (-0.5 * q.y + 0.5) * Hd]
  }
  const C2 = document.createElement('canvas')
  C2.width = Wd
  C2.height = Hd
  const Y = C2.getContext('2d')
  // ── фон рисунка
  function back(c, o, ink) {
    const { T } = o,
      b = Math.floor(T * FPS),
      j = [0, 0.013, -0.011][b % 3],
      z = [1, 1.02, 0.985][b % 3],
      Ta = Tof(INK[ink - 1]),
      u = clamp((T - Ta) / (Tof(INK[ink]) - Ta)),
      dt = T - Ta,
      lt = T - Tof(HIT),
      [hx, hy] = scr(hitP),
      [mx, my] = scr(o.mz)
    c.globalAlpha = 1
    c.fillStyle = ['#05070f', '#f3f6ff', '#070d2e'][ink - 1]
    c.fillRect(0, 0, Wd, Hd)
    if (ink === 1) {
      // тьма; мазки чуть светлее тьмы, вокруг Ловибума — рваный ореол, который разгорается
      four(c, 'mazki_k_centru', '#0b1330', mx, my, 1250 * z, 0.3 + j - 0.05 * dt)
      const g = 0.55 + 0.45 * sm(u * 1.3)
      four(c, 'vzryv_kraski', '#0c1d55', mx, my, 620 * g * z, j + 0.06 * dt)
      four(c, 'vzryv_kraski', '#1440a8', mx, my, 380 * g * z, 0.7 - j - 0.08 * dt)
      four(c, 'vzryv_kraski', '#1fa6e8', mx, my, 215 * g * z, 1.3 + j + 0.1 * dt)
    } else if (ink === 2) {
      const e = lt > 0 ? 1 - 0.9 * Math.exp(-lt * 10) + 0.05 * lt : 0 // краска выстреливает сразу, потом медленно растёт
      four(c, 'rastr', '#c3d4ff', hx, hy, 620, 0.2)
      four(c, 'mazki_k_centru', '#a9c0ff', hx, hy, 860 * z, 0.42 - j - 0.03 * dt)
      four(c, 'mazki_k_centru', '#0a0f2a', hx, hy, 800 * z * (1 + 0.12 * e), 0.1 + j + 0.04 * dt)
      if (e > 0) {
        four(c, 'vzryv_kraski', '#0a0f2a', hx, hy, 470 * e * z, 0.5 + j)
        four(c, 'vzryv_kraski', '#ffb52e', hx - 40 * K, hy - 20 * K, 440 * e * z, 0.9 + j)
        four(c, 'vzryv_kraski', '#25c8ff', hx + 30 * K, hy + 14 * K, 380 * e * z, 0.2 - j)
        four(c, 'vzryv_kraski', '#ffffff', hx, hy, 270 * e * z, 1.2 + j)
      }
    } else {
      const e = 0.62 + 0.38 * (1 - Math.exp(-dt * 2.2)) + 0.05 * dt
      four(c, 'vzryv_kraski', '#10268f', hx, hy, 1060 * e * z, 0.3 + j + 0.03 * dt)
      four(c, 'vzryv_kraski', '#1b5fe0', hx, hy, 780 * e * z, 1.0 - j - 0.03 * dt)
      four(c, 'rastr', '#4fa0ff', hx, hy, 660 * e, 0.35)
      four(c, 'vzryv_kraski', '#ff9d1e', hx - 130 * e * K, hy - 30 * K, 520 * e * z, 0.6 + j + 0.05 * dt)
      four(c, 'vzryv_kraski', '#2cc4ff', hx + 30 * K, hy + 14 * K, 500 * e * z, 0.1 - j + 0.05 * dt)
      four(c, 'vzryv_kraski', '#ffffff', hx, hy, 290 * e * z, 1.35 + j - 0.05 * dt)
    }
  }
  // ── поверх фона, но позади бойцов / впереди бойцов
  const AM = '#ffb021',
    CY = '#21c9ff',
    TU = '#0a0f2a'
  function behind(c, o, ink) {
    const { T, w0 } = o,
      b = Math.floor(T * FPS),
      lt = T - Tof(HIT),
      [hx, hy] = scr(hitP),
      [mx, my] = scr(o.mz)
    if (ink === 1) {
      // штрихи со всего кадра стягиваются к Ловибуму
      for (let q = 0; q < 34; q++) {
        const v = (w0 * 0.85 + h1(q)) % 1,
          a = h1(q + 50) * 6.283 + 0.15 * w0,
          r = lerp(760, 120, Math.pow(v, 0.8)) * K,
          s = Math.sin(Math.PI * v)
        img(c, 'tush', q % 5 ? '#e9f7ff' : '#5fe0ff', mx + Math.cos(a) * r, my + Math.sin(a) * r, (90 + 190 * h1(q + 9)) * s, (26 + 40 * h1(q + 20)) * s, {
          ...DASH(q),
          roll: a + Math.PI,
        })
      }
    } else if (lt > 0) {
      // кольца кистью
      for (let q = 0; q < 2; q++) {
        const v = lt * 0.5 - q * 0.32
        if (v <= 0 || v > 0.9) continue
        const R = 160 + 1150 * v
        img(c, 'tush', ink === 2 ? TU : '#ffffff', hx, hy, R, R, { ...TUSH, cell: 2, roll: q * 2 + 0.2 * lt, o: clamp((0.9 - v) * 4) })
      }
      const g = clamp(lt / 0.5),
        z = ink === 2 ? 1 : 1.25
      ;[
        [2.75, 430, 0, AM],
        [3.75, 400, 5, AM],
        [-2.2, 330, 2, AM],
        [-0.55, 420, 1, CY],
        [0.6, 400, 7, CY],
        [1.55, 280, 3, CY],
      ].forEach(([a, l, k, col], q) => bolt(c, hx, hy, a + 0.05 * Math.sin(b * 1.9 + q), l * z * (1 + 0.03 * Math.sin(b * 2.3 + q)), k, sm(g * 1.2 - q * 0.03), col, ink === 2 ? TU : '#ffffff'))
    }
  }
  const DASH = (q) => ({ grid: [2, 8], cell: 9 + (q % 4) * 2 }) // четыре штриха лежат в правой нижней четверти
  function front(c, o, ink) {
    const { T, w0 } = o,
      b = Math.floor(T * FPS),
      Ta = Tof(INK[ink - 1]),
      u = clamp((T - Ta) / (Tof(INK[ink]) - Ta)),
      [mx, my] = scr(o.mz)
    // капли дождя висят и плывут
    const m = o.c.look
    for (let q = 0; q < 60; q++) {
      const H = 26,
        p = V(m.x + (h1(q) - 0.5) * 34, m.y - 13 + (((h1(q + 70) * H - w0 * (5 + 3 * h1(q + 30))) % H) + H) % H, m.z + (h1(q + 140) - 0.5) * 34),
        d = p.distanceTo(cam.position)
      if (d < 9 || p.clone().sub(cam.position).dot(m.clone().sub(cam.position)) < 0) continue
      const [x, y] = scr(p),
        r = Math.min(5 * K, (Hd / d / Math.tan((cam.fov * D) / 2)) * 0.5 * (0.07 + 0.07 * h1(q + 200)))
      c.globalAlpha = 1
      c.beginPath()
      c.moveTo(x + r * 0.5, y - r * 6)
      c.quadraticCurveTo(x + r * 1.1, y - r, x + r, y)
      c.arc(x, y, r, 0, Math.PI)
      c.quadraticCurveTo(x - r * 0.9, y - r, x + r * 0.5, y - r * 6)
      c.fillStyle = ink === 1 ? '#bff2ff' : '#ffffff'
      c.strokeStyle = ink === 1 ? '#0c1d55' : TU
      c.lineWidth = 1.6 * K
      c.stroke()
      c.fill()
    }
    if (ink === 1) {
      // Ловибум копит разряд
      for (let q = 0; q < 5; q++) {
        const k = (b * 0.5 + q * 0.4) | 0
        bolt(c, mx, my, q * 1.257 + 0.8 * h1(k + q * 9) + 0.2, (70 + 130 * u) * (0.7 + 0.6 * h1(q + k)), (q + k) % 8, 0.55 + 0.45 * h1(k * 3 + q), CY, '#ffffff')
      }
      star(c, mx, my, (70 + 60 * u) * (1 + 0.06 * Math.sin(b * 2.1)), 0.2 * T, '#ffffff', CY)
      // злая искра в глазу пса
      const [ex, ey] = scr(V(-0.36, 0.1, 0).applyMatrix4(G.eyes[1].matrixWorld)),
        ez = 1 + 0.12 * Math.sin(b * 1.7)
      img(c, 'tush', AM, ex, ey, 150 * ez, 22, { ...DASH(1), roll: -0.35 })
      star(c, ex, ey, 46 * ez, 0.3 - 0.15 * T, '#fff3d0', AM)
    }
  }
  // между псом и героем: мазок за Ловибумом, звезда удара, брызги
  function middle(c, o, ink) {
    const { T } = o,
      b = Math.floor(T * FPS),
      lt = T - Tof(HIT),
      [hx, hy] = scr(hitP)
    if (ink === 2) {
      // след руки (в Roblox — Trail с картинкой кисти)
      const P = []
      for (let q = 0; q < 16; q++) P.push(scr(V(0, -2.6, 0).applyMatrix4(F[Math.max(0, o.i - q * 2)].Q.FArmR)))
      const fade = lt > 0 ? clamp(1 - lt / 0.35) : 1
      for (const [n, w, col] of [
        [15, 62, TU],
        [14, 50, CY],
        [10, 26, '#ffffff'],
      ]) {
        c.beginPath()
        const up = [],
          dn = []
        for (let q = 0; q <= n; q++) {
          const a = P[Math.max(0, q - 1)],
            d = P[Math.min(15, q + 1)],
            L = Math.hypot(d[0] - a[0], d[1] - a[1]) || 1,
            k = ((1 - q / n) * w * K * fade) / 2 / L
          up.push([P[q][0] - (d[1] - a[1]) * k, P[q][1] + (d[0] - a[0]) * k])
          dn.push([P[q][0] + (d[1] - a[1]) * k, P[q][1] - (d[0] - a[0]) * k])
        }
        up.concat(dn.reverse()).forEach((p) => c.lineTo(...p))
        c.fillStyle = col
        c.fill()
      }
    }
    if (ink > 1 && lt > 0) {
      const pop = 1 + 0.5 * Math.exp(-lt * 7),
        z = 280 + 420 * (1 - Math.exp(-lt * 1.4))
      img(c, 'tush', ink === 2 ? TU : '#ffffff', hx, hy, z, z, { ...TUSH, cell: 1, roll: 0.3 + 0.1 * lt })
      star(c, hx, hy, 210 * pop * (1 + 0.05 * Math.sin(b * 2.1)), 0.35 * T, '#ffffff', ink === 2 ? TU : CY)
    }
  }
  // слово-звук: в Roblox TextLabel (Bangers) с UIStroke, выскакивает с отскоком
  function word(c, s, x, y, z, roll, col, t) {
    if (t <= 0) return
    const k = 1 - Math.exp(-t * 13) * Math.cos(t * 21)
    c.save()
    c.translate(x * K, y * K)
    c.rotate(roll)
    c.scale(k, k)
    c.font = `${z * K}px Bangers`
    c.textAlign = 'center'
    c.textBaseline = 'middle'
    c.lineJoin = 'round'
    const n = s.length,
      ws = [...s].map((q) => c.measureText(q).width + 2 * K),
      all = ws.reduce((a, q) => a + q, 0)
    for (const [w, a] of [
      [0.34, '#ffffff'],
      [0.2, TU],
      [0, col],
    ]) {
      let at = -all / 2
      for (let i = 0; i < n; i++) {
        c.save()
        c.translate(at + ws[i] / 2, (i % 2 ? -0.05 : 0.05) * z * K)
        c.rotate((i % 2 ? 1 : -1) * 0.06)
        const v = 1 + 0.1 * Math.sin((i / (n - 1)) * Math.PI)
        c.scale(v, v)
        if (w) {
          c.lineWidth = w * z * K
          c.strokeStyle = a
          c.strokeText(s[i], 0, 0)
        } else {
          c.fillStyle = a
          c.fillText(s[i], 0, 0)
        }
        c.restore()
        at += ws[i]
      }
    }
    c.restore()
  }
  // ── бойцы: рисованные материалы, каждый слой со своим контуром (Highlight)
  function fighters(o, ink) {
    const P = PAL[ink - 1]
    U.L.value.copy(ink === 1 ? o.mz : hitP.clone().add(V(1.6, 0.6, -1.2)))
    const L0 = U.L.value.clone()
    if (ink === 3) U.L.value.lerp(o.c.c.chest.clone().lerp(o.c.c.head, 0.6).add(V(7, 3, -3)), 0.55 * ramp(o.t, 11.34, 11.42))
    U.far.value = [26, 24, 34][ink - 1]
    U.th.value = P.q
    U.furA.value.set(P.fur[0])
    U.furB.value.set(P.fur[1])
    U.whtA.value.set(P.wht[0])
    U.whtB.value.set(P.wht[1])
    U.seed.value = Math.floor(o.T * FPS) % 3
    U.grow.value = [0.03, 0.07, 0.05][ink - 1]
    const vis = []
    sc.traverse((m) => {
      if (m.isMesh || m.isSprite) vis.push([m, m.visible])
    })
    const keep = new Set([G.cubes, G.cubesO])
    for (const k in groups) groups[k].forEach((g) => g.traverse((m) => keep.add(m)))
    vis.forEach(([m]) => keep.has(m) || (m.visible = false))
    const was = [...groups.dog, ...groups.hero].map((g) => [g, g.visible]),
      show = (k, on) => groups[k].forEach((g) => (g.visible = on && was.find((q) => q[0] === g)[1]))
    SWAP.forEach((q) => (q[0].material = q[2]))
    lhull.forEach((h) => (h.visible = true))
    const shut = o.f.J.EyelidL.lid > 0.4
    squint.forEach((m) => (m.visible = shut))
    if (shut) G.eyes.forEach((m) => (m.visible = false))
    ren.setClearColor(0, 0)
    const layer = (edge, w) => {
      ren.render(sc, cam)
      const e = w * K
      X.filter = edge ? `drop-shadow(${e}px 0 0 ${edge}) drop-shadow(${-e}px 0 0 ${edge}) drop-shadow(0 ${e}px 0 ${edge}) drop-shadow(0 ${-e}px 0 ${edge})` : 'none'
      X.drawImage(ren.domElement, 0, 0, Wd, Hd)
      X.filter = 'none'
    }
    show('dog', false)
    show('hero', false)
    layer(P.dog, 1.4)
    G.cubes.visible = G.cubesO.visible = false
    show('dog', true)
    layer(P.dog, [1.3, 0, 2.4][ink - 1])
    middle(X, o, ink)
    // герой: пёс только загораживает
    U.L.value.copy(L0)
    show('hero', true)
    occ(true)
    layer(P.hero, [1.8, 0, 2.4][ink - 1])
    occ(false)
    SWAP.forEach((q) => (q[0].material = q[1]))
    lhull.forEach((h) => (h.visible = false))
    squint.forEach((m) => (m.visible = false))
    was.forEach(([g, v]) => (g.visible = v))
    vis.forEach(([m, v]) => (m.visible = v))
  }
  const occM = new THREE.MeshBasicMaterial({ colorWrite: false }),
    occO = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.BackSide }),
    occV = []
  const occ = (on) => {
    if (on)
      groups.dog.forEach((g) =>
        g.traverse((m) => {
          if (!m.isMesh) return
          occV.push([m, m.material])
          m.material = m.material === inkM ? occO : occM
        }),
      )
    else while (occV.length) occV.pop().reduce((m, a) => (m.material = a))
  }
  const ink = (t) => (t >= INK[0] && t < INK[3] ? (t < INK[1] ? 1 : t < INK[2] ? 2 : 3) : 0),
    opening = (T) => T >= Tof(INK[0]) && T < Tof(INK[0]) + TIN
  // щит позади бойцов для выхода: краска рвётся кругом от Ловибума
  const bT = new THREE.CanvasTexture(C2)
  bT.colorSpace = THREE.SRGBColorSpace
  const brd = new THREE.Mesh(
    new THREE.PlaneGeometry(1, 1),
    new THREE.MeshBasicMaterial({ map: bT, alphaTest: 0.5, alphaToCoverage: true, depthFunc: THREE.AlwaysDepth, fog: false }),
  )
  brd.visible = false
  brd.frustumCulled = false
  brd.renderOrder = 1
  sc.add(brd)
  return {
    ink,
    opening,
    world(o) {
      if (o.ink !== 3) return
      // осколки летят от удара медленно
      const e = 1 - Math.exp(-(o.T - Tof(INK[2])) * 0.55)
      for (let q = 0; q < 26; q++) {
        const a = h1(q + 5) * 6.283,
          el = (h1(q + 25) - 0.4) * 2,
          r = 4 + (8 + 13 * h1(q + 45)) * e,
          s = 0.45 + 0.9 * h1(q + 65) ** 2,
          p = hitP.clone().add(V(Math.cos(a) * r - 5 * h1(q + 9), el * r * 0.8, Math.sin(a) * r))
        G.cube(p, [s, s, s], [a + o.w0 * 1.6, q + o.w0, a * 2], ['#ffffff', '#38c8ff', '#ffb52e', '#2f5fe0'][q % 4])
      }
    },
    page(o) {
      const k = o.ink,
        [mx, my] = scr(o.mz)
      X.save()
      X.globalAlpha = 1
      X.globalCompositeOperation = 'source-over'
      Y.setTransform(1, 0, 0, 1, 0, 0)
      Y.globalCompositeOperation = 'source-over'
      back(Y, o, k)
      behind(Y, o, k)
      const Ta = Tof(INK[0])
      if (opening(o.T)) {
        // вход: мир ещё виден, клякса туши вырастает из Ловибума позади бойцов
        const all = [...groups.dog, ...groups.hero],
          was = all.map((g) => g.visible)
        all.forEach((g) => (g.visible = false))
        ren.setClearColor(0, 1)
        ren.render(sc, cam)
        X.drawImage(ren.domElement, 0, 0, Wd, Hd)
        all.forEach((g, i) => (g.visible = was[i]))
        const u = (o.T - Ta) / TIN,
          z = 160 + 3900 * Math.pow(u, 1.7)
        Y.globalCompositeOperation = 'destination-in'
        img(Y, 'klyaksa', '#ffffff', mx, my, z, z, { roll: 0.5 })
        img(X, 'klyaksa', CY, mx, my, z * 1.17 + 30, z * 1.17 + 30, { roll: 0.35 })
        img(X, 'klyaksa', '#ffffff', mx, my, z * 1.06 + 14, z * 1.06 + 14, { roll: 0.5 })
      }
      X.drawImage(C2, 0, 0)
      fighters(o, k)
      front(X, o, k)
      if (k === 2) word(X, 'BAM!', 752, 102, 152, -0.12, '#ffc62e', o.T - Tof(HIT) - 0.04)
      X.restore()
    },
    // выход: первые доли секунды после рисунка 3 щит с дырой ещё стоит за бойцами
    board(o) {
      const u = (o.T - Tof(INK[3])) / TOUT
      brd.visible = u >= 0 && u < 1
      const ord = brd.visible ? 2 : 0
      for (const q of SWAP) q[0].renderOrder = ord
      G.lovi.traverse((m) => (m.renderOrder = ord))
      if (!brd.visible) return
      const [x, y] = scr(o.mz),
        z = 1200 * Math.pow(6.5, u * u * 0.6 + u * 0.4)
      Y.setTransform(1, 0, 0, 1, 0, 0)
      Y.globalCompositeOperation = 'source-over'
      Y.clearRect(0, 0, Wd, Hd)
      four(Y, 'dyra', '#ffffff', x, y, z * 0.9, 0.5)
      four(Y, 'dyra', '#2cc4ff', x, y, z * 0.97, 0.1)
      four(Y, 'dyra', '#1b5fe0', x, y, z * 1.12, 0.7)
      four(Y, 'dyra', '#070d2e', x, y, z * 1.5, 0.3)
      bT.needsUpdate = true
      const d = cam.position.distanceTo(o.c.c.dog) + 22,
        h = 2 * d * Math.tan((cam.fov * D) / 2)
      brd.scale.set((h * Wd) / Hd, h, 1)
      brd.quaternion.copy(cam.quaternion)
      brd.position.copy(cam.position).addScaledVector(V(0, 0, -1).applyQuaternion(cam.quaternion), d)
    },
  }
}
