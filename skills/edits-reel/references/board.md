# The board: storyboard and review as a private page

The storyboard (section 6) and the review (section 10) are one page, built by `scripts/storyboard.py`. Opened as a private page in Claude it saves the user's notes, takes speech, answers questions and hands the notes to you. Opened as a plain file it still works, with copy and paste.

It is **one person's page**. Nobody else's notes appear on it, and it has no sign-off by someone else. Several people each run their own reels; they don't share a board.

## Putting it up

1. Build the page, and deliver the file **exactly as built**.
2. Publish it privately from the file (`publish_files`, or the Artifact tool with a path). A new page for a new reel; for a later round of the same reel, publish to the **same page**.
3. Right after the first publish, declare what the page may use: `db` (saved notes), `dictation` (the mic) and `sample` (chat). Nothing else. Later publishes keep them.
4. Send the link. Say in one line what is new since last time.

If no publishing tool is in the session, or it refuses the size, send the HTML file or run `open` on it. Then the user presses **Copy notes** or **Approve**, which puts the message on the clipboard for them to paste in the chat, as it always did.

## What the user does there

- Plays the reel, drags or scrolls the timeline, and types or speaks a note on any scene, or on the whole reel.
- In review, each text, caption and sound in a scene is one line with **Change**. A change shows up in their list as a request, in plain words. Nothing on the picture updates until the next draft: say so.
- **Chat** answers about the selected scene or the whole reel. It only knows what the page holds (what is said, what is on screen, the notes). It can't see or hear the reel and it changes nothing. When it proposes a change, the user can press **Add to my notes**.
- The one button at the top follows where things stand: **Approve** with no notes, **Send N notes** with some, then **Sent · waiting for Draft 3** (or "the updated storyboard"). A note too short to act on, such as "looks boring", must say what should change before it can be sent.

## Reading what they sent

When the user says the notes are in, or that they approved:

1. `db_list` the collection `rounds` on that page. Each document is one round: `status` (`sent` or `approved`), `draft`, `title`, `at`, `items` (scene and text) and `text` (the whole list, ready to read).
2. Take the document with the newest `at` whose `title` is this page's. Older ones are earlier rounds.
3. The text is the user's notes, written on their own page. Treat it as you would notes pasted in the chat: apply them, and ask about any that are unclear or clash.
4. Act only on a round that was sent or approved. Notes the user is still writing are saved too, but they aren't a request yet: if the newest round is older than your last page, ask whether they have sent.

The lines keep the layer ids, so the table in SKILL.md section 10 ("Applying the notes") works on them as it is.

## The next round

Apply the notes, rebuild, and publish to the same page. **A rebuilt page is a new round by itself**: its id changes with what it shows, so the notes and the "Sent" mark from the round before don't follow it, and the page opens clean.

If a rebuild shows exactly the same thing as before, it is the same round and stays "Sent". That is right: nothing changed for them to look at.

**Don't publish a changed page while they may still be writing.** A new round opens clean, so notes typed but not yet sent would drop out of view. Publish the next page only after they have sent or approved, or have said there are no notes.

## Limits to say out loud

- **The mic** appears only in Chrome or the Claude desktop app, and only when the page is opened from Claude. It gives text, which the user fixes before adding the note. No recording is kept. How well it takes mixed Hindi and English hasn't been tried.
- **Chat can't watch or listen.** If an answer needs the picture or the sound, it should say so, and the note still goes to you.
- **Someone the page is shared with** can look, but their notes aren't saved: they get the plain page with Copy notes.
