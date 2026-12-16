---
name: scrapreel
description: Make fast, maximalist vertical videos (Reels, TikTok, YouTube Shorts) out of public-domain archive footage, museum cut-outs and one AI or human voiceover whose glitches act out the words. Runs locally with Python and ffmpeg, no video-generation API and no paid stock. Use this skill whenever the user wants a launch video, promo, ad, hook, teaser or short film and mentions old or vintage footage, Internet Archive, Prelinger, collage, glitch, VHS, kaleidoscope, grandiose, maximalist, surreal or "something that stops the scroll", or asks for glitch effects on a voice, cuts that land on music hits, or word-by-word captions, even if they do not name the skill.
license: MIT
compatibility: Python 3.10-3.12, ffmpeg, about 1 GB of disk for voice and speech models. Built and tested on macOS (Apple silicon).
---

# Scrapreel

Old films in, new film out. You write a short script in which every line is something the voice can **do** to itself. The scripts record one clean take, damage it on cue, and cut archive footage and paper cut-outs to the same clock.

The whole film is one file, `film.json`. You rarely need to write code.

## The idea that makes it work

Voice and picture act out the same word at the same moment. She says "it slows you down", the tape runs down, the picture melts, the letters drip. If a line has no action in it, rewrite the line before you touch the picture. Effects that don't mean anything read as noise, however many you add.

Three more rules carry the rest:

- **One villain.** Something is doing this to the voice (the feed, the noise, the old way). Name it early.
- **One silence.** After the loudest damage, cut to black for 0.8 s, then one calm, clean picture. The finale only feels big because of that hole.
- **Cut on the music's real hits.** Find where the cannon or drum lands and put the cut there, not near it.

## Set up (once)

`S` below is this skill's `scripts` folder.

```bash
bash $S/setup.sh            # add --cutouts if you will cut out your own pictures
P=~/.cache/scrapreel/venv/bin/python
```

Work in a new empty project folder. Everything is read from and written to the current folder.

## The process

### 1. Brief
Find out: who it is for, the one thing they should do at the end, the real name and address to show, and what may not be said. Take facts from the user or their site. Don't invent numbers, reviews or customers: a made-up claim in a 25-second film is the whole film.

### 2. Script
45 to 75 words, 12 lines at most. Read `references/script-and-voice.md` for the shape and for what each voice effect does. Show the script to the user before going on; it is the cheapest moment to change anything.

### 3. Find the footage
```bash
$P $S/find_footage.py search "television" "parade" "how the eye"
$P $S/find_footage.py sheet Designfo1956 HowtheEy1941      # then look at sheets/*.jpg
```
Look at the contact sheets yourself. Pick clips with one large, simple shape (a mouth, an eye, hands, a wheel, a dancer) because they survive being cropped tall and mirrored. `references/footage-and-rights.md` has films that work, how to read dates and licences, and what to avoid.

### 4. Pictures and music
```bash
$P $S/find_images.py search "Haeckel jellyfish" "gilded frame MET"
$P $S/find_images.py get "Haeckel Actiniae.jpg" pictures/anemone.jpg
$P $S/cutout.py paper pictures/anemone.jpg anemone --box .5,0,1,.5
$P $S/find_images.py music "overture Marine Band"
$P $S/music_map.py music/1812.opus                          # prints where the hits are
```
Twelve cut-outs already ship with the skill (plaster arm, flowers, jellyfish, rosettes, gold frames, butterfly, thumb), so this step can be short.

### 5. Write film.json
Start from `assets/film.example.json`. Each beat joins a line, a voice effect and a scene. `references/film-json.md` lists every setting; `references/scenes.md` shows the sixteen scenes and what each one needs.

```bash
$P $S/find_footage.py grab                                  # downloads the clips in film.json
```

### 6. Record the voice
```bash
$P $S/voice.py takes --voice bf_emma --n 3
$P $S/voice.py use audio/take2.wav
```
One take for the whole script, because separate takes drift and the glitches would sound like different people. Compare "script" with "heard": a misheard brand name is fine, a missing line is not. If the user has their own recording, `use` takes any audio file. You cannot hear it, so tell the user to listen.

### 7. Build the sound
```bash
$P $S/sound.py
```
This writes `audio/mix.wav` and `cues.json`. The picture reads every time from `cues.json`, so always rerun this after changing words, voice or music, and before rendering.

### 8. Look before you render
```bash
$P $S/render.py sheet look.jpg                              # a still every half second
```
Open the sheet and describe what you see in each frame. Check: can you read the words at phone size? Is the first frame already loud and readable? Is anything important under y = 1320, where the apps put their buttons? Is a title card or a blank frame hiding inside a clip? Fix `at`, `cx` and clips in `film.json`, then look again. Expect two or three rounds.

### 9. Render and check
```bash
$P $S/render.py film film.mp4
$P $S/render.py check film.mp4
```
About three seconds of rendering per second of film on a 12-core laptop. `check` reports length, loudness and fast flashing. If it finds flashing, say so to the user and put "Flashing images" at the start of the caption.

### 10. Hand over
Give the user the file, the script with times, a caption per app, and the credits (`CREDITS.txt` plus the archive items). Read `references/posting.md`. Say plainly what you could not check: you have not heard the sound, and some archive pages carry no licence line. Never post it yourself without being asked.

## When something is off

| You see | Do this |
|---|---|
| A clip shows a title card or goes black | change `at`, or grab a tighter `start` and `seconds` |
| The face is cropped badly | set `cx`, `cy` on the clip (0 to 1, the point that sits in the middle) |
| Words too long for the frame | write `lines` by hand; capitals get the heavy face, lower case the fancy one |
| Noise in a dark shot | raise `floor` to .8 on that beat |
| Two beats feel the same | change the scene, not the palette |
| It feels busy but flat | make the silence longer and the beat before it shorter |
| A scene you need doesn't exist | write `scene_<name>(b, t, u)` in a `scenes.py` in the project; `references/scenes.md` shows how |

`references/lessons.md` lists the mistakes already made once, so you don't have to repeat them.
