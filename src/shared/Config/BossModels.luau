-- Модели боссов из Blender (D40): у каждой части свой меш (импорт FBX в Studio даёт MeshId), карты SurfaceAppearance
-- общие на группу частей (голова и тело, assets/textures/art/IDS.md). turn — поворот меша частей вокруг вертикали
-- после импорта, чтобы он совпал со скелетом. Нет меша у части — часть показывается заготовкой (блок цвета из
-- скелета) до импорта. Скелет и позы — Config/Boss<N>…Rig (1 — пёс, 2 — торговец, 3 — Крысиный король, 4 — Сфинкс,
-- 5 — Йети, 10 — дракон, 101 — новый пёс D142: Config/Boss1Dog2Rig, включает Config/BossLooks). Ни от чего
-- не зависит.

export type BossModel = {
	name: string,
	-- metal, rough, glow — только у части боссов (босс 10): металл, шероховатость, маска свечения (Looks через make_looks)
	maps: { [string]: { color: string, normal: string, metal: string?, rough: string?, glow: string? } },
	meshes: { [string]: string },
	turn: number,
}

local ROUGHNESS = "rbxassetid://120633114716941"

-- MeshId частей пса из импорта Boss1_Dog.fbx (владелец, 2026-11-02; assets/models/Boss1_meshids.json).
-- Импорт повернул меши на 180° вокруг вертикали — turn = 180.
local DOG_MESHES: { [string]: number } = {
	BLowerL = 137250136190249,
	BLowerR = 124331422196767,
	BUpperL = 104633290669632,
	BUpperR = 125922436330102,
	EarL = 106455314556039,
	EarR = 139039230448770,
	EyelidL = 90682315510664,
	EyelidR = 102060066850738,
	FLowerL = 119589483306303,
	FLowerR = 103144601510934,
	FUpperL = 89740211608879,
	FUpperR = 76645415165349,
	Head = 132977355807397,
	Jaw = 85791501528323,
	Tail = 106766032217885,
	Torso = 103252526545154,
}

-- MeshId частей торговца — из Boss2_Trader.fbx (загружен 2026-11-14 через Open Cloud, модель 134330107033271; привязан
-- scripts/bind_meshes.py). Часть без меша — заготовка цвета из скелета (Config/Boss2TraderRig).
local TRADER_MESHES: { [string]: number } = {
	ArmLowerL = 86415180042589,
	ArmLowerR = 120434606344060,
	ArmUpperL = 102432014766061,
	ArmUpperR = 139107500659146,
	Head = 105533304393094,
	Jaw = 138746933715630,
	LegLowerL = 103683259722894,
	LegLowerR = 109616170207781,
	LegUpperL = 100693482010533,
	LegUpperR = 119087892398115,
	Sack = 80408592501846,
	Torso = 93208582888005,
}

-- Крысиный король (D54): MeshId частей из Boss3_RatKing.fbx (загружен 2026-11-14 через Open Cloud, привязан
-- scripts/bind_meshes.py). Часть без меша — Part-версия по утверждённой модели (Config/Boss3RatKingParts, BossService).
local RATKING_MESHES: { [string]: number } = {
	ArmLowerL = 108524552729346,
	ArmLowerR = 137559848794758,
	ArmUpperL = 92072669138159,
	ArmUpperR = 112217731885409,
	Cape = 140049790516190,
	Crown = 111432056197919,
	EarL = 135238031138059,
	EarR = 117818467375364,
	EyelidL = 137802704365121,
	EyelidR = 136255820200481,
	Head = 79336837251371,
	Jaw = 140141247113542,
	LegLowerL = 93126552545582,
	LegLowerR = 140274471492526,
	LegUpperL = 81993658216949,
	LegUpperR = 124811778184299,
	Pouch = 90221963618593,
	Scepter = 90541314799039,
	Tail1 = 108645944659540,
	Tail2 = 101515201637640,
	Torso = 90029549678441,
}

-- Сфинкс-лежебока (босс 4): MeshId частей из импорта Boss4_Sphinx_game.fbx (вписывает
-- scripts/boss4_bind_after_import.py через bind_meshes.py). Часть без MeshId — заготовка цвета из скелета
-- (Config/Boss4SphinxRig).
local SPHINX_MESHES: { [string]: number } = {
	BLowerL = 136264078358695,
	BLowerR = 126567884344964,
	BPawL = 124898513096469,
	BPawR = 131242002217036,
	BUpperL = 120775202082723,
	BUpperR = 126676089715939,
	BrowL = 73163774260801,
	BrowR = 124577627512160,
	EarL = 98739411571232,
	EarR = 112245618017850,
	EyelidL = 88135963321120,
	EyelidR = 123651834859234,
	FLowerL = 119831363139709,
	FLowerR = 137833052195452,
	FPawL = 108122523500804,
	FPawR = 140127274993861,
	FUpperL = 101035420250003,
	FUpperR = 120957225116513,
	Head = 116433705091188,
	Jaw = 117035870634500,
	NemesL = 113971683732431,
	NemesR = 105354763479477,
	Tail1 = 71467404458675,
	Tail2 = 115105922182203,
	Tail3 = 127859571110775,
	Tassel = 127241642082178,
	Torso = 124012337691510,
}

-- Король-дракон (босс 10, этап C): MeshId частей, добавочных мешей (Body_2 — правая половина корпуса, EyeL/R —
-- глаза) и перепонок WingMembranes (skinned) из Open Cloud; вписывает scripts/boss10_bind_after_import.py.
local DRAGON_MESHES: { [string]: number } = {
	Body = 139220072749968,
	Body_2 = 127674892660899,
	Collar = 118892073217748,
	EyeL = 104602639068037,
	EyeR = 100423302782160,
	Finger1L = 93819254332704,
	Finger1R = 96811032850035,
	Finger2L = 102977905139313,
	Finger2R = 132854898651346,
	Finger3L = 113376045871634,
	Finger3R = 125190025050369,
	Finger4L = 114333529689983,
	Finger4R = 86455763022601,
	ForearmL = 132528750194414,
	ForearmR = 79634318501644,
	Head = 70958083264654,
	HindPawL = 104002470267805,
	HindPawR = 78186701159571,
	Jaw = 74107897491758,
	MantleL1 = 76462303862261,
	MantleL2 = 86590112524449,
	MantleL3 = 111334663267521,
	MantleR1 = 113366023536384,
	MantleR2 = 132410633825063,
	MantleR3 = 96671384764827,
	MetaL = 90531810135067,
	MetaR = 135816688226567,
	Neck1 = 85176900995463,
	Neck2 = 100121819908603,
	Neck3 = 112118708241973,
	Neck4 = 135238618103172,
	PauldronL = 92444798001251,
	PauldronR = 140688846045240,
	PawL = 102400730169067,
	PawR = 118943317268274,
	Scepter = 73460449645829,
	ScepterCircle = 90972963230008,
	ScepterShards = 95869115258290,
	ShinL = 81655608217461,
	ShinR = 136074974916163,
	Tail1 = 77231043627239,
	Tail2 = 98064806239587,
	Tail3 = 89929460133755,
	Tail4 = 117127218113255,
	Tail5 = 85753931734007,
	Tail6 = 140485815735764,
	Tail7 = 99082251196393,
	ThighL = 130907301746218,
	ThighR = 135102514272688,
	UpperArmL = 131001855179187,
	UpperArmR = 72533211317645,
	WingArmL = 138549759163619,
	WingArmR = 108254742001210,
	WingForeL = 129042891481881,
	WingForeR = 134132668550394,
	WingMembranes = 120947390133081,
}

-- MeshId частей Йети-коллекционера — модель Open Cloud 81588590365439 (Boss5_Yeti.fbx v2, загружена 2026-11-25;
-- assets/models/Boss5_meshids.json, вписывает scripts/bind_meshes.py).
local YETI_MESHES: { [string]: number } = {
	Block = 92018031908899,
	BlockFrame = 129670003068831,
	BlockTop = 78753557165025,
	BlockTopFrame = 95608811130821,
	BrowL = 127742719894488,
	BrowR = 98410730061618,
	ExCritter = 120438780570006,
	ExCup = 103094086126022,
	ExGem = 103121246042529,
	ExLovibum = 72172693210861,
	EyelidL = 135880482273931,
	EyelidR = 138408304256772,
	FingersL = 136742894629751,
	FingersR = 87615735179764,
	FootL = 77884554823168,
	FootR = 81914325446537,
	ForeArmL = 123784516181703,
	ForeArmR = 108304200525776,
	HandL = 92164908211429,
	HandR = 119655609769684,
	Head = 136352406131019,
	Jaw = 79352699759839,
	Lens = 133160884983976,
	Monocle = 121716652755827,
	ShinL = 76802776319321,
	ShinR = 107427268827355,
	ThighL = 114709404851630,
	ThighR = 136101499055448,
	Torso = 127096479016665,
	UpperArmL = 81337829205729,
	UpperArmR = 111124413752864,
}

-- Новый пёс (D142 п. 11, гибкий; шерсть — п. 13): MeshId 25 частей из Boss1Dog2Fur.fbx (загружен 2026-12-28, модель
-- 98719299197950; assets/models/Boss1Dog2Fur_meshids.json). Номер записи — 100 + зона: старого или нового выбирает
-- Config/BossLooks.
local DOG2_MESHES: { [string]: number } = {
	BFootL = 92499829981720,
	BFootR = 129794857846507,
	BLowerL = 137363086135747,
	BLowerR = 136470134165504,
	BUpperL = 118483317337178,
	BUpperR = 84322066761172,
	ChainL = 92651609867702,
	ChainR = 73239900243952,
	EarL = 136719861043967,
	EarR = 104380990922370,
	EyelidL = 115151918723300,
	EyelidR = 83182150613391,
	FHandL = 75874973590340,
	FHandR = 118295561680733,
	FLowerL = 76518202735197,
	FLowerR = 81415935155831,
	FUpperL = 132371907478945,
	FUpperR = 130569949998865,
	Head = 128702246079971,
	Jaw = 112933559257899,
	Neck = 75114232559418,
	Pelvis = 73274401061669,
	Tail = 112657857891824,
	TailTip = 121575501397766,
	Torso = 124689020810802,
}

-- Новый Барахольщик (D142 п. 15): MeshId 36 частей из Boss2Brute2.fbx (загружен 2026-12-30, модель 115837537923764;
-- assets/models/Boss2Brute2_meshids.json; карты — assets/textures/art/Boss2Brute2_maps.json).
local BRUTE2_MESHES: { [string]: number } = {
	ArmLowerL = 115381934956860,
	ArmLowerR = 112556347342051,
	ArmUpperL = 80356717439479,
	ArmUpperR = 76442607574532,
	BrowL = 101099932334683,
	BrowR = 71388591849429,
	Chain = 110013853267163,
	Fingers = 119612506405749,
	FootL = 136510931991183,
	FootR = 134197800847682,
	GearArm = 112310740238772,
	GearSack = 82667919466786,
	HandL = 97788063978089,
	HandR = 96649754704045,
	Head = 87669347145421,
	Hook = 82852311284405,
	Jaw = 83281027075074,
	Ladle = 113882577308369,
	LampL = 101281501856029,
	LampR = 111896679712996,
	LegLowerL = 85027118249503,
	LegLowerR = 122769103697668,
	LegUpperL = 94877506785120,
	LegUpperR = 82361555394077,
	Lids = 106280440195677,
	Loop = 122750239491185,
	Neck = 71801919722065,
	PadL = 125625967365790,
	PadR = 78684157287263,
	Pans = 97907459269397,
	Pelvis = 128691059891046,
	Sack = 133449976227875,
	ScarfTail = 90216590627418,
	SkirtB = 91041266930704,
	SkirtF = 86227849738329,
	Torso = 98478605708348,
}

-- Новый Сфинкс (D142 п. 17): MeshId 36 частей из Boss4Sphinx2.fbx (загружен 2026-12-30, модель 122669852271935;
-- assets/models/Boss4Sphinx2_meshids.json; карты — assets/textures/art/Boss4Sphinx2_maps.json).
local SPHINX2_MESHES: { [string]: number } = {
	BHockL = 73808395850840,
	BHockR = 102574758992905,
	BLowerL = 93614896733477,
	BLowerR = 97799979714710,
	BPawL = 94845719848470,
	BPawR = 87680590469886,
	BUpperL = 114409918811976,
	BUpperR = 138471568523086,
	BrowL = 113918681457311,
	BrowR = 93469323390094,
	EarL = 84124037487059,
	EarR = 134418112678250,
	EyelidL = 82075624503786,
	EyelidR = 78918539957788,
	FLowerL = 110124730614160,
	FLowerR = 131050901557350,
	FPawL = 83516272549267,
	FPawR = 92329355220430,
	FUpperL = 88998151740129,
	FUpperR = 118469553087892,
	Head = 112928491746344,
	Jaw = 94928358819438,
	Neck = 110731902661889,
	NemesL = 84000317491036,
	NemesR = 121041402319619,
	Pelvis = 139908684352769,
	Pendant = 125654174902903,
	Tail1 = 110658706807506,
	Tail2 = 125363825876172,
	Tail3 = 117826720120216,
	Tassel = 95171767318919,
	Torso = 74871146346874,
	WingL = 99525659473720,
	WingR = 136275261063023,
	WingTipL = 101267329899483,
	WingTipR = 73432854462640,
}

-- Новый Крысиный король (D142 п. 18): MeshId 36 частей из Boss3RatKing2.fbx (загружен 2026-12-30, модель 82600136694211;
-- assets/models/Boss3RatKing2_meshids.json; карты — assets/textures/art/Boss3RatKing2_maps.json).
local RATKING2_MESHES: { [string]: number } = {
	ArmLowerL = 124838102808794,
	ArmLowerR = 109731324526073,
	ArmUpperL = 89178489731389,
	ArmUpperR = 117989923728985,
	Brows = 84473757421098,
	Cape = 75588126088744,
	Cape2 = 91422916872622,
	CapeL = 73422357787028,
	CapeR = 96937491444525,
	Chain = 136633823028275,
	EarL = 137394352402389,
	EarR = 75409958442579,
	Eyelids = 111133354781138,
	FingersL = 82909906834058,
	FootL = 139595235748679,
	FootR = 131553449693798,
	HandL = 129193788686589,
	HandR = 117832880378012,
	Head = 108417407166736,
	Jaw = 103130983090821,
	LegLowerL = 76144729048569,
	LegLowerR = 123321772621284,
	LegUpperL = 82180566335392,
	LegUpperR = 135214275126539,
	Neck = 134780193540604,
	Nose = 77336859665013,
	PadL = 96295712082480,
	PadR = 126590432280627,
	Pelvis = 71171817953553,
	Scepter = 70384728996881,
	Skirt = 113432170252427,
	Tail1 = 92104971648364,
	Tail2 = 85100461378236,
	Tail3 = 113701599558376,
	Tassels = 139328271699701,
	Torso = 110318987199466,
}

-- Новый Йети (D142 п. 18): MeshId 31 частей из Boss5Yeti2.fbx (загружен 2026-12-30, модель 140302102252400;
-- assets/models/Boss5Yeti2_meshids.json; карты — assets/textures/art/Boss5Yeti2_maps.json).
local YETI2_MESHES: { [string]: number } = {
	ArmLowerL = 95482948033286,
	ArmLowerR = 84534732366424,
	ArmUpperL = 126193988470679,
	ArmUpperR = 133587088409370,
	Beard = 111896068824021,
	BrowL = 97514378981429,
	BrowR = 99808128949425,
	EarL = 110843989314675,
	EarR = 96052439841865,
	FingersL = 87618946469798,
	FingersR = 133174819232175,
	FootL = 111785821844900,
	FootR = 128760816245820,
	HandL = 123333799136729,
	HandR = 92071799819578,
	Head = 121613995387105,
	Jaw = 97271740764742,
	LegLowerL = 133897404983871,
	LegLowerR = 82609969067305,
	LegUpperL = 74532577357179,
	LegUpperR = 139925998854541,
	LidL = 79286310259368,
	LidR = 106666235011973,
	Neck = 134590239470783,
	Pelvis = 90110401913669,
	SkirtF = 103670300203190,
	TailA = 116992624297508,
	TailB = 131674219650849,
	ThumbL = 86655688831461,
	ThumbR = 85464230279302,
	Torso = 124941381042219,
}

-- Новый Дракон (D142 п. 18): MeshId 36 частей из Boss10Dragon2.fbx (загружен 2026-12-30, модель 115716176482870;
-- assets/models/Boss10Dragon2_meshids.json; карты — assets/textures/art/Boss10Dragon2_maps.json).
local DRAGON2_MESHES: { [string]: number } = {
	ArmLowerL = 108651073137234,
	ArmLowerR = 106997661270541,
	ArmUpperL = 122524224638786,
	ArmUpperR = 125160199551497,
	BrowL = 92100750295189,
	BrowR = 82166710782397,
	Club = 82716084651493,
	Finger1L = 74169410038168,
	Finger1R = 97817135178032,
	Finger2L = 79386907730354,
	Finger2R = 72056102311815,
	FootL = 84348543480267,
	FootR = 108717638291029,
	HandL = 71290532379702,
	HandR = 97250477858627,
	Head = 80912850781016,
	Jaw = 133010698113043,
	LegLowerL = 106406206528743,
	LegLowerR = 112258663839928,
	LegUpperL = 80607893658590,
	LegUpperR = 102617467560743,
	LidL = 139079726238082,
	LidR = 132959076768073,
	Neck = 88925371408005,
	PadL = 85668819304825,
	PadR = 124516157745921,
	Pelvis = 136522549838247,
	Tail1 = 82490262343146,
	Tail2 = 101054136591464,
	Tail3 = 124398697806662,
	Tail4 = 121782150813843,
	Torso = 117379066734327,
	WingArmL = 77726655022438,
	WingArmR = 126413967826193,
	WingForeL = 81764904225774,
	WingForeR = 83955051805830,
}

local function ids(list: { [string]: number }): { [string]: string }
	local out = {}
	for part, id in list do
		out[part] = "rbxassetid://" .. id
	end
	return out
end

return table.freeze({
	Roughness = ROUGHNESS,
	[1] = {
		name = "Junkyard Dog",
		maps = {
			Head = { color = "rbxassetid://114075578064919", normal = "rbxassetid://72281207474806" },
			Body = { color = "rbxassetid://94835517459826", normal = "rbxassetid://94675390063511" },
		},
		meshes = ids(DOG_MESHES),
		turn = 180,
	} :: BossModel,
	-- Карты торговца загружены до бана аккаунта (2026-11-02, assets/textures/art/IDS.md).
	[2] = {
		name = "Bargain Brute",
		maps = {
			Head = { color = "rbxassetid://111835541987471", normal = "rbxassetid://95234991557771" },
			Body = { color = "rbxassetid://88982407819751", normal = "rbxassetid://111891368383392" },
			Limbs = { color = "rbxassetid://126025887496516", normal = "rbxassetid://71574604601669" },
		},
		meshes = ids(TRADER_MESHES),
		turn = 180,
	} :: BossModel,
	-- D55: бой Крысиного короля на материалах D54. Меши и карты загружены 2026-11-14 по просьбе владельца
	-- (assets/models/Boss3_RatKing.fbx — модель 113666622053915; карты — assets/textures/art/Boss3_maps.json).
	[3] = {
		name = "King Squeak",
		maps = {
			Head = { color = "rbxassetid://108766978169224", normal = "rbxassetid://75118020083926" },
			Body = { color = "rbxassetid://90018895426012", normal = "rbxassetid://84063571761459" },
			Limbs = { color = "rbxassetid://76021961664339", normal = "rbxassetid://94011461040911" },
		},
		meshes = ids(RATKING_MESHES),
		turn = 180,
	} :: BossModel,
	-- Сфинкс-лежебока (модель v2): карты загружены 2026-11-12 (assets/textures/art/IDS.md). Меши — после импорта
	-- assets/models/Boss4_Sphinx_game.fbx (scripts/bind_meshes.py); turn 180 — как у FBX пса с теми же настройками
	-- экспорта, проверить после импорта.
	[4] = {
		name = "Snoozy Sphinx",
		maps = {
			Head = { color = "rbxassetid://70978354612891", normal = "rbxassetid://100113950885464" },
			Body = { color = "rbxassetid://137503317136619", normal = "rbxassetid://130409217850998" },
			Limbs = { color = "rbxassetid://79180327028035", normal = "rbxassetid://130003429663958" },
		},
		meshes = ids(SPHINX_MESHES),
		turn = 180,
	} :: BossModel,
	-- Йети-коллекционер (D64, шаг 2): меши — модель Open Cloud 81588590365439, карты 1024² (Body — 2026-11-25)
	-- (assets/textures/art/Boss5Yeti_maps.json). turn 180 — сверено в Studio по центрам 31 части (отклонение 0.004 ст.).
	[5] = {
		name = "Collector Yeti",
		maps = {
			Head = { color = "rbxassetid://102344471750384", normal = "rbxassetid://126413183189503" },
			Body = { color = "rbxassetid://130027774518374", normal = "rbxassetid://91157337003771" },
			Limbs = { color = "rbxassetid://110096942919118", normal = "rbxassetid://84860610722819" },
		},
		meshes = ids(YETI_MESHES),
		turn = 180,
	} :: BossModel,
	-- Король-дракон (модель v7, риг 53 кости, этап C 2026-11-15): меши — модели Open Cloud 139253334200457 (части)
	-- и 104012151110699 (перепонки со скелетом крыльев), карты — 6 групп по 1024². turn 180 проверен по костям
	-- перепонок: все 14 — в точках вращения суставов (±0.0001 ст.). Карты — версия 3.1 (утверждена владельцем
	-- 2026-11-16, этап C.2): цвет — assets/textures/art/boss10_v31 (Boss10v31_maps.json), нормали — v1 (Boss10_maps.json),
	-- металл, шероховатость и маска свечения кристаллов — v2 (Boss10v2_maps.json). Прежние v1 — Boss10_maps.json.
	[10] = {
		name = "Dragon King",
		maps = {
			BodyA = {
				color = "rbxassetid://97824864734119",
				normal = "rbxassetid://97740415846196",
				metal = "rbxassetid://127965315052836",
				rough = "rbxassetid://75191317775917",
				glow = "rbxassetid://96235359390691",
			},
			BodyB = {
				color = "rbxassetid://118049841751082",
				normal = "rbxassetid://128434721194884",
				metal = "rbxassetid://121361927122142",
				rough = "rbxassetid://125732338054485",
				glow = "rbxassetid://138631968228834",
			},
			Head = {
				color = "rbxassetid://109255891740493",
				normal = "rbxassetid://125790867034344",
				metal = "rbxassetid://109310974878078",
				rough = "rbxassetid://124257029309690",
				glow = "rbxassetid://117202839310093",
			},
			Front = {
				color = "rbxassetid://127425167160086",
				normal = "rbxassetid://121558917166924",
				metal = "rbxassetid://136992338912413",
				rough = "rbxassetid://128600824623045",
				glow = "rbxassetid://103680150010354",
			},
			Hind = {
				color = "rbxassetid://112563599144014",
				normal = "rbxassetid://133886269615008",
				metal = "rbxassetid://109390347258859",
				rough = "rbxassetid://98911529472181",
				glow = "rbxassetid://97671711735950",
			},
			Tail = {
				color = "rbxassetid://135526331200356",
				normal = "rbxassetid://90440010286672",
				metal = "rbxassetid://119895837358586",
				rough = "rbxassetid://103015669978885",
				glow = "rbxassetid://108147856316601",
			},
		},
		meshes = ids(DRAGON_MESHES),
		turn = 180,
	} :: BossModel,
	-- Новый Сторожевой пёс (D142), карты — assets/textures/art/Boss1Dog2Fur_maps.json.
	[101] = {
		name = "Junkyard Dog",
		maps = {
			Head = {
				color = "rbxassetid://87414852934984",
				normal = "rbxassetid://113404898427163",
				glow = "rbxassetid://138295233639002",
			},
			Body = {
				color = "rbxassetid://108232557986234",
				normal = "rbxassetid://84146972894232",
				glow = "rbxassetid://126398220876883",
			},
			Limbs = {
				color = "rbxassetid://90947613961648",
				normal = "rbxassetid://125099553361906",
				glow = "rbxassetid://106395610035679",
			},
		},
		meshes = ids(DOG2_MESHES),
		turn = 180,
	} :: BossModel,
	[102] = {
		name = "Bargain Brute",
		maps = {
			Head = {
				color = "rbxassetid://138051720455245",
				normal = "rbxassetid://103606914956283",
				glow = "rbxassetid://122132170438875",
			},
			Body = {
				color = "rbxassetid://118295584748435",
				normal = "rbxassetid://71930965971779",
			},
			Pack = {
				color = "rbxassetid://95748751792629",
				normal = "rbxassetid://89823443508104",
				glow = "rbxassetid://101318112879856",
			},
			Limbs = {
				color = "rbxassetid://94056579710113",
				normal = "rbxassetid://96660102781781",
			},
		},
		meshes = ids(BRUTE2_MESHES),
		turn = 180,
	} :: BossModel,
	[103] = {
		name = "King Squeak",
		maps = {
			Head = {
				color = "rbxassetid://76975571128422",
				normal = "rbxassetid://88759462178996",
				glow = "rbxassetid://73815041888168",
			},
			Body = {
				color = "rbxassetid://109415954624653",
				normal = "rbxassetid://125714236126614",
				glow = "rbxassetid://97326961437929",
			},
			Cloth = {
				color = "rbxassetid://125047527145169",
				normal = "rbxassetid://0",
				glow = "rbxassetid://127481606940287",
			},
			Limbs = {
				color = "rbxassetid://85503193505046",
				normal = "rbxassetid://81832054142107",
				glow = "rbxassetid://77233438265785",
			},
		},
		meshes = ids(RATKING2_MESHES),
		turn = 180,
	} :: BossModel,
	[104] = {
		name = "Snoozy Sphinx",
		maps = {
			Head = {
				color = "rbxassetid://101927161089989",
				normal = "rbxassetid://106269470589430",
				glow = "rbxassetid://122052422627877",
			},
			Body = {
				color = "rbxassetid://118489790755781",
				normal = "rbxassetid://77851739854887",
				glow = "rbxassetid://83855760048553",
			},
			Wings = {
				color = "rbxassetid://73492526042436",
				normal = "rbxassetid://133418313515809",
				glow = "rbxassetid://106584047254373",
			},
			Limbs = {
				color = "rbxassetid://111658413606817",
				normal = "rbxassetid://113661922434155",
				glow = "rbxassetid://138926897258879",
			},
		},
		meshes = ids(SPHINX2_MESHES),
		turn = 180,
	} :: BossModel,
	[105] = {
		name = "Collector Yeti",
		maps = {
			Head = {
				color = "rbxassetid://71341337704748",
				normal = "rbxassetid://0",
				glow = "rbxassetid://119151463052091",
			},
			Torso = {
				color = "rbxassetid://94819839686487",
				normal = "rbxassetid://0",
				glow = "rbxassetid://91587009541735",
			},
			Limbs = { color = "rbxassetid://96679699027400", normal = "rbxassetid://0" },
			Arms = {
				color = "rbxassetid://71569235012483",
				normal = "rbxassetid://0",
				glow = "rbxassetid://75796687789493",
			},
		},
		meshes = ids(YETI2_MESHES),
		turn = 180,
	} :: BossModel,
	[110] = {
		name = "Dragon King",
		maps = {
			Head = {
				color = "rbxassetid://121369618652786",
				normal = "rbxassetid://125358610635704",
				glow = "rbxassetid://106229539533859",
			},
			Body = {
				color = "rbxassetid://72839326963476",
				normal = "rbxassetid://106521387981800",
				glow = "rbxassetid://126933934390218",
			},
			Wings = {
				color = "rbxassetid://95781953586658",
				normal = "rbxassetid://140449744628371",
				glow = "rbxassetid://106930487656639",
			},
			Limbs = {
				color = "rbxassetid://101259089138767",
				normal = "rbxassetid://104712574435014",
				glow = "rbxassetid://120092677458014",
			},
		},
		meshes = ids(DRAGON2_MESHES),
		turn = 180,
	} :: BossModel,
})
