-- Full build analysis inside Path of Building, one process:
--   items: remove each mod / each item     tree: remove each allocated node (+ what hangs off it),
--   add each node up to 3 points away       gems: disable each support / skill group, level up skills,
--   and try other supports in each group's weakest support socket.
-- Usage (via run.sh):  ENGINE_SCRIPT=analyse.lua engine/run.sh build.xml  -> JSON on stdout
local XML = arg[1]
local C = dofile(os.getenv("ENGINE_DIR") .. "/common.lua")
C.load(XML)

local result = { base = C.measure(), items = {}, tree = { allocated = {}, candidates = {} }, gems = {} }
-- PARTS=items,tree,gems (default all) lets callers run the parts in parallel processes
local PARTS = {}
for p in (os.getenv("PARTS") or "items,tree,gems"):gmatch("[^,]+") do PARTS[p] = true end
local function clean(s) return (tostring(s or ""):gsub("%^x%x%x%x%x%x%x", ""):gsub("%^%d", "")) end

---------------------------------------------------------------- items
local tab = build.itemsTab
local function modText(modLine)
	return clean(itemLib.applyRange(modLine.line, modLine.range or main.defaultItemAffixQuality or 0.5, modLine.valueScalar))
end
local function openCount(list)
	local n = 0
	for _, a in ipairs(list or {}) do if a.modId == "None" then n = n + 1 end end
	return n
end
local slotNames = {}
for name, slot in pairs(PARTS.items and tab.slots or {}) do
	if not slot.nodeId and slot.selItemId and slot.selItemId ~= 0 then table.insert(slotNames, name) end
end
table.sort(slotNames)
for _, name in ipairs(slotNames) do
	local slot = tab.slots[name]
	local item = tab.items[slot.selItemId]
	local skip = name:match("^Flask") or name:match("^Charm") or (slot.weaponSet and slot.weaponSet ~= C.activeSet)
	if item and not skip then
		local entry = { slot = name, name = item.name, rarity = item.rarity, base = item.baseName, mods = {},
			openPrefixes = openCount(item.prefixes), openSuffixes = openCount(item.suffixes) }
		for _, listName in ipairs({ "implicitModLines", "explicitModLines" }) do
			local list = item[listName]
			for idx = 1, #list do
				local modLine = list[idx]
				if modLine.modList and #modLine.modList > 0 and not modLine.line:match("^Grants Skill") then
					local saved = table.remove(list, idx)
					item:BuildModList()
					local r = C.measure()
					table.insert(list, idx, saved)
					item:BuildModList()
					table.insert(entry.mods, { text = modText(saved), kind = listName == "implicitModLines" and "implicit" or "explicit",
						affix = saved.prefix and "prefix" or saved.suffix and "suffix" or "", result = r })
				end
			end
		end
		-- What could still roll here (for crafting advice): mod groups this base allows at its item level,
		-- minus groups already on the item. PoB has no real spawn weights (all 1/0), so only counts are meaningful.
		entry.itemLevel, entry.corrupted = item.itemLevel, item.corrupted and true or false
		entry.fractured = {}
		for _, ml in ipairs(item.explicitModLines) do
			if ml.fractured then table.insert(entry.fractured, modText(ml)) end
		end
		if item.rarity == "RARE" and item.affixes then
			local have = {}
			for _, list in ipairs({ item.prefixes or {}, item.suffixes or {} }) do
				for _, a in ipairs(list) do
					local m = a.modId and item.affixes[a.modId]
					if m then have[m.group] = true end
				end
			end
			local pool = { Prefix = {}, Suffix = {} }
			for modId, mod in pairs(item.affixes) do
				if pool[mod.type] and not have[mod.group] and (mod.level or 0) <= (item.itemLevel or 100)
					and item:GetModSpawnWeight(mod) > 0 then
					local g = pool[mod.type][mod.group]
					if not g or mod.level > g.level then
						local lines = {}
						for i = 1, #mod do table.insert(lines, mod[i]) end
						pool[mod.type][mod.group] = { group = mod.group, text = clean(table.concat(lines, " / ")),
							level = mod.level, lines = lines }
					end
				end
			end
			-- Measure each one: add it (middle roll) to the item, recalculate, take it off again
			entry.canRoll = { prefix = {}, suffix = {} }
			for kind, groupsByName in pairs(pool) do
				for _, g in pairs(groupsByName) do
					local added = 0
					for _, line in ipairs(g.lines) do
						local modList = modLib.parseMod(itemLib.applyRange(line, 0.5))
						if modList then
							table.insert(item.explicitModLines, { line = line, range = 0.5, modList = modList })
							added = added + 1
						end
					end
					if added > 0 then
						item:BuildModList()
						g.result = C.measure()
						for _ = 1, added do table.remove(item.explicitModLines) end
						item:BuildModList()
					end
					g.lines = nil
					table.insert(entry.canRoll[kind:lower()], g)
				end
			end
		end
		local old = slot.selItemId
		slot.selItemId = 0
		entry.unequipped = C.measure()
		slot.selItemId = old
		table.insert(result.items, entry)
	end
end

---------------------------------------------------------------- tree
local spec = build.spec
local function nodeInfo(node)
	return { id = node.id, name = clean(node.dn), type = node.type, stats = (function()
		local t = {}
		for _, s in ipairs(node.sd or {}) do table.insert(t, clean(s)) end
		return t
	end)(), ascendancy = node.ascendancyName }
end
for id, node in pairs(PARTS.tree and spec.allocNodes or {}) do
	if node.type ~= "ClassStart" and node.type ~= "AscendClassStart" and node.modKey ~= "" then
		local remove = {}
		local n = 0
		for _, dep in ipairs(node.depends or { node }) do remove[dep] = true; n = n + 1 end
		local info = nodeInfo(node)
		info.points = n
		info.result = C.measure({ removeNodes = remove })
		table.insert(result.tree.allocated, info)
	end
end
for id, node in pairs(PARTS.tree and spec.nodes or {}) do
	if not node.alloc and node.path and #node.path > 0 and #node.path <= 3 and node.modKey ~= ""
		and not node.ascendancyName and node.type ~= "ClassStart" and node.type ~= "AscendClassStart"
		and not node.isProxy then
		local add = {}
		for _, p in ipairs(node.path) do add[p] = true end
		local info = nodeInfo(node)
		info.points = #node.path
		info.result = C.measure({ addNodes = add })
		table.insert(result.tree.candidates, info)
	end
end

---------------------------------------------------------------- gems
local groups = build.skillsTab.socketGroupList
local usedFamilies, maxTier = {}, 0
for _, group in ipairs(groups) do
	for _, gem in ipairs(group.gemList) do
		if gem.gemData then
			usedFamilies[gem.gemData.gemFamily or gem.gemData.name] = true
			if gem.gemData.grantedEffect and gem.gemData.grantedEffect.support then
				maxTier = math.max(maxTier, gem.gemData.Tier or 0)
			end
		end
	end
end
local supportPool = {}
for _, gd in pairs(build.data.gems) do
	local ge = gd.grantedEffect
	if ge and ge.support then
		if not ge.legacy and not ge.isLineage and (gd.Tier or 0) >= 1 and (gd.Tier or 0) <= maxTier
			and not usedFamilies[gd.gemFamily or gd.name] then
			table.insert(supportPool, gd)
		end
	end
end

table.sort(supportPool, function(a, b) return a.name < b.name end)
result.gemsMaxTier = maxTier

local function calcGem() return C.measure() end
for gi, group in ipairs(PARTS.gems and groups or {}) do
	if group.includeInFullDPS then
		local active = nil
		for _, gem in ipairs(group.gemList) do
			if gem.gemData and not gem.gemData.grantedEffect.support then active = gem; break end
		end
		local entry = { index = gi, label = clean(group.displayLabel or group.label), source = group.source,
			slot = group.slot, supports = {}, swaps = {} }
		-- whole group off: what this skill (aura, banner, minion, ...) is worth to the build
		local was = {}
		for i, gem in ipairs(group.gemList) do was[i] = gem.enabled; gem.enabled = false end
		group.enabled = false
		entry.disabled = calcGem()
		group.enabled = true
		for i, gem in ipairs(group.gemList) do gem.enabled = was[i] end
		-- each support off
		local weakest, weakestIdx = nil, nil
		for si, gem in ipairs(group.gemList) do
			if gem.gemData and gem.gemData.grantedEffect.support and gem.enabled ~= false then
				gem.enabled = false
				local r = calcGem()
				gem.enabled = true
				table.insert(entry.supports, { index = si, name = gem.gemData.name, tier = gem.gemData.Tier, result = r })
			end
		end
		-- one level higher for the active gem (if it's a real gem, not granted by an item)
		if active and not (group.source and tostring(group.source):match("^Item")) then
			local old = active.level
			active.level = old + 1
			entry.levelUp = { from = old, result = calcGem() }
			active.level = old
		end
		entry.active = active and active.gemData and active.gemData.name or entry.label
		table.insert(result.gems, entry)
	end
end

-- In each group, try every unused support in the socket of the support that adds the least damage.
-- Damage-only (fast path): supports rarely change defences.
for _, entry in ipairs(result.gems) do
	local group = groups[entry.index]
	local worstIdx, worstLoss, worstDps = nil, math.huge, 0
	for _, s in ipairs(entry.supports) do
		local loss = result.base.dps - s.result.dps
		if not C.triggered[s.name] and loss < worstLoss then worstIdx, worstLoss, worstDps = s.index, loss, s.result.dps end
	end
	local worth = (result.base.dps - entry.disabled.dps) / math.max(result.base.dps, 1)
	if worstIdx and worth >= 0.02 then  -- skills worth <2% of your damage aren't worth a support hunt
		local gem = group.gemList[worstIdx]
		local oldData, oldLevel = gem.gemData, gem.level
		entry.swapSlot = worstIdx
		-- Every unused support is tried: PoB's quick compatibility check misses supports that become
		-- compatible through the group's other gems, so it can't be used to skip any.
		for _, gd in ipairs(supportPool) do
			gem.gemData = gd
			gem.level = build.skillsTab:ProcessGemLevel(gd)
			local r = C.measure(nil, true)
			collectgarbage("step", 200)
			if math.abs(r.dps - worstDps) > 0.001 * math.max(worstDps, 1) then  -- skip supports that change nothing
				table.insert(entry.swaps, { name = gd.name, tier = gd.Tier, dps = r.dps })
			end
		end
		gem.gemData, gem.level = oldData, oldLevel
	end
end

result.triggered = {}
for n in pairs(C.triggered) do table.insert(result.triggered, n) end
C.write(result)
