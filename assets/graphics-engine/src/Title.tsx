import React from "react";
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {clamp} from "./Card";
import {fontStack} from "./fonts";
import type {CardProps} from "./types";

/** Floating text, no card. props: y (0-1, top of the block), hold (no exit), align, scrim ("top" | "bottom"), motion, rows.
 *  motion: rise (default) | pop | slide | fade | type | drop | none. How the words arrive. "none" shows them at their cue with no movement.
 *  row: {text, at (seconds), size?, font? ("body" | "display" | "brand"), tick?, gap?}. *word* = accent. */
type Row = {text: string; at: number; size?: number; font?: "body" | "display" | "brand"; tick?: boolean; gap?: number};
type Motion = "rise" | "pop" | "slide" | "fade" | "type" | "drop" | "none";
type P = {y: number; motion?: Motion; hold?: boolean; align?: "center" | "left"; scrim?: "top" | "bottom"; rows: Row[]};

export const Title: React.FC<CardProps<P>> = ({clip, style, safeArea, fontsOk}) => {
  const frame = useCurrentFrame();
  const {fps, height, durationInFrames} = useVideoConfig();
  const {y, hold, align = "center", scrim, motion = "rise", rows} = clip.props;
  const last = durationInFrames - 1;
  const out = hold ? 1 : interpolate(frame, [last - 6, last], [1, 0], clamp);
  const fonts = {
    body: {fontFamily: fontStack(style.fontBody, "body", fontsOk), fontWeight: 600},
    display: {fontFamily: fontStack(style.fontDisplay, "display", fontsOk), fontStyle: "italic", fontWeight: 400},
    brand: {fontFamily: fontStack("Cinzel", "display", fontsOk), fontWeight: 600, letterSpacing: "0.04em"},
  } as const;
  const shade = interpolate(frame, [0, 6], [0.35, 1], clamp) * out;
  return (
    <AbsoluteFill>
      {scrim ? (
        <AbsoluteFill style={{opacity: shade, background: scrim === "top" ? "linear-gradient(180deg, rgba(0,0,0,.62) 0%, rgba(0,0,0,.45) 20%, rgba(0,0,0,0) 42%)" : "linear-gradient(0deg, rgba(0,0,0,.68) 0%, rgba(0,0,0,.5) 22%, rgba(0,0,0,0) 46%)"}} />
      ) : null}
      <div style={{position: "absolute", top: Math.round(y * height), left: safeArea.sidePadding, right: safeArea.sidePadding, display: "flex", flexDirection: "column", alignItems: align === "center" ? "center" : "flex-start", opacity: out}}>
        {rows.map((row, r) => {
          const cue = Math.round(row.at * fps);
          const size = row.size ?? 92;
          return (
            <div key={r} style={{display: "flex", alignItems: "center", gap: size * 0.32, marginTop: r ? row.gap ?? size * 0.12 : 0}}>
              {row.tick ? <Tick size={size * 0.9} color={style.accent} at={frame - cue} /> : null}
              <div style={{display: "flex", flexWrap: "wrap", justifyContent: align === "center" ? "center" : "flex-start", columnGap: size * 0.26, fontSize: size, lineHeight: 1.12, color: "#FFFFFF", textShadow: "0 2px 6px rgba(0,0,0,.55), 0 6px 34px rgba(0,0,0,.55)", ...fonts[row.font ?? "body"]}}>
                {row.text.split(" ").map((raw, i) => {
                  const accent = raw.startsWith("*");
                  // starts one step in, so the first frame of the reel already shows text
                  const p = spring({frame: frame - cue - i * 2 + 1, fps, config: {damping: 15, stiffness: 210, mass: 0.7}});
                  const shown = frame >= cue + i * 2 ? 1 : 0;
                  return (
                    <span key={i} style={{display: "inline-block", ...arrive(motion, p, shown, size, frame - cue - i * 2, frame - cue), ...(accent ? {...fonts.display, fontSize: size * 1.12, color: style.accent} : {})}}>
                      {motion === "type" ? typed(row.text, i, frame - cue) : raw.replace(/\*/g, "")}
                    </span>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/** One word's style as it arrives. p is a spring from 0 to 1, at/rowAt are frames since the word/row started. */
const arrive = (motion: Motion, p: number, shown: number, size: number, at: number, rowAt: number): React.CSSProperties => {
  const soft = interpolate(at, [-1, 9], [0, 1], clamp);
  switch (motion) {
    case "pop": return {opacity: shown, transform: `scale(${0.6 + 0.4 * p})`};
    case "slide": return {opacity: shown * soft, transform: `translateX(${(1 - p) * size * -0.45}px)`};
    case "drop": return {opacity: shown, transform: `translateY(${(1 - p) * size * -0.4}px)`};
    case "fade": return {opacity: soft};
    case "type":
    case "none": return {opacity: rowAt >= 0 ? 1 : 0};
    default: return {opacity: shown * Math.min(1, 0.25 + p), transform: `translateY(${(1 - p) * size * 0.35}px)`};
  }
};

/** Typing: two letters a frame-pair, with the letters still to come kept invisible so nothing shifts. */
const typed = (text: string, word: number, at: number) => {
  const words = text.split(" ").map((w) => w.replace(/\*/g, ""));
  const before = words.slice(0, word).reduce((n, w) => n + w.length + 1, 0);
  const n = Math.max(0, Math.min(words[word].length, Math.floor((at + 1) * 0.9) - before));
  return <>{words[word].slice(0, n)}<span style={{opacity: 0}}>{words[word].slice(n)}</span></>;
};

const Tick: React.FC<{size: number; color: string; at: number}> = ({size, color, at}) => {
  const {fps} = useVideoConfig();
  const s = spring({frame: at + 1, fps, config: {damping: 12, stiffness: 200}});
  const draw = interpolate(at, [2, 9], [1, 0], clamp);
  return (
    <svg width={size} height={size} viewBox="0 0 52 52" style={{opacity: at >= 0 ? 1 : 0, transform: `scale(${s})`, filter: "drop-shadow(0 3px 10px rgba(0,0,0,.45))"}}>
      <circle cx={26} cy={26} r={25} fill={color} />
      <path d="M15 27 L23 35 L38 19" pathLength={1} fill="none" stroke="#1C1408" strokeWidth={5.5} strokeLinecap="round" strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={draw} opacity={draw < 1 ? 1 : 0} />
    </svg>
  );
};
