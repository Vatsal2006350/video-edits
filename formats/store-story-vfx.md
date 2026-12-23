# Store story VFX (3D set built from real footage)

Code: [`vfx/store-story/`](../vfx/store-story/). A 90 s reel, 1080x1920 @30.
Two people talk in front of a shop. Every number they say becomes a place the camera flies through, and every 3D
object is made from the real store, the real products or a real photo. No generated people.
Per-frame OpenCV compositor (`film.py`) over Blender layers (`bl/*.py`). `tl.py` is the timeline.

## The beats
| reel | what happens | how |
|---|---|---|
| 0-4 | "more than 125 stores": the real storefront pulls back into a round atrium of 125 stores, counter ticking with the lit ones | camera solved from the plate (`bl/solve.py`, `cam_A.json`), then `bl/atrium.py` with the plate on store 13 |
| 9-13.6 | the queue: blue figures in a queue, the lead in a ring, then 50,000 figures seen from above form his portrait | `bl/crowd.py`; the portrait is a real frame |
| 23-31 | doubt: the shop lights die bank by bank until only a cone on him is left, and come back on "But still" | `OFF` / `ON` / `COLS` in `film.py`, person kept by the matte |
| 36.3 (drop) | the turn of the story: the glass cracks, then shatters into a light tunnel of products; one sandal flies up and lands on the same sandal in the real shop | `bl/drop.py`, match cut f1146 -> f1147 |
| 38-41 | zoom-out / zoom-in chain through three product shots | `ZC`: his macro-to-wide clips, out to wide, dive to a product that opens the next clip |
| 41-45 | product turntables, then a tornado of products that closes into the logo ring, which becomes the ring on the real sign | `bl/prod.py`, `clean/sign.mp4` |
| 46-50 | phone with the web shop, products fall out, dive through it into the ribbon cutting | `bl/phone.py` |
| 56-58.5 | 13 brand boxes drop on beat into a counter in front and a roof behind | `bl/house.py`, times in `house_t.json` |
| 70.6-end | 125 stores go dark, only his stays lit, push in on it | `bl/atrium.py` end mode |

## Brightening two faces without touching the sign (`look.py`, `matte2.py`)
- Two exposures of the same HLG clip: BG (sign and shop correct) and KEY (faces correct). Mix through the person matte only. The logo is never in the matte.
- A full-frame RVM matte made holes in a beard and in a moving hand. Second pass: a **close 4K head crop, taken from the darker exposure**, blended into the body matte. That fixed the beard. 

## Numbers
- Hero type: DIN condensed, yellow (explainer look), 145-430 px, above the head or behind it, never on the face. Check the rendered width: 724 px for centred lines.
- Captions: Montserrat 800, white, one yellow key phrase, chest height.
- Punch-in on the stressed word: 5 frames, 1.16 -> 1.42, whoosh at -21 dB. No talking shot goes longer than about 1.5 s without a move.
- Music: start the song so its drop is on the glass. Bed 13.7 dB or more under every spoken line.

## Lessons
- 3D over footage reads as real when the last 3D frame and the first real frame show the **same object at the same size and angle**. Every join here is that trick.
- Put a big prop beside the speaker, not in front. Phone, counter and numbers all covered his face in the first pass.
- A counter that starts at its final value is dead. Drive it from the number of lit objects.
- Zoom chains need a small constant drift at the wide end, or one frame holds still and reads as a stutter.
- A plate one frame shorter than its section holds the last frame. Cut one frame earlier (`motion-qc.py` finds it).
- Measure every title's pixels (`puthero` on black, > 200) against x 59-918, y 278-1536. Three were 4-12 px over the header line and looked fine by eye.
- Applause under a quiet word hides the word: the transcript lost the last words until everything else came down 7.5 dB there.
- Say only what the person says on camera.

## v2: the notes and what fixed them
| note | fix | where |
|---|---|---|
| "show the place going from desert to city, with the shops" | the storefront stands alone in real-looking dunes, pull-back while 125 numbered shoe shops and a city rise in one wave from sunset to night; lights go out again at the end | `bl/terrain.py`, `bl/city3.py`, `bl/city3b.py`, `bl/cityplan.py`, `bl/shops.py` |
| "way more realistic" | Cycles with real sand scans (ambientCG) and skies (Poly Haven), low sun, footprints, motion blur, shop windows with real room meshes; the two people are never rendered: 4K cut-outs placed with the solved camera; real little cars on the road | `ppl3.py`, `bl/ppl2.py`, `cars.py` |
| "beard faded", "outline glitchy", "body frame glitchy when the lights come up" | ViTMatte alpha from a trimap of the old mask, averaged over 3 frames along the optical flow; edge pixels take their colour from the solid person just inside, so no lit wall is left as a bright line | `matte4.py`, `decon()` in `look.py` |
| "the 3D shoe is a caricature" | no 3D shoes at all: 30 real product photos as cards that face the camera, one photo per move | `pops.py`, `bl/shoelib.py` |
| "the discount part is overwhelming" | one idea per sentence: two price tags leave his real LED sign on "30" and "50" and stay on the tracked wall, +10% behind his head, the typed comment | `s_off()` in `film2.py` |
| "the floating shoe flickers on his face" | one spline orbit; it goes behind or in front, and changes photo, only on frames where nothing of it touches his outline | `orbit()`; proof: `orbit_check.py` |

### Lessons from v2
- An object that passes behind a person must switch layers while it is **clear of the silhouette**. Switching at a fixed time put half a shoe on his face for some frames. Check it with numbers (overlap in pixels), not by eye.
- Swapping product angles every few frames reads as flicker. Change the photo once, while it is hidden.
- When a viewer says "overwhelming", remove things. The tags, +10% and the comment box say the same as 40 flying shoes did.
- Judge edges at full size on consecutive frames, at the darkest and the brightest background. A phone-size sheet hides exactly what he complained about.
- Hue-shifted relight of a dark jacket shows as a coloured outline. A rim light should be 3-4 px, warm, and fade with the alpha.
- 3D city: photos stretched on shop fronts look fake up close. Rooms with real depth, painted from his product photos, do not.
- One heavy GPU job at a time. Matting and Blender together filled the disk with swap.
- Traffic made of glowing blocks looks like toy bricks near the camera. `cars.py` takes the pattern formula and the render's own camera, paints the near blocks out and draws small shaded cars with tail lights and headlights in exactly the same spots. No new Blender render, 0.3 s per frame.
- Warm "sunlight" on the edge of a black jacket in front of sand reads as a see-through sleeve. Light only pixels that are already bright, and take the colour out of the near-black ones.
- Blender with kept data (`use_persistent_data`) grew about 1.5 GB per frame in the city scene. `PD=0` and 8 frames per process stay at 13-15 GB.
- Swap lives on the disk. Look at `top -o mem` before a long render.
- Someone cut out against black: the matting model has to guess the colour of hair edges, and it guesses forehead skin or the wall behind. On a bright store you never see it, on black it is a pale rim that shimmers. `hairfix.py` compares the guessed colours with the real opened footage and lets the real frame show through in that thin band, only while the room round the head is dark. Shimmer of the outline 3.2 -> 0.8. Compare every such fix before / after on each plate it touches, lit frames included: the first version removed the top of a head in the one shot with two people. The same trim (mask only, no colour) also removes the pale dome in bright shots where a dark poster is behind the hair (`trim()` in `film2.py`).
- After cutting people out again, compare the solid area of the new mask with the old one on every plate. In the wide shot the face list held one person only, so the cut-out window ended in the middle of the other one and half of him went dark. Give the second face by hand.
- The cut-out range of a shot has to cover every frame the film shows. Five shots were 2 to 20 frames short, so the outline changed for a moment right at the cut: `check_ranges.py` finds them, `fill_m4.py` cuts out only the missing frames.
- A lamp that comes on must not drop back to dark for one frame. Next to a cut-out it reads as a fault, not as a flicker.
- Speech check: a caption that is shown later than its words (because a graphic covers its place) must be checked at the time the words are SPOKEN, or `speech-qc.py` reports a clipped word that is fine.
