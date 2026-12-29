// Full-picture scenes from a scenes.json. Usage:
//   node scenes.mjs <scenes.json> still 0.1 1.5 3     -> <json dir>/<json name>-stills/<seconds>.jpg   (look at these first)
//   node scenes.mjs <scenes.json> video <out.mp4>      -> picture only; add sound with scripts/assemble.py
// scenes.json names its "layers" folder, made by scripts/cutouts.py. Optional: CHROME=/path/to/chrome, PARALLEL=3 (fewer pictures at once, if layers go missing in busy scenes)
import {bundle} from "@remotion/bundler";
import {openBrowser, renderMedia, renderStill, selectComposition} from "@remotion/renderer";
import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import {fileURLToPath} from "node:url";
const root = path.dirname(fileURLToPath(import.meta.url)), [json, mode, ...rest] = process.argv.slice(2), fail = (m) => { console.error(m); process.exit(1); };
if (!json || !["still", "video"].includes(mode) || !rest.length) fail("usage: node scenes.mjs <scenes.json> still <seconds...> | video <out.mp4>");
const file = path.resolve(json), D = JSON.parse(fs.readFileSync(file, "utf8")), dir = path.resolve(path.dirname(file), (D.layers || "").replace(/^~/, os.homedir()));
if (!D.layers || !fs.existsSync(dir + "/media.json")) fail(`"layers" must point to a folder made by cutouts.py (looked in ${dir})`);
const media = JSON.parse(fs.readFileSync(dir + "/media.json", "utf8")), known = [...fs.readFileSync(root + "/src/scenes/Scenes.tsx", "utf8").matchAll(/^WORK\.(\w+) =/gm)].map((m) => m[1]), bad = [];
let end = 0; D.scenes.forEach((s, i) => { if (Math.abs(s.from - end) > 0.02) bad.push(`scene ${i + 1} starts at ${s.from}, but the one before ends at ${end}`); end = s.to; });
if (Math.abs(end - D.duration) > 0.04) bad.push(`scenes end at ${end}, duration is ${D.duration}`);
const walk = (ls, i, s) => ls.forEach((l) => { const w = `scene ${i + 1}, ${l.type}`; if (!known.includes(l.type)) bad.push(`${w}: unknown layer. Known: ${known.join(" ")}`); if (l.layers) walk(l.layers.map((x) => ({from: l.from, to: l.to, ...x})), i, s); if (l.inside) walk([{type: "clip", from: l.from, ...l.inside}], i, s);
  if (["letters", "bunting"].includes(l.type) && !D.papers) bad.push(`${w}: needs "papers" at the top of the file`);
  if (l.type !== "clip") return; const m = media[l.clip], k = l.kind || "full"; if (!m) return bad.push(`${w}: clip ${l.clip} is not in ${dir}`); if (!m.kinds.includes(k)) return bad.push(`${w}: no "${k}" frames for ${l.clip}; run cutouts.py on it`);
  const a = l.from ?? s.from, b = l.to ?? s.to, src = Array.isArray(l.src) ? [Math.min(...l.src.map((q) => q[1])), Math.max(...l.src.map((q) => q[1]))] : [l.src, l.src + (b - a) * (l.speed ?? 1)];
  if (src[0] < m.offset - 0.02 || src[1] > m.offset + m.frames / m.fps + 0.06) bad.push(`${w}: uses ${l.clip} ${src.map((v) => v.toFixed(2)).join("-")} s, but only ${m.offset}-${(m.offset + m.frames / m.fps).toFixed(2)} was prepared`);
  if (k !== "full") for (const [x, y] of m.breaks || []) if (src[0] < y && src[1] > x) bad.push(`${w}: the cut-out of ${l.clip} breaks at ${x}-${y} s. End the shot before, or slow it down`); });
D.scenes.forEach((s, i) => walk(s.layers, i, s)); if (bad.length) fail(bad.join("\n"));
const inputProps = {fps: 30, width: 1080, height: 1920, ...D, media};
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "scenes-")), ch = {browserExecutable: process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", chromeMode: "chrome-for-testing"};
let code = 0;
try {
  const serveUrl = await bundle({entryPoint: root + "/src/scenes/index.tsx", publicDir: dir, outDir: tmp + "/b", symlinkPublicDir: true, enableCaching: false}), composition = await selectComposition({serveUrl, id: "Scenes", inputProps, ...ch});
  if (mode === "still") { const out = file.replace(/\.json$/, "-stills"); fs.mkdirSync(out, {recursive: true}); const b = await openBrowser("chrome", ch), q = rest.map(Number);
    await Promise.all([0, 1, 2, 3].map(async () => { while (q.length) { const s = q.shift(); await renderStill({serveUrl, composition, inputProps, puppeteerInstance: b, ...ch, frame: Math.min(composition.durationInFrames - 1, Math.round(s * composition.fps)), scale: 0.5, imageFormat: "jpeg", output: `${out}/${s.toFixed(2).padStart(6, "0")}.jpg`}); } })); console.log("stills in " + out);
  } else { const t0 = Date.now(); await renderMedia({serveUrl, composition, inputProps, ...ch, codec: "h264", crf: 14, muted: true, concurrency: Number(process.env.PARALLEL) || Math.max(2, Math.min(8, os.cpus().length - 3)), imageFormat: "jpeg", jpegQuality: 95, outputLocation: path.resolve(rest[0])}); console.log(`${rest[0]}: ${composition.durationInFrames} frames in ${Math.round((Date.now() - t0) / 1000)} s`); }
} catch (e) { console.error(String(e.stack || e)); code = 1; } finally { fs.rmSync(tmp, {recursive: true, force: true}); }
process.exit(code);   // the browser can otherwise keep the process alive after the file is finished
