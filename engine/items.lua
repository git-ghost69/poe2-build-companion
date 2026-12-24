-- Item report inside Path of Building: for each equipped item, remove each mod (and then the whole item)
-- using PoB's own item objects, recalculate, restore. Avoids editing item text, which PoB re-parses
-- (uniques get re-matched against its database and rolls shift).
-- Usage (via run.sh):  luajit items.lua <build.xml>  -> JSON on stdout
local xmlPath = arg[1]

print = function(...)
	local parts = {}
	for i = 1, select("#", ...) do parts[i] = tostring(select(i, ...)) end
	io.stderr:write(table.concat(parts, "\t"), "\n")
end

dofile("HeadlessWrapper.lua")
local f = assert(io.open(xmlPath, "r"))
loadBuildFromXML(f:read("*a"), "companion")
f:close()

local KEYS = { "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken", "LightningMaximumHitTaken",
	"ChaosMaximumHitTaken", "TotalEHP", "CombinedDPS", "Life", "EnergyShield" }

local function snapshot()
	build.calcsTab:BuildOutput()
	local out = build.calcsTab.mainOutput
	local r = { player = {}, minion = {} }
	for _, k in ipairs(KEYS) do
		r.player[k] = out[k]
		if out.Minion then r.minion[k] = out.Minion[k] end
	end
	return r
end

local function text(modLine)
	local line = itemLib.applyRange(modLine.line, modLine.range or main.defaultItemAffixQuality or 0.5, modLine.valueScalar)
	return (line:gsub("%^x%x%x%x%x%x%x", ""):gsub("%^%d", ""))
end

local function openCount(list)
	local n = 0
	for _, a in ipairs(list or {}) do
		if a.modId == "None" then n = n + 1 end
	end
	return n
end

local result = { base = snapshot(), items = {} }
local tab = build.itemsTab
local slotNames = {}
for name, slot in pairs(tab.slots) do
	if not slot.nodeId and slot.selItemId and slot.selItemId ~= 0 then table.insert(slotNames, name) end
end
table.sort(slotNames)

for _, name in ipairs(slotNames) do
	local slot = tab.slots[name]
	local item = tab.items[slot.selItemId]
	-- skip flasks/charms and the weapon set that isn't active
	local skip = name:match("^Flask") or name:match("^Charm") or (slot.weaponSet and slot.weaponSet ~= (tab.activeItemSet.useSecondWeaponSet and 2 or 1))
	if item and not skip then
		local entry = { slot = name, name = item.name, rarity = item.rarity, mods = {},
			openPrefixes = openCount(item.prefixes), openSuffixes = openCount(item.suffixes) }
		for _, listName in ipairs({ "implicitModLines", "explicitModLines" }) do
			local list = item[listName]
			for idx = 1, #list do
				local modLine = list[idx]
				if modLine.modList and #modLine.modList > 0 and not modLine.line:match("^Grants Skill") then
					local saved = table.remove(list, idx)
					item:BuildModList()
					local r = snapshot()
					table.insert(list, idx, saved)
					item:BuildModList()
					table.insert(entry.mods, { text = text(saved), kind = listName == "implicitModLines" and "implicit" or "explicit",
						affix = saved.prefix and "prefix" or saved.suffix and "suffix" or "", crafted = saved.crafted and true or false,
						result = r })
				end
			end
		end
		local old = slot.selItemId
		slot.selItemId = 0
		entry.unequipped = snapshot()
		slot.selItemId = old
		table.insert(result.items, entry)
	end
end

local dkjson = require "dkjson"
io.stdout:write(dkjson.encode(result))
