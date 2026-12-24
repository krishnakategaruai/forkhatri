# The start film and the pictures

Everything Vyapar shows as a picture comes from one 3D world: the start film, the street over the greeting and the objects on cards.

## The film

Five seconds, played once per device when Vyapar opens (`vyapar-web/lib/welcome.ts`, `WelcomeFilm.tsx`). A person with a bag walks down a bazaar lane in Hyderabad at dusk, looking left and right for work. They pass a fruit stall, a tailor, a brass shop, a chai counter, a design studio with a freelancer, a contractor in a helmet and a person who is hiring. The Vyapar sign comes on, a shopkeeper waves, and they step into the light.

Every shop sign says only what the shop is ("Tailor", "Chai"). No made-up business names (owner, 24 Dec 2026).

## Making it again

- `signs.js` (Playwright, fonts from `@fontsource`) paints the signs and the work board into `$FILM_DIR/tex`.
- `lane.py` builds the whole scene in Blender (`pip install bpy==5.2.6`, Python 3.13) and renders it: `python lane.py w=540 h=1170 spp=16 out=ph frames=0:120` for phones, `w=960 h=540 out=wd` for wide screens. About half a minute a frame on four cores.
- `post.py <dir>` does the haze, glow and colour, and writes PNG frames.
- `row.py out=<dir> sky=morning|day|evening|night w=1680 h=420 spp=40` renders the street over the greeting (`public/art/street-<sky>.webp`) from the shops and people in `lane.py`.
- `things.py out=<dir> [only=tap,bulb] spp=48` renders the objects (`public/art/<name>.webp`), one function each, on a clear background with their own shadow. Set `FONT` to a bold font file. A new kind of work: add a function here and its name to `SceneName` in `Scene.tsx`.
  A function marked `@icon` is a small square object for a trade tile (`public/art/i-<name>.webp`); it is fitted to its square by itself. Its name goes in `IconArt` in `trades.tsx`.
- `toweb.py`, run in `FILM_DIR`, softens the shadow edges of the objects (`th/*.png`) and writes them and the street as webp.
- `FILM_DIR` is a working folder; `ROCKETBOX` is a checkout of the people.

## Credits

The people and their walks are from Microsoft Rocketbox (https://github.com/microsoft/Microsoft-Rocketbox), MIT License, Copyright (c) 2020 Microsoft. Everything else in the scene is made by these scripts.
