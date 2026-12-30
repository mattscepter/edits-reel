# Working in the Edits app

Contents: Basics · Transcribing · Building the cut · Colour · On-screen text · Captions · Sound and music · Export · When the cut changes

## Basics
- Editor tools only exist while a project is open. After `newProject` or `openProject`, load them again.
- Imports only work from `~/Movies`.
- Send independent calls together in one message. It saves a lot of re-reading.
- A call that returns `running` gives a `jobId`. Poll `jobStatus`; results are kept for 5 minutes.
- Save with `saveProject` after each stage. Name the project with `setTitle`.
- Read before changing: the user edits by hand too. `elements` with `id, startTime, endTime, sourceInPoint, sourceOutPoint, speed` gives the current cut.

## Transcribing

Whisper on this Mac is the default (SKILL.md, step 1.4). Use this only if the user agrees to upload the audio, for example when Whisper can't make out an important line.

1. `importToMediaBin` each file in `listen/`. It returns an `aliasId` and does not touch the timeline.
2. `transcribeClip` with that id and the language code, such as `hi` for Hindi and Hinglish.
3. Send two or three at a time, with `background: true`, and poll `jobStatus`. Eight at once coincided with a dropped connection. Retry any that fail.
4. `python3 scripts/collect_transcripts.py <work folder>` saves the results from the session log, so nothing is copied by hand. For one clip alone, import `audio/<id>.wav`.

The audio is uploaded to the app's service, so it needs a connection.

If the timeline has no footage, Edits puts the audio on it. Do this in a scratch project or delete the item afterwards.

What goes wrong:
- **Long files lose clips.** One 9-minute file returned nothing for its last 18 clips. That is why the intake makes groups of about 90 seconds and keeps quiet clips apart.
- **Quiet files lose their timing.** The words are real but crammed into the first seconds, so you can't tell which clip they came from. `transcripts.py` lists them separately. If it is only crew talk ("three, two, one, go"), move on. If anything sounds like a script line, transcribe those clips alone.
- **Takes get missed.** Compare the number of takes with the clips where someone is clearly talking.
- **Word ends run into the pause after them.** `transcripts.py` pulls them back to where the sound stops.
- Hinglish may come back in Devanagari or Latin letters. Captions use Latin letters.

## Building the cut
1. `setCanvas` with aspect `9:16`, frame rate 30.
2. `importToMediaBin` each raw file used.
3. `addMediaPanelItemsToTimeline` with `aliasIds`, `sourceIn`, `sourceOut`, one call per shot, in order.
4. Read back with `elements` and compare with `cut.json`.

Clips with a missing rotation flag have to be turned: re-encode an upright copy into `~/Movies` and import that.

Rough-cut export: `setExportSettings` 720p, quality `Med`, SDR, 30 fps, then `export`.

## Colour
1. Work out one ffmpeg filter per lighting setup on a small copy, comparing before and after.
2. Turn it into a colour file: `python3 scripts/make_lut.py "<name>" "<filter>" ~/Movies/reel-<name>/luts/<name>.cube`
3. `importLUT` with `path` and the clip `id`, once per clip.

- Each `importLUT` call adds another entry to the user's preset list. Tell them, and don't repeat calls needlessly.
- Captured frames use a wide colour space. Convert them by their embedded profile before comparing, or colours will seem wrong when they aren't. A difference of 2 to 3 levels from the preview is normal.
- Check the source colour first. Log footage needs converting before correcting.
- **HDR phone clips** (`intake.md` lists them): the small copies are already in normal colour, but Edits gets the originals and converts them its own way. A colour file made on the small copies hasn't been compared there, so try it on one clip and look at a captured frame before doing the rest.

## On-screen text
Engine: `~/Reels/graphics-engine/`. Copy `assets/graphics.example.json` from this skill as a starting point; `assets/sfx.example.json` is the same for sound. Kinds: `title` (floating words, ticks, end card; `motion`: rise, pop, slide, drop, fade, type, none), `quote`, `bars`, `checklist`.

1. Render: `GRAPHICS_JSON=<path>/graphics.json node render.mjs`
2. Convert for Edits, keeping transparency:
   ```bash
   ffmpeg -i in.mov -c:v hevc_videotoolbox -allow_sw 1 -alpha_quality 0.9 -q:v 65 -tag:v hvc1 -pix_fmt bgra out.mov
   ```
3. `addOverlay` with `path`, `startSeconds`, `x` 0.5, `y` 0.5, `scale` 1.

The engine runs on Remotion, which is free for teams of up to three. Larger companies need a paid licence. Raise this if the work is for a company.

## Captions
1. Finish the cut and voice levels first, then `generateCaptions` with `source: video`, style `Word Highlight` and the language.
2. Fix wording with `editCaption`. Fix the font with `setTextFont`, family `AvenirNext-Bold`, and `setTextStyle`, size 72. The style's own font looks condensed.
3. Don't trim a caption's left edge. It stretched one to about 21 seconds and could not be undone by trimming. Delete and generate again.
4. Captions must sit above any B-roll laid over the cut (`moveToLayer`).

## Sound and music
- `setVolume` per clip to even out the voice.
- Effects: `addMedia` with the wav and `audioKind: soundEffect`, starting at 0.
- Music: `listMusicTracks` with `license: royaltyFree` and **no search text** (with a search, only licensed songs come back, so it returns none), then `seek` to 0 and `addMusicTrack`. If a track fails with `durationMismatch`, choose another.
- **Dipping music under the voice:** `splitAt` the music around each line and `setVolume` on each piece. About 0.32 under the voice, 0.8 between lines, and a tenth of a second at 0.52 on either side worked. `setDucking` is quicker, but with `voiceover` and `any` it answered ok and changed nothing in the export. `video`, for a voice in the clip's own sound, hasn't been measured. If you use it, compare the music's level in the export under a line and between lines.
- **A voice file:** `importToMediaBin`, then `addMediaPanelItemsToTimeline` with `startTime` and `trackId`. `addMedia` with `audioKind: voiceover` puts it after whatever is on the first audio track, and cut longer lines to 3 seconds.
- `audioLevels` and `audioOnsets` fail on library music, and `beatMarkers` returns a huge list. To find the beat, export the track over a black clip and run `beats.py` on that file.
- `setFade` with `fadeOut: 2.4` on the music.
- Making the last clip longer also makes the music longer. Read it back before trimming.

## Export
`setExportSettings`: HD, `nineBySixteen`, quality `High`, SDR, 30 fps. Then `saveProject`, `export` to `~/Movies/reel-<name>/`, and wait on `exportStatus`. Exports peak close to 0 dB, so always run `finish.py`.

## When the cut changes
Lock the cut before adding layers. If it has to change later, this is what Edits does to things attached to a clip:

| Change | What happens |
|---|---|
| Move a clip | Everything on it moves too |
| Trim | Later items shift. A caption on the edge can be left as a tiny stub |
| Slip | **Nothing follows.** Captions, graphics and sounds are now out of sync |
| Speed | Captions re-time. A graphic is **cut short**, so render it again at the new length |
| Delete | Its captions, graphics and sounds go with it, and music attached to the main clip too |
| `replaceElementMedia` | Keeps the music. A shorter clip leaves the music running over black at the end, so trim it. A longer one may keep the old length: read it back |

To check, read `elements` again and compare each caption, graphic and sound with the words and shots now under it.

If the user moved something on purpose it will look out of place too. Ask, don't "fix" it.
