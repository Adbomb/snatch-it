-- Сила свечения карт босса (EmissiveStrength): своя сила карты × гроза × огонь клипа. Один на модель:
-- лампа крыши (World/RoofBossLamp) и свет огня (rig.Fire, канал glow клипа — Shared/BossClips) друг друга не затирают. У Йети
-- свет трещин пишет World/BossBreath (rig.Glow): грозовой силы (BossStorm.Lamp.Glow) у него нет, спорить не с кем.
--   Storm(k)  — во сколько раз ярче весь босс (в грозу);
--   Fire(v)   — во сколько раз ярче группы скелета rig.Fire: грудь (X), горло (Y), пасть (Z).
-- Пишет только при смене больше чем на STEP: не в каждом кадре. Ставит Controllers/BossAnimController. Ни от чего не зависит.

local STEP = 0.04

export type Glow = { Storm: (self: Glow, k: number) -> (), Fire: (self: Glow, v: Vector3) -> () }

local BossGlow = {}

-- groups — части по группам (rig.Fire); nil — у скелета огня нет, действует только гроза.
function BossGlow.New(model: Model, groups: { { string } }?): Glow
	local groupOf: { [string]: number } = {}
	for i, names in groups or {} do
		for _, name in names do
			groupOf[name] = i
		end
	end
	local own: { [SurfaceAppearance]: number } = {} -- своя сила карты
	local storm, fire = 1, { 1, 1, 1 }
	local function write(d: SurfaceAppearance)
		local group = if d.Parent then groupOf[d.Parent.Name] else nil
		d.EmissiveStrength = own[d] * storm * (if group then fire[group] else 1)
	end
	local function add(d: Instance)
		if d:IsA("SurfaceAppearance") and not own[d] then
			own[d] = d.EmissiveStrength
			if storm ~= 1 or fire[1] ~= 1 or fire[2] ~= 1 or fire[3] ~= 1 then
				write(d)
			end
		end
	end
	for _, d in model:GetDescendants() do
		add(d)
	end
	model.DescendantAdded:Connect(add) -- часть пришла позже (стриминг)

	local self = {}
	function self.Storm(_self: Glow, k: number)
		if k == storm then
			return
		end
		storm = k
		for d in own do
			write(d)
		end
	end
	function self.Fire(_self: Glow, v: Vector3)
		for i, now in { v.X, v.Y, v.Z } do
			if math.abs(now - fire[i]) >= STEP or (now == 1 and fire[i] ~= 1) then
				fire[i] = now
				for d in own do
					if d.Parent and groupOf[d.Parent.Name] == i then
						write(d)
					end
				end
			end
		end
	end
	return self
end

return BossGlow
