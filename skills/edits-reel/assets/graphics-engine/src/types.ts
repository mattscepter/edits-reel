export type Word = {i: number; text: string; at: number; end: number};
export type Style = {
  cardBg: string; ink: string; muted: string; accent: string; accentSoft: string;
  radius: number; fontDisplay: string; fontBody: string;
};
export type SafeArea = {top: number; bottom: number; sidePadding: number};
export type Clip<P = any> = {id: string; kind: string; frames: number; words: Word[]; props: P};
export type CardProps<P = any> = {clip: Clip<P>; style: Style; safeArea: SafeArea; fontsOk: boolean};

/** `i` is a global word index, not an array position. */
export const word = (clip: Clip, i: number): Word => {
  const w = clip.words.find((x) => x.i === i);
  if (!w) throw new Error(`Clip ${clip.id}: no word with i=${i}`);
  return w;
};
