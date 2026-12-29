import React from "react";
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import type {SafeArea, Style} from "./types";

export const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
export const easeOut = Easing.out(Easing.cubic);

const ENTER = 10;
const EXIT = 8;

/** One card, vertically centred in the safe band. Owns entry and exit. */
export const Card: React.FC<{style: Style; safeArea: SafeArea; children: React.ReactNode}> = ({style, safeArea, children}) => {
  const frame = useCurrentFrame();
  const {height, durationInFrames} = useVideoConfig();
  const enter = interpolate(frame, [0, ENTER], [0, 1], {...clamp, easing: easeOut});
  // reaches 0 opacity on the very last frame
  const exit = interpolate(frame, [durationInFrames - 1 - EXIT, durationInFrames - 1], [0, 1], clamp);
  const top = Math.round(safeArea.top * height);
  const bottom = Math.round(safeArea.bottom * height);
  return (
    <AbsoluteFill>
      <div style={{position: "absolute", top, height: bottom - top, left: safeArea.sidePadding, right: safeArea.sidePadding, display: "flex", flexDirection: "column", justifyContent: "center"}}>
        <div
          style={{
            background: style.cardBg,
            borderRadius: style.radius,
            boxShadow: "0 12px 40px rgba(0,0,0,.28)",
            padding: 44,
            boxSizing: "border-box",
            opacity: enter * (1 - exit),
            transform: `translateY(${(1 - enter) * 40 + exit * 20}px)`,
          }}
        >
          {children}
        </div>
      </div>
    </AbsoluteFill>
  );
};
