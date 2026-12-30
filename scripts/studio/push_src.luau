-- Перенос src/ в Studio без плагина Rojo. Лежит в том же файле, что собирает scripts/studio/push_src.py; звать одной строкой
-- в Edit через MCP execute_luau:
--   local box = game:GetObjects("rbxasset://textures/snatch_push.rbxm")[1] return require(box.Push)(box)
-- Меняет только отличия: исходники скриптов, шаблоны Looks (таблицу переводов — целиком); лишнее убирает, новое добавляет. В конце сверяет всё ещё раз.
-- Ручные правки в Studio затрёт, как и Rojo. Живой плагин Rojo («Disconnect» в его окне) — не запускать.
local SES = game:GetService("ScriptEditorService")
local LOOK =
	{ "ColorMap", "NormalMap", "RoughnessMap", "MetalnessMap", "EmissiveMaskContent", "EmissiveStrength", "AlphaMode" }
local said, scripts, writes = {}, 0, 0

local function text(v: any): string
	return if typeof(v) == "Content" then tostring(v.Uri) else tostring(v)
end

local function differs(a: Instance, b: Instance): boolean
	if a:IsA("LuaSourceContainer") then
		return (a :: any).Source ~= (b :: any).Source
	elseif a:IsA("SurfaceAppearance") then
		for _, p in LOOK do
			if text((a :: any)[p]) ~= text((b :: any)[p]) then
				return true
			end
		end
	end
	return false
end

-- from — с диска, to — в Studio; fix = false — только сверка
local function sync(from: Instance, to: Instance, fix: boolean)
	local have = {}
	for _, d in to:GetChildren() do
		have[d.Name] = d
	end
	for _, d in from:GetChildren() do
		local mine = have[d.Name]
		have[d.Name] = nil
		if d:IsA("LuaSourceContainer") and not fix then
			scripts += 1
		end
		if not mine and d.ClassName == "Folder" and #d:GetChildren() == 0 then
			continue -- пустые папки примерки (MeshFixture) не нужны
		end
		if not mine or mine.ClassName ~= d.ClassName or (d:IsA("SurfaceAppearance") and differs(d, mine)) then
			table.insert(said, (if fix then "новое " else "НЕТ ") .. to.Name .. "." .. d.Name)
			if fix then
				if mine then
					mine:Destroy()
				end
				d:Clone().Parent = to
			end
			continue
		elseif differs(d, mine) then
			table.insert(said, (if fix then "правка " else "РАЗНОЕ ") .. to.Name .. "." .. d.Name)
			if fix then
				local source = (d :: any).Source
				SES:UpdateSourceAsync(mine :: any, function()
					return source
				end)
				writes += 1
			end
		end
		sync(d, mine, fix)
	end
	for name, d in have do
		table.insert(said, (if fix then "лишнее " else "ЛИШНЕЕ ") .. to.Name .. "." .. name)
		if fix then
			d:Destroy()
		end
	end
end

return function(box: Instance): string
	for pass = 1, 2 do
		for _, node in box:GetChildren() do
			if node.Name == "Push" then
				continue -- сам переносчик
			end
			local path = string.split(node.Name, ".")
			local at: Instance = game:GetService(path[1] :: any)
			for i = 2, #path - 1 do
				at = (at :: any)[path[i]]
			end
			local last = path[#path]
			local whole = #path == 1 -- папка целиком ложится в службу (ReplicatedFirst)
			local target = if whole then at else at:FindFirstChild(last)
			if target and (whole or target.ClassName == node.ClassName) then
				if node:IsA("LocalizationTable") then
					local have, need = #(target :: any):GetEntries(), #(node :: any):GetEntries()
					if have ~= need then
						table.insert(
							said,
							("таблица %s: строк %d, с диска %d"):format(last, have, need)
						)
					end
					if pass == 1 then
						(target :: any):SetEntries((node :: any):GetEntries())
					end
				else
					if differs(node, target) then
						table.insert(said, "правка " .. last)
						if pass == 1 then
							local source = (node :: any).Source
							SES:UpdateSourceAsync(target :: any, function()
								return source
							end)
						end
					end
					sync(node, target, pass == 1)
				end
			else
				table.insert(said, "нет узла " .. node.Name)
			end
		end
		if pass == 1 then
			table.insert(said, "— сверка —")
		end
	end
	box:Destroy()
	return ("скриптов %d, записано %d\n%s"):format(scripts, writes, table.concat(said, "\n"))
end
