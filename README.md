# video-harness

Claude Code skills and tools for making short vertical videos. Each skill lives in its own folder under `skills/` and works by itself.

| Skill | What it does |
|---|---|
| [`edits-reel`](skills/edits-reel/SKILL.md) | Turns raw footage into a finished vertical reel with the Instagram Edits app: cut, creative direction, storyboard, captions, graphics, sound, review page and export. Three kinds of reel: an **ad**, someone **talking**, or a personal **story**. |
| [`download-reel`](skills/download-reel/SKILL.md) | Saves an Instagram reel from a link you give, as an mp4 with its caption, to study as a reference. Needs `uv` and `ffmpeg`. |

`tools/` is for things several skills share. It is empty for now.

## Install on a computer

Needs Node 22.20 or later.

```bash
npx skills add mattscepter/video-harness -g -a claude-code --copy -y
```

That installs every skill. For one only, add `--skill download-reel`.

Start a new Claude Code session. For edits-reel, say: "Run the edits-reel setup check and help me install what's missing."

Reel projects go in `~/Reels`. To use another folder, copy `skills/edits-reel/local.example.md` to `~/.config/edits-reel/local.md` and change the first line.

| Computer | What works |
|---|---|
| Mac with Apple silicon, macOS 15.1 or later | Everything |
| Any other computer | download-reel, where `bash`, `uv` and `ffmpeg` are installed. With Python 3, edits-reel storyboards without video. Editing needs the Edits app, which is only on the Mac |

### Coming from the old edits-reel repo

This repo used to be called `edits-reel` and held that one skill at its top. On a computer that installed it then, remove it and install again:

```bash
npx skills remove edits-reel -g -y
```
```bash
npx skills add mattscepter/video-harness -g -a claude-code --copy -y
```

## Update

```bash
npx skills update -g
```

Then start a new Claude session. The update replaces each skill's folder, so keep your own settings in `~/.config/edits-reel/local.md`, not in the skill.

## Change it

On the computer you make changes from, keep one copy of the repo and link each skill into Claude's skills folder:

```bash
git clone https://github.com/mattscepter/video-harness.git ~/video-harness
```
```bash
git -C ~/video-harness config core.hooksPath .githooks
```
```bash
for s in ~/video-harness/skills/*/; do ln -s "$s" ~/.claude/skills/; done
```
To update that copy:
```bash
git -C ~/video-harness pull --rebase --autostash
```

Edit a skill, commit and push. Before each commit, `check.py` confirms every skill is well formed, runs each skill's own check, and looks through every file for private details. Then run the update on the other computers.

## Add a skill

Make `skills/<name>/SKILL.md` with the same `name` as the folder, put its scripts and guides beside it, and add a row to the table above. `check.py` refuses a commit if any of that is missing. On the computer you make changes from, link it once: `ln -s ~/video-harness/skills/<name> ~/.claude/skills/`.

## Share one skill as a file

```bash
git -C ~/video-harness archive --format=zip --prefix=edits-reel/ -o ~/Desktop/edits-reel.skill HEAD:skills/edits-reel
```

Someone without Node can unpack that file into `~/.claude/skills/`.

## What never goes in here

Footage, finished reels, client names, keys. Reels live in the projects folder, not in a skill.

## Licence

MIT, see `LICENSE`. It covers this repo only. The tools the skills use have their own licences: Remotion, which renders the graphics, is free for individuals and teams of up to three, and larger companies need a paid licence. Reels you download belong to whoever made them.
