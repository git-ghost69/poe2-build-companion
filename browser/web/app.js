// PoE2 Build Companion in the browser: paste a PoB build code, get the dashboard.
// Python (the companion's own code) runs in Pyodide; PoB's engine runs in Web Workers (worker.js).
// Nothing leaves the browser: the build is measured on this computer.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const params = new URLSearchParams(location.search);
// Each engine run peaks near 1.5 GB, so only run two at once on computers with plenty of memory.
const WORKERS = Number(params.get("workers")) || ((navigator.deviceMemory || 4) >= 8 ? 2 : 1);

const $ = (id) => document.getElementById(id);
let glue = null;
let pool = null;

class EnginePool {
  constructor(n, pack) {
    this.queue = [];
    this.waiting = new Map();
    this.nextId = 1;
    this.idle = [];
    this.ready = Promise.all(Array.from({ length: n }, () => new Promise((resolve, reject) => {
      const w = new Worker("worker.js");
      w.onerror = (e) => reject(new Error(e.message || "engine worker failed to start"));
      w.onmessage = (event) => {
        const msg = event.data;
        if (msg.type === "ready") { this.idle.push(w); this.pump(); resolve(); return; }
        const job = this.waiting.get(msg.id);
        this.waiting.delete(msg.id);
        this.idle.push(w);
        this.pump();
        if (msg.ok) job.resolve(msg.out);
        else job.reject(new Error(`PoB's engine stopped with an error:\n${msg.err.slice(-1500)}`));
      };
      w.postMessage({ type: "init", pack: pack.slice(0) });
    })));
  }

  run(script, xmls, parts) {
    return new Promise((resolve, reject) => {
      this.queue.push({ id: this.nextId++, script, xmls, parts, resolve, reject });
      this.pump();
    });
  }

  pump() {
    while (this.idle.length && this.queue.length) {
      const job = this.queue.shift();
      this.waiting.set(job.id, job);
      this.idle.shift().postMessage({ type: "run", id: job.id, script: job.script, xmls: job.xmls, parts: job.parts });
    }
  }
}

async function loadPython() {
  await new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = PYODIDE + "pyodide.js";
    s.onload = resolve;
    s.onerror = () => reject(new Error("couldn't load Python (Pyodide)"));
    document.head.appendChild(s);
  });
  const py = await loadPyodide({ indexURL: PYODIDE });
  const files = await (await fetch("py/files.json")).json();
  for (const name of files) {
    const data = new Uint8Array(await (await fetch("py/" + name)).arrayBuffer()); // bytes: the font is binary
    const path = "/home/pyodide/app/" + name;
    py.FS.mkdirTree(path.slice(0, path.lastIndexOf("/")));
    py.FS.writeFile(path, data);
  }
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide/app')");
  return py.pyimport("glue");
}

async function setup() {
  status("Getting ready: downloading Path of Building's engine and Python (about 20 MB, once)…");
  try {
    const pack = await (await fetch("engine.pack.gz")).arrayBuffer();
    pool = new EnginePool(WORKERS, pack);
    [glue] = await Promise.all([loadPython(), pool.ready]);
    status("Ready. Paste a build code and press Analyse.");
    $("go").disabled = false;
  } catch (e) {
    status("Couldn't start: " + e.message, true);
  }
}

let timer = null;
function status(text, isError = false, started = null) {
  clearInterval(timer);
  const el = $("status");
  el.className = isError ? "error" : "";
  const draw = () => {
    const s = started ? Math.round((Date.now() - started) / 1000) : null;
    el.textContent = text + (s !== null ? `  ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}` : "");
  };
  draw();
  if (started) timer = setInterval(draw, 1000);
}

// The dashboard sits in an iframe sized to its content, so the page has one scrollbar.
// Each update keeps the scroll position and which sections were open.
function sectionName(d) { const s = d.querySelector("summary"); return s ? s.textContent.trim() : ""; }

function show(html) {
  const frame = $("result");
  const open = {};
  frame.contentDocument?.querySelectorAll("details").forEach((d) => { open[sectionName(d)] = d.open; });
  const y = window.scrollY;
  if (frame.offsetHeight) frame.style.minHeight = frame.offsetHeight + "px"; // no jump while the new page loads
  frame.onload = () => {
    const doc = frame.contentDocument;
    doc.querySelectorAll("details").forEach((d) => { if (sectionName(d) in open) d.open = open[sectionName(d)]; });
    doc.documentElement.style.overflowY = "hidden";
    doc.documentElement.classList.add("embedded"); // the page behind shows through, embers included
    const fit = () => { frame.style.height = doc.documentElement.offsetHeight + "px"; };
    new ResizeObserver(fit).observe(doc.documentElement); // sections opening, narrower screens
    fit();
    frame.style.minHeight = "";
    window.scrollTo(0, y);
  };
  frame.srcdoc = html;
  frame.hidden = false;
  $("divider").hidden = false;
}

async function analyse() {
  let xml;
  try {
    xml = glue.to_xml($("code").value);
  } catch (e) {
    status("That doesn't look like a Path of Building build code. In PoB: Import/Export Build → Generate → Copy.", true);
    return;
  }
  $("go").disabled = true;
  const started = Date.now();
  try {
    show(glue.first_page(xml));
    status("Measuring your items and upgrade priorities…", false, started);
    const priorities = (async () => {
      const base = await pool.run("calc.lua", [xml]);
      const jobs = JSON.parse(glue.plan(xml, base));
      glue.priorities_done(await pool.run("calc.lua", jobs));
    })();
    const [, items] = await Promise.all([priorities, pool.run("analyse.lua", [xml], "items")]);
    show(glue.items_done(xml, items));
    status("Items done. Measuring your passive tree and gems…", false, started);
    const [tree, gems] = await Promise.all([
      pool.run("analyse.lua", [xml], "tree"),
      pool.run("analyse.lua", [xml], "gems"),
    ]);
    show(glue.all_done(xml, tree, gems));
    const s = Math.round((Date.now() - started) / 1000);
    status(`Done in ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}.`);
  } catch (e) {
    status("Something went wrong: " + e.message, true);
  } finally {
    $("go").disabled = false;
  }
}

$("go").addEventListener("click", analyse);
setup();
