# D107 — промпты генератора кубического листа (дизайнер 2026-12-15)

Метод — D107_REFS §16, рецепт модели — CREATURE_QUALITY «Кубический лист — рецепт мамонта». Здесь шаблон промпта
генератора картинок, по которому получился лист мамонта (`assets/concepts/refs_d107/set9_mammoth_voxel.jpg`), и
6 промптов пачки 1, 6 промптов зоны 1 и 2 промпта зверей с листа владельца. **Когда генерировать — решает владелец.** Готовый лист кладётся в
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

Шесть типов тела по docs/ANATOMY.md. У всех ZONE — строка «1 зелёный лес» таблицы «Пейзажи зон».

### Дискорог (Canopy Jackalope) — четвероногий
- WHO: `Canopy Jackalope — the horned hare of fairy tales, whose antlers are two little forest trees`
- BODY: `a sturdy hare: long powerful hind legs with the heel high, shorter front legs, a round body, long upright ears, a short fluffy tail`
- COLOURS: `warm sandy-brown fur with a cream belly and lighter cheeks; the tree crowns are fresh leaf green (#2A9006, #248205) on dark brown trunks (#240300)`
- SIGNATURE: `two antlers that are small trees — dark branching trunks carrying 2–3 tiers of flat round disc-shaped leaf crowns, like stacked green plates; small glowing warm-white orbs hang in the crowns like fruit`
- EYE COLOUR: `warm green`
- FACE EXTRA: `(empty)`
- POSE: `alert, sitting up on its hind legs with the front paws down, ears up, antlers high`

### Цветохвост (Bloomtail Peafowl) — птица
- WHO: `Bloomtail Peafowl — a fairy-tale peacock, a cousin of the firebird`
- BODY: `a plump ground bird like a peacock: strong legs with three forward toes and one back toe, a short neck, a small head with a crest, folded wings; a huge tail fan raised behind it`
- COLOURS: `emerald-green body with a sky-blue chest; the tail fan is leafy green (#178100) with raspberry-pink flowers (#B73A69); the main colour is not gold`
- SIGNATURE: `the raised tail fan is a flowering bush — leaf-shaped feathers dotted with big raspberry flowers that glow softly, like a blooming hedge; the crest is a raspberry flower bud`
- EYE COLOUR: `golden-green`
- FACE EXTRA: `a short closed beak is part of the bird; no other mouth`
- POSE: `proud, chest out, tail fan fully open`

### Ромашковая стрекоза (Daisywing Dragonfly) — насекомое
- WHO: `Daisywing Dragonfly — a giant fairy-forest dragonfly whose wings are daisy petals`
- BODY: `a chunky dragonfly: a large head, a strong thorax that carries six jointed legs (thigh up, knee above the body, shin down) and four wings, and a long segmented abdomen`
- COLOURS: `leaf-green body (#2A9006) with lighter segment rims; the wings are white daisy petals (#B7BDB5 shading) with a pale yellow glow at the base; the thorax core is warm yellow`
- SIGNATURE: `four long white wings shaped exactly like daisy petals around a glowing yellow thorax — seen from above the dragonfly reads as a big daisy flower; the long abdomen is a green flower stem with segment joints`
- EYE COLOUR: `bright yellow`
- FACE EXTRA: `small glowing almond eyes, not big compound eyes; small mandibles are part of the insect`
- POSE: `perched standing on its six legs, wings spread flat and level`

### Мшистый двуглав (Mossback Amphisbaena) — змей
- WHO: `Mossback Amphisbaena — the two-headed serpent of old bestiaries, with a head at each end of its body`
- BODY: `a thick legless serpent with a head at BOTH ends and no tail; the body waves in gentle S-curves in one plane; cross belly plates underneath; both heads are a little wider than the neck`
- COLOURS: `dark chocolate-brown stone scales (#471C01, #2A0B00) with a bright moss-green cap along the back (#1F8A05, lit #34A709) and moss drips down the sides; cream belly plates`
- SIGNATURE: `two heads, one at each end, looking in different directions; a thick moss cap with stepped drips covering the whole back, like the top of the canyon walls`
- EYE COLOUR: `lime green`
- FACE EXTRA: `both heads have the same face; the jaws are closed`
- POSE: `coiled in a low S, both heads raised, one looking forward and one to the side`

### Островоспин (Isleback Saur) — двуногий
- WHO: `Isleback Saur — a fairy-tale dinosaur on two legs that carries tiny floating islands over its back`
- BODY: `a bipedal dinosaur: two strong legs like big hind legs (heel high off the ground, three thick toes), the body held level, a long heavy tail as a counterweight, short strong arms with three claws, a big blocky head on a short thick neck`
- COLOURS: `warm clay-tan body with dark brown stripes (#471C01) across the back, cream belly; the islands have bright green grass tops (#1F8A05) and dark brown earth undersides with hanging roots`
- SIGNATURE: `instead of back plates, a row of small grassy floating islands hovers above its spine with a clear gap, each with hanging roots and a few white daisies, biggest over the hips`
- EYE COLOUR: `amber`
- FACE EXTRA: `the jaw is closed with no teeth showing`
- POSE: `a confident striding step, tail up behind`

### Светошар (Glowpuff) — парящее
- WHO: `Glowpuff — a puffer fish that floats through the forest air and glows like a lamp`
- BODY: `a round inflated puffer fish: a ball-shaped body, small side fins right behind the head, a short tail with a vertical fin; it floats, so the ground line is under its belly with a small gap`
- COLOURS: `warm white body glowing from inside, soft pale lime-green back, a few short block-shaped spines in leaf green (#2A9006)`
- SIGNATURE: `the whole round body glows softly like the light orbs floating over the forest; three small glowing orbs (its babies) float next to it`
- EYE COLOUR: `green`
- FACE EXTRA: `no mouth visible`
- POSE: `floating calmly, body slightly tilted nose down, fins spread`

## Звери с листа владельца — 2 промпта (D107_REFS §17)

### Жаба с грибной шляпкой (Mushroom-Cap Toad) — зона 4
Шляпка светится и не красная в белый горошек — иначе персонаж Mario (CREATURE_QUALITY п. 18).
- ZONE: строка «4 ночной грибной» таблицы «Пейзажи зон»
- WHO: `Mushroom-Cap Toad — a fat night toad that wears a glowing mushroom cap like a hat`
- BODY: `a squat, heavy toad: a wide flat body, short strong front legs, big folded hind legs (thigh, knee, long foot), wide flat feet, a broad head that sits straight on the body`
- COLOURS: `mossy olive-brown skin (#754800 shading) with a pale cream belly; the cap is violet (#963D96, rings #A474B4); not red, no white polka dots, no spots`
- SIGNATURE: `a broad flat mushroom cap on its head like a hat, in stepped rings, glowing softly from inside — brightest at the rim and the gills under it, pale lilac-turquoise glow, like the glowing mushrooms of a night canyon`
- EYE COLOUR: `lilac-turquoise`
- FACE EXTRA (заменяет строку «No mouth…» шаблона): `Exception for this creature: the wide toad mouth line is part of the animal — closed and calm, no lips, no tongue, no smile.`
- POSE: `sitting low and proud, front legs straight, cap tilted a little back`

### Коралловый дракон (Coral Dragon) — зона 11
Пасть закрыта (D108).
- ZONE: строка «11 коралловый риф» таблицы «Пейзажи зон»
- WHO: `Coral Dragon — a reef dragon grown from living coral`
- BODY: `a classic dragon: four strong legs, a deep chest, a long neck and a long tail, two wings from the shoulders; the wing membranes are sea-fan corals`
- COLOURS: `dusty coral-pink body (#B0879C) with a pale belly; branching corals in teal (#62ABA6), warm orange (#955E03) and white (#ECF5F7)`
- SIGNATURE: `horns and a crest of branching corals in teal, orange and white; the wings are lace-like sea-fan coral fans; small glowing turquoise polyps along the spine`
- EYE COLOUR: `turquoise`
- FACE EXTRA: `the mouth is closed, no teeth or fangs showing`
- POSE: `standing proud on four legs, head high, wings half-open`
