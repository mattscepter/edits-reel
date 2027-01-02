---
name: edits-reel
description: End-to-end workflow for turning raw footage into a finished vertical reel with the Instagram Edits app on this Mac. Covers intake of every clip, transcribing all of them, finding missing files, cut, playable storyboard, colour, on-screen text, captions, sound effects, music, export and feedback. Use it whenever the user shares raw video, zips or a Drive folder of clips, or asks to edit, cut, storyboard, caption, colour, score or fix a reel or short, including multi-clip shoots, client or business reels, talking heads, "start the rough cut", "get the cuts ready", "what did you skip" or "make a reel from these clips".
---

# Edits reel

Raw footage in, approved reel out. The user approves each stage before the next one starts:

**Intake → Research → Script → Idea and openings → Cut → Storyboard → Colour, text and captions → Sound → Draft → Review page → Final export**

The idea comes before the cut, because it decides which shots matter. A reel about discipline and a reel about friendship need different footage from the same run. (On the reel this was learned from, the cut was locked first, and had to be redone around the idea.) What gets locked early is the **words**: the script and the voice. Pictures stay open until the cut is approved, and after that captions, graphics and sounds hang off it, so changing it gets expensive.

First decide with the user what kind of reel this is: **ad, talking or story**. Read `references/kinds.md` before anything else. It changes the length, the pace, the sound and what counts as good.

## Three rules above the rest

### 1. Go through everything
Transcribe **every** clip that has sound and look at **every** clip, including ones that look like B-roll. On the shoot this workflow was built on, only 32 of 78 clips were transcribed at first, on a guess about which had talking. Three problems went unnoticed until the client asked what was missing:
- nine files (nearly four minutes of recording) had never arrived
- three good clips were rejected as "sideways" when they only needed rotating
- a selling point printed on every label was never mentioned

So the cut is not ready to show until `coverage.py` passes: every clip looked at and noted, then used or skipped with a real reason, and every selling point made.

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
- If there is no cut yet, or no footage or ffmpeg here, use `--plan` (section 6). It is the same page.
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
| Brand files, one per client | `~/Reels/brands/<client>.json`, from `assets/brand.example.json` |
| Graphics engine | `~/Reels/graphics-engine/` (first time: copied from this skill's `assets/graphics-engine/`, see setup) |
| Scripts | `scripts/` in this skill's own folder. Run them by full path |

**If `~/.config/edits-reel/local.md` exists, read it first.** It holds this computer's settings and notes. Its `Projects folder:` line replaces `~/Reels` everywhere in these instructions, and its notes win over the general ones here. Without it, use `~/Reels`.

**Don't sit and wait.** Slow steps run in the background while the next one starts. While intake reads the footage, do the research and ask for the script. While Whisper listens, look at the picture sheets. While the openings render, write the sound. Send separate jobs in one message. But one heavy job at a time: two renders at once, or a render during intake, make both slower.

**Every fix goes the cheap way first:** `scenes.mjs check` and stills (seconds), then a render, which redraws only the scenes that changed. Finished steps are remembered, so running a script again costs little.

Start each reel in a fresh session: a long chat re-reads itself on every step, which uses most of the tokens. If the user asks for token use, read it from the session log rather than estimating.

Zips: unpack into the working folder, then check file count and sizes against the archives before going on. Keep the originals. Deleting them needs the user's yes.

## 1. Intake

1. **Read the brief.** Transcribe voice notes too. Write `brief.md`: what was said, a translation if needed, and the points the reel must land.
2. **Run the intake.**
   ```bash
   python3 scripts/intake.py <raw folder> ~/Movies/reel-<name>
   ```
   Run it in the background: 78 clips (14 GB of 4K) took about six minutes, and a second run takes seconds because clips it has read are kept. It probes every file, finds gaps in file numbers and timecode, makes small copies and picture sheets, and prepares short audio files. Put voiceovers and songs in the raw folder too: they are taken in and transcribed like clips. Safe to run again when files are added or replaced.
3. **Look at every picture sheet** in `sheets/` and fill in `shotlog.md` as you go: what happens, the best second, how it could be used, anything written in the picture. Each picture shows its second; "moves" and "loud" mark moments where something changed. For a long clip, look closer where it matters: `ffmpeg -ss <t> -t 4 ... fps=6`. For clips marked SIDEWAYS?, check whether text and people really are. If so, re-run with `--rotate 4115=ccw`. Don't discard them.
4. **Transcribe every clip on this Mac with Whisper.** Nothing is uploaded. Run it in the background, about three minutes for 78 clips:
   ```bash
   python3 scripts/whisper_transcribe.py ~/Movies/reel-<name> --lang hi
   python3 scripts/transcripts.py ~/Movies/reel-<name>
   ```
   `transcripts.py` lists any stretch with **sound but no words**. Listen to each one alone with `whisper_transcribe.py <work> --piece voiceover:12.2-30`, then run `transcripts.py` again: a first pass once lost 18 seconds of a voiceover, with the brand name in it.

   Read `transcript.md`, work out the script lines, then run a **second pass** on the clips with talking and any marked "not trusted", with those lines as the hint, spelled as captions should read:
   ```bash
   python3 scripts/whisper_transcribe.py ~/Movies/reel-<name> --only 4138,4140 --hint "Toh aap apne guest count aur food preference ke according..."
   python3 scripts/transcripts.py ~/Movies/reel-<name>
   ```
   When the passes disagree, or a word is clear but makes no sense, put the likelier one in `say` and ask on that scene. The second pass recovers broken takes and spells Hinglish in Latin letters. It can lean towards the hint, so the first pass decides which words were said. Whisper makes words up in near-silent clips; the script flags those. If a clip matters and both passes are unclear, ask the user what is said. Don't send it to Edits to transcribe without asking: that uploads it.
5. **Read `transcript.md` in full.** Separate script lines from crew talk. Mark every take of each line.
6. **Compare with the brief.** Which points were said, which were only shown, which exist nowhere? Read signs, labels and packaging in frame as well. In an ad they often carry a selling point nobody said aloud; in a story, a place or a name.
7. **Tell the user what came in:** clips received, files missing and where they fall, lines found, points with no footage, and your questions. If missing files may hold spoken lines, ask whether to wait.

**If the user shares someone else's edit of the same footage**, treat it as the best lesson available. Break it down before defending your own: every line, every shot matched to its clip, every graphic and what it tells the viewer. Say plainly what it does better. Then take its lessons, not its design.

## 2. Research

Find out what already works for this audience, and what every video like it looks like. Read `references/research.md`: where to look, how to study a video in the browser without downloading it, and how to judge it. Start while intake is still processing.

- Study 6 to 10 videos: direct competitors, the most watched, and a few from other trades. Ask the user for any reels they love, and for the client's own page.
- `scripts/study_video.js` for a video open in the browser, `scripts/study_file.py` for a file.
- **A reel the user shares as an Instagram link** can be saved as a file with the **download-reel** skill (same repo as this one), then studied with `scripts/study_file.py`. Only links the user gives, never ones you found yourself. If that skill isn't installed, ask the user for the file.
- Write `research.md` and show only the decisions: everyone says, everyone looks like, nobody does, missing from our script.

**Ask about missing facts now,** such as price, minimum order, area or booking time. They're cheap to add before the cut and expensive after it.

If the user is in a hurry, study three and say so. Skip it only if they ask.

## 3. Script

Lock the words before anything is built on them.

1. **Ask for the whole script, every time:** "Is there a voiceover, a written script or a finished edit I should see?" One reel was finished, approved and wrong: 14 voiceover lines had never been sent, and with them pure veg, free cutlery and delivery across the city. The files marked missing at intake were the clue. If the user can't find the recording but has an edit with it, `scripts/voice_only.swift` lifts the voice out on this Mac.
2. Write `script.md`: every line in order, who says it, which clip or voiceover file and which seconds, best take first. Choose takes by delivery, framing and clean sound. For a **story**, this is the few things really said, and the sounds that matter.
3. For an **ad**, list the selling points from the brief, the packaging, the script and research. Mark each: said, shown, or nowhere. Points that are nowhere are a question for the client now.
4. For a **story**, there may be no lines at all. Then the script is the order of moments and sounds, and the questions are about people: who is this, have they agreed, what was it like?
5. Write a line only if the user agrees, and mark it as yours.
6. **No recorded voice, but the reel needs one?** Offer to have it recorded, or generated (ElevenLabs, if its tools are in this session). Generating sends the script to that service and uses credits, so say both and wait for a yes. Do it **before the cut**: added afterwards, lines didn't fit and scenes had to be stretched. Let the user choose between two or three voices on two real lines, then make all the lines in one go so the delivery stays even. Save them in `<work>/voice/` and run the intake again, so they are transcribed and checked like any recording.
7. **For an ad or a talking reel, check the words** against `references/hooks.md`: the opening, one thread, and whether it stays clear. Ask its two questions at the stop below: **sales or reach**, and **what proof do we have**.

**Stop:** kind of reel, the script, the points, the missing facts, sales or reach, the proof, and **with or without the Edits app**. One message, with your suggested answers. Edits is the default: the user can trim by hand there and use its music. Suggest going without it when it would help (see section 7), but the user decides. No answer means Edits.

## 4. Idea and openings

Correct isn't the same as good. This stage decides the one idea the reel is built on. Read `references/direction.md` in full, then:

1. Write down what only this footage offers (from the shot log), and the most predictable version: that is "everyone looks like" in `research.md`.
2. Write three concepts that differ in idea, not in decoration. Each says which shots it would use, what it leaves out, and what it sounds like. Run `python3 scripts/look.py check <scenes.json>` once there is something to compare with recent reels.
3. **Choose the music with the idea,** because the cut and the openings are built on it. Use what the user gave or has cleared. If there is none, ask; don't start cutting to a track that may not be allowed. A story may need no music.
4. Build **two short openings** (8 to 13 s, with sound), each from its own shots. For a **story**, an opening can be one held shot with its real sound; use the scene engine only where the idea needs it. Effects and when to avoid each: `references/effects.md`.
5. `check_render.py` must pass on both. Then a critic who doesn't know who made what compares them, a fresh viewer watches each, and the opening check runs on each: `references/critic.md`. Do both **before** the user picks. Once they've picked, it's too late to hear that an opening is slow.
6. Send both and ask which, and why. Tell them what the critic and viewer said. **The user's pick stands,** even if the reviewers disagreed. If a later review still complains about the picked idea, don't change it quietly: finish the reel as picked and put the change to them as a question.

**Stop for the pick.** Record it with the reason in `~/.config/edits-reel/taste.md`, and read that file at the start of every idea stage.

Skip the openings only if the user asks for something plain or quick. Still write the three concepts and say which you're using.

## 5. Cut

- Built for the picked idea, on the locked script, to the chosen music. Length and pace from `kinds.md` and `research.md`, not from habit.
- **The voice is its own layer.** A line can run over any picture: show what is being said, not only the person saying it. In `cut.json`, `voice` holds every line with its place in the reel and `shots` holds the pictures (format at the top of `scripts/coverage.py`). Lines said on camera are in both, in step. Set `own` where a shot's own sound should be heard.
- **Read the shot log again with the script beside it.** A shot with no place in one idea is often the right picture for a line.
- Never cut inside a word: start from the times in `words.json`, check both edges of every line against the sound (`silencedetect`, or the level every 30 ms) because about 1 word in 25 is timed wrong, and leave a little air.
- **Don't reuse people.** The same guests in four scenes makes a party look like two people. Name the people you recognise in each shot (`who` in `cut.json`, plain names such as "man in red") and `coverage.py` counts them. If there are ten dishes, don't show three.
- A long shot with something happening in it may stay long. Use `hold` for a planned still moment.
- Write every skipped clip with an honest reason, then:
   ```bash
   python3 scripts/coverage.py ~/Movies/reel-<name> cut.json cut.md --sound sound.json
   ```
  It fails on unread clips, missing points, overlapping lines, and mouth and sound out of step. It also writes the voice and natural sound for `assemble.py` and `check_render.py`, so nobody types those times twice.
- The user chose to work without Edits, or just wants a quick look? `python3 scripts/picture.py <work> cut.json rough.mp4`, then `assemble.py`.
- Build it in Edits from the full-quality files, export a small rough cut, and check a frame from every shot.
- **Show the user** the rough cut together with a short "what I left out and why". List clips in the "Worth a look" group first, since those are the ones they may want back.

**Stop for approval.** Then read the timeline back from Edits, because the user may have edited it by hand. Update `cut.json` to match, speeds included, and lock those times.

## 6. Storyboard

The cut is locked by now, so the storyboard **plays it**: click a scene to watch it, play the whole reel, or drag along the timeline. The planned text and captions show over the picture.

Keep this layout: scene list, player, fields, timeline. It was settled through several rounds of feedback: a stripped-down page with one text box was worse, and so was a page full of settings and explanations. Keep the controls and keep the words few. So no help captions, stats, stage lists, repeated descriptions or explanations of what a control does. If something needs explaining, make it more obvious instead.

1. Add the colour file to each shot in `cut.json` (`"lut": "..."`) if you have one, so they see corrected colour.
2. Write `storyboard.json` (format at the top of `scripts/storyboard.py`). For each scene:
   - `desc`: one plain sentence on what the viewer sees. No editing terms.
   - `say`: the spoken line, spelled as the captions will be.
   - `text`, `sound`, `transition`: your plan for them. None is a full answer.
   - `why` and `hear`: what the scene does for the viewer, and what carries it (voice, natural, music, effect or silence). The script stops without them. They aren't shown on the page. If you can't write a why, cut the scene.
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
4. Put it up as a private page and send the link: `references/board.md`. There the user notes what they want by typing or speaking, can ask about a scene, and presses **Send notes** or **Approve**. When they say the notes are in, read them from the page as that guide says.

   With video inside, the page is several MB, too big to paste into a publishing tool: use one that takes a file path, and keep it private. Never make a smaller page to get round this. With no such tool, send the HTML file itself: it works on its own in any browser, with **Copy notes** to paste in the chat.

**Stop for approval.** Apply every note, update the page, and say what changed.

## 7. Colour, text and captions

Details, settings and known traps: `references/edits.md`. Look and taste: `references/style.md`. Read both before this stage.

- **Colour:** group shots by lighting, one correction per group. Keep skin and food natural. Show before and after on real frames.
- **Styled scenes:** in the picked concept, from the scene engine (`references/direction.md`, section 6). Follow its rules everywhere, including plain shots.
- **On-screen text:** built in the graphics engine as transparent clips, tied to a word or a cut.
- **Captions, either way:** `python3 scripts/check_captions.py <work> cut.json <scenes.json or captions.json>` compares every caption with what was heard without a hint. Settle each difference by listening to that piece again, or ask. A hint spelled wrong gets into every caption: a brand said one way was once captioned another way all through a reel. It also lists words that light up in a pause.
- **Captions made in Edits:** generated in Edits from the locked cut, then checked word by word against `transcript.md`, both passes. Making them uploads the reel's audio (see Limits). Where the caption and the transcript differ, look at the sound; if that doesn't settle it, ask. Never drop or change a spoken word while tidying. The look comes from the brand file.
- Check every on-screen name and number against the footage and have the user confirm it.
- Look at a frame of every graphic over its shot: nothing over faces, food or captions.

### Without the Edits app

The scene engine can make the whole reel: one `scenes.json` with every shot, caption and graphic. It is quicker to correct, nothing is uploaded, and the user can't trim it by hand afterwards, so say that when you suggest it. **Only when the user has chosen it.** Suggest it when the footage is confidential or most scenes are styled. If Edits isn't available, say so and ask before switching.

The cut can still be done in Edits first: the user trims it by hand, you read the timeline back into `cut.json`, and only the captions and graphics are made here.

1. `cutouts.py` for every shot in the cut (without `cut` where nobody is cut out), then write `scenes.json` from the locked `cut.json`: same shots, same times.
2. `node scenes.mjs scenes.json check`, fix every PROBLEM, look at the sheet. Then `video picture.mp4`.
3. `python3 scripts/assemble.py picture.mp4 sound.json mix.mp4`, then section 9 with `--scenes scenes.json` and without `--edits`.
4. In section 10, leave out step 1 and use `--scenes scenes.json` in place of `--graphics` and `--captions`. Notes on `scene12.3` mean the third layer of the twelfth scene.

## 8. Sound

- Even out the voice first, so every line sits at a similar level.
- **Effects:** write `sfx.json` and run `scripts/sfx.py <sfx.json> ~/Movies/reel-<name>/sfx_track.wav`. Every sound marks something visible. Offer different kinds of sound to suit the reel rather than the same few each time.
- **Music:** the track chosen with the idea, clearly audible, dipping just before each line. For a business, confirm the licence with the user.
- **Natural sound** (`own` in cut.json): keep it where it tells the viewer something. In a story it leads.
- **Ending:** let it land. Usually the last shot holds and the music fades over about 2 seconds.

## 9. Draft and check

Export the draft from Edits, then:
```bash
python3 scripts/finish.py <export.mp4> ~/Reels/reel-<name>/draft_vN.mp4 <seconds>
```
It sets the loudness, checks size, length and peaks, and refuses to overwrite an earlier draft. Then check what loudness can't show:
```bash
python3 scripts/check_render.py draft_vN.mp4 --sound sound.json --cut cut.json --lang <language> --edits --like <a reel they like, if you have one>
```
An "odd frame" can be meant, such as a jolt or a fast time-lapse. Look at it first. If it belongs, list it under `known` in `cut.json` with what it is, and check the times again after every change to the cut.

`sound.json` comes from `coverage.py --sound`. It hears every line in the left and the right ear, lifts the voice out of the mix to find speech where none belongs, finds frozen, black and odd frames, and makes a sheet of the reel and of every cut. Use `--no-voice` if nobody speaks. "NOT checked" counts as a failure: fix the cause and run it again. Leave out `--edits` for a file made by `assemble.py`.

**What it can't catch:** two voices mixed equally into both ears. `coverage.py` and `assemble.py` refuse overlapping lines, so this can only happen in a mix put together by hand in Edits. For those, compare the voice clips on the Edits timeline with `sound.json`, and ask the user to listen.

Then look at frames across the finished file, including each cut and the last second. You can't hear the mix, so say so, and ask the user to listen for voice against music. Run the critic and the fresh viewer from `references/critic.md`, and fix the real faults before the user sees the draft.

## 10. Review page, then final export

No reel is final until the user has been through the review page. It is the storyboard page again, playing the **edited draft**, with every motion graphic, caption and sound listed under the scene where it starts.

1. Save the captions as they are in Edits: call `mcp__edits__captions`, then
   ```bash
   python3 scripts/collect_transcripts.py --captions captions.json
   ```
2. Build it. `cut.json` must match the cut that was exported; the script stops if the lengths differ.
   ```bash
   python3 scripts/storyboard.py ~/Movies/reel-<name> cut.json storyboard.json review.html --review draft_vN.mp4 --graphics graphics.json --sfx sfx.json --captions captions.json
   ```
3. Check it in the browser, put it up the same way as the storyboard (`references/board.md`; add `--title "<Name>: final review"`), and send the link. The page takes its draft number from the file name. For later drafts, publish to the same page: each draft opens as a clean round.

There they can pause and type or speak a note at that moment. Each text, caption and sound in a scene is one line with **Change**: the text, movement, position, size, sound or start time, or remove it. The page collects the changes and they send them with one button; the picture does not update until you make the next draft, so say so.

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

Save lasting corrections in `references/style.md` with the date, so the next reel starts from them. Leave out client names: that file is shared. Anything private or about this computer goes in `~/.config/edits-reel/local.md`. After approval, note the reel's idea so the next one differs: `python3 scripts/look.py add <scenes.json> "<reel>" "<idea>" --brand <client>`. For a series, add the episode to `series.md`.

Tell the user what you added. If the skill folder is a git repo they can push to, offer to commit and push so their other computers get it too. If it isn't (installed with npx or from a file), an update replaces the whole folder, so put every correction in `~/.config/edits-reel/local.md` instead.

## What the user sees at each stop

| Stop | They get | You need |
|---|---|---|
| Script | What arrived and what's missing, the kind of reel, the script and points, what research found, facts to confirm, sales or reach, what proof there is | Answers, or "go ahead" |
| Openings | Three concepts in a few lines, two short openings with sound | Which one, and why |
| Cut | Rough cut, plus what was skipped and why | "Cut approved" |
| Storyboard | Private page link | Approve or Send notes on the page, then "my notes are in" |
| Draft | Review page link, what changed, what you couldn't check | Approve or Send notes on the page, then "my notes are in" |

Keep messages short and plain. Link files. Say what is not checked. An approval covers that stage only.

## Limits

- Nothing paid without showing the cost and getting a yes.
- Extra footage comes from the shoot first, then stock. No AI-generated footage unless asked.
- Client footage, names and numbers stay private, and pages are published private. Transcribing runs on this Mac. **Captions made in Edits upload the reel's audio** to the app's own service: say so before the first time, and for confidential footage ask first, or build the captions in the graphics engine from Whisper's words instead (they can't then be edited by hand in Edits). Use no other outside service without asking.
- Keys live in `~/Reels/.env`. Never print them or ask for them in chat.
