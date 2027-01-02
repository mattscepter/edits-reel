import React from "react";
import {Easing, continueRender, delayRender, interpolate, random} from "remotion";
import {loadFont as rozha} from "@remotion/google-fonts/RozhaOne";
import {loadFont as cinzel} from "@remotion/google-fonts/Cinzel";
import {loadFont as hanken} from "@remotion/google-fonts/HankenGrotesk";
import {loadFont as dela} from "@remotion/google-fonts/DelaGothicOne";
import {loadFont as news} from "@remotion/google-fonts/Newsreader";

/* Fonts. Add a face here, then name it in scenes.json ("fonts" or a layer's "font"). Any other name is used as an installed font. */
const l = {subsets: ["latin"]} as any;
const LOADED: Record<string, {fontFamily: string; waitUntilDone: () => Promise<unknown>; weight: number; italic?: boolean}> = {
  Rozha: {...rozha("normal", l), weight: 400},
  Cinzel: {...cinzel("normal", {weights: ["700"], ...l}), weight: 700},
  Hanken: {...hanken("normal", {weights: ["700", "800"], ...l}), weight: 700},
  Dela: {...dela("normal", l), weight: 400},
  Newsreader: {...news("italic", {weights: ["500"], ...l}), weight: 500, italic: true},
};
export const face = (name: string) => LOADED[name] ?? {fontFamily: name, weight: 700, italic: false};
export const useFonts = () => {
  const [ok, set] = React.useState(false);
  React.useEffect(() => { let on = true; const h = delayRender("fonts"); Promise.all(Object.values(LOADED).map((f) => f.waitUntilDone())).then(() => { if (on) set(true); continueRender(h); }); return () => { on = false; }; }, []);
  return ok;
};
let cx: CanvasRenderingContext2D | null = null;
/** font size that makes a line exactly this wide */
export const fit = (t: string, font: string, width: number) => { cx = cx || document.createElement("canvas").getContext("2d")!; const f = face(font); cx.font = `${f.italic ? "italic " : ""}${f.weight} 100px '${f.fontFamily}'`; return width / (cx.measureText(t).width / 100); };

/* Movement. Things arrive fast and settle (out), leave by speeding up (in), and the camera eases both ways (both). */
export const EASE: Record<string, (n: number) => number> = {out: Easing.bezier(0.05, 0.7, 0.1, 1), in: Easing.bezier(0.6, 0, 0.9, 0.2), both: Easing.bezier(0.65, 0, 0.35, 1), line: (n) => n, hold: (n) => (n < 1 ? 0 : 1)};
const C = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
export const tw = (v: number, a: number, b: number, x: number, y: number, e = "out") => interpolate(v, [a, b], [x, y], {...C, easing: EASE[e]});
/** a number, or keyframes [[seconds, value, ease?], ...]; the ease is how it travels TO that key */
export type Track = number | [number, number, string?][];
export const val = (k: Track | undefined, t: number, d: number): number => {
  if (k === undefined) return d; if (typeof k === "number") return k;
  if (t <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) if (t < k[i][0]) return tw(t, k[i - 1][0], k[i][0], k[i - 1][1], k[i][1], k[i][2] ?? "out");
  return k[k.length - 1][1];
};
export const R = (s: string, a: number, b: number) => a + random(s) * (b - a);
/** a rough paper edge, as a clip path */
export const torn = (seed: string, d = 3, n = 9) => {
  const p: string[] = [];
  for (let i = 0; i <= n; i++) p.push(`${(i / n) * 100}% ${R(seed + "t" + i, 0, d)}%`);
  for (let i = 0; i <= 3; i++) p.push(`${100 - R(seed + "r" + i, 0, d * 0.5)}% ${(i / 3) * 100}%`);
  for (let i = n; i >= 0; i--) p.push(`${(i / n) * 100}% ${100 - R(seed + "b" + i, 0, d)}%`);
  return `polygon(${p.join(",")})`;
};
