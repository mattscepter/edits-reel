# Direction: from footage to one clear idea

Read this after the cut is approved and before the storyboard. Without it, edits come out correct and plain: the same text entrance eight times, over footage that nothing interacts with. AI drifts to the most common look unless it commits to a specific one, so commit early, while changing your mind is cheap.

Contents: 1 Read the footage · 2 Three concepts · 3 Two openings · 4 Movement rules · 5 The pick · 6 The full reel

## 1. Read the footage for ideas

Look at frames of every shot in the cut and write in `direction.md`:

- **What only this footage has:** colours that repeat, empty space around people, strong shapes that could be cut out, doors, hands, things opening, something moving towards the camera, words printed on objects, the place itself.
- **The line that matters most**, and the words she leans on.
- **The one moment to remember.** If you can't name it, the reel doesn't have one yet.
- **What the viewer should feel** at the start, middle and end.

Read the decisions in `research.md`. If there is no research yet, do it first (`references/research.md`).

Then read the taste file, `~/.config/edits-reel/taste.md`, if there is one. Entries for this kind of reel come first. Taste is a starting point, not a cage: don't hand back last time's look just because it was approved.

## 2. Write three concepts

First write down **the most predictable version** of this reel. None of the three may be it.

| Each concept has | Test |
|---|---|
| One idea, in one sentence | Could you explain it to a friend without mentioning fonts? |
| Where it comes from in the footage | Point to a shot |
| Opening, and what's on frame 0 | Works as a cover with the sound off |
| Signature moment | One, with its time |
| Its own rules: type, colour, movement, sound | Three words each |
| What it leaves out | Name good shots or effects it refuses |
| One risk | What might make it fail |

**A different font, colour, transition or music track is not a different concept.** If two would share the same frames with other decoration, replace one. Write five quickly, including two you think are unlikely, then keep the best three: the first ideas are the common ones.

Don't invent claims, prices, reviews or messages for the sake of an idea.

Show the user the three in a few lines each, say which two you'll make and why the third is out, and carry on. They can swap one.

## 3. Make two short openings

Build the first 8 to 13 seconds of the two concepts that differ most, with sound. This is where taste gets decided, so make them properly, not as sketches.

1. **Beats.** `beats.py <music> --cuts ...`. Move cuts to the nearest beat where no word is touched. If the beat is weak, cut on words and movement instead.
2. **Layers.** Write `clips.json` with only the seconds you need (a few seconds of clips take about a minute or two) and run `cutouts.py`. Look at `cutouts.jpg`: hair, hands, held objects, stray bits. Remove strays with `erase`. Moments it marks as broken can't be used.
3. **Scenes.** Write one JSON per concept. Layers and when to use them: `effects.md`. **Word times:** transcript times can be 0.3 s out. For every word that a graphic lands on, check the sound level every 30 ms around it. Start from `assets/scenes.room.example.json` or `scenes.paper.example.json` for the format, **not for the look**.
4. **Stills first.** `node scenes.mjs a.json still 0.1 1.5 ...`: at least frame 0, the middle of every scene, and each big word once it has landed. Look for text running off the frame or under Instagram's buttons: nothing warns you. Fix before rendering video; stills take seconds, video takes minutes.
5. **Video**, in the background: `node scenes.mjs a.json video a_pic.mp4`.
6. **Sound.** A different set of effects for each concept, made with `sfx.py`. Then `assemble.py a_pic.mp4 a_sound.json a.mp4`.
7. **Check.** `check_render.py a.mp4 --scenes a.json --sound a_sound.json --lang <language>`. It must pass. Look at the two sheets it makes, the whole thing and every cut.
8. **Critic.** Follow `critic.md`, fix what it finds, once or twice.

The scene engine is in the graphics engine folder (`~/Reels/graphics-engine`, see setup). If `scenes.mjs` is missing there, copy it and `src/scenes/` from this skill's `assets/graphics-engine/`.

## 4. Movement rules

- **Arrive fast and settle. Leave by speeding up. The camera eases both ways.** One timing on everything is the clearest sign of a machine.
- Exits take about half as long as entrances.
- Never the same entrance twice in a row. Two or three kinds in a reel is plenty.
- Words arrive on the word being said, a frame early rather than late. Hits land with the picture or one frame after it.
- Once a title has landed, it holds still. No pulsing or floating. The camera may move.
- A scene does one thing. One or two big moments in a reel; the rest is quieter so they stand out.
- Every effect answers "why here?". No answer, no effect.
- Fewer than half the scenes use the concept's main trick. A critic ranked a version lower because it put a word behind a head five times.
- Keep the picture brighter than the shadow behind it: dim the background, never the face.

## 5. The pick

Send both files, a silent side-by-side if there is an earlier version, and two lines on each. Say what you couldn't check, such as how the mix sounds. Ask which one, **and what made them choose it**.

**Stop for the answer.** Then add it to `~/.config/edits-reel/taste.md` (format there, or below). Private file, never in the skill's repo.

```markdown
## 2026-12-30 · food delivery, festive · openings
Chose: paper cut-outs over giant words behind people
Because: "feels like a party" (their words. If they gave none, write "no reason given")
Limits: only seen on an upbeat reel
Seen: 1
```

- Keep reasons in their words. Don't invent one.
- One pick is a clue, not a rule. Call it a preference once it has come up three times for the same kind of reel, and say so to the user.
- Corrections count too: what you made, what they changed it to, and why.
- A dislike is worth as much as a like. Note both.

If they like neither, ask what feels off before making more.

## 6. The full reel

- Take the picked concept through the storyboard. Its rules go at the top of `brief.md`.
- **Whole scenes come from the scene engine** as finished picture without sound, one file per run of styled scenes. Put them in Edits in place of those shots, so the user can still trim and rearrange, and add the voice, music and effects there. Shots that stay as plain footage remain normal clips.
- Captions: either the engine's, inside styled scenes, or Edits', in plain ones. Never both at once.
- **Plan where the idea changes** before building: list each part of the reel and what the idea does there. A trick used in every shot stops being an idea. Four or five uses of the main one, then variations: words painted on a wall, crossed out, held still while shots change.
- When someone lists things to camera ("guest count, food preference"), show those things over their voice instead of adding a list beside them.
- **Set something up early and pay it off late, in the same place on screen.** A hollow FOOD on her chest at 5 s, filled in gold at 52 s when she says "sorted", works. The first try put the filled word behind her head for half a second, and viewers missed it.
- For a brand reel, end on the first frame again with the brand in place of the question.
- Let the idea develop: set it up, repeat it with a change, then pay it off at the end. Doing the same trick for 40 seconds is not a concept.
- Run the critic and the fresh viewer on the full draft before the review page.
