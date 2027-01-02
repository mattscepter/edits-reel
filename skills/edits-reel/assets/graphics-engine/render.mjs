// Usage: GRAPHICS_JSON=/path/to/graphics.json node render.mjs [clipId ...]
// Writes <json dir>/graphics/<id>.mov (ProRes 4444 + alpha) and <id>.png (still).
// Optional: CHROME=/path/to/chrome
import {bundle} from "@remotion/bundler";
import {renderMedia, renderStill, selectComposition} from "@remotion/renderer";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";

const root = path.dirname(fileURLToPath(import.meta.url));
if (!process.env.GRAPHICS_JSON) throw new Error("Set GRAPHICS_JSON to the graphics.json path");
const jsonPath = path.resolve(process.env.GRAPHICS_JSON);
const data = JSON.parse(fs.readFileSync(jsonPath, "utf8"));

const ids = process.argv.slice(2);
const unknown = ids.filter((id) => !data.clips.some((c) => c.id === id));
if (unknown.length) throw new Error(`Unknown clip id(s): ${unknown.join(", ")}`);
const clips = data.clips.filter((c) => !ids.length || ids.includes(c.id));

// If Google Fonts is unreachable, render with fallback fonts instead of hanging.
const fontsOk = await fetch("https://fonts.gstatic.com/", {method: "HEAD", signal: AbortSignal.timeout(8000)})
  .then(() => true, () => false);
if (!fontsOk) console.warn("WARNING: Google Fonts unreachable; using Georgia / Helvetica Neue.");
fs.writeFileSync(path.join(root, "src/data.json"), JSON.stringify({...data, fontsOk}, null, 1));

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "graphics-engine-"));
const browserExecutable = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const chrome = {browserExecutable, chromeMode: "chrome-for-testing"};
const outDir = path.join(path.dirname(jsonPath), "graphics");
fs.mkdirSync(outDir, {recursive: true});

// A frame where every element has finished animating, before the exit fade.
const stillFrame = (clip) => {
  const at = (i) => clip.words.find((w) => w.i === i).at;
  const end = (i) => clip.words.find((w) => w.i === i).end;
  const p = clip.props;
  const last = clip.kind === "title" ? Math.max(...p.rows.map((r) => r.at))
    : clip.kind === "quote" ? Math.max(...p.lines.map((l) => end(l.toWord)))
    : Math.max(...(p.bars || p.items).map((x) => at(x.atWord)));
  return Math.min(Math.round(last * data.fps) + 24, clip.frames - 8);
};

try {
  // caching off: the cache would be written into the (shared, symlinked) node_modules
  const serveUrl = await bundle({entryPoint: path.join(root, "src/index.ts"), outDir: path.join(tmp, "bundle"), enableCaching: false});
  for (const clip of clips) {
    const composition = await selectComposition({serveUrl, id: clip.id, ...chrome});
    const mov = path.join(outDir, `${clip.id}.mov`);
    await renderMedia({serveUrl, composition, ...chrome, codec: "prores", proResProfile: "4444", pixelFormat: "yuva444p10le", imageFormat: "png", muted: true, outputLocation: mov});
    const frame = stillFrame(clip);
    const png = path.join(outDir, `${clip.id}.png`);
    await renderStill({serveUrl, composition, ...chrome, frame, imageFormat: "png", output: png});
    console.log(`${clip.id}: ${mov} + still at frame ${frame}`);
  }
} finally {
  fs.rmSync(tmp, {recursive: true, force: true});
}
