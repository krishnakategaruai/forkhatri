# The start film

Five seconds, played once per device when Vyapar opens (`vyapar-web/lib/welcome.ts`, `WelcomeFilm.tsx`). A person with a bag walks down a bazaar lane in Hyderabad at dusk, looking left and right for work. They pass a fruit stall, a tailor, a brass shop, a chai counter, a design studio with a freelancer, a contractor in a helmet and a person who is hiring. The Vyapar sign comes on, a shopkeeper waves, and they step into the light.

Every shop sign says only what the shop is ("Tailor", "Chai"). No made-up business names (owner, 24 Dec 2026).

## Making it again

- `signs.js` (Playwright, fonts from `@fontsource`) paints the signs and the work board into `$FILM_DIR/tex`.
- `lane.py` builds the whole scene in Blender (`pip install bpy==5.2.6`, Python 3.13) and renders it: `python lane.py w=540 h=1170 spp=16 out=ph frames=0:120` for phones, `w=960 h=540 out=wd` for wide screens. About half a minute a frame on four cores.
- `post.py <dir>` does the haze, glow and colour, and writes PNG frames.
- `FILM_DIR` is a working folder; `ROCKETBOX` is a checkout of the people.

## Credits

The people and their walks are from Microsoft Rocketbox (https://github.com/microsoft/Microsoft-Rocketbox), MIT License, Copyright (c) 2020 Microsoft. Everything else in the scene is made by `lane.py`.
