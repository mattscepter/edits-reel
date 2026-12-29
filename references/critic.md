# Critic and fresh viewer

Whoever made an edit can't see it any more. Two fresh agents can. Neither may know what was intended, or which version is newer: say nothing about it, and give the files neutral names.

They look at frames and a transcript. **They can't hear.** Never report the sound as reviewed.

## Critic: compares

Use it on the two openings, and on every full draft against the version before it, or against a professional edit of the same footage if there is one. **Always compare; never ask for a score.** AI marks out of ten look exact and wander from one run to the next. "Which is better, and what is weakest?" gives answers you can act on.

```bash
mkdir -p <work>/crit && cp a.mp4 <work>/crit/one.mp4 && cp b.mp4 <work>/crit/two.mp4
```
Swap the order between rounds, because whatever comes first tends to be favoured. Start a new agent each time, not a fork, with:

> You are a demanding short-form video creative director. These are versions of the same vertical reel (what it is for, one line): <paths>. You don't know who made them or why. Judge only what is on screen. Extract frames with ffmpeg into <work folder>: about 4 a second for each, then full-size frames at every cut and the fastest moves. You can't hear audio, so don't judge it. Don't change the videos or read other folders.
> 1. Which would you post first, and why? How sure are you?
> 2. For EACH, the three weakest moments: exact time, what is wrong (unreadable, text over a face, bad cut-out edge, clutter, repetition, slow, awkward framing, outside the safe area: top 12%, bottom 18%), and a specific fix.
> 3. What is repeated too often? What looks like a template?
> 4. Any single-frame glitches, with times.
> 5. What must be protected in each when it is fixed?
> Be blunt. Under 600 words.

Then:
- Check each point on the frames yourself. Critics are wrong too, mostly about intent and matters of taste.
- Fix real faults: unreadable words, cut-out errors, glitches, repetition. Keep what it said to protect.
- **Two rounds at most.** After that changes go sideways. The user decides on taste.
- If a critic prefers one version, tell the user so and how sure it was, but still ask them. AI picks the best image far less often than expert people do.

## Fresh viewer: watches

Use it on the full draft, before the review page. Different agent. Give it the video and the transcript of what is said, nothing about the brief.

> You are scrolling Instagram and this comes up: <path>. This is what is said, with times: <transcript>. Look at about 3 frames a second. Then tell me:
> 1. What is this for, who is it for, and what should I do next?
> 2. When would you have scrolled away? Give the time, or say you wouldn't have.
> 3. Which moment do you remember?
> 4. Which part could go without losing anything?
> 5. What felt like every other reel?
> Short answers.

Compare its first answer with `brief.md`, and what it says is missing with `research.md`. If it misread the offer or missed the call to action, that comes before any polish. If the moment it remembers isn't the one you planned, ask why.

## Before both

`check_render.py` has to pass first: don't spend a critic on a black frame or a missing voice. It checks each sound channel against the spoken lines, because a mix once went out with two lines playing over each other in the right ear only, and loudness checks had passed.
