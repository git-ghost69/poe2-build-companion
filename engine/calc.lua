-- Run Path of Building's real calculation engine headless on a build XML file.
-- Usage (run.sh sets paths):  luajit calc.lua <build.xml>   -> prints JSON to stdout
local xmlPath = arg[1]
local f = assert(io.open(xmlPath, "r"), "cannot open " .. tostring(xmlPath))
local xmlText = f:read("*a")
f:close()

-- PoB prints startup chatter on stdout; keep stdout clean for our JSON
local realPrint = print
print = function(...) io.stderr:write(table.concat({ ... }, "\t"), "\n") end

dofile("HeadlessWrapper.lua")
loadBuildFromXML(xmlText, "companion")

local out = build.calcsTab.mainOutput
local result = { player = {}, minion = {} }
for k, v in pairs(out) do
	if type(v) == "number" then result.player[k] = v end
end
if out.Minion then
	for k, v in pairs(out.Minion) do
		if type(v) == "number" then result.minion[k] = v end
	end
end

local dkjson = require "dkjson"
io.stdout:write(dkjson.encode(result))
