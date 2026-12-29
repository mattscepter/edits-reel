---
name: edits-reel
description: End-to-end workflow for turning raw footage into a finished vertical reel with the Instagram Edits app on this Mac. Covers intake of every clip, transcribing all of them, finding missing files, cut, playable storyboard, colour, on-screen text, captions, sound effects, music, export and feedback. Use it whenever the user shares raw video, zips or a Drive folder of clips, or asks to edit, cut, storyboard, caption, colour, score or fix a reel or short, including multi-clip shoots, client or business reels, talking heads, "start the rough cut", "get the cuts ready", "what did you skip" or "make a reel from these clips".
---

# Edits reel

Raw footage in, approved reel out. The user approves each stage before the next one starts:

**Intake → Research → Cut → Direction → Storyboard → Colour, text and captions → Sound → Draft → Review page → Final export**

Cuts first, then the creative direction, then the storyboard, then everything else. A later stage is expensive to redo when an earlier one changes, because captions, graphics and sounds all hang off the cut.

## Three rules above the rest

### 1. Go through everything
Transcribe **every** clip that has sound and look at **every** clip, including ones that look like B-roll. On the shoot this workflow was built on, only 32 of 78 clips were transcribed at first, on a guess about which had talking. Three problems went unnoticed until the client asked what was missing:
- nine files (nearly four minutes of recording) had never arrived
- three good clips were rejected as "sideways" when they only needed rotating
- a selling point printed on every label was never mentioned

So the cut is not ready to show until `coverage.py` passes: every clip is either used or skipped with a reason.

### 2. When in doubt, ask
The user would rather answer a question than find a wrong guess in the draft. Ask when the answer changes what the viewer sees or hears and the footage or brief doesn't settle it:
- files look missing, or a line in the brief was never filmed
- a name, price, phone number, address or claim that will be on screen or in a caption
- a word you can't make out, or two transcripts that disagree
- two takes or two orders that would make a different reel
- whether music is cleared for a business ad, or whether anything costs money
- anything irreversible

How to ask: check the material first, then put the questions together, each with your suggested answer. Missing footage is asked **before** cutting. Scene questions go inside the storyboard, on the scene they belong to. If work can go on without the answer, carry on with the rest and say what is waiting. Don't ask about things with an obvious default, such as frame rate or folder names.

### 3. The storyboard and review page come only from the script
Both pages are made by `scripts/storyboard.py` from the template in `assets/storyboard/`. The user settled that design over several rounds and rejected the alternatives, so a page you design yourself is wrong even if it looks good. That includes a "quick" or "simpler" HTML page, a table or list in the chat, a document, slides, a canvas, or an artifact made from another type. General advice about designing pages doesn't apply here: the design is already done.

- You write `storyboard.json`; the script writes the HTML. Never write, retype, shorten or restyle that HTML.
- If the script stops, do what its message says and run it again. If you can't get it to run, tell the user what is missing and wait.
- If there is no cut yet, or no footage or ffmpeg here, use `--plan` (section 5). It is the same page.
- If this skill's `scripts/` or `assets/storyboard/` folder is missing, the skill was only partly installed. Say so and ask for the full `.skill` file.
- To change the design itself, because the user asked, edit the files in `assets/storyboard/`, so every later reel gets it.

## Set up

Run this first, every time. It takes a few seconds and changes nothing:
```bash
python3 scripts/check_setup.py
```
Then check that the Edits tools are in this session (`mcp__edits__*`, through ToolSearch). If anything is missing, open `references/setup.md`, which covers every tool, app, connector and key, and how to install each. Installing or downloading needs the user's yes: name what, from where and how big.

| What | Where |
|---|---|
| Project folder (what the user opens) | `~/Reels/reel-<name>/` |
| Working media | `~/Movies/reel-<name>/`, because Edits can only import from `~/Movies` |
| Graphics engine | `~/Reels/graphics-engine/` (first time: copied from this skill's `assets/graphics-engine/`, see setup) |
| Scripts | `scripts/` in this skill's own folder. Run them by full path |

**If `~/.config/edits-reel/local.md` exists, read it first.** It holds this computer's settings and notes. Its `Projects folder:` line replaces `~/Reels` everywhere in these instructions, and its notes win over the general ones here. Without it, use `~/Reels`.

Start each reel in a fresh session: a long chat re-reads itself on every step, which uses most of the tokens. If the user asks for token use, read it from the session log rather than estimating.

Zips: unpack into the working folder, then check file count and sizes against the archives before going on. Keep the originals. Deleting them needs the user's yes.

## 1. Intake

1. **Read the brief.** Transcribe voice notes too. Write `brief.md`: what was said, a translation if needed, and the points the reel must land.
2. **Run the intake.**
   ```bash
   python3 scripts/intake.py <raw folder> ~/Movies/reel-<name>
   ```
   Run it in the background: 78 clips (14 GB of 4K) took under six minutes. It probes every file, finds gaps in file numbers and timecode, makes small copies and picture sheets, and prepares short audio files.
3. **Look at every picture sheet** in `sheets/`. For clips marked LANDSCAPE, check whether text and people are sideways. If so, re-run with `--rotate 4115=ccw`. Don't discard them.
4. **Transcribe every clip on this Mac with Whisper.** Nothing is uploaded. Run it in the background, about three minutes for 78 clips:
   ```bash
   python3 scripts/whisper_transcribe.py ~/Movies/reel-<name> --lang hi
   python3 scripts/transcripts.py ~/Movies/reel-<name>
   ```
   Read `transcript.md`, work out the script lines, then run a **second pass** on the clips with talking and any marked "not trusted", with those lines as the hint, spelled as captions should read:
   ```bash
   python3 scripts/whisper_transcribe.py ~/Movies/reel-<name> --only 4138,4140 --hint "Toh aap apne guest count aur food preference ke according..."
   python3 scripts/transcripts.py ~/Movies/reel-<name>
   ```
   When the passes disagree, or a word is clear but makes no sense, put the likelier one in `say` and ask on that scene. The second pass recovers broken takes and spells Hinglish in Latin letters. It can lean towards the hint, so the first pass decides which words were said. Whisper makes words up in near-silent clips; the script flags those. If a clip matters and both passes are unclear, ask the user what is said. Don't send it to Edits to transcribe without asking: that uploads it.
5. **Read `transcript.md` in full.** Separate script lines from crew talk. Mark every take of each line.
6. **Compare with the brief.** Which points were said, which were only shown, which exist nowhere? Read the packaging, signs and labels in frame as well: they often carry a selling point nobody said aloud.
7. **Tell the user what came in**, before cutting: clips received, files missing and where they fall, lines found, points with no footage, and your questions. If missing files may hold spoken lines, ask whether to wait.

8. **Ask for the whole script, every time:** "Is there a voiceover, a written script or a finished edit I should see?" Then list the selling points and mark which ones the footage actually says. One reel was finished, approved and wrong: 14 voiceover lines had never been sent, and with them pure veg, free cutlery and delivery across the city. The files marked missing at intake were the clue. If the user can't find the recording but has an edit with it, `scripts/voice_only.swift` lifts the voice out on this Mac.

**If the user shares someone else's edit of the same footage**, treat it as the best lesson available. Break it down before defending your own: every line, every shot matched to its clip, every graphic and what it tells the viewer. Say plainly what it does better. Then take its lessons, not its design.

## 2. Research

Find out what already works for this audience, and what every video like it looks like. Read `references/research.md`: where to look, how to study a video in the browser without downloading it, and how to judge it. Start while intake is still processing.

- Study 6 to 10 videos: direct competitors, the most watched, and a few from other trades. Ask the user for any reels they love, and for the client's own page.
- `scripts/study_video.js` for a video open in the browser, `scripts/study_file.py` for a file.
- Write `research.md` and show only the decisions: everyone says, everyone looks like, nobody does, missing from our script.

**Ask about missing facts now,** such as price, minimum order, area or booking time. They're cheap to add before the cut and expensive after it.

If the user is in a hurry, study three and say so. Skip it only if they ask.

## 3. Cut

- Take the structure, length and pace from `research.md`, not from habit.
- Order: hook in the first 3 seconds (best shot or strongest line), problem, brand, how it works, proof, offer, one call to action. Adapt to the footage rather than forcing it.
- Aim for 25 to 40 seconds unless the material earns more.
- Choose the best take of each line by delivery, framing and clean sound. Never cut inside a word: start from the times in `words.json`, check both edges of every line against the sound (`silencedetect`, or the level every 30 ms) because about 1 word in 25 is timed wrong, and leave a little air.
- **Give every clip in "Worth a look" a second chance** once the script is final. A shot with no place in the first cut is often the right picture for a voiceover line.
- **Don't reuse people.** The same guests in four scenes makes a party look like two people.
- Show range. If there are ten dishes or five guests, don't show three and two. Fast cuts can carry it.
- Write `cut.json` with every shot, and every skipped clip with an honest reason, then:
   ```bash
   python3 scripts/coverage.py ~/Movies/reel-<name> cut.json cut.md
   ```
- Build it in Edits from the full-quality files, export a small rough cut, and check a frame from every shot.
- **Show the user** the rough cut together with a short "what I left out and why". List clips in the "Worth a look" group first, since those are the ones they may want back.

**Stop for approval.** Then read the timeline back from Edits, because the user may have edited it by hand, and lock those times.

## 4. Direction

Correct isn't the same as good. This stage decides the one idea the reel is built on, so it doesn't come out as plain text over footage. Read `references/direction.md` in full, then:

1. Write down what only this footage offers, and the most predictable version of the reel: that is "everyone looks like" in `research.md`.
2. Write three concepts that differ in idea, not in decoration. Show them in a few lines each.
3. Build **two short openings** (8 to 13 s, with sound) with the scene engine: people and objects cut out, words that live inside the picture, cuts on the beat. Effects and when to avoid each: `references/effects.md`.
4. `check_render.py` must pass on both. Then a critic who doesn't know who made what compares them: `references/critic.md`.
5. Send both and ask which, and why.

**Stop for the pick.** Record it with the reason in `~/.config/edits-reel/taste.md`, and read that file at the start of every direction stage.

Skip the openings only if the user asks for something plain or quick. Still write the three concepts and say which you're using.

## 5. Storyboard

The cut is locked by now, so the storyboard **plays it**: click a scene to watch it, play the whole reel, or drag along the timeline. The planned text and captions show over the picture.

Keep this layout: scene list, player, fields, timeline. It was settled through several rounds of feedback: a stripped-down page with one text box was worse, and so was a page full of settings and explanations. Keep the controls and keep the words few. So no help captions, stats, stage lists, repeated descriptions or explanations of what a control does. If something needs explaining, make it more obvious instead.

1. Add the colour file to each shot in `cut.json` (`"lut": "..."`) if you have one, so they see corrected colour.
2. Write `storyboard.json` (format at the top of `scripts/storyboard.py`). For each scene:
   - `desc`: one plain sentence on what the viewer sees. No editing terms.
   - `say`: the spoken line, spelled as the captions will be.
   - `text`, `sound`, `transition`: your plan for them.
   - `question`: only for a real doubt, with suggested answers. They can always type their own.
3. Build it, then check it at phone and desktop width: play a scene, play all, drag the timeline.
   ```bash
   python3 scripts/storyboard.py ~/Movies/reel-<name> cut.json storyboard.json storyboard.html
   ```
   **No cut yet?** If there is footage, suggest doing the cut first, since the storyboard then plays the real clips. If the user wants the storyboard now, or there is only a script or an idea, build the same page without video. It needs only Python, so nothing has to be installed first. Allow about 2.5 spoken words a second, put the lines you wrote yourself and any guess to the user as a `question`, and give scenes `secs`, and an `image` where there is a real picture:
   ```bash
   python3 scripts/storyboard.py --plan storyboard.json storyboard.html
   ```
   Once the cut is locked, rebuild it with the cut.
4. Deliver the built file **exactly as it is**, and send the link. **Approve** and **Copy notes** put a message on the clipboard, which they paste in the chat. They may also comment on the page.

   With video inside, the page is several MB, too big to paste into a publishing tool. Whatever its size, use one that takes a file path (`publish_files`, or the Artifact tool with a path), and keep it private. If there is none, or it refuses the size, send the HTML file itself or run `open storyboard.html`: it works on its own in any browser. Never make a smaller page to get round this.

**Stop for approval.** Apply every note, update the page, and say what changed.

## 6. Colour, text and captions

Details, settings and known traps: `references/edits.md`. Look and taste: `references/style.md`. Read both before this stage.

- **Colour:** group shots by lighting, one correction per group. Keep skin and food natural. Show before and after on real frames.
- **Styled scenes:** in the picked concept, from the scene engine (`references/direction.md`, section 6). Follow its rules everywhere, including plain shots.
- **On-screen text:** built in the graphics engine as transparent clips, tied to a word or a cut.
- **Captions:** generated in Edits from the locked cut, then checked word by word against `transcript.md`, both passes. Making them uploads the reel's audio (see Limits). Where the caption and the transcript differ, look at the sound; if that doesn't settle it, ask. Never drop or change a spoken word while tidying. Avenir Next Bold, size 72.
- Check every on-screen name and number against the footage and have the user confirm it.
- Look at a frame of every graphic over its shot: nothing over faces, food or captions.

## 7. Sound

- Even out the voice first, so every line sits at a similar level.
- **Effects:** write `sfx.json` and run `scripts/sfx.py <sfx.json> ~/Movies/reel-<name>/sfx_track.wav`. Every sound marks something visible. Offer different kinds of sound to suit the reel rather than the same few each time.
- **Music:** upbeat and clearly audible, dipping under the voice. For a business, use royalty-free tracks and confirm the licence with the user.
- **Ending:** hold the last shot and fade the music for about 2.4 seconds. Reels that stop dead feel broken.

## 8. Draft and check

Export the draft from Edits, then:
```bash
python3 scripts/finish.py <export.mp4> ~/Reels/reel-<name>/draft_vN.mp4 <seconds>
```
It sets the loudness, checks size, length and peaks, and refuses to overwrite an earlier draft. Then check what loudness can't show:
```bash
python3 scripts/check_render.py draft_vN.mp4 --sound sound.json --lang <language> --like <a reel they like, if you have one>
```
`sound.json` lists the voice lines with their times (format in `assemble.py`). It listens to the left and right channels separately and compares each with the script, makes a sheet of every cut, and shows how the pace compares.

Then look at frames across the finished file, including each cut and the last second. You can't hear the mix, so say so, and ask the user to listen for voice against music. Run the critic and the fresh viewer from `references/critic.md`, and fix the real faults before the user sees the draft.

## 9. Review page, then final export

No reel is final until the user has been through the review page. It is the storyboard page again, playing the **edited draft**, with every motion graphic, caption and sound listed under the scene where it starts.

1. Save the captions as they are in Edits: call `mcp__edits__captions`, then
   ```bash
   python3 scripts/collect_transcripts.py --captions captions.json
   ```
2. Build it. `cut.json` must match the cut that was exported; the script stops if the lengths differ.
   ```bash
   python3 scripts/storyboard.py ~/Movies/reel-<name> cut.json storyboard.json review.html --review draft_vN.mp4 --version "Draft N" --graphics graphics.json --sfx sfx.json --captions captions.json
   ```
3. Check it in the browser, deliver it the same way as the storyboard (the file as built, private, called "<Name> final review"), and send the link. For later drafts, update the same page and change the version name.

There they can pause and type a note at that moment, and for each layer change the text, movement, position, size, sound or start time, remove it, or type their own idea. The page collects the changes; the picture does not update until you make the next draft, so say so.

**Applying the notes.** Each line names the layer id, which is the id in the source file:

| Note | Change |
|---|---|
| `Graphic ... (t04-brand)` | that clip in `graphics.json`: `rows` text, `motion`, `y` (top about 0.1, middle 0.45, lower 0.72), row `size` (about 20% per step), `start`. Render only that clip, convert it, replace the overlay in Edits |
| `Caption ... (c3)` | third entry of `captions.json`, whose `id` is the Edits caption: `editCaption`, `trim` for timing |
| `Sound ... (s2)` | second cue in `sfx.json`: re-run `sfx.py`, replace the effects track |
| `at 0:08.8: ...` | look at the draft at that moment, then decide what to change |
| A movement they describe | build it as a new `motion` in the engine's `Title.tsx`, so the next reel has it too |

If a note is unclear, or two notes clash, ask before rendering. If the cut changed, re-check everything attached to it (last section of `references/edits.md`).

Then make the next draft, list what changed in plain words, and update the review page. Repeat until they approve.

**Final export**, only after "approved": if the approval came with changes, make them and show that draft first. Copy the approved draft to `<Name> reel - final.mp4` in the project folder; it is already full quality, so don't encode it again.

Save lasting corrections in `references/style.md` with the date, so the next reel starts from them. Leave out client names: that file is shared. Anything private or about this computer goes in `~/.config/edits-reel/local.md`. Tell the user what you added. If the skill folder is a git repo they can push to, offer to commit and push so their other computers get it too. If it isn't (installed with npx or from a file), an update replaces the whole folder, so put every correction in `~/.config/edits-reel/local.md` instead.

## What the user sees at each stop

| Stop | They get | You need |
|---|---|---|
| Intake | What arrived, what's missing, questions | Answers, or "go ahead" |
| Research | What everyone says and shows, what nobody does, facts missing from the script, with links | Answers about the missing facts |
| Cut | Rough cut, plus what was skipped and why | "Cut approved" |
| Direction | Three concepts, two short openings with sound | Which one, and why |
| Storyboard | Private page link | "Storyboard approved" or notes |
| Draft | Review page link, what changed, what you couldn't check | "Approved" or notes |

Keep messages short and plain. Link files. Say what is not checked. An approval covers that stage only.

## Limits

- Nothing paid without showing the cost and getting a yes.
- Extra footage comes from the shoot first, then stock. No AI-generated footage unless asked.
- Client footage, names and numbers stay private, and pages are published private. Transcribing runs on this Mac. **Captions made in Edits upload the reel's audio** to the app's own service: say so before the first time, and for confidential footage ask first, or build the captions in the graphics engine from Whisper's words instead (they can't then be edited by hand in Edits). Use no other outside service without asking.
- Keys live in `~/Reels/.env`. Never print them or ask for them in chat.
