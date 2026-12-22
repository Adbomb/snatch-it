# D107 — промпты генератора кубического листа (дизайнер 2026-12-15)

Метод — D107_REFS §16, рецепт модели — CREATURE_QUALITY «Кубический лист — рецепт мамонта». Здесь шаблон промпта
генератора картинок, по которому получился лист мамонта (`assets/concepts/refs_d107/set9_mammoth_voxel.jpg`), и
6 промптов пачки 1, 6 промптов зоны 1 и 2 промпта зверей с листа владельца (у зоны 1 и этих двух — готовые
промпты целиком). **Когда генерировать — решает владелец.** Готовый лист кладётся в
`assets/concepts/refs_d107/<вид>_voxel.jpg` (не в git) и идёт по §16: скелет замером, потом модель.

Правила шаблона:
- текст промпта — английский;
- монстр рождается из пейзажа своей зоны (DESIGN D109): поле `{ZONE}` — пейзаж каньона зоны из таблицы «Пейзажи
  зон» ниже; названий биомов в промпте нет — в игре нет свалки, барахолки и метро;
- образец стиля — лист мамонта (приложить картинкой, брать только стиль);
- один зверь на лист;
- глаза в промпте: маленький светящийся миндаль без белка, щель-зрачок, тёмная глазница под тяжёлой бровью-блоком, рта нет —
  это просьба к генератору; модель делается, как вышло на листе (D108 п. 2, владелец, 2026-12-22): с белком — с белком, есть пасть — с пастью;
- основной цвет тела не золото: золото и латунь — только мелкая отделка;
- без плиты, подставки и земли под 3/4 (у мамонта ледяную плиту в модель не брали).

## Шаблон

Подставить поля в `{…}`; строки без полей не менять.

```text
STYLE REFERENCE: use the attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout,
the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

A 16:9 character turnaround reference sheet of ONE fantasy creature: {WHO — name and one line of what it is}.
It is born of {ZONE — the zone landscape from the table}.
Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line:
front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.
Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the
creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks,
stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient
occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: {BODY — the base animal's real anatomy, legs, neck, tail}.
Colours: {COLOURS — main body colour first, then pattern and accents}. The main body colour is NOT gold; gold or
brass only on small trims.
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there;
draw the creature only, not the landscape.
Signature, big and readable from far away in every view: {SIGNATURE — the one fantasy feature, glowing if magical}.
Face: small glowing almond-shaped eyes in {EYE COLOUR}, no eye whites, vertical slit pupil, set in a dark eye socket
under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No mouth, no lips, no
tongue, no smile, no fangs, no big cartoon eyes. {FACE EXTRA — or leave empty}
Pose: {POSE}. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no
gore, no nudity, no weapons.
```

Суровое лицо (Эпический, Легендарный) генерировать не нужно — модель делает его кодом глаза (`D107_MOOD=stern`). Если
нужен лист с суровым лицом, строку `Face` заменить:

```text
Face: … the same glowing almond eyes, narrower, with the heavy brow block angled down toward the nose like a
hunter's frown; stern but not scary. No mouth.
```

## Пейзажи зон — поле ZONE

Пейзаж — по каньону зоны в игре (`Config/ZoneAtmosphere`, `World/CanyonThemes`, `World/CanyonZones`); раскладка видов
по зонам — D107_REFS §17. Пример: «a creature born of a sakura canyon…».

| Зона | ZONE |
|---|---|
| 1 зелёный лес | `a sunny green forest canyon: blue sky, soft blue haze, round disc-shaped trees, flowering bushes, small glowing light orbs drifting in the air` |
| 2 пустыня | `a sunny desert canyon: warm sandy haze, orange mesas, saguaro cacti, warm orange rocks` |
| 3 сакура | `a sakura canyon: deep blue sky, pink blossom trees like clouds, little pagodas and lanterns, falling pink petals` |
| 4 ночной грибной | `a mushroom canyon at night: blue-violet sky, thick violet fog, giant mushrooms, fireflies` |
| 5 конфетный каньон | `a candy canyon: pink-lilac haze, walls of pink icing, lollipops, candy canes, cupcakes, jelly sweets and sugar trees, falling sprinkles` |
| 6 пляж | `a sunny beach canyon: clear blue sky, warm sand, palm trees, seashells, white sparkles hanging in the air` |
| 7 подсолнухи | `a sunflower canyon: deep blue sky, big bright clouds, giant sunflowers, round ball-shaped trees, drifting petals, soft lilac haze` |
| 8 кристальная ночь | `a crystal canyon at night: dark navy walls, violet ground, lilac clouds, tall glowing crystals` |
| 9 осень | `an autumn canyon: blue sky, rusty-orange haze, round orange and red trees, pumpkins, falling leaves` |
| 10 тёмный мох | `a dark moss canyon: thick green-teal haze, no sun, moss-covered cubes, shells, small square glowing fireflies` |
| 11 коралловый риф | `a coral reef canyon: clear blue sky, mint-topped walls, branching and finger corals, palm trees, seashells, pale blue floating orbs` |
| 12 кристальная глубина | `a deep crystal cave: no sun, deep blue walls fading into turquoise haze, glowing domes, mushrooms on stems, fireflies` |

## Пачка 1 — 6 промптов (образы D107_REFS §13, лицо D108, зона — §17)

Каждый промпт — шаблон выше с полями ниже: вставить поля в шаблон и отправить вместе с листом мамонта как образцом
стиля.

### #06 Солнечный скарабей (Solar Scarab Beast)
- ZONE: строка «2 пустыня» таблицы «Пейзажи зон» (предложение §17)
- WHO: `Solar Scarab Beast — a sacred sun beetle of the desert that rolls the sun across the sky, like in the Egyptian myth`
- BODY: `true beetle anatomy: a wide flat body, a smooth domed shell of wing cases, six thin jointed legs, the front pair are digging legs with saw teeth along the edge; the head is a wide flat shovel-shaped shield with a toothed front edge (the teeth read as sun rays); small mandibles at the sides under the shield; no animal or monkey muzzle`
- COLOURS: `copper and warm bronze body; the wing cases are a smooth deep lapis-blue dome with a copper sheen and a simple sun-ray pattern along the centre seam; no enamel panels, no jewellery frames, no engraving`
- SIGNATURE: `a crescent horn rising from the head shield that holds a big glowing amber-orange sun disc — "the beetle carries the sun"`
- EYE COLOUR: `amber`
- FACE EXTRA: `the small glowing eyes sit at the sides of the head under the shield edge`
- POSE: `standing proud on its six legs, head shield raised so the sun disc is high`

### #28 Геодовый василиск (Prismatic Geode Basilisk)
- ZONE: строка «12 кристальная глубина» таблицы «Пейзажи зон» (предложение §17)
- WHO: `Prismatic Geode Basilisk — the little king of lizards, carved from dark geode stone`
- BODY: `a low, heavy, powerful lizard: wide chest, strong bowed legs with claws, a wedge-shaped head, a long snake-like tail that is thick at the root`
- COLOURS: `dark geode stone with cracks; glowing crystals and turquoise veins shine from inside the cracks`
- SIGNATURE: `a crown of prismatic crystals on the head that continues as a dense crystal druse crest along the spine, tallest over the shoulders`
- EYE COLOUR: `turquoise`
- FACE EXTRA: `the eyes sit in the head under heavy stone brow ridges, not on top of the head like a frog's; the jaw is closed with no teeth showing`
- POSE: `a low walking stride, head raised, the tail curving behind`

### #20 Восковой зверь (Candle-Wax Beast)
Голова — восковой череп-свеча: исключение владельца 2026-12-14 (DESIGN D108, D107_REFS §13), дизайнер подтвердил
2026-12-15. Канделябра нет (D109).
- ZONE: строка «9 осень» таблицы «Пейзажи зон» (предложение §17)
- WHO: `Candle-Wax Beast — a beast of living, melting candle wax, with candles growing from its back`
- BODY: `a heap of living wax, like a wax golem: a sagging, melting silhouette, wax drips hanging from the chin, belly and elbows, the feet spreading into small puddles of wax; front legs with real elbow and wrist joints`
- COLOURS: `warm ivory and cream wax with honey-coloured shading; a few faded red and cream candles`
- SIGNATURE: `candles growing out of its back and shoulders, burning with soft magical flames, and a wick tuft with a small flame on top of the head`
- EYE COLOUR: `warm amber, like candle flame`
- FACE EXTRA (заменяет строку «No mouth…» шаблона): `Exception for this creature: the head is a cartoon wax skull-candle — rounded and friendly, a heart-shaped nose hole, a row of square teeth (no fangs) glowing softly from inside, the glowing eyes deep in the eye sockets under a heavy wax brow. Cute and spooky, not scary.`
- POSE: `hunched, heavy, head slightly forward but eyes looking up`

### #30 Небесный облачный олень (Celestial Cloud-Stag)
- ZONE: строка «7 подсолнухи» таблицы «Пейзажи зон» (предложение §17)
- WHO: `Celestial Cloud-Stag — a magical stag that walks on clouds`
- BODY: `a slender, majestic deer: long thin legs, a high neck, a small head`
- COLOURS: `soft periwinkle-blue body (#6F89B9) with deeper blue-violet shading (#4E5682), plain with no star pattern on the body; the mane is pale blue and white`
- SIGNATURE: `huge chandelier antlers almost the size of the body made of glowing pale-lilac and ice crystal, brass only on the small joints and rosettes, glowing crystal drops hanging from the tines; white fluffy clouds around each hoof; a glowing aurora mane fading from turquoise to lilac along the neck; a glowing nebula tail with sparks inside; a glowing crescent moon on the forehead`
- EYE COLOUR: `pale turquoise`
- FACE EXTRA: `(empty)`
- POSE: `proud, head raised high, one front leg slightly lifted`

### #29 Горгулья-сова (Nightmare Owl-Panther)
- ZONE: строка «10 тёмный мох» таблицы «Пейзажи зон» (предложение §17)
- WHO: `Owl-Panther Gargoyle — a carved stone night guardian of old rooftops`
- BODY: `a panther's body with bat-like membrane wings and an owl's head: sitting on its hind legs, front paws gripping the edge of a short stone cornice block (the cornice is part of the creature model), chest forward, wings half-open up and back like a cloak, head forward`
- COLOURS: `carved slate-violet stone with chipped edges and dark masonry seams; the wing membranes are dusty raspberry, not red`
- SIGNATURE: `the gargoyle silhouette: an owl facial disc carved into the stone, ear tufts as small stone horns, a hooked beak, a tail ending in a spear tip`
- EYE COLOUR: `yellow`
- FACE EXTRA: `the hooked beak is part of the owl head, closed; no mouth otherwise`
- POSE: `perched gargoyle pose on the cornice, wings half-open`

### #11 Небесный кит (Cloud-Whale)
Как на исходном референсе: облако на спине и фонарь на удочке; без пыли и страниц (D109, дизайнер 2026-12-15).
- ZONE: строка «8 кристальная ночь» таблицы «Пейзажи зон» (дизайнер 2026-12-15)
- WHO: `Cloud-Whale — a whale that swims through the night sky`
- BODY: `a huge, smooth whale: streamlined body, very large pectoral fins like wings, a broad tail fluke; it floats, so the ground line is under its belly with a small gap`
- COLOURS: `soft grey-teal body (#99B4BD), pale belly, a soft white cloud`
- SIGNATURE: `a soft white cloud resting on its back, a warm glowing lantern hanging from a fishing-rod lure over its head that lights the dark, cloud curls trailing from the fin tips and the tail, soft glowing turquoise stripes along the throat`
- EYE COLOUR: `turquoise`
- FACE EXTRA: `no visible mouth line`
- POSE: `gliding, head slightly up, fins spread`
- Облака под китом нет; пыли и страниц нет.

## Зона 1 «зелёный лес» — 6 промптов (образы D107_REFS §17, лицо D108)

Шесть типов тела по docs/ANATOMY.md. **Прикладывать к каждому — одну картинку: лист мамонта**
`assets/concepts/refs_d107/set9_mammoth_voxel.jpg` (образец стиля). Ниже у каждого — поля и **готовый промпт
целиком** (копировать блок `text` как есть). У всех ZONE — строка «1 зелёный лес» таблицы «Пейзажи зон», и в каждом
после строки Colours — строка контраста (дизайнер 2026-12-15):

```text
The main body color must stand out against green grass and chocolate-brown rock (no camouflage).
```

### Дискорог (Canopy Jackalope) — четвероногий
- WHO: `Canopy Jackalope — the horned hare of fairy tales, whose antlers are two little forest trees`
- BODY: `a sturdy hare: long powerful hind legs with the heel high, shorter front legs, a round body, long upright ears, a short fluffy tail`
- COLOURS: `creamy white fur with warm peach-sand ears, cheeks and paw tips and a pure white belly; the tree crowns are fresh leaf green (#2A9006, #248205) on dark brown trunks (#240300)`
- SIGNATURE: `two antlers that are small trees — dark branching trunks carrying 2–3 tiers of flat round disc-shaped leaf crowns, like stacked green plates; small glowing warm-white orbs hang in the crowns like fruit`
- EYE COLOUR: `warm green`
- FACE EXTRA: `(empty)`
- POSE: `alert, sitting up on its hind legs with the front paws down, ears up, antlers high`

Готовый промпт:

```text
STYLE REFERENCE: use the attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout, the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

A 16:9 character turnaround reference sheet of ONE fantasy creature: Canopy Jackalope — the horned hare of fairy tales, whose antlers are two little forest trees. It is born of a sunny green forest canyon: blue sky, soft blue haze, round disc-shaped trees, flowering bushes, small glowing light orbs drifting in the air.

Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line: front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.

Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks, stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: a sturdy hare: long powerful hind legs with the heel high, shorter front legs, a round body, long upright ears, a short fluffy tail.
Colours: creamy white fur with warm peach-sand ears, cheeks and paw tips and a pure white belly; the tree crowns are fresh leaf green (#2A9006, #248205) on dark brown trunks (#240300). The main body colour is NOT gold; gold or brass only on small trims.
The main body color must stand out against green grass and chocolate-brown rock (no camouflage).
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there; draw the creature only, not the landscape.
Signature, big and readable from far away in every view: two antlers that are small trees — dark branching trunks carrying 2–3 tiers of flat round disc-shaped leaf crowns, like stacked green plates; small glowing warm-white orbs hang in the crowns like fruit.
Face: small glowing almond-shaped eyes in warm green, no eye whites, vertical slit pupil, set in a dark eye socket under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No mouth, no lips, no tongue, no smile, no fangs, no big cartoon eyes.
Pose: alert, sitting up on its hind legs with the front paws down, ears up, antlers high. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no gore, no nudity, no weapons.
```

### Цветохвост (Bloomtail Peafowl) — птица
- WHO: `Bloomtail Peafowl — a fairy-tale peacock, a cousin of the firebird`
- BODY: `a plump ground bird like a peacock: strong legs with three forward toes and one back toe, a short neck, a small head with a crest, folded wings; a huge tail fan raised behind it`
- COLOURS: `bright peacock-blue body with a turquoise neck and a white chest; the tail fan is leafy green (#178100) dotted with raspberry-pink flowers (#B73A69)`
- SIGNATURE: `the raised tail fan is a flowering bush — leaf-shaped feathers dotted with big raspberry flowers that glow softly, like a blooming hedge; the crest is a raspberry flower bud`
- EYE COLOUR: `golden-green`
- FACE EXTRA: `a short closed beak is part of the bird; no other mouth`
- POSE: `proud, chest out, tail fan fully open`

Готовый промпт:

```text
STYLE REFERENCE: use the attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout, the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

A 16:9 character turnaround reference sheet of ONE fantasy creature: Bloomtail Peafowl — a fairy-tale peacock, a cousin of the firebird. It is born of a sunny green forest canyon: blue sky, soft blue haze, round disc-shaped trees, flowering bushes, small glowing light orbs drifting in the air.

Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line: front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.

Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks, stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: a plump ground bird like a peacock: strong legs with three forward toes and one back toe, a short neck, a small head with a crest, folded wings; a huge tail fan raised behind it.
Colours: bright peacock-blue body with a turquoise neck and a white chest; the tail fan is leafy green (#178100) dotted with raspberry-pink flowers (#B73A69). The main body colour is NOT gold; gold or brass only on small trims.
The main body color must stand out against green grass and chocolate-brown rock (no camouflage).
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there; draw the creature only, not the landscape.
Signature, big and readable from far away in every view: the raised tail fan is a flowering bush — leaf-shaped feathers dotted with big raspberry flowers that glow softly, like a blooming hedge; the crest is a raspberry flower bud.
Face: small glowing almond-shaped eyes in golden-green, no eye whites, vertical slit pupil, set in a dark eye socket under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No mouth, no lips, no tongue, no smile, no fangs, no big cartoon eyes. a short closed beak is part of the bird; no other mouth
Pose: proud, chest out, tail fan fully open. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no gore, no nudity, no weapons.
```

### Ромашковая стрекоза (Daisywing Dragonfly) — насекомое
- WHO: `Daisywing Dragonfly — a giant fairy-forest dragonfly whose wings are daisy petals`
- BODY: `a chunky dragonfly: a large head, a strong thorax that carries six jointed legs (thigh up, knee above the body, shin down) and four wings, and a long segmented abdomen`
- COLOURS: `sky-blue body with white segment rims; the wings are white daisy petals with a pale yellow glow at the base; the thorax core glows warm yellow`
- SIGNATURE: `four long white wings shaped exactly like daisy petals around a glowing yellow thorax — seen from above the dragonfly reads as a big daisy flower; the long abdomen is a slender sky-blue stem with white segment joints`
- EYE COLOUR: `bright yellow`
- FACE EXTRA: `small glowing almond eyes, not big compound eyes; small mandibles are part of the insect`
- POSE: `perched standing on its six legs, wings spread flat and level`

Готовый промпт:

```text
STYLE REFERENCE: use the attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout, the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

A 16:9 character turnaround reference sheet of ONE fantasy creature: Daisywing Dragonfly — a giant fairy-forest dragonfly whose wings are daisy petals. It is born of a sunny green forest canyon: blue sky, soft blue haze, round disc-shaped trees, flowering bushes, small glowing light orbs drifting in the air.

Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line: front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.

Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks, stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: a chunky dragonfly: a large head, a strong thorax that carries six jointed legs (thigh up, knee above the body, shin down) and four wings, and a long segmented abdomen.
Colours: sky-blue body with white segment rims; the wings are white daisy petals with a pale yellow glow at the base; the thorax core glows warm yellow. The main body colour is NOT gold; gold or brass only on small trims.
The main body color must stand out against green grass and chocolate-brown rock (no camouflage).
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there; draw the creature only, not the landscape.
Signature, big and readable from far away in every view: four long white wings shaped exactly like daisy petals around a glowing yellow thorax — seen from above the dragonfly reads as a big daisy flower; the long abdomen is a slender sky-blue stem with white segment joints.
Face: small glowing almond-shaped eyes in bright yellow, no eye whites, vertical slit pupil, set in a dark eye socket under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No mouth, no lips, no tongue, no smile, no fangs, no big cartoon eyes. small glowing almond eyes, not big compound eyes; small mandibles are part of the insect
Pose: perched standing on its six legs, wings spread flat and level. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no gore, no nudity, no weapons.
```

### Кольчатый двуглав (Glowring Amphisbaena) — змей
- WHO: `Glowring Amphisbaena — the two-headed serpent of old bestiaries, with a head at each end of its body`
- BODY: `a thick legless serpent with a head at BOTH ends and no tail; the body waves in gentle S-curves in one plane; cross belly plates underneath; both heads are a little wider than the neck`
- COLOURS: `cool slate-blue stone scales with a pale cream belly; glowing turquoise ring patterns around the whole body; only a thin line of moss tufts along the spine as a small accent`
- SIGNATURE: `two heads, one at each end, looking in different directions; bright glowing turquoise rings and ring patterns around the body from head to head, and a light, softly glowing belly`
- EYE COLOUR: `turquoise`
- FACE EXTRA: `both heads have the same face; the jaws are closed`
- POSE: `coiled in a low S, both heads raised, one looking forward and one to the side`

Готовый промпт:

```text
STYLE REFERENCE: use the attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout, the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

A 16:9 character turnaround reference sheet of ONE fantasy creature: Glowring Amphisbaena — the two-headed serpent of old bestiaries, with a head at each end of its body. It is born of a sunny green forest canyon: blue sky, soft blue haze, round disc-shaped trees, flowering bushes, small glowing light orbs drifting in the air.

Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line: front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.

Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks, stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: a thick legless serpent with a head at BOTH ends and no tail; the body waves in gentle S-curves in one plane; cross belly plates underneath; both heads are a little wider than the neck.
Colours: cool slate-blue stone scales with a pale cream belly; glowing turquoise ring patterns around the whole body; only a thin line of moss tufts along the spine as a small accent. The main body colour is NOT gold; gold or brass only on small trims.
The main body color must stand out against green grass and chocolate-brown rock (no camouflage).
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there; draw the creature only, not the landscape.
Signature, big and readable from far away in every view: two heads, one at each end, looking in different directions; bright glowing turquoise rings and ring patterns around the body from head to head, and a light, softly glowing belly.
Face: small glowing almond-shaped eyes in turquoise, no eye whites, vertical slit pupil, set in a dark eye socket under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No mouth, no lips, no tongue, no smile, no fangs, no big cartoon eyes. both heads have the same face; the jaws are closed
Pose: coiled in a low S, both heads raised, one looking forward and one to the side. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no gore, no nudity, no weapons.
```

### Островоспин (Isleback Saur) — двуногий, тероподный ящер
- WHO: `Isleback Saur — a fairy-tale theropod dinosaur that carries tiny floating islands over its back`
- BODY: `a theropod dinosaur: the body held horizontal and balanced over the hips like a seesaw; two strong legs like big hind legs (thigh forward, heel high off the ground, three thick toes); a long heavy tail held straight out behind as a counterweight, almost in line with the back; short front legs with three claws that never touch the ground; a big blocky head on a short thick neck. Not an upright lizard-man: the body is never vertical`
- COLOURS: `warm terracotta-orange body with pale sand stripes across the back and a cream belly, not green; the islands have bright green grass tops (#1F8A05) and dark brown earth undersides with hanging roots`
- SIGNATURE: `instead of back plates, a row of small grassy floating islands hovers above its spine with a clear gap, each with hanging roots and a few white daisies, biggest over the hips`
- EYE COLOUR: `amber`
- FACE EXTRA: `the jaw is closed with no teeth showing`
- POSE: `a confident striding step, body level, tail straight out behind`

Готовый промпт:

```text
STYLE REFERENCE: use the attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout, the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

A 16:9 character turnaround reference sheet of ONE fantasy creature: Isleback Saur — a fairy-tale theropod dinosaur that carries tiny floating islands over its back. It is born of a sunny green forest canyon: blue sky, soft blue haze, round disc-shaped trees, flowering bushes, small glowing light orbs drifting in the air.

Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line: front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.

Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks, stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: a theropod dinosaur: the body held horizontal and balanced over the hips like a seesaw; two strong legs like big hind legs (thigh forward, heel high off the ground, three thick toes); a long heavy tail held straight out behind as a counterweight, almost in line with the back; short front legs with three claws that never touch the ground; a big blocky head on a short thick neck. Not an upright lizard-man: the body is never vertical.
Colours: warm terracotta-orange body with pale sand stripes across the back and a cream belly, not green; the islands have bright green grass tops (#1F8A05) and dark brown earth undersides with hanging roots. The main body colour is NOT gold; gold or brass only on small trims.
The main body color must stand out against green grass and chocolate-brown rock (no camouflage).
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there; draw the creature only, not the landscape.
Signature, big and readable from far away in every view: instead of back plates, a row of small grassy floating islands hovers above its spine with a clear gap, each with hanging roots and a few white daisies, biggest over the hips.
Face: small glowing almond-shaped eyes in amber, no eye whites, vertical slit pupil, set in a dark eye socket under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No mouth, no lips, no tongue, no smile, no fangs, no big cartoon eyes. the jaw is closed with no teeth showing
Pose: a confident striding step, body level, tail straight out behind. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no gore, no nudity, no weapons.
```

### Светошар (Glowpuff) — парящее
- WHO: `Glowpuff — a fugu puffer fish that floats through the forest air and glows like a lamp`
- BODY: `an inflated fugu puffer fish that still reads as a fish, not a ball: a plump rounded body covered with short thick cone spikes in neat rows, a clear head with the eyes on the sides, small pectoral fins behind the head, a dorsal fin and an anal fin near the back, and a short tail stalk with a vertical tail fin; it floats, so the ground line is under its belly with a small gap`
- COLOURS: `warm white body glowing from inside, a pale sky-blue back, warm yellow spikes and fins`
- SIGNATURE: `the spiky fugu body glows softly like the light orbs floating over the forest; spikes, fins and tail make a clear spiky fish silhouette; three small glowing orbs (its babies) float next to it`
- EYE COLOUR: `green`
- FACE EXTRA: `no mouth visible`
- POSE: `floating calmly, body slightly tilted nose down, fins spread`

Готовый промпт:

```text
STYLE REFERENCE: use the attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout, the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

A 16:9 character turnaround reference sheet of ONE fantasy creature: Glowpuff — a fugu puffer fish that floats through the forest air and glows like a lamp. It is born of a sunny green forest canyon: blue sky, soft blue haze, round disc-shaped trees, flowering bushes, small glowing light orbs drifting in the air.

Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line: front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.

Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks, stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: an inflated fugu puffer fish that still reads as a fish, not a ball: a plump rounded body covered with short thick cone spikes in neat rows, a clear head with the eyes on the sides, small pectoral fins behind the head, a dorsal fin and an anal fin near the back, and a short tail stalk with a vertical tail fin; it floats, so the ground line is under its belly with a small gap.
Colours: warm white body glowing from inside, a pale sky-blue back, warm yellow spikes and fins. The main body colour is NOT gold; gold or brass only on small trims.
The main body color must stand out against green grass and chocolate-brown rock (no camouflage).
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there; draw the creature only, not the landscape.
Signature, big and readable from far away in every view: the spiky fugu body glows softly like the light orbs floating over the forest; spikes, fins and tail make a clear spiky fish silhouette; three small glowing orbs (its babies) float next to it.
Face: small glowing almond-shaped eyes in green, no eye whites, vertical slit pupil, set in a dark eye socket under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No mouth, no lips, no tongue, no smile, no fangs, no big cartoon eyes. no mouth visible
Pose: floating calmly, body slightly tilted nose down, fins spread. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no gore, no nudity, no weapons.
```

## Звери с листа владельца — 2 промпта (D107_REFS §17)

**Прикладывать — две картинки по порядку:** первая — лист мамонта `assets/concepts/refs_d107/set9_mammoth_voxel.jpg`
(образец стиля), вторая — лист владельца с пятью монстрами (дизайн зверя — с него; дизайнер 2026-12-15). Поля ниже —
только то, что лист не задаёт, и запреты.

### Жаба с грибной шляпкой (Mushroom-Cap Toad) — зона 4
Шляпка светится и не красная в белый горошек — иначе персонаж Mario (CREATURE_QUALITY п. 18). Рот — линия пасти,
закрыта (часть зверя, D108).
- ZONE: строка «4 ночной грибной» таблицы «Пейзажи зон»
- WHO: `Mushroom-Cap Toad — a fat night toad that wears a glowing mushroom cap like a hat (design from the second image)`
- BODY: `as in the second image: a squat, heavy toad with a wide flat body, short strong front legs, big folded hind legs and wide flat feet`
- COLOURS: `as in the second image, but the cap must NOT be red with white polka dots — no red cap, no white dots, no spots`
- SIGNATURE: `the mushroom cap on its head glows softly from inside, brightest at the rim and the gills under it, like the glowing mushrooms of a night canyon`
- EYE COLOUR: `the eye colour from the second image`
- FACE EXTRA: `Exception for this creature: the wide toad mouth line is part of the animal — closed and calm.`
- POSE: `sitting low and proud, front legs straight, cap tilted a little back`

Готовый промпт:

```text
STYLE REFERENCE: use the FIRST attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout, the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

DESIGN REFERENCE: the SECOND attached image is a sheet of five monsters. Take only the toad with the mushroom cap from it — its anatomy, shapes, colours and features — and rebuild it in the style of the first image. Ignore the other monsters.

A 16:9 character turnaround reference sheet of ONE fantasy creature: Mushroom-Cap Toad — a fat night toad that wears a glowing mushroom cap like a hat (design from the second image). It is born of a mushroom canyon at night: blue-violet sky, thick violet fog, giant mushrooms, fireflies.

Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line: front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.

Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks, stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: as in the second image: a squat, heavy toad with a wide flat body, short strong front legs, big folded hind legs and wide flat feet.
Colours: as in the second image, but the cap must NOT be red with white polka dots — no red cap, no white dots, no spots. The main body colour is NOT gold; gold or brass only on small trims.
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there; draw the creature only, not the landscape.
Signature, big and readable from far away in every view: the mushroom cap on its head glows softly from inside, brightest at the rim and the gills under it, like the glowing mushrooms of a night canyon.
Face: small glowing almond-shaped eyes in the eye colour from the second image, no eye whites, vertical slit pupil, set in a dark eye socket under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No lips, no tongue, no smile, no fangs, no big cartoon eyes. Exception for this creature: the wide toad mouth line is part of the animal — closed and calm.
Pose: sitting low and proud, front legs straight, cap tilted a little back. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no gore, no nudity, no weapons.
```

### Коралловый дракон (Coral Dragon) — зона 11
Пасть закрыта (D108).
- ZONE: строка «11 коралловый риф» таблицы «Пейзажи зон»
- WHO: `Coral Dragon — a reef dragon grown from living coral (design from the second image)`
- BODY: `as in the second image: a dragon with four strong legs, a deep chest, a long neck and tail and two wings`
- COLOURS: `as in the second image`
- SIGNATURE: `the coral horns, crest and wings from the second image, with softly glowing details`
- EYE COLOUR: `the eye colour from the second image`
- FACE EXTRA: `the mouth is closed, no teeth or fangs showing`
- POSE: `standing proud on four legs, head high, wings half-open`

Готовый промпт:

```text
STYLE REFERENCE: use the FIRST attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout, the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

DESIGN REFERENCE: the SECOND attached image is a sheet of five monsters. Take only the coral dragon from it — its anatomy, shapes, colours and features — and rebuild it in the style of the first image. Ignore the other monsters.

A 16:9 character turnaround reference sheet of ONE fantasy creature: Coral Dragon — a reef dragon grown from living coral (design from the second image). It is born of a coral reef canyon: clear blue sky, mint-topped walls, branching and finger corals, palm trees, seashells, pale blue floating orbs.

Four views in one row, the same model in the same pose at the same scale, all standing on one shared ground line: front view, side view (facing left), back view, and a three-quarter view from the front-left and slightly above.

Background: dark navy blueprint grid, thin dashed horizontal guide lines at the ground, mid-body and top of the creature, a small pale-blue scale cube next to the back view. No text, no labels, no numbers, no logo, no watermark.

Style: chunky cubic stylized 3D, like a premium Roblox voxel-art model: built from large clean bevelled blocks, stepped edges only where they shape the silhouette, crisp light edges, soft studio light and gentle ambient occlusion. Not pixel noise, not a smooth sculpt, not realistic, not plush.

Anatomy: as in the second image: a dragon with four strong legs, a deep chest, a long neck and tail and two wings.
Colours: as in the second image. The main body colour is NOT gold; gold or brass only on small trims.
Born of the landscape: its colours, materials and signature grow out of this landscape, so it clearly lives there; draw the creature only, not the landscape.
Signature, big and readable from far away in every view: the coral horns, crest and wings from the second image, with softly glowing details.
Face: small glowing almond-shaped eyes in the eye colour from the second image, no eye whites, vertical slit pupil, set in a dark eye socket under a heavy block-shaped brow ridge; calm, confident expression with the brow almost level. No mouth, no lips, no tongue, no smile, no fangs, no big cartoon eyes. the mouth is closed, no teeth or fangs showing
Pose: standing proud on four legs, head high, wings half-open. The same pose in all four views.

No base, no plinth, no ice or rock plate, no terrain, no props, no second creature. Family-friendly: no blood, no gore, no nudity, no weapons.
```

## Образ уровня босса — Цветущий кирин (первый образец восстановленного метода, 2026-12-17)

Аудит `2026-12-17_1800_audit_bossy_vs_d107`: боссы строились по законченной иллюстрации персонажа (референс Сфинкса
`assets/concepts/boss4/reference.png`), а не по кубическому листу. Этот промпт даёт такую иллюстрацию для кирина.
- **Стиль** — только от референса Сфинкса (приложить картинкой).
- **Лицо** — боссов: владелец 2026-12-17 «да, с лицом боссов» вместо D108.
- **Голова — драконья.** Владелец: морда фу-дога читается собакой, v5 — лошадкой.
- **Генерирует владелец.** Готовую картинку положить в `assets/concepts/refs_d107/z3_kirin_boss_ref.png` (не в git).

```text
STYLE REFERENCE: use the attached image (a blocky sphinx-lion boss character) for style only — the same chunky
stylized blocky 3D look, the same crisp bevelled block edges, painted texture with subtle square block pattern, warm
soft studio lighting, saturated clean colours, gold-and-turquoise ornament language. Do not copy the sphinx itself.

A single character illustration, full body, three-quarter view from the front-left and slightly above, the creature
centred and filling most of the frame, on a plain soft light-violet background (no scenery, no ground slab, no text,
no logo, no watermark).

Character: the Blossom Kirin — a proud, smug guardian spirit of a sakura temple, a mythical dragon-horse (Chinese
qilin), clearly NOT a dog, NOT a lion and NOT a pony. Personality: self-important and a little cheeky, like a vain
temple guardian who knows he is beautiful.

Anatomy: a DRAGON head — a long flat dragon snout with flared nostrils at the tip, a slightly open mouth showing two
small fangs, a short pointed goatee under the chin, swept-back pointed ears; one thick glowing turquoise horn that
curves backwards from the forehead; big expressive cartoon eyes with white sclera, bright golden iris, dark pupil, one
white glint, heavy half-lidded upper lids and thick dark eyebrows — a smug, confident look. The head is big
(about one third of the body height). Body of a strong deer-horse: deep chest, tucked waist, compact rump; jade-green
dragon scales in large stepped rows on the back and shoulders, a cream belly. Four slender but strong deer legs with
clear joints (elbow, wrist, knee, hock bent backwards) ending in split cloven hooves; small flame-like sakura tufts at
the elbows and fetlocks. A long dragon tail ending in a big sakura-pink flame-shaped tuft. The mane is made of large
sakura-pink and coral flame-shaped locks flowing back from the head down the neck.

Pose: standing proudly, head raised, one front hoof lifted, tail curving up.
Costume (2–3 pieces, like the sphinx's regalia): a gold collar with turquoise inlays and an octagonal medallion with a
glowing turquoise gem on the chest; a gold crown ring at the base of the horn; gold cuffs with turquoise stones above
the hooves.
Colours: jade green body with darker emerald scales, cream belly and snout underside, sakura pink and coral mane and
tail flame, gold ornaments, glowing turquoise horn and gems. Main body colour is NOT gold.
Must not resemble any existing franchise character (Monster Hunter, My Little Pony, Pokémon, Digimon).
```
