# Store story

The effects behind a shop-opening interview reel. Python and OpenCV put each frame together; Blender (Cycles) renders the 3D places. The people are always the real footage, cut out and placed with the solved camera. Notes on why it is built this way: [`formats/store-story-vfx.md`](../../formats/store-story-vfx.md).

```bash
./py.sh demo.py        # out/demo.jpg: title behind a person, a card orbiting them, bloom, grain, caption
```

**What runs as it is:** `demo.py`, and the modules `fx`, `cap`, `fin`, `pops`. **What is a worked example:** `film.py`, `film2.py`, the timelines, the sound and most Blender scenes. They expect your own plates, cut-outs, product photos and camera files under `raw/`, `clean/`, `cut/`, `work/` and `bl/tex/`, and their times and pixel positions belong to one film. Read them for the method, then change the numbers.

## The parts

| Files | Job |
|---|---|
| `fx.py` `cap.py` `fin.py` | clip reader, easing, warps, zoom blur, writer / captions and big titles, also behind a person / bloom, colour fringe, grain |
| `pops.py` | real product photos as moving cards, with motion blur and people in front of them |
| `plates.sh` `plates2.sh` | two exposures of the same iPhone HLG clip: one for the room, one for the faces |
| `matte*.py` `fill_m4.py` `hairfix.py` `tools/segpipe.swift` | cut-outs. `matte4.py` is the current one: ViTMatte, averaged over 3 frames along the optical flow |
| `look.py` | puts the brighter exposure on the people only, and cleans the colour of the edge pixels |
| `ppl3.py` `cars.py` `ktrack.py` `facetrk2.py` | people standing in the 3D shot, small cars drawn over the render, wall and face tracking |
| `bl/solve.py` | camera from the real storefront, so 3D and footage line up |
| `bl/city3.py` (runs `city3b.py`), `terrain`, `skyprep`, `cityplan`, `shops` | desert to night city |
| `bl/atrium` `crowd` `drop` `phone` `house` `steps` `founders` `prod` | the other scenes; `common`, `nod`, `shoelib`, `prodlib`, `agxinv` are helpers |
| `tl*.py` `film*.py` `audio*.py` `join2.py` `render3.sh` | the worked example: timeline, picture, sound, join |
| `orbit_check` `check_ranges` `flick` `held` `tools/` | checks: does an object touch the person when it changes layer, does every shown frame have a cut-out, single-frame jumps, frozen frames |

## Order of work

1. `plates.sh`: point `FOOTAGE` at your clips and edit the list of pieces.
2. `./run_m4.sh A B C`: one cut-out per process. `matte4.py` refines earlier, rougher masks, so run `matte.py` / `matte2.py` first.
3. `blender -b -P bl/solve.py`, then `./run_bl.sh <scene> <from> <to> <frames per process>`.
4. `./py.sh film2.py stills out.jpg 1.2 3.4`, look, then `./py.sh film2.py render <from> <to> out.mp4`.
5. `check_ranges.py` and `orbit_check.py`, then `join2.py`.

Blender was driven on an Apple GPU (Metal) with 24 GB. Run one heavy job at a time; `run_bl.sh` restarts Blender every few frames so memory does not build up.

## Get separately

- Sand, granite and facades: [ambientCG](https://ambientcg.com) `Ground080`, `Ground097`, `Ground098`, `Granite001A`, `Facade009`, `Facade011` (CC0) into `bl/ext/`.
- Skies: [Poly Haven](https://polyhaven.com) `qwantani_dusk_1`, `qwantani_dusk_2`, `qwantani_late_afternoon`, `qwantani_sunset`, `syferfontein_18d_clear` (CC0).
- Fonts: `Montserrat-Bold.ttf` and `Montserrat-ExtraBold.ttf` in the repo's `fonts/`. Titles use DIN Condensed, which comes with macOS. The 2D modules fall back to a system font.
- Music: set `MUSIC=/path/to/song`. Sound effects come from `bin/sfx-kit.py`.
