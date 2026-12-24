// Runs Path of Building's engine (Lua compiled to WebAssembly) off the main thread.
// Messages in:  {type: "init", pack: ArrayBuffer}            -> {type: "ready"}
//               {type: "run", id, script, xmls: [..], parts} -> {type: "done", id, ok, out, err}
// Each run gets a fresh Lua instance, so memory from one run is released before the next.
importScripts("lua.js");

let wasmModule = null;
let files = null;

async function gunzip(buffer) {
  const stream = new Blob([buffer]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

function unpack(bytes) {  // format: see browser/pack.py
  const n = new DataView(bytes.buffer, bytes.byteOffset).getUint32(0, true);
  const index = JSON.parse(new TextDecoder().decode(bytes.subarray(4, 4 + n)));
  let off = 4 + n;
  return index.map(([path, size]) => {
    const data = bytes.subarray(off, off + size);
    off += size;
    return [path, data];
  });
}

async function run({ script, xmls, parts }) {
  const out = [];
  const err = [];
  const env = {
    LUA_PATH: "/pob/runtime/lua/?.lua;/pob/runtime/lua/?/init.lua;;",
    ENGINE_DIR: "/app/engine",
    PARTS: parts || "items,tree,gems",
  };
  const lua = await createLua({
    noInitialRun: true,
    preRun: [(mod) => Object.assign(mod.ENV, env)],  // read once at start-up, so set it before
    print: (line) => out.push(line),
    printErr: (line) => { err.push(line); if (err.length > 200) err.shift(); },
    instantiateWasm: (imports, receive) => {
      WebAssembly.instantiate(wasmModule, imports).then((instance) => receive(instance, wasmModule));
      return {};
    },
  });
  const made = new Set();
  for (const [path, data] of files) {
    const dir = path.slice(0, path.lastIndexOf("/"));
    if (!made.has(dir)) { lua.FS.mkdirTree(dir); made.add(dir); }
    lua.FS.writeFile(path, data);
  }
  lua.FS.mkdirTree("/job");
  const paths = xmls.map((xml, i) => {
    lua.FS.writeFile(`/job/build${i}.xml`, xml);
    return `/job/build${i}.xml`;
  });
  lua.FS.chdir("/pob/src");
  let code;
  try {
    code = lua.callMain(["/app/compat.lua", `/app/engine/${script}`, ...paths]);
  } catch (e) {
    if (e && e.name === "ExitStatus") code = e.status;
    else throw e;
  }
  return { ok: code === 0 || code === undefined, out: out.join("\n"), err: err.join("\n") };
}

onmessage = async (event) => {
  const msg = event.data;
  try {
    if (msg.type === "init") {
      wasmModule = await WebAssembly.compileStreaming(fetch("lua.wasm"));
      files = unpack(await gunzip(msg.pack));
      postMessage({ type: "ready" });
    } else if (msg.type === "run") {
      postMessage({ type: "done", id: msg.id, ...(await run(msg)) });
    }
  } catch (e) {
    postMessage({ type: "done", id: msg.id, ok: false, out: "", err: String(e && e.stack || e) });
  }
};
