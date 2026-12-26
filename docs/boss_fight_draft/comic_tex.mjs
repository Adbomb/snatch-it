// Текстуры пса для комикса → comic_tex/*.png (по две на рисунок: тело и голова). Запуск: node comic_tex.mjs
// Тот же рисованный шейдер, что и в fx_komiks.js, но вершины разложены по развёртке: свет, штриховка и линии тушью
// запекаются в картинку в позе середины рисунка. Развёртка пса без наложений, поэтому у каждой грани своё место.
import fs from 'fs'
import { execFileSync } from 'child_process'
import { Tof } from './tempo.js'
import { openScene } from './page.mjs'
const AT = [
  ['1_zamah', Tof(11.17)],
  ['2_kasanie', Tof(11.3) + 0.25],
  ['3_otdacha', Tof(11.335) + 0.75],
]
const { page, close } = await openScene(640)
fs.mkdirSync('comic_tex', { recursive: true })
for (const [name, T] of AT) {
  const png = await page.evaluate(
    ([T, Z]) => {
      const { ren, sc, THREE, dogG } = G,
        real = ren.render,
        out = {}
      ren.render = (scene, cam) => {
        // рисунок уже подставил псу рисованные материалы — забрать их и напечатать развёртку
        if (!out.body && dogG.Torso.visible && dogG.Torso.children[0].material.isShaderMaterial) {
          const s = new THREE.Scene(),
            size = ren.getSize(new THREE.Vector2()),
            by = { Boss1_DogBody: [], Boss1_DogHead: [] }
          for (const n in dogG) {
            const m = dogG[n].children[0],
              mat = m.material.clone()
            mat.uniforms = m.material.uniforms
            mat.vertexShader = mat.vertexShader.replace('gl_Position=projectionMatrix*viewMatrix*q;', 'gl_Position=vec4(uv*2.-1.,0.,1.);')
            mat.side = THREE.DoubleSide
            mat.depthTest = false
            const q = new THREE.Mesh(m.geometry, mat)
            q.matrixAutoUpdate = false
            q.matrix.copy(dogG[n].matrix)
            q.frustumCulled = false
            s.add(q)
            by[m.material.uniforms.m.value.image.src.includes('Head') ? 'Boss1_DogHead' : 'Boss1_DogBody'].push(q)
          }
          ren.setSize(Z, Z, false)
          for (const k in by) {
            s.children.forEach((q) => (q.visible = by[k].includes(q)))
            real.call(ren, s, cam)
            const c = document.createElement('canvas')
            c.width = c.height = Z
            c.getContext('2d').drawImage(ren.domElement, 0, 0)
            out[k] = c.toDataURL('image/png')
          }
          out.body = true
          ren.setSize(size.x, size.y, false)
        }
        return real.call(ren, scene, cam)
      }
      draw(T)
      ren.render = real
      return out
    },
    [T, 2048],
  )
  for (const k of ['Boss1_DogBody', 'Boss1_DogHead']) fs.writeFileSync(`comic_tex/_${k}_${name}.png`, Buffer.from(png[k].split(',')[1], 'base64'))
}
await close()
execFileSync('../p22/pachka2/venv/bin/python', ['comic_tex.py'], { stdio: 'inherit' })
