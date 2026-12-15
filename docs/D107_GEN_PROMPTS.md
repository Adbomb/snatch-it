# D107 — промпты генератора кубического листа (дизайнер 2026-12-15)

Метод — D107_REFS §16, рецепт модели — CREATURE_QUALITY «Кубический лист — рецепт мамонта». Здесь шаблон промпта
генератора картинок, по которому получился лист мамонта (`assets/concepts/refs_d107/set9_mammoth_voxel.jpg`), и
6 промптов пачки 1. **Когда генерировать — решает владелец.** Готовый лист кладётся в
`assets/concepts/refs_d107/<вид>_voxel.jpg` (не в git) и идёт по §16: скелет замером, потом модель.

Правила шаблона:
- текст промпта — английский;
- монстр рождается из пейзажа своей зоны (DESIGN D109): поле `{ZONE}` — пейзаж каньона зоны из таблицы «Пейзажи
  зон» ниже; названий биомов в промпте нет — в игре нет свалки, барахолки и метро;
- образец стиля — лист мамонта (приложить картинкой, брать только стиль);
- один зверь на лист;
- глаза D108: маленький светящийся миндаль без белка, щель-зрачок, тёмная глазница под тяжёлой бровью-блоком, рта нет;
- основной цвет тела не золото: золото и латунь — только мелкая отделка;
- без плиты, подставки и земли под 3/4 (у мамонта ледяную плиту в модель не брали).

## Шаблон

Подставить поля в `{…}`; строки без полей не менять.

```text
STYLE REFERENCE: use the attached image (the ice mammoth turnaround sheet) for style only — the same sheet layout,
the same cubic block language, the same rendering and lighting. Do not copy the mammoth itself.

A 16:9 character turnaround reference sheet of ONE fantasy creature born of {ZONE — the zone landscape from the table}:
{WHO — name and one line of what it is}.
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
Born of the landscape: its colours, materials and signature grow out of {ZONE}, so it clearly lives there; draw the
creature only, not the landscape.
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
- WHO: `Solar Scarab Beast — a sacred scarab beetle that came alive from an ancient Egyptian amulet brooch`
- BODY: `true beetle anatomy: a wide flat body, a smooth domed shell of wing cases, six thin jointed legs, the front pair are digging legs with saw teeth along the edge; the head is a wide flat shovel-shaped shield with a toothed front edge (the teeth read as sun rays); small mandibles at the sides under the shield; no animal or monkey muzzle`
- COLOURS: `copper and warm bronze body; the wing cases are amulet enamel — lapis-blue and carnelian-red panels in thin gold cloisonné frames, a gold engraved wing pattern along the centre seam`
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
Голова — восковой череп-свеча (владелец 2026-12-14: «там череп должен быть»; D107_REFS §14). В §13 стоит «не
череп», поэтому череп здесь записан исключением из §13. Если дизайнер имел в виду наоборот — убрать череп, взять
строку «HEAD без черепа».
- ZONE: строка «9 осень» таблицы «Пейзажи зон» (предложение §17)
- WHO: `Candle-Wax Beast — a beast that came alive from the melted candles of an old candelabra`
- BODY: `a heap of living wax, like a wax golem: a sagging, melting silhouette, wax drips hanging from the chin, belly and elbows, the feet spreading into small puddles of wax; front legs with real elbow and wrist joints`
- COLOURS: `warm ivory and cream wax with honey-coloured shading; a few faded red and cream candles`
- SIGNATURE: `candles growing out of its back and shoulders, burning with soft magical flames, and a wick tuft with a small flame on top of the head`
- EYE COLOUR: `warm amber, like candle flame`
- FACE EXTRA (заменяет строку «No mouth…» шаблона): `Exception for this creature: the head is a cartoon wax skull-candle — rounded and friendly, a heart-shaped nose hole, a row of square teeth (no fangs) glowing softly from inside, the glowing eyes deep in the eye sockets under a heavy wax brow. Cute and spooky, not scary.`
- HEAD без черепа (запасная строка): `the head is a beast's head made of melted wax, with a heavy wax brow and no mouth`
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
- ZONE: строка «6 пляж» таблицы «Пейзажи зон» (предложение §17)
- WHO: `Cloud-Whale — a whale that swims through the sky`
- BODY: `a huge, smooth whale: streamlined body, very large pectoral fins like wings, a broad tail fluke; it floats, so the ground line is under its belly with a small gap`
- COLOURS: `soft grey-teal body (#99B4BD), pale belly; old paper pages in warm off-white (#D8D9CD)`
- SIGNATURE: `a small cloud island on its back with a stack of old book pages, a warm glowing lantern hanging from a fishing-rod lure over its head, cloud curls trailing from the fin tips and the tail, soft glowing turquoise stripes along the throat`
- EYE COLOUR: `turquoise`
- FACE EXTRA: `no visible mouth line`
- POSE: `gliding, head slightly up, fins spread`
- Облака под китом нет: пыль — частицами в игре (§12).
