import {loadFont as loadNewsreader} from "@remotion/google-fonts/Newsreader";
import {loadFont as loadCinzel} from "@remotion/google-fonts/Cinzel";
import {loadFont as loadFigtree} from "@remotion/google-fonts/Figtree";

// Fonts that can be named in style.fontDisplay / style.fontBody. Add new ones here.
// Any other name is used as a locally installed font.
const loaders: Record<string, () => {waitUntilDone: () => Promise<unknown>}> = {
  Cinzel: () => loadCinzel("normal", {weights: ["600"], subsets: ["latin"]}),
  Newsreader: () => loadNewsreader("italic", {weights: ["400"], subsets: ["latin"]}),
  Figtree: () => loadFigtree("normal", {weights: ["400", "600"], subsets: ["latin"]}),
};

// render.mjs sets fontsOk=false when Google Fonts is unreachable; we then skip
// loading (the library would otherwise hang the render) and use the fallback.
export const fontStack = (name: string, kind: "display" | "body", fontsOk: boolean) => {
  if (fontsOk) loaders[name]?.().waitUntilDone();
  const fallback = kind === "display" ? "Georgia, serif" : "'Helvetica Neue', Helvetica, sans-serif";
  return `'${name}', ${fallback}`;
};
