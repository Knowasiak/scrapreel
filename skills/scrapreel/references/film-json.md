# film.json, every setting

```json
{
  "voice": "audio/voice.wav",
  "music": { "file": "music/1812.opus", "start": 550.32, "finale": 681.02, "hits": [1.94, 4.43] },
  "footage": {
    "eye": { "item": "HowtheEy1941", "file": "HowtheEy1941.mpeg", "start": 36.5, "seconds": 4, "size": "640:480" }
  },
  "beats": [
    { "say": "There you are.", "fx": "clean", "scene": "reveal", "clips": ["eye"], "hold": 0.35 }
  ]
}
```

## Top level
| Key | Meaning |
|---|---|
| `voice` | the chosen take (default `audio/voice.wav`) |
| `lead` | seconds before the first word (default .06: start at once) |
| `tail` | seconds after the last word (default .05, so it loops) |
| `music` | leave out for no music |

## music
| Key | Meaning |
|---|---|
| `file` | anything ffmpeg can read |
| `start` | second of the recording that plays at 0:00 |
| `finale` | second of the recording where the biggest hit lands. It is placed exactly on the beat marked `"finale": true` |
| `hits` | further big hits, in seconds after `finale` |

`music_map.py` prints candidates for all three.

## footage
One entry per clip; the key is the name you use in `clips`.
| Key | Meaning |
|---|---|
| `item` | archive.org identifier (the last part of the page address) |
| `file` | file inside the item. Leave out to let the script pick the best one |
| `start`, `seconds` | which part to download |
| `size` | `"640:480"` for Prelinger `.mpeg` files, which store stretched pixels. Leave out for normal files |

Your own videos: put them in `footage/<name>.mp4` and use the name.

## beats
| Key | Meaning |
|---|---|
| `say` | the line. Leave it out for a beat without words and give `seconds` |
| `speak` | what the voice should read if it differs (phonetic names) |
| `fx` | voice effect, see script-and-voice.md |
| `word` | which word sticks in `stutter` or `chop`, counting from 0 |
| `scene` | see scenes.md |
| `clips` | a list of clip names, picture paths, or objects (below) |
| `lines` | hand-set caption lines with the same words as `say` |
| `size`, `caption_y` | largest letter size (default 250) and height of the caption's middle (default 1150) |
| `gap` | seconds before the next line (default .12) |
| `hold` | extra seconds on this picture after the line |
| `at` | force a start time |
| `rise` | the music comes back here after the silence |
| `finale` | this beat gets the big hit |
| `saturation`, `floor` | colour strength (1.4); `floor` .8 stops noise in dark shots |

Extra keys for `altar`: `seconds`, `hits`, `beat` (length of the fast cuts, default .31), `title`, `tagline` (`|` starts a new line), `logo` (a picture for the frame).
Extra key for `frame`: `images` (screenshots, shown in order).

## A clip as an object
`{ "clip": "singer", "at": 5, "speed": 2, "palette": "fire", "cx": .42, "cy": .5 }`

`at` is the second inside the clip. `cx`, `cy` is the point that sits in the middle of the frame. `palette` prints it in five inks: `fire candy sea royal jade acid blood ink deep`. Without a palette you get the film's own colours.
