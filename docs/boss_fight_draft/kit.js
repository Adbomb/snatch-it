// инструменты движения: дорожки с гладкой скоростью, пружины, обратная кинематика лап
import * as THREE from './node_modules/three/build/three.module.js'
export const V = (x, y, z) => new THREE.Vector3(x, y, z),
  D = Math.PI / 180
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
  lerp = (a, b, u) => a + (b - a) * u,
  sm = (u) => {
    u = clamp(u)
    return u * u * (3 - 2 * u)
  }
export const ramp = (t, a, b) => sm((t - a) / (b - a))
// точка {вправо, вперёд, вверх} → мир (вперёд = −z)
export const pt = (r, f, u = 0) => V(r, u, -f)
// дорожка: [[t, значение|массив, 'c'?]] — монотонный кубический сплайн; 'c' — излом (удар); два ключа с одним t — склейка
export function track(keys) {
  const n = keys.length,
    T = keys.map((k) => k[0]),
    A = keys.map((k) => (Array.isArray(k[1]) ? k[1] : [k[1]])),
    m = A[0].length,
    single = !Array.isArray(keys[0][1])
  const L = [],
    R = []
  for (let i = 0; i < n; i++) {
    L.push(new Array(m).fill(0))
    R.push(new Array(m).fill(0))
  }
  const s = (i, j) => {
    const h = T[i + 1] - T[i]
    return h > 1e-6 ? (A[i + 1][j] - A[i][j]) / h : 0
  }
  for (let j = 0; j < m; j++)
    for (let i = 0; i < n; i++) {
      const hasL = i > 0 && T[i] - T[i - 1] > 1e-6,
        hasR = i < n - 1 && T[i + 1] - T[i] > 1e-6,
        a = hasL ? s(i - 1, j) : 0,
        b = hasR ? s(i, j) : 0
      if (keys[i][2] === 'c') {
        L[i][j] = a * 1.6
        R[i][j] = b * 1.6
        continue
      }
      if (!hasL || !hasR || a * b <= 0) continue
      const h0 = T[i] - T[i - 1],
        h1 = T[i + 1] - T[i],
        w1 = 2 * h1 + h0,
        w2 = h1 + 2 * h0,
        d = (w1 + w2) / (w1 / a + w2 / b)
      L[i][j] = R[i][j] = d
    }
  return (t) => {
    let i = 0
    if (t <= T[0]) i = 0
    else {
      while (i < n - 2 && t >= T[i + 1]) i++
    }
    const h = T[i + 1] - T[i]
    let u = h > 1e-6 ? clamp((t - T[i]) / h) : 1
    const o = []
    for (let j = 0; j < m; j++) {
      const a = A[i][j],
        b = A[i + 1][j],
        p = R[i][j] * h,
        q = L[i + 1][j] * h
      o.push((2 * u * u * u - 3 * u * u + 1) * a + (u * u * u - 2 * u * u + u) * p + (-2 * u * u * u + 3 * u * u) * b + (u * u * u - u * u) * q)
    }
    return single ? o[0] : o
  }
}
export class Spring {
  constructor(w, z, x = 0) {
    this.w = w
    this.z = z
    this.x = x
    this.v = 0
  }
  step(target, dt, push = 0) {
    const a = this.w * this.w * (target - this.x) - 2 * this.z * this.w * this.v + push
    this.v += a * dt
    this.x += this.v * dt
    return this.x
  }
}
export const Rx = (a) => new THREE.Matrix4().makeRotationX(a),
  Ry = (a) => new THREE.Matrix4().makeRotationY(a),
  Rz = (a) => new THREE.Matrix4().makeRotationZ(a),
  Tr = (v) => new THREE.Matrix4().makeTranslation(v.x, v.y, v.z)
export const mul = (...m) => m.reduce((a, b) => a.clone().multiply(b))
// лапа из двух звеньев: d — от бедра до ступни в осях корпуса; back — середина уходит назад (перед) или вперёд (зад)
export function leg(d, a, b, back) {
  const h = -d.y,
    e = clamp(1 - Math.abs(h) / 2.2),
    splay = Math.atan((d.x * h) / (h * h + 1.8 * e * e + 1e-6)),
    y = -d.x * Math.sin(splay) + d.y * Math.cos(splay),
    z = d.z
  const L0 = Math.hypot(y, z),
    L = clamp(L0, Math.abs(a - b) + 0.25, a + b - 0.01),
    phi = Math.atan2(-z, -y)
  const al = Math.acos(clamp((a * a + L * L - b * b) / (2 * a * L), -1, 1)),
    be = Math.acos(clamp((b * b + L * L - a * a) / (2 * b * L), -1, 1)),
    s = back ? 1 : -1
  const t1 = phi + s * al,
    t2 = phi - s * be
  return { upper: mul(Rz(splay), Rx(t1)), lower: Rx(t2 - t1), miss: L0 - (a + b) }
}
