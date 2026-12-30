# ForKhatri in one minute (Telugu, 60 seconds, 1080 x 1920)

A shorter cut of `../film-3d`, with new pictures and new music. There are no drawn people: brass lamps stand for the family and the Samaj.

| Time | What is said | What is seen |
|---|---|---|
| 0:00 | | The ForKhatri medallion and name |
| 0:02 | Every family had an elder brother, who kept everyone together | One lamp, then many lit around it |
| 0:07 | Today nobody has time | The lamps drift apart and dim |
| 0:10 | So ForKhatri is with you, all in one place | The ForKhatri home screen, its four modules lifted out |
| 0:15 | ForKhatri has four modules | They fly out and are joined by golden threads |
| 0:22 | Mangalya, Vyapar, Counsel, Milavn | Real app screens, under one ForKhatri bar |
| 0:54 | Full details soon | The four return to ForKhatri, the lamps lit again |

Every spoken line is a take from `../film-3d/voice.flac`; nothing was re-recorded. To record new lines, use `../film-3d/voices.py` (it needs speech.platform.bing.com).

To make it (`$W` is an empty working folder; needs Pillow, numpy, scipy, soundfile, Playwright and ffmpeg):

1. `python cut.py $W`: the voice and the time of every word.
2. `python prep.py $W <new screens or any folder> <node_modules>`: pictures and fonts. Uses `screens/` when there are no newer ones. Fonts: the `@fontsource` packages for Anek Telugu, Anek Latin, Sora, Instrument Serif, Fraunces and Bricolage Grotesque.
3. Copy `film.html` to `$W/film/`, then `node render.js $W/film shot test 1,20,40` (stills go to `$W/tmp`, which must exist; this also writes the sound cues).
4. `python score.py $W`: the voice clean-up, the music and the mix.
5. `node render.js $W/film part 0 3600 60 out.mp4`, then join it with `mix.wav` in ffmpeg.

`lamp.py` (Blender) draws `lamp.png`. The app screens are the real apps on sample data; Mangalya's come from `marketing/mangalya-video`.
Telugu still needs a native speaker's check before release.
