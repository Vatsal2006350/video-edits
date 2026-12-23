# vfx

Two effect kits taken out of finished reels. The code is what the films were made with; names, captions, footage, photos, logos and music are not included.

| Kit | What it does | Try it without footage |
|---|---|---|
| [`store-story/`](store-story/) | A two-person interview where the numbers turn into 3D places: a desert that grows into a night city of shops, a crowd that forms a portrait, glass that breaks on the drop, products that orbit the speaker | `cd vfx/store-story && ./py.sh demo.py` |
| [`portal-transitions/`](portal-transitions/) | The camera goes through a real object in the shot (passport, poster, phone, window), or a shoe wipes one place into the next | `cd vfx/portal-transitions && uv run --with opencv-python-headless --with numpy --with pillow python demo.py` |

Both need `uv` and `ffmpeg`. Frames are 1080x1920 at 30 fps.
