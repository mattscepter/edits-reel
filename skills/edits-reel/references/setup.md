# Setup

Everything the workflow uses. Run `python3 scripts/check_setup.py` to see what is missing, then use the matching section.

Only a storyboard without video (`storyboard.py --plan`) is wanted? That needs Python and nothing else. The graphics engine and earshot are not needed until after the storyboard is approved.

Before installing or downloading anything, tell the user what it is, where it comes from and how big it is, and get a yes. The user runs anything involving a password, a token or an account.

Contents: Quick install · Edits app and connector · Whisper · Graphics engine · Sound effects · Keys · Claude connectors · Problems

## What each thing is for

| Needed | For |
|---|---|
| Mac with Apple silicon, macOS 15.1 or later | Edits for Mac |
| **Edits app** and its **connector** | Cut, colour, captions, music, export |
| **Whisper** and a 1.6 GB model | Transcribing every clip on this Mac |
| **ffmpeg** | Small copies, sound levels, colour files, checks |
| **Python 3** and **Pillow** | All the scripts, picture sheets |
| **Node** and **Google Chrome** | Rendering the motion graphics |
| **Graphics engine** (Remotion) | On-screen text and cards |
| **uv** and **earshot** | Making sound effects on this Mac, free |
| About 40 GB free | 4K footage is roughly 2 GB a minute |

| Optional | For |
|---|---|
| Pixabay key | Free stock clips |
| fal key | Paid AI clips, only when asked for |
| Google Drive connector | Reading a shared footage folder |

## Quick install

Install the skill itself with npx, or by unpacking the `.skill` file into `~/.claude/skills/edits-reel`, then start a new Claude session (the repo's `README.md` has the commands). Then, on a new Mac, in this order. Each line on its own:

```bash
xcode-select --install
```
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```
```bash
brew install ffmpeg node uv whisper-cpp
```
```bash
python3 -m pip install --user Pillow
```
```bash
uv tool install --python 3.12 "earshot[mcp] @ git+https://github.com/Leonxlnx/earshot"
```

Chrome comes from google.com/chrome. If `earshot` isn't found afterwards, run `uv tool update-shell` and open a new terminal.

## Edits app and connector

1. Install **Edits** by Instagram for Mac from Instagram's own page and sign in. The user does this.
2. In Edits, open **Settings, then Automation**, and turn it on.
3. Under "Connect an AI client", press **Copy** next to Claude Code.
4. The user pastes that line into Terminal and runs it. It holds a private token, so it never goes in the chat, a file or a screenshot. It looks like this, with their own address and token:
   ```
   claude mcp add --transport http --scope user edits http://127.0.0.1:<port>/mcp --header "Authorization: Bearer <token>"
   ```
   Keep the name `edits`: this skill expects tools called `mcp__edits__*`. `--scope user` makes it work in every folder.
5. Start a new Claude session, or type `/mcp`, find **edits** and press Reconnect.
6. Check: ToolSearch for `mcp__edits__appState`, then call it.

Edits has to be open the whole time. The menu names come from guides written by users, not from Instagram, and may change; follow what the app shows. Use only the connector to talk to Edits: don't read its token or call its address from a script.

## Whisper

Transcribes every clip on this Mac. Nothing is uploaded, and it works with no internet once the model is there.

```bash
brew install whisper-cpp
```
```bash
mkdir -p ~/.cache/whisper-cpp && curl -L --fail -o ~/.cache/whisper-cpp/ggml-large-v3-turbo.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
```

The model is a 1.6 GB download. Then, after `intake.py`:
```bash
python3 scripts/whisper_transcribe.py ~/Movies/reel-<name> --lang hi
```
and `transcripts.py`. SKILL.md, step 1.4, explains the two passes.

- **Models ending in `.en` only know English.** On Hindi they return "speaking in foreign language".

Tested on 78 clips of Hinglish speech against Edits, December 2026:
- **It found every script line.** Without a hint it broke down on a clip with several restarts and misheard "Hi guys"; with the lines as a hint it got both.
- **Without a hint it writes Hindi in Devanagari**, with some words misspelled. With a Latin-letter hint it writes Latin letters.
- **Word times:** in 11 clips compared word for word (121 words), half were within 0.02 s of Edits and 90% within 0.10 s, but 5 were over 0.25 s off, one by 1.3 s. Check the edges of a cut against the sound.
- **Near-silent clips: it invents words.** Mumbling can make it repeat a phrase. The script marks both, and `transcripts.py` keeps them out of the timings.
- **A hint can mislead.** It once turned a Hindi line into English. Never take the hinted pass alone as proof of what was said.

- Captions made in Edits still upload the audio. For confidential work, make them as graphics.

## Graphics engine

It comes with this skill, in `assets/graphics-engine/`. Copy it out once, so packages and changes stay out of the skill folder, then install its packages (Remotion, pinned to one version so all parts match):

```bash
mkdir -p ~/Reels && cp -R <this skill's folder>/assets/graphics-engine ~/Reels/
```
```bash
cd ~/Reels/graphics-engine && npm install
```

The same folder holds the **scene engine** (`scenes.mjs`), which makes whole styled scenes with people cut out. **After every update of this skill,** copy `scenes.mjs` and `src/scenes/` across again; `check_setup.py` says when that is needed. The cut-outs use the Mac's own Vision framework through `swiftc`, which comes with `xcode-select --install`, and need macOS 14 or later. Nothing else to install.

It uses the installed Google Chrome and needs internet the first time for its fonts. Another Chrome: set `CHROME=<path>`.

Remotion is free for individuals and teams of up to three. Larger companies need a paid licence: check before client or company work.

## Keys

In `~/Reels/.env`, one per line. The user types them in; never ask for them in chat, print them or copy them elsewhere.
```
PIXABAY_KEY=
FAL_KEY=
```
Pixabay's key is free, from pixabay.com/api/docs. fal.ai is paid and only used when the user asks for AI clips and has seen the cost.

## Claude connectors

- **edits**: above. Required.
- **Google Drive**: Claude's settings, Connectors, Google Drive. Only for footage shared as a folder. Large footage is quicker as a download the user starts from Drive in the browser. Compare the folder's file list with what arrived.

## Problems

| What you see | Do this |
|---|---|
| Edits tools missing | Is Edits open, is Automation on? Then `/mcp`, Reconnect, or a new session |
| Most Edits tools disappeared | They only exist while a project is open. Open or create one and load them again |
| "Network is unreachable" when transcribing | Check the internet, retry two or three at a time |
| An import is refused | The file has to be under `~/Movies` |
| Graphics render hangs or uses the wrong font | No internet for the fonts, or Chrome is missing |
| `earshot: command not found` | `uv tool update-shell`, then a new terminal |
| A script can't read Desktop files | System Settings, Privacy & Security, Files & Folders: allow the app Claude runs in |
