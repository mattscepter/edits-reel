import React from "react";
import {interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {Card, clamp} from "./Card";
import {fontStack} from "./fonts";
import {CardProps, word} from "./types";

type Item = {text: string; atWord: number};

export const CheckList: React.FC<CardProps<{items: Item[]}>> = ({clip, style, safeArea, fontsOk}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const body = fontStack(style.fontBody, "body", fontsOk);
  return (
    <Card style={style} safeArea={safeArea}>
      {clip.props.items.map((item, n) => {
        const cue = Math.round(word(clip, item.atWord).at * fps);
        const on = frame >= cue;
        const scale = on ? interpolate(spring({frame: frame - cue, fps, config: {damping: 14, stiffness: 180}}), [0, 1], [1.06, 1]) : 1;
        const draw = interpolate(frame, [cue, cue + 8], [1, 0], clamp);
        return (
          <div key={n} style={{display: "flex", alignItems: "center", gap: 26, width: "fit-content", marginTop: n ? 30 : 0, opacity: on ? 1 : 0.25, transform: `scale(${scale})`, transformOrigin: "left center"}}>
            <svg width={52} height={52} viewBox="0 0 52 52">
              <circle cx={26} cy={26} r={23} fill={on ? style.accent : "none"} stroke={on ? style.accent : style.muted} strokeWidth={4} />
              {on ? (
                <path d="M15 27 L23 35 L38 19" pathLength={1} fill="none" stroke="#FFFFFF" strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={draw} opacity={draw < 1 ? 1 : 0} />
              ) : null}
            </svg>
            <div style={{fontFamily: body, fontSize: 44, fontWeight: 600, lineHeight: 1.2, color: style.ink}}>{item.text}</div>
          </div>
        );
      })}
    </Card>
  );
};
