# Portal transitions

One real object in the shot is the transition. The camera never cuts to the payoff, it goes through something. Code: [`vfx/portal-transitions/`](../vfx/portal-transitions/), about 1-2 min per reel.

| object | move | payoff |
|---|---|---|
| passport | the cover opens on its hinge, twice, then pulls back out so the reel loops | arrivals hall |
| poster or stage wall | the still picture comes alive | the show |
| one pan | a street slides into the next country, both frames on one strip | family |
| plane window | the shade shuts on the beat, a new world each time it opens, then through the glass | the destination |
| phone screens | through one fan's screen, then the next, back into the first (loops) | the stage |
| shoe | phone on the floor, a leg swings over the lens, the shoe's trailing edge uncovers the next clip | anything; no direction match needed |

## Rules that made them work
- Video, never photos. Slow motion = `eng.slow()`; `uniq()` finds the frames a 30 fps clip repeats inside a 60 fps plate.
- A swing or swipe joins two clips when both cover the lens in the same direction: cut at the largest cover.
- Shoe wipe: five frames, trailing edge at x = .850 .655 .468 .292 .140 of the width, spline outline with a 15 px horizontal feather. If the shoe is narrow, push in to 1.75x over the last 12 frames so it covers the lens.
- Mark the quad on the native frame, never by eye on a thumbnail, then track it with `track.py` so nothing freezes.
- `dive()` weights the corner path by log scale, so the zoom speed is even. Ease `eio(p, 2.2)`.
- Fingers over the object go back on top through a hand polygon until p = 0.55-0.8, then fade.
- 13 sub-frames of motion blur only while the camera flies. Stop one frame before the drop: sub-frames that include the drop shake give a double face.
- Whip between two worlds = both frames side by side on one strip that slides. Reflected borders show a mirrored face.
- 60 fps plate slowed at exactly 0.5. 0.62 judders; below 0.5 use `blend()`.
- The opening frame already shows the object and the hook line. Payoff exactly on the drop: song start = drop - payoff time.
- Blur names and numbers on a boarding pass or passport.

## DJ switch (`djmix.py`)
Song A untouched -> last 4 beats: A's vocal out, high-pass 40 -> 1600 Hz, its chant looped 1/2, 1/4, 1/8, a reverse swell cut from B's own drop -> B's vocal cue alone -> B's title word on the downbeat -> last bar A's chant over B's instrumental, stretched to B's tempo and pitched to B's key, so it loops. Both decks come from demucs stems. Transcribe the mix to check that the cue and the title word are heard.
