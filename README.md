# edits-reel

A Claude Code skill that turns raw footage into a finished vertical reel with the Instagram Edits app: cut, creative direction, storyboard, captions, graphics, sound, review page and export.

It can also save a reel from an Instagram link you give it, to study as a reference (needs `uv` and `ffmpeg`).

Three kinds of reel, each with its own pace, sound and checks: an **ad**, someone **talking**, or a personal **story**.

The words are locked first, then the idea: three concepts and two short openings, so you choose a direction by watching it. The cut is built for that idea. Before you see anything, scripts check that every clip was looked at, every selling point is made, every spoken line is clear in both ears and no stray voice is left in.

## Install on a computer

Needs Node 22.20 or later.

```bash
npx skills add mattscepter/edits-reel -g -a claude-code --copy -y
```

Start a new Claude Code session and say: "Run the edits-reel setup check and help me install what's missing."

Projects go in `~/Reels`. To use another folder, copy `local.example.md` to `~/.config/edits-reel/local.md` and change the first line.

| Computer | What works |
|---|---|
| Mac with Apple silicon, macOS 15.1 or later | Everything |
| Any other computer with Python 3 | Storyboards without video. Editing needs the Edits app, which is only on the Mac |

## Update

```bash
npx skills update edits-reel -g
```

Then start a new Claude session. The update replaces the whole skill folder, so keep your own settings in `~/.config/edits-reel/local.md`, not in here.

## Change it

On a computer you make changes from, use git instead of npx, and turn on the check once:

```bash
git clone https://github.com/mattscepter/edits-reel.git ~/.claude/skills/edits-reel
```
```bash
git -C ~/.claude/skills/edits-reel config core.hooksPath .githooks
```
To update that copy:
```bash
git -C ~/.claude/skills/edits-reel pull --rebase --autostash
```

Edit the skill, commit and push. Before each commit, `scripts/self_check.py` builds a storyboard, confirms it is the real template, and looks for private details. Then run the npx update on the other computers.

## Share it as one file

```bash
git -C ~/.claude/skills/edits-reel archive --format=zip --prefix=edits-reel/ -o ~/Desktop/edits-reel.skill HEAD
```

Someone without Node can unpack that file into `~/.claude/skills/`.

## What never goes in here

Footage, finished reels, client names, keys. Reels live in the projects folder, not in the skill.

## Licence

MIT, see `LICENSE`. It covers this skill only. The tools it uses have their own licences: Remotion, which renders the graphics, is free for individuals and teams of up to three, and larger companies need a paid licence.
