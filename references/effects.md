# Effects

Every layer the scene engine has, when it helps and when it hurts. Pick by what the line is doing, not by what looks impressive.

Contents: Choosing · Footage · Words · Paper world · Combinations · Moves made in the cut · File format · Adding one

## Choosing

Starting points, not a lookup table. If a scene's effect could be guessed from this table alone, look once more for something only this footage could do. The first question is always whether it needs anything at all.

| The moment is | Try |
|---|---|
| The hook | An object in front of its own title. Everything readable on frame 0 |
| A name or place | A big word behind the person, landing as they say it |
| A list | One item at a time on its word: `bunting`, `letters`, or ticks from the graphics engine |
| An arrival or a brand | Something in the footage uncovers it: a door, a walk, a hand |
| A promise or verdict | `stamp`, or a word with a slow push in |
| A reveal | `tear`, or zoom into the object and out of the next one |
| Emotion, a real reaction | Nothing. Hold the shot |

## Footage: `clip`

`{"type":"clip","clip":"4096","kind":"cut","src":0.95,"scale":[[1.2,1.3],[1.53,1.03]],"origin":"50% 48%"}`

`kind`: `full`, `cut` (person or object only), `paper` (with a paper rim). `src` is the second in the camera file at the start of the layer, or `[[reel time, camera time], ...]` to speed up and slow down. Also `speed`, `x`, `y`, `rot`, `scale`, `blur`, `dim`, `opacity`, `step` (2 = every second picture, a stop-motion feel).

| Use | When | Avoid |
|---|---|---|
| **Depth:** `full`, then a word, then the same clip as `cut` | Space above or beside the person, steady shot | A fast-moving shot; hair against a busy bright background; when the head hides more than two letters |
| **Object as actor:** a cut-out flies in | It has a clear outline and is what's being talked about | Cropped by the frame edge: keep that edge off screen, and exit the way it came in |
| **Push in:** person scales more than background | One key word | Every sentence |
| **Speed ramp** | A dull stretch before something good, such as a door opening | People talking. It breaks lip sync |
| **Zoom through:** scale up with blur, next shot starts large and settles | Two shots share a shape or an object | More than twice in 15 s |

The `full` and `cut` layers of one shot need the same `src`, or the person doubles.

**Lip sync:** a plain `src` counts from the layer's own `from`. A layer that starts later than its scene needs its own `src`, or keyframes `[[reel time, camera time], ...]`, which are always safe.

**One person, one shot, no props** (a selfie or a talking head) is not a reason to be plain. The person is the material: parts of a face through a `window`, several copies of them, a very large or very small crop, empty colour around them. Tight selfies have straight cropped edges at the sides, so a cut-out smaller than full size must hide those edges behind another layer or off screen.

`window` shows layers through a shape: `x y w h`, `shape` (`torn`, `box`, `circle`, or an SVG path in the window's own pixels), `rim` (a colour, not for custom paths), `seed` for a different tear, `rot`, `scale`. What's inside keeps its full-frame position, so the window acts like a hole; set `lookX` and `lookY` to look at another part of the picture. Use it to hide, then reveal. Avoid it when the whole expression is the point.

## Words

| Layer | Fields | Use when | Avoid when |
|---|---|---|---|
| `word` | `text y w font color enter` (still, slam, whip, rise, spread, fade), `exit:"none"`, `strike` (seconds: crosses the word out), `onSurface` to print it on a cloth or wall | One to three words that carry the line | It repeats the caption for a whole sentence |
| `word` with `hollow:true` | `fill` (seconds), `fillColor fillOver` | A problem or a gap that gets solved later. Show it hollow, fill it at the answer | The answer never comes |
| `count` | `a b over`, `text` with # for the number, any `word` field | A real quantity from the brief | A number nobody gave you |
| `crowd` | `text rows cols over y h` | "So many of these" | Anything readable matters behind it |
| `letters` | `text x y w h gap papers placed every` | Playful, handmade, festive | Serious or premium brands; more than about 8 letters a line |
| `strip` | `text y size rot color ink` | A second, quieter line | More than two on screen |
| `stamp` | `text y rot ink` | A verdict: PERFECT, SOLD OUT | More than once in a reel |
| `note` | `text x y size size2 rot arrow head rate` (font `hand`). `arrow` is an SVG path on the full picture, `head` its tip: `[x, y, angle]` | A dry remark about someone or something in the picture, like a friend writing on a photo | It says what the voice says, or it covers a face or hair |
| `print` | `clip src quads w h lines` (each line `text size`), `solid` for paint that hides what's under it | Words that belong on a real box, plate or wall in a moving shot | The surface bends, is mostly hidden, or is in view under a second |
| `bunting` | `text y papers` | Celebration, a word of 4 to 8 letters | Anything not festive |

**Printing on a surface.** `python3 scripts/track.py <layers> <clip> <second> "x,y x,y x,y x,y" quads.json` follows the surface from its four corners. Look at the sheet it makes. If a hand crosses it and the outline slips, give the right corners at a later moment with `--fix`. Then `"quads": "quads.json"`, with the same `clip` and `src` as the picture under it. `w` and `h` set the shape of the sheet the words are laid out on.

**Read every big word with the sound off.** Someone who says "no tension" next to a giant TENSION is advertising tension. Strike it out, or show the opposite. Same for a word whose picture shows something else.

**Every graphic has to add something.** Cover the caption and ask what the graphic tells you that the voice doesn't: how many, which ones, before and after, done or not done, where. A big copy of the spoken word is decoration, and two or three of those is enough for a whole reel. A professional edit of the same footage beat ours on exactly this: a "Food" box left unticked at the start, ticked at the end.

Spelling, prices and numbers come from the footage or the user, never from you.

**Keep clear:** the top 12% and bottom 18% (Instagram's buttons), faces, and hands that are saying something. A brand name must be fully readable for at least a second before anything covers it.

## Paper world

`card` (coloured ground, optional `floor`), `table`, `balloons`, `shape` (any SVG path: skyline, leaf, road), `doors`, `burst`, `tear`. For joyful, local, handmade subjects. It needs clean cut-outs and hides the real place, so avoid it when the location is the selling point. Go back to real footage for the thing being sold: that contrast is the payoff.

- Three to five colours, taken from the footage.
- Texture belongs on paper, not on skin or food. The engine already does this.
- Draw shapes that belong to this subject. Don't reuse another reel's skyline.

| Layer | Fields | Use when | Avoid when |
|---|---|---|---|
| `draw` | `paths` (each `d at over fall rot dx fill`), `color stroke` | A simple symbol that is drawn, traced over footage, or falls apart. Filled shapes look better than thin outlines, which a critic called toy-like | It could be taken for a real record of how something looked |

`shadeBottom` darkens the bottom for captions (`amount`). `group` moves several layers together: `layers x y rot scale blur origin`.

| Layer | More fields |
|---|---|
| `tear` | `inside` (a clip), `cx cy` centre in %, `over` seconds, `rim`, `seed` |
| `shape` | `path viewBox w h x y rot scale color`. It is clipped to `w` and `h`: draw it oversized if it moves |
| `card` | `color floor floorY` |
| `balloons` | `items` as `[x, y, size, color]`, `rise` in pixels a second |
| `burst` | `x y r color` |

## Combinations that worked

From past reels, to show how things can work together. Not for the same client again.

- Title in the hook, then the same words behind the speaker as she says them.
- Brand word rises behind someone walking in, they cover it, and the box in their hands shows the name.
- Object lands, the picture jolts a few pixels, two words are printed on the surface it landed on.
- Paper world tears open on real product footage.

## Moves made in the cut, not the engine

| Move | Use when | Avoid when |
|---|---|---|
| Next line starts before its picture (J-cut) | The next shot opens on a blink or a look away | The new speaker needs introducing |
| Line runs on over the next picture (L-cut) | You can show what they're describing | Their face is the point |
| Cut on movement | Two shots of one action | Actions don't match |
| Match cut | Same shape or position in both | You have to explain it |
| Silence for half a second | Just before the biggest moment | There isn't a big moment |

## File format

```json
{"fps":30,"duration":6,"style":"room","layers":"~/Movies/reel-x/layers",
 "colors":{"text":"#FFF0D2","accent":"#FFD27A"}, "fonts":{"big":"Rozha","body":"Hanken"},
 "papers":[["cream","red"],["red","cream"]],
 "captions":[{"from":1.2,"to":2.4,"words":[["Hello",1.3],["there",1.7]]}],
 "scenes":[{"from":0,"to":1.2,"layers":[ ...back to front... ]}]}
```

- Times are seconds in the reel. Positions are pixels in 1080x1920.
- Any position, scale, turn, blur or dim can be a number or keyframes: `[[time, value], [time, value, "in"]]`. Eases: `out` (default), `in`, `both`, `line`, `hold`.
- `brand` points to a brand file for colours, fonts and caption look; anything set in the scenes file wins. Names every look needs: colours `text accent ink` (and `paper bg dark` for paper layers), fonts `big body` (and `cut tag brand` where used).
- `captionLook`: `{"look":"plain|strip|box","font":"body","size":62,"y":1430,"color":"text","highlight":"accent"}`. `highlight` puts a coloured block behind the word being said (plain look). Good for ads and talking; it shows every wrong word time, so run `check_captions.py`. Leave it out for quieter looks. Two lines at 62 end just above Instagram's buttons.
- `holds`: `[[62, 65]]`, planned still moments, so the check doesn't call them freezes. `known`: `[[6.4, 6.6, "steps in the time-lapse"]]`, odd frames you have looked at and that belong there.
- `style` is `room` or `paper`: whether cut-outs wobble like paper. Everything else can be mixed freely.
- `from` and `to` on a layer are optional. `papers` is needed for `letters` and `bunting`.
- **Choose type for this reel.** Any font installed on the Mac works by its name, such as Futura or Bodoni 72. Built in as well: Rozha, Cinzel, Hanken, Dela, Newsreader. Add web fonts in `src/scenes/kit.tsx`. Using the same faces every time is how a style becomes a template.

## Adding one

If the concept needs something that isn't here, build it: add `WORK.<name>` in `src/scenes/Scenes.tsx`, in the user's engine folder and in this skill's `assets/graphics-engine/`, then a row in this file with "use when" and "avoid when". An idea shouldn't shrink to fit the list.
