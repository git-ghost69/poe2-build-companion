-- Run Path of Building's real calculation engine headless on one or more build XML files.
-- Usage (run.sh sets paths):  luajit calc.lua <a.xml> [b.xml ...]  -> JSON array on stdout, one result per file
local paths = { ... }

-- PoB prints startup chatter on stdout; keep stdout clean for our JSON
print = function(...)
	local parts = {}
	for i = 1, select("#", ...) do parts[i] = tostring(select(i, ...)) end
	io.stderr:write(table.concat(parts, "\t"), "\n")
end

dofile("HeadlessWrapper.lua")  -- slow part: loads the engine and game data once

local function numbers(t)
	local r = {}
	for k, v in pairs(t or {}) do
		if type(v) == "number" then r[k] = v end
	end
	return r
end

local results = {}
for i, path in ipairs(paths) do
	local f = assert(io.open(path, "r"), "cannot open " .. tostring(path))
	local xmlText = f:read("*a")
	f:close()
	loadBuildFromXML(xmlText, "companion")
	local out = build.calcsTab.mainOutput
	results[i] = { player = numbers(out), minion = numbers(out.Minion) }
end

local dkjson = require "dkjson"
io.stdout:write(dkjson.encode(results))
