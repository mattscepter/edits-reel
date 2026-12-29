import React from "react";
import {interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {Card, clamp} from "./Card";
import {fontStack} from "./fonts";
import {CardProps, word} from "./types";

type Props = {lines: {text: string; fromWord: number; toWord: number; accent?: string}[]; attribution?: string};

const bare = (s: string) => s.toLowerCase().replace(/[^\p{L}\p{N}']/gu, "");

export const QuoteCard: React.FC<CardProps<Props>> = ({clip, style, safeArea, fontsOk}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const display = fontStack(style.fontDisplay, "display", fontsOk);
  const body = fontStack(style.fontBody, "body", fontsOk);
  return (
    <Card style={style} safeArea={safeArea}>
      {clip.props.lines.map((line, n) => {
        // Display words differ from spoken words, so spread them evenly over the spoken span.
        const t0 = word(clip, line.fromWord).at;
        const t1 = word(clip, line.toWord).end;
        const words = line.text.split(/\s+/);
        return (
          <div key={n} style={{fontFamily: display, fontStyle: "italic", fontWeight: 400, fontSize: 46, lineHeight: 1.3, textWrap: "balance", color: style.ink, marginTop: n ? 10 : 0}}>
            {words.map((w, k) => {
              const cue = Math.round((t0 + ((t1 - t0) * k) / words.length) * fps);
              const accented = line.accent && bare(w) === bare(line.accent);
              return (
                <React.Fragment key={k}>
                  <span style={{opacity: interpolate(frame, [cue - 1, cue + 2], [0, 1], clamp), color: accented ? style.accent : undefined}}>{w}</span>{" "}
                </React.Fragment>
              );
            })}
          </div>
        );
      })}
      {clip.props.attribution ? (
        <div style={{fontFamily: body, fontSize: 26, lineHeight: 1.3, color: style.muted, marginTop: 20}}>— {clip.props.attribution}</div>
      ) : null}
    </Card>
  );
};
