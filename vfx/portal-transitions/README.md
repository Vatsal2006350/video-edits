# Portal transitions

One real object in the shot is the transition: the camera goes through it into the next place, exactly on the drop. OpenCV only, no ML. Notes: [`formats/portal-transitions.md`](../../formats/portal-transitions.md).

| File | Job |
|---|---|
| `eng.py` | the engine: `dive()` (even zoom through a quad), `mb()` (motion blur while it flies), `slow()` (slow motion from optical flow), captions that refuse to leave the Instagram safe box |
| `track.py` | follows the object through the clip (SIFT + RANSAC) |
| `plate.sh` | tonemapped 60 fps working copy of an iPhone clip in `plates/` |
| `shoe_wipe.py` | worked example: phone on the floor, a leg swings over the lens, the edge of the shoe uncovers the next place |
| `djmix.py` | worked example: DJ switch between two songs, the title word lands on the drop |
| `cvstrip.py` `drop.py` | frame strip for a quick look; where the drop really lands in the finished file |
| `demo.py` | runs without footage |

```bash
uv run --with opencv-python-headless --with numpy --with pillow python demo.py --video
bash plate.sh my-clip.mov 1.0 6 aisle 1440      # then track.py on the object, then your own frame(t)
```

A reel is one function, `frame(t)`, that returns a picture. `run(frame, seconds, name, argv)` writes stills or the video. `djmix.py` also needs `soundfile`, `rubberband` and demucs stems, and every time in it has to be measured again for your songs. No music is included.
