# edits-reel

A Claude Code skill that turns raw footage into a finished vertical reel with the Instagram Edits app: cut, storyboard, captions, graphics, sound, review page and export.

## Install on a computer

```bash
git clone https://github.com/mattscepter/edits-reel.git ~/.claude/skills/edits-reel
```

Start a new Claude Code session and say: "Run the edits-reel setup check and help me install what's missing."

Projects go in `~/Reels`. To use another folder, copy `local.example.md` to `local.md` and change the first line.

| Computer | What works |
|---|---|
| Mac with Apple silicon, macOS 15.1 or later | Everything |
| Any other computer with Python 3 | Storyboards without video. Editing needs the Edits app, which is only on the Mac |

## Update

```bash
git -C ~/.claude/skills/edits-reel pull --rebase --autostash
```

Then start a new Claude session.

## Change it

Turn on the check once on each computer you make changes from:

```bash
git -C ~/.claude/skills/edits-reel config core.hooksPath .githooks
```

Edit the skill, commit and push. Before each commit, `scripts/self_check.py` builds a storyboard, confirms it is the real template, and looks for private details. Then update the other computers.

## Share it as one file

```bash
git -C ~/.claude/skills/edits-reel archive --format=zip --prefix=edits-reel/ -o ~/Desktop/edits-reel.skill HEAD
```

Someone without access to this repo can unpack that file into `~/.claude/skills/`.

## What never goes in here

Footage, finished reels, client names, keys. Reels live in the projects folder, not in the skill.
