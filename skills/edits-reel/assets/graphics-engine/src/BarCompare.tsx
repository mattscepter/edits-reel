import React from "react";
import {interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {Card, clamp, easeOut} from "./Card";
import {fontStack} from "./fonts";
import {CardProps, word} from "./types";

type Bar = {value: number; unit: string; label: string; atWord: number; emphasis?: boolean};

export const BarCompare: React.FC<CardProps<{bars: Bar[]}>> = ({clip, style, safeArea, fontsOk}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const body = fontStack(style.fontBody, "body", fontsOk);
  const {bars} = clip.props;
  // the widest final number sizes the number column, so nothing shifts while counting
  const widest = bars.map((b) => `${b.value}${b.unit}`).sort((a, b) => b.length - a.length)[0];
  return (
    <Card style={style} safeArea={safeArea}>
      <div style={{fontFamily: body, fontVariantNumeric: "tabular-nums"}}>
        {bars.map((bar, n) => {
          const cue = Math.round(word(clip, bar.atWord).at * fps);
          const on = frame >= cue;
          const p = interpolate(frame, [cue, cue + Math.round(0.6 * fps)], [0, 1], {...clamp, easing: easeOut});
          return (
            <div key={n} style={{marginTop: n ? 36 : 0}}>
              <div style={{display: "flex", alignItems: "baseline", gap: 22}}>
                <div style={{display: "grid", fontSize: 72, fontWeight: 600, lineHeight: 1, color: style.ink, opacity: on ? 1 : 0}}>
                  <span style={{gridArea: "1 / 1", visibility: "hidden"}}>{widest}</span>
                  <span style={{gridArea: "1 / 1"}}>{Math.round(p * bar.value)}{bar.unit}</span>
                </div>
                <div style={{fontSize: 28, fontWeight: 400, color: style.muted, opacity: on ? 1 : 0.35}}>{bar.label}</div>
              </div>
              <div style={{position: "relative", height: 22, marginTop: 12}}>
                {/* track is a sibling so its opacity does not affect the fill */}
                <div style={{position: "absolute", inset: 0, borderRadius: 11, background: style.accentSoft, opacity: 0.35}} />
                <div style={{position: "absolute", top: 0, bottom: 0, left: 0, width: `${p * bar.value}%`, borderRadius: 11, background: bar.emphasis ? style.accent : style.accentSoft}} />
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
};
