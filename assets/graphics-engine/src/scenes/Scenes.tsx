import React from "react";
import {AbsoluteFill, Img, getInputProps, staticFile, useCurrentFrame} from "remotion";
import {R, Track, face, fit, torn, tw, useFonts, val} from "./kit";

/** Full-picture scenes, described in scenes.json. A scene is a stack of layers, back to front. Fields: references/effects.md */
type L = {type: string; from?: number; to?: number; [k: string]: any};
type Data = {fps: number; width: number; height: number; duration: number; style: "room" | "paper"; colors: Record<string, string>; fonts?: Record<string, string>; papers?: [string, string][];
  media: Record<string, {offset: number; fps: number; frames: number}>; captions?: {from: number; to: number; words: [string, number][]}[]; captionY?: number; captionSize?: number; captionLook?: {look?: "plain" | "strip" | "box"; font?: string; size?: number; y?: number; color?: string; highlight?: string}; scenes: {from: number; to: number; layers: L[]}[]};
const D = getInputProps() as unknown as Data;      // each render gets its own, so several can run at once
const col = (c: string | undefined, d: string) => (c ? D.colors[c] ?? c : D.colors[d] ?? d);
const PAPER = D.style === "paper", INK = col("ink", "#111"), CAP = {look: PAPER ? "strip" : "plain", size: D.captionSize ?? 62, y: D.captionY ?? 1430, ...D.captionLook};      // no colours or fonts of its own: they come from the brand file or scenes.json
const FONTS: Record<string, string> = {...D.fonts};
const font = (l: L, d: string) => { const n = l.font ?? d; return FONTS[n] ?? n; };
const fr = (s: number) => Math.round(s * D.fps);
const style = (n: string): React.CSSProperties => { const f = face(n); return {fontFamily: `'${f.fontFamily}'`, fontWeight: f.weight, fontStyle: f.italic ? "italic" : "normal"}; };
const WORK: Record<string, React.FC<{l: L; t: number; f: number; k: number}>> = {};
const shade = "0 7px 7px rgba(40,10,0,.38)";

/* ---------- footage ---------- */
WORK.clip = ({l, t, f}) => {
  const m = D.media[l.clip], kind = l.kind ?? "full", step = l.step ?? (PAPER && kind !== "full" ? 2 : 1);
  const ts = step > 1 ? t - (f % step) / D.fps : t;
  const src = Array.isArray(l.src) ? val(l.src.map(([a, b]: number[]) => [a, b, "line"]) as Track, ts, 0) : l.src + (ts - l.from!) * (l.speed ?? 1);
  const n = Math.max(0, Math.min(m.frames - 1, Math.round((src - m.offset) * m.fps)));
  const j = Math.floor(f / 6), wob = l.wobble ?? (PAPER && kind === "paper"), id = l.clip + (l.seed ?? "");
  const x = val(l.x, t, 0) + (wob ? R(id + j, -2, 2) : 0), y = val(l.y, t, 0), r = val(l.rot, t, 0) + (wob ? R(id + "r" + j, -0.35, 0.35) : 0), b = val(l.blur, t, 0), dim = val(l.dim, t, 1);
  const shadow = l.shadow ?? (kind === "cut" ? "0 6px 26px rgba(20,0,0,.36)" : kind === "paper" ? "0 14px 14px rgba(40,10,0,.45)" : "");
  const fl = [shadow && kind !== "full" ? `drop-shadow(${shadow})` : "", dim !== 1 ? `brightness(${dim}) saturate(${1 + (1 - dim) * 0.9})` : "", b > 0.05 ? `blur(${b}px)` : ""].join(" ").trim();
  return <Img src={staticFile(`${l.clip}/${kind}/${String(n).padStart(4, "0")}.${kind === "full" ? "jpg" : "webp"}`)} style={{position: "absolute", inset: 0, width: D.width, height: D.height, opacity: val(l.opacity, t, 1), transform: `translate(${x}px,${y}px) rotate(${r}deg) scale(${val(l.scale, t, 1)})`, transformOrigin: l.origin ?? "50% 50%", filter: fl || undefined}} />;
};

/* ---------- words ---------- */
/** an outline that fills up at `fill` seconds: a worry, then its answer */
const Hollow: React.FC<{l: L; t: number; size: number}> = ({l, t, size}) => { const c = col(l.color, "text"), p = l.fill === undefined ? 0 : tw(t, l.fill, l.fill + (l.fillOver ?? 0.3), 0, 100, "both");
  return <><span style={{color: "transparent", WebkitTextStroke: `${Math.max(3, size * 0.018)}px ${c}`}}>{l.text}</span><span style={{position: "absolute", left: 0, top: 0, color: col(l.fillColor, l.color ?? "text"), clipPath: `inset(${130 - p * 1.6}% -5% -30% -5%)`}}>{l.text}</span></>; };
/** one big word. enter: still slam whip rise spread. Put it before a "cut" clip in the list and it stands behind the person. */
WORK.word = ({l, t, k}) => {
  const size = l.size ?? fit(l.text, font(l, "big"), l.w ?? 1000), p = tw(k, -1, 9, 0, 1), b = (1 - p) * 14, e = l.enter ?? "still";
  const st: React.CSSProperties = e === "slam" ? {transform: `scale(${1.7 - 0.7 * p})`, filter: `blur(${b}px)`} : e === "whip" ? {transform: `translateX(${(1 - p) * -1150}px) skewX(${(1 - p) * -14}deg)`, filter: `blur(${b}px)`}
    : e === "rise" ? {transform: `translateY(${(1 - tw(k, -1, 13, 0, 1)) * 620}px)`} : e === "spread" ? {transform: `scaleX(${0.35 + 0.65 * tw(k, -1, 12, 0, 1)})`, opacity: tw(k, -1, 3, 0, 1)} : e === "fade" ? {opacity: tw(k, 0, 8, 0, 1)} : {};
  const out = l.exit === "none" ? 0 : tw(t, l.to! - 0.16, l.to!, 0, 1, "in");
  return <div style={{position: "absolute", left: l.left ?? 0, right: l.right ?? 0, top: l.y, transform: `scale(${val(l.scale, t, 1)})`, transformOrigin: l.origin ?? "50% 50%", mixBlendMode: l.onSurface ? "multiply" : undefined}}><div style={{opacity: 1 - out}}><div style={{...style(font(l, "big")), textAlign: l.align ?? "center", fontSize: size, lineHeight: 0.8, whiteSpace: "nowrap", color: col(l.color, "text"), textShadow: l.shadow ? "0 2px 14px rgba(0,0,0,.7)" : undefined, ...st}}><span data-text={l.text} style={{position: "relative", display: "inline-block"}}>{l.hollow ? <Hollow l={l} t={t} size={size} /> : l.text}{l.strike !== undefined && t >= l.strike ? <span style={{position: "absolute", left: "-3%", top: "44%", height: size * 0.11, width: `${tw(t, l.strike, l.strike + 0.2, 0, 106)}%`, background: col(l.strikeColor, "accent"), transform: "rotate(-3deg)", borderRadius: size * 0.05}} /> : null}</span></div></div></div>;
};
/** a number that counts: a, b, over seconds, plus any field of `word`. text may hold # for the number */
WORK.count = ({l, t, f, k}) => { const W = WORK.word, n = Math.round(tw(t, l.from!, l.from! + (l.over ?? 1), l.a ?? 0, l.b, "both")); return <W l={{...l, text: (l.text ?? "#").replace("#", String(n)), size: l.size ?? 420}} t={t} f={f} k={k} />; };
/** one word multiplying until it fills the picture: too many of something */
WORK.crowd = ({l, t}) => { const rows = l.rows ?? 9, cols = l.cols ?? 3, N = rows * cols, n = Math.floor(tw(t, l.from!, l.from! + (l.over ?? 1.8), 1, N, "in")), order = [...Array(N)].map((_, i) => i).sort((a, b) => R("c" + a, 0, 1) - R("c" + b, 0, 1)); const on = new Set(order.slice(0, n)), cw = D.width / cols, ch = (l.h ?? 1200) / rows;
  return <div style={{opacity: val(l.opacity, t, 1)}}>{order.map((i) => on.has(i) ? <div key={i} style={{position: "absolute", left: (i % cols) * cw, top: (l.y ?? 220) + Math.floor(i / cols) * ch, width: cw, textAlign: "center", ...style(font(l, "big")), fontSize: fit(l.text, font(l, "big"), cw * 0.86), lineHeight: 1, color: col(l.color, "text")}}>{l.text}</div> : null)}</div>; };
/** letters cut from different papers and stuck down one by one */
WORK.letters = ({l, f, k}) => {
  const {text: t, w, h, gap = -6, every = 2, seed = l.text, papers} = l, P = D.papers!, use: number[] = papers ?? P.map((_, i) => i), F = font(l, "cut"), W = [...t].length * (w + gap) - gap, left = l.x ?? (D.width - W) / 2, j = Math.floor(f / 6);
  return <>{[...t].map((ch: string, i: number) => { const q = l.placed ? 99 : k - i * every; if (q < 0 || ch === " ") return null;
    const [bg, fg] = P[use[(i * 5 + Math.floor(R(seed, 0, 3))) % use.length]], s = q < 2 ? 1.45 : q < 4 ? 0.94 : 1, r = R(seed + i, -7, 7) + R(seed + i + j, -1.1, 1.1) + (q < 2 ? 14 : 0);
    return <div key={i} data-text={ch} data-of={t} style={{position: "absolute", left: left + i * (w + gap), top: l.y + R(seed + "y" + i, -14, 14), width: w, height: h, transform: `rotate(${r}deg) scale(${s})`, filter: `drop-shadow(${shade})`, zIndex: i}}>
      <div style={{width: "100%", height: "100%", background: col(bg, bg), clipPath: torn(seed + i, 7, 5), display: "flex", alignItems: "center", justifyContent: "center", ...style(F), fontSize: h * (l.letterSize ?? 0.74), lineHeight: 1, color: col(fg, fg)}}>{ch}</div></div>; })}</>;
};
const Strip: React.FC<{l: L; f: number; k: number; children: React.ReactNode}> = ({l, f, k, children}) => (
  <div style={{position: "absolute", left: l.x ?? 0, right: -(l.x ?? 0), top: l.y, display: "flex", justifyContent: "center", transform: `translateX(${k < 2 ? -260 : k < 4 ? 26 : 0}px) rotate(${(l.rot ?? -3) + R(l.seed + Math.floor(f / 6), -0.5, 0.5)}deg)`, filter: "drop-shadow(0 8px 8px rgba(40,10,0,.4))"}}>
    <div data-text={l.text ?? "caption"} data-cap={l.type === "strip" && l.cap ? 1 : undefined} style={{background: col(l.color, "paper"), color: col(l.ink, INK), clipPath: torn(l.seed, 9, 14), padding: "16px 44px 20px", ...style(font(l, "body")), fontWeight: 800, fontSize: l.size ?? 70, lineHeight: 1.1, whiteSpace: "nowrap"}}>{children}</div></div>);
/** a torn strip of paper with a short line on it */
WORK.strip = ({l, f, k}) => <Strip l={{seed: l.text, ...l}} f={f} k={k}>{l.text}</Strip>;
/** a rubber stamp */
WORK.stamp = ({l, k}) => <div style={{position: "absolute", left: 90, right: 90, top: l.y, height: 250, transform: `rotate(${l.rot ?? -9}deg) scale(${k < 1 ? 1.7 : k < 3 ? 0.95 : 1})`, background: col(l.color, "paper"), clipPath: torn("stamp" + l.text, 6, 12), display: "flex", alignItems: "center", justifyContent: "center"}}>
  <div data-text={l.text} style={{border: `12px solid ${col(l.ink, "accent")}`, borderRadius: 18, padding: "10px 34px 20px", ...style(font(l, "cut")), fontSize: l.size ?? Math.min(150, fit(l.text, font(l, "cut"), 700)), lineHeight: 1, color: col(l.ink, "accent")}}>{l.text}</div></div>;
/** party flags on a string, one letter each */
WORK.bunting = ({l, f, k}) => { const n = l.text.length, gap = 984 / n, P = D.papers!, use: number[] = l.papers ?? P.map((_, i) => i), y0 = l.y ?? 100;
  return <><svg width={1080} height={420} style={{position: "absolute", top: y0, left: 0}}><path d="M-10 40 Q540 210 1090 40" stroke={INK} strokeWidth={5} fill="none" /></svg>
    {[...l.text].map((ch: string, i: number) => { const q = k - i * 2, x = 54 + i * gap, w = Math.min(150, gap - 12); if (q < 0) return null; const [bg, fg] = P[use[i % use.length]];
      return <div key={i} style={{position: "absolute", left: x, top: y0 + 36 + 85 * (1 - Math.pow((x + w / 2 - 540) / 540, 2)), width: w, height: w * 1.4, transformOrigin: "50% 0", transform: `rotate(${Math.sin(Math.floor(f / 3) * 3 / 7 + i) * (q < 14 ? 13 : 4)}deg)`, filter: "drop-shadow(0 7px 6px rgba(40,10,0,.35))"}}><div style={{width: "100%", height: "100%", background: col(bg, bg), color: col(fg, fg), clipPath: "polygon(0 0,100% 2%,52% 100%)", textAlign: "center", ...style(font(l, "cut")), fontSize: w * 0.59, lineHeight: `${w * 0.79}px`}}>{ch}</div></div>; })}</>; };

/* ---------- paper world ---------- */
const Tex: React.FC<{o: number}> = ({o}) => <Img src={staticFile("paper.png")} style={{position: "absolute", inset: 0, width: "100%", height: "100%", mixBlendMode: "multiply", opacity: o}} />;
/** coloured card. floor: a second colour from floorY down */
WORK.card = ({l}) => <AbsoluteFill style={{background: col(l.color, "bg")}}>{l.floor ? <div style={{position: "absolute", left: 0, right: 0, top: l.floorY ?? 930, bottom: -20, background: col(l.floor, "bg"), clipPath: torn("floor", 2, 16)}} /> : null}<Tex o={0.85} /></AbsoluteFill>;
/** a paper surface in front of someone's legs: a table, a counter, a ground line */
WORK.table = ({l}) => <div style={{position: "absolute", left: -20, right: -20, top: l.y, bottom: -40, filter: "drop-shadow(0 -8px 10px rgba(40,10,0,.35))"}}><div style={{width: "100%", height: "100%", background: col(l.color, "paper"), clipPath: torn("cloth", 3, 20)}} /></div>;
WORK.balloons = ({l, t, f}) => { const q = Math.floor(f / 3) * 3; return <>{(l.items as [number, number, number, string][]).map(([x, y, r, c], i) => { const s = "b" + i + (l.seed ?? "");
  return <svg key={i} width={r * 2.4} height={r * 5} viewBox="0 0 240 500" style={{position: "absolute", left: x + Math.sin(q / 14 + R(s, 0, 6)) * 9, top: y - (t - l.from!) * (l.rise ?? 150) * (0.8 + R(s + "v", 0, 0.4)), transform: `rotate(${Math.sin(q / 17 + R(s, 0, 6)) * 4}deg)`, filter: "drop-shadow(0 8px 8px rgba(40,10,0,.35))"}}><path d="M120 236 Q100 330 128 400 T118 500" stroke={INK} strokeWidth={3} fill="none" opacity={0.6} /><path d="M120 10C190 10 218 66 212 118C206 176 160 224 126 232L138 252H102L114 232C80 224 34 176 28 118C22 66 50 10 120 10Z" fill={col(c, c)} /><path d="M66 60Q80 36 104 32" stroke="#fff" strokeWidth={10} strokeLinecap="round" fill="none" opacity={0.55} /></svg>; })}</>; };
/** any flat shape cut from paper, as SVG path data: a skyline, a leaf, a road, a logo outline the client owns */
WORK.shape = ({l, t}) => <svg width={l.w ?? 1080} height={l.h ?? 900} viewBox={l.viewBox ?? "0 0 1080 900"} style={{position: "absolute", left: val(l.x, t, 0), top: val(l.y, t, 0), transform: `rotate(${val(l.rot, t, 0)}deg) scale(${val(l.scale, t, 1)})`, filter: "drop-shadow(0 -4px 8px rgba(40,10,0,.32))"}}><path d={l.path} fill={col(l.color, "dark")} fillRule="evenodd" /></svg>;
/** two paper doors that swing open. Put it last in the scene. */
WORK.doors = ({l, t, f}) => { const o = tw(t - (f % 2) / D.fps, l.from! + 0.1, l.from! + 0.5, 0, 1); return <>{[0, 1].map((d) => <div key={d} style={{position: "absolute", top: 0, [d ? "right" : "left"]: 0, width: 541, height: 1920, transformOrigin: d ? "100% 50%" : "0 50%", transform: `perspective(1600px) rotateY(${(d ? 1 : -1) * o * -104}deg)`, backfaceVisibility: "hidden", background: col(l.color, "bg"), boxShadow: "0 0 40px rgba(40,10,0,.5)"} as any}><Tex o={0.6} />
  {[150, 800, 1370].map((y, i) => <div key={i} style={{position: "absolute", left: 80, right: 80, top: y, height: i ? 440 : 560, border: `12px solid ${col(l.ink, "dark")}`, borderRadius: i ? 8 : "240px 240px 8px 8px", opacity: 0.85}} />)}<div style={{position: "absolute", top: 960, [d ? "left" : "right"]: 26, width: 44, height: 44, borderRadius: 30, background: col(l.ink, "dark")} as any} /></div>)}</>; };
/** short lines bursting from a point: something lands */
WORK.burst = ({l, k}) => k > 7 ? null : <svg width={1080} height={1920} style={{position: "absolute", inset: 0}}>{[...Array(9)].map((_, i) => { const a = Math.PI + (i / 8) * Math.PI, r = (l.r ?? 330) + Math.floor(k / 2) * 32, X = l.x ?? 540, Y = l.y ?? 1430; return <line key={i} x1={X + Math.cos(a) * r} y1={Y + Math.sin(a) * r * 0.75} x2={X + Math.cos(a) * (r + 90)} y2={Y + Math.sin(a) * (r + 90) * 0.75} stroke={col(l.color, "dark")} strokeWidth={14} strokeLinecap="round" />; })}</svg>;
/** everything before it tears open to show real footage. inside: a clip layer */
WORK.tear = ({l, t, f}) => { const len = l.over ?? 0.47, q = Math.floor(f / 2) * 2 / D.fps, r = tw(q, l.from!, l.from! + len, 8, 135, "in"), cxp = l.cx ?? 50, cy = l.cy ?? 60;
  const pts = (m: number) => `polygon(${[...Array(26)].map((_, i) => { const a = (i / 26) * 6.283, rr = r * m * (1 + R("h" + (l.seed ?? "") + i, -0.13, 0.13)); return `${cxp + Math.cos(a) * rr}% ${cy + Math.sin(a) * rr * 0.6}%`; }).join(",")})`;
  const Clip = WORK.clip, open = r > 130;
  return <><AbsoluteFill style={{background: col(l.rim, "paper"), clipPath: open ? undefined : pts(1.12)}} /><AbsoluteFill style={{clipPath: open ? undefined : pts(1)}}><Clip l={{from: l.from, to: l.to, step: 1, ...l.inside}} t={t} f={f} k={0} /></AbsoluteFill></>; };
/** footage (or any layers) seen through a shape. shape: torn | box | circle | an SVG path in the window's own pixels. The layers inside keep their full-frame positions. */
WORK.window = ({l, t, f}) => { const {w, h, shape = "torn", seed = "w", rim} = l, x = val(l.x, t, 0), y = val(l.y, t, 0), m = rim ? l.rimSize ?? 16 : 0;
  const cut = (g: number) => shape === "circle" ? `ellipse(${w / 2 + g}px ${h / 2 + g}px at 50% 50%)` : shape === "box" ? undefined : shape === "torn" ? torn(seed, l.rough ?? 6, 7) : `path('${shape}')`;
  const pane = (g: number, body: React.ReactNode, bg?: string) => <div style={{position: "absolute", left: -g, top: -g, width: w + 2 * g, height: h + 2 * g, overflow: "hidden", clipPath: cut(g), background: bg}}>{body}</div>;
  return <div style={{position: "absolute", left: x, top: y, width: w, height: h, transform: `rotate(${val(l.rot, t, 0)}deg) scale(${val(l.scale, t, 1)})`, filter: rim ? "drop-shadow(0 10px 12px rgba(20,5,0,.4))" : undefined}}>{rim && shape !== "circle" && shape !== "box" && shape !== "torn" ? null : rim ? pane(m, null, col(rim, rim)) : null}
    {pane(0, <div style={{position: "absolute", left: -(l.lookX ?? x), top: -(l.lookY ?? y), width: D.width, height: D.height}}><Stack layers={l.layers} from={l.from!} to={l.to!} t={t} f={f} /></div>)}</div>; };
/** words printed on a real surface that moves: a box, a plate, a wall in a moving shot. quads: where the surface's corners are in each picture, made by scripts/track.py.
 *  lines: [{text, size, font?, color?, y?}] on a sheet of w by h that is stretched onto the surface. Uses the same clip and src as the picture under it. */
const quadM = (w: number, h: number, q: number[]) => { const [x0, y0, x1, y1, x2, y2, x3, y3] = q, dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3, dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3, d = dx1 * dy2 - dx2 * dy1, g = (dx3 * dy2 - dx2 * dy3) / d, k = (dx1 * dy3 - dx3 * dy1) / d;
  const a = x1 - x0 + g * x1, b = x3 - x0 + k * x3, c = y1 - y0 + g * y1, e = y3 - y0 + k * y3; return `matrix3d(${[a / w, c / w, 0, g / w, b / h, e / h, 0, k / h, 0, 0, 1, 0, x0, y0, 0, 1].join(",")})`; };
WORK.print = ({l, t}) => { const m = D.media[l.clip], src = Array.isArray(l.src) ? val(l.src.map(([a, b]: number[]) => [a, b, "line"]) as Track, t, 0) : l.src + (t - l.from!) * (l.speed ?? 1), n = Math.max(0, Math.min(m.frames - 1, Math.round((src - m.offset) * m.fps))), q = l.quads[n]; if (!q) return null;
  const inPlace: React.CSSProperties = {position: "absolute", inset: 0, transform: `translate(${val(l.x, t, 0)}px,${val(l.y, t, 0)}px) rotate(${val(l.rot, t, 0)}deg) scale(${val(l.scale, t, 1)})`, transformOrigin: l.origin ?? "50% 50%", opacity: val(l.opacity, t, 1) * tw(t, l.from! - 0.03, l.from! + (l.placed ? 0 : 0.1), 0, 1), mixBlendMode: l.solid ? undefined : "multiply"};
  return <div style={inPlace}><div style={{position: "absolute", left: 0, top: 0, width: l.w, height: l.h, transformOrigin: "0 0", transform: quadM(l.w, l.h, q), display: "flex", flexDirection: "column", justifyContent: "center", alignItems: l.align === "left" ? "flex-start" : "center", backfaceVisibility: "hidden"}}>{l.img ? <Img src={staticFile(l.img)} style={{width: "100%", height: "100%"}} /> : l.lines.map((x: any, i: number) => <span key={i} data-text={x.text} style={{...style(font(x, l.font ?? "big")), fontSize: x.size, lineHeight: 1.02, whiteSpace: "nowrap", color: col(x.color ?? l.color, "ink"), marginTop: x.y ?? 0}}>{x.text}</span>)}</div></div>; };
/** a handwritten note, written as you watch, with an arrow drawn to what it is about. x y: top left of the words. arrow: SVG path on the full picture; head: [x, y, angle] of its tip */
WORK.note = ({l, t, k}) => { const rows: string[] = l.text.split("\n"), chars = Math.floor(l.placed ? 999 : k * (l.rate ?? 1.4)), dx = Math.floor(k / 5) % 2 ? 0.2 : -0.2; let used = 0; const p = l.placed ? 1 : tw(t, l.from! + 0.12, l.from! + 0.42, 0, 1, "both"), c = col(l.color, "text"), out = l.exit === "none" ? 1 : tw(t, l.to! - 0.1, l.to!, 1, 0, "in");
  return <div style={{position: "absolute", inset: 0, opacity: out, filter: "drop-shadow(0 3px 5px rgba(20,0,0,.55))"}}>{l.arrow ? <svg width={1080} height={1920} style={{position: "absolute", inset: 0}}><path d={l.arrow} pathLength={1} stroke={c} strokeWidth={l.stroke ?? 10} strokeLinecap="round" strokeLinejoin="round" fill="none" strokeDasharray="1 1" strokeDashoffset={1 - p} />{l.head && p > 0.96 ? <path d="M-44 -30 L0 0 L-44 30" transform={`translate(${l.head[0]},${l.head[1]}) rotate(${l.head[2]})`} stroke={c} strokeWidth={l.stroke ?? 10} strokeLinecap="round" strokeLinejoin="round" fill="none" /> : null}</svg> : null}
    <div data-text={l.text} style={{position: "absolute", left: l.x, top: l.y, textAlign: l.align ?? "left", transform: `rotate(${(l.rot ?? -4) + dx}deg)`, transformOrigin: "0 50%", ...style(font(l, "hand")), fontSize: l.size ?? 120, lineHeight: 1.02, whiteSpace: "nowrap", color: c}}>{rows.map((r, i) => { const n = Math.max(0, Math.min(r.length, chars - used)); used += r.length; return <div key={i} style={{fontSize: i ? l.size2 : undefined}}><span>{r.slice(0, n)}</span><span style={{opacity: 0}}>{r.slice(n)}</span></div>; })}</div></div>; };
WORK.shadeBottom = ({l}) => <AbsoluteFill style={{background: `linear-gradient(0deg, rgba(10,0,0,${l.amount ?? 0.42}) 0%, rgba(0,0,0,0) 32%)`}} />;
WORK.group = ({l, t, f}) => <div style={{position: "absolute", inset: 0, transform: `translate(${val(l.x, t, 0)}px,${val(l.y, t, 0)}px) rotate(${val(l.rot, t, 0)}deg) scale(${val(l.scale, t, 1)})`, transformOrigin: l.origin ?? "50% 50%", filter: val(l.blur, t, 0) > 0.05 ? `blur(${val(l.blur, t, 0)}px)` : undefined}}><Stack layers={l.layers} from={l.from!} to={l.to!} t={t} f={f} /></div>;

const Stack: React.FC<{layers: L[]; from: number; to: number; t: number; f: number}> = ({layers, from, to, t, f}) => <>{layers.map((x, i) => {
  const l = {...x, from: x.from ?? from, to: x.to ?? to}, W = WORK[l.type]; if (!W) throw new Error(`Unknown layer type "${l.type}"`);
  if (f < fr(l.from) || f >= fr(l.to)) return null;
  return <div key={i} style={{position: "absolute", inset: 0, zIndex: 0, isolation: l.onSurface ? undefined : "isolate"} as any}><W l={l} t={t} f={f} k={f - fr(l.from)} /></div>; })}</>;
const Captions: React.FC<{f: number}> = ({f}) => {
  const c = D.captions?.find((x) => f >= fr(x.from) && f < fr(x.to)); if (!c) return null; const y = CAP.y, said = (i: number) => f >= fr(c.words[i]?.[1] ?? 999) - 1;
  if (CAP.look === "box") return <div style={{position: "absolute", left: 90, right: 90, top: y, textAlign: "center"}}><span data-text="caption" data-cap={1} style={{...style(FONTS[CAP.font ?? "body"] ?? CAP.font!), display: "inline-block", background: col("ink", "#111"), padding: "10px 26px 14px", borderRadius: 14, fontSize: CAP.size, lineHeight: 1.15}}>{c.words.map(([w], i) => <span key={i} style={{color: said(i) && !said(i + 1) ? col("accent", "#fff") : col(CAP.color, "text")}}>{w}{i < c.words.length - 1 ? " " : ""}</span>)}</span></div>;
  if (CAP.look === "strip") return <Strip l={{type: "strip", cap: true, y: y - 12, rot: -1.2, seed: "cap" + c.from, size: CAP.size - 6}} f={f} k={c.from <= 0 ? 99 : f - fr(c.from)}>{c.words.map(([w], i) => <span key={i} style={{marginRight: i < c.words.length - 1 ? 14 : 0, color: said(i) ? (said(i + 1) ? INK : col("accent", INK)) : "#8a765f"}}>{w}</span>)}</Strip>;
  return <div data-text="caption" data-cap={1} style={{position: "absolute", left: 90, right: 90, top: y, textAlign: "center", ...style(FONTS[CAP.font ?? "body"] ?? CAP.font!), fontSize: CAP.size, lineHeight: 1.15, wordSpacing: "0.04em", textWrap: "balance" as any, textShadow: "0 2px 5px rgba(0,0,0,.8), 0 0 24px rgba(0,0,0,.65)"}}>{c.words.map(([w], i) => <React.Fragment key={i}><span style={CAP.highlight ? (said(i) && !said(i + 1) ? {color: INK, background: col(CAP.highlight, "accent"), textShadow: "none", borderRadius: 12, padding: "0.02em 0.16em 0.08em", margin: "0 -0.16em"} : {color: col(CAP.color, "#fff")}) : {color: said(i) ? col(CAP.color, "#fff") : "rgba(255,255,255,.78)"}}>{w}</span>{i < c.words.length - 1 ? " " : ""}</React.Fragment>)}</div>;
};
/** for "check": where every piece of text really ended up, and whether its font exists */
const probe = () => { const seen: any[] = []; document.querySelectorAll("[data-text]").forEach((e) => { const g = document.createRange(); g.selectNodeContents(e); const b = g.getBoundingClientRect(), s = getComputedStyle(e), big = e.getBoundingClientRect().width / ((e as HTMLElement).offsetWidth || 1);
    // the box a browser gives is as tall as the font allows; trim it to the letters really there
    const m = document.createElement("canvas").getContext("2d")!; m.font = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`; const k = m.measureText((e.textContent || "x").trim()), up = Math.max(0, k.fontBoundingBoxAscent - k.actualBoundingBoxAscent) * big, down = Math.max(0, k.fontBoundingBoxDescent - k.actualBoundingBoxDescent) * big; if (b.width) seen.push({text: (e as HTMLElement).dataset.of ?? (e as HTMLElement).dataset.text, cap: Boolean((e as HTMLElement).dataset.cap), x: b.left, y: b.top + up, r: b.right, b: b.bottom - down, o: +s.opacity}); });
  const x = document.createElement("canvas").getContext("2d")!, wide = (f: string) => { x.font = `80px ${f}`; return x.measureText("mmMWil10Qg@").width; }, names = [...new Set([...Object.values(FONTS), ...D.scenes.flatMap((s) => s.layers.map((l) => l.font)).filter(Boolean).map((n: string) => FONTS[n] ?? n)])];
  const lost = names.filter((n) => { const q = `'${face(n).fontFamily}'`; return wide(`${q}, monospace`) === wide("monospace") && wide(`${q}, serif`) === wide("serif"); }); console.log("PROBE" + JSON.stringify({seen, lost})); };
export const Scenes: React.FC = () => {
  const f = useCurrentFrame(), t = f / D.fps, ok = useFonts(); React.useEffect(() => { if (ok && (D as any).probe) probe(); }, [ok]); if (!ok) return null;
  // The pictures get a layer of their own. Without it Chrome sometimes drops the captions when a surface is turned in 3D under them.
  return <AbsoluteFill style={{background: "#000", overflow: "hidden"}}><div style={{position: "absolute", inset: 0, isolation: "isolate", zIndex: 0, overflow: "hidden", filter: "opacity(0.9999)"}}>{D.scenes.filter((s) => f >= fr(s.from) && f < fr(s.to)).map((s) => <Stack key={s.from} layers={s.layers} from={s.from} to={s.to} t={t} f={f} />)}</div><div style={{position: "absolute", inset: 0, zIndex: 1}}><Captions f={f} /></div></AbsoluteFill>;
};
