# ForKhatri film (Telugu, 86 seconds)

The remake of the leaders film (`../leaders`): same script and story.

1. `voices.py`: records each line with two Telugu voices (needs speech.platform.bing.com) and writes the timing of every word, `timeline.json`. Result: `voice.flac`. (`sep.py` and `sep3.py` took the voice out of the old film and are no longer needed.)
2. `retime.py`: fits `film.html` to that timing and writes `film3.html`. `sound.py`: the score, set to -14 LUFS.
3. `family.py` (Blender, uses the helpers in `things.py`): the 3D family and home, one layer for each person. `objects.py`: the marigold and the lamp.
4. `capture.js`: pictures of the real app screens, from local copies with sample data only.
5. `prep.py`, `film.html`, `render.js`: the film itself, drawn frame by frame in Chromium and joined with ffmpeg.

The scripts expect one working folder in `$SP`. Rendered pictures and videos are not kept here.
Telugu still needs a native speaker's check before release.
