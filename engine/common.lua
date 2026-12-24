-- Shared setup for the analysis scripts: load the build headless, count every skill on the active
-- weapon set toward Full DPS (minions, traps, totems, ...), and expose a measure() helper.
-- Usage inside a script:  local C = dofile(ENGINE_DIR .. "/common.lua"); C.load(xmlPath)
local C = {}

print = function(...)
	local parts = {}
	for i = 1, select("#", ...) do parts[i] = tostring(select(i, ...)) end
	io.stderr:write(table.concat(parts, "\t"), "\n")
end

local HIT_KEYS = { "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken",
	"LightningMaximumHitTaken", "ChaosMaximumHitTaken" }

function C.load(xmlPath)
	if not C.started then dofile("HeadlessWrapper.lua"); C.started = true end  -- slow: engine + game data
	local f = assert(io.open(xmlPath, "r"))
	loadBuildFromXML(f:read("*a"), "companion")
	f:close()
	C.activeSet = build.itemsTab.activeItemSet.useSecondWeaponSet and 2 or 1
	for _, group in ipairs(build.skillsTab.socketGroupList) do
		local set = group.usingSkillSet
		group.includeInFullDPS = group.enabled and (set == nil or set == C.activeSet) or false
	end
	build.calcsTab:BuildOutput()
	C.calc = build.calcsTab:GetMiscCalculator()
	-- The damage we judge by: every skill the build already runs. Skills named after a support gem
	-- (Fiery Death, Bone Shrapnel, ...) are on-death/on-hit triggers PoB assumes fire nonstop; left out.
	local supportNames = {}
	for _, gd in pairs(build.data.gems) do
		if gd.grantedEffect and gd.grantedEffect.support then supportNames[gd.name] = true end
	end
	C.baseNames, C.triggered = {}, {}
	for _, s in ipairs(build.calcsTab.mainOutput.SkillDPS or {}) do
		local name = s.name
		if supportNames[name] or (s.source and supportNames[s.source]) then
			C.triggered[name] = true
		elseif not name:match("^Best ") then  -- "Best Ignite" etc. duplicate a skill's own ailment
			C.baseNames[name] = true
		end
	end
end

-- Compact result of one calculation: hits you can survive, EHP, pools, and DPS per skill
function C.snapshot(out)
	local r = { hits = {}, skills = {} }
	for _, k in ipairs(HIT_KEYS) do r.hits[k] = out[k] end
	r.ehp, r.life, r.es = out.TotalEHP, out.Life, out.EnergyShield
	if out.Minion then  -- the main skill's minion; minion life/res mods apply to all minions alike
		r.minionHits = {}
		for _, k in ipairs(HIT_KEYS) do r.minionHits[k] = out.Minion[k] end
	end
	for _, s in ipairs(out.SkillDPS or {}) do
		local dps = (s.dps or 0) * (s.count or 1)
		if dps ~= dps or dps == math.huge or dps == -math.huge then dps = 0 end  -- NaN/inf -> 0 (JSON-safe)
		table.insert(r.skills, { name = s.name, dps = dps, source = s.source })
	end
	r.dps = 0
	for _, s in ipairs(r.skills) do
		if C.baseNames and C.baseNames[s.name] and not s.source then r.dps = r.dps + s.dps end
	end
	return r
end

-- Recalculate with an optional override ({addNodes=..., removeNodes=...}); dpsOnly skips defences
function C.measure(override, dpsOnly)
	if dpsOnly then
		return C.snapshot(C.calc(override, true, { fullDPSOnly = true }))
	end
	return C.snapshot(C.calc(override, true))
end

function C.write(result)
	local dkjson = require "dkjson"
	io.stdout:write(dkjson.encode(result))
end

return C
