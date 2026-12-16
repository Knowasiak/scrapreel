# Script and voice

## The shape (25 to 35 seconds)

| Part | Time | Job | Example |
|---|---|---|---|
| Hook | 0 to 2 s | break into whatever they were watching | "We interrupt your scroll." |
| Stake | 2 to 6 s | what the viewer has, and cares about | "You built this with your own two hands." |
| Damage | 6 to 14 s | what is being done to it, one verb per line | "It speeds you up. It slows you down. It chops you up." |
| Silence | about 1 s | black, nothing | |
| Turn | 1 s | one calm line, clean voice | "There you are." |
| Answer | 3 to 5 s | what to do, in plain words | "Type your website. We build the page." |
| Finale | 6 to 7 s | the name, at full volume, with the music | (no words, or three) |
| Loop | 1.5 s | hand them back, and lead into second 0 | "Now, back to your scroll." |

## Writing lines the voice can act

Start from verbs a recording can physically do: stutter, jump, drop, speed up, slow down, get chopped, sink, cut out, double, swell, repeat. Then write the sentence round the verb.

- Short. Three to seven words. One idea.
- Say it out loud. If you would not say it to a friend, change it.
- No slogans in threes, no "not just X, it's Y", no "unlock" or "elevate".
- The last word carries the effect, so end on the word that matters ("one **thumb**").

## Voice effects (`fx`)

| fx | What happens | Good for | Pair with scene |
|---|---|---|---|
| `clean` | nothing | the turn, the answer | `reveal`, `frame` |
| `wide` | a very light double on each side | statements, lists | `medallion`, `hands`, `sign`, `doors` |
| `stutter` | one word sticks, in five dirty slices (`word` picks which, from 0) | the hook | `face` |
| `drop` | the last word falls an octave into a thud | a disappointing fact | `feed` |
| `speed` | accelerates, then repeats itself faster and higher | "speeds", "rush", "more" | `rush` |
| `slow` | the tape runs down, with a long room | "slow", "wait", "tired" | `melt` |
| `chop` | sliced on a grid, some slices re-pitched | "chops", "cuts", "edits" | `slices` |
| `bury` | sinks under water while things land on it | "buried", "lost", "ignored" | `pile` |
| `cut` | drop-outs, then the last word never ends. Add `"hold": 0.85` for the silence | the lowest point | `signal` |
| `choir` | grows into a chord and holds it | the climb to the finale | `dial` |
| `loop` | the last word breaks up, straight into second 0 | the very last line | `outro` |

The music follows along by itself: it speeds up, runs down, gets sliced, goes under water and dies with the voice.

## Choosing a voice

- Kokoro (`voice.py takes`) runs anywhere. Good starts: `bf_emma`, `bf_isabella`, `af_heart`, `af_bella`, `am_michael`, `bm_george`.
- On Apple silicon, `voice.py design "..."` uses Qwen3-TTS, where you describe the voice: "A mature woman, smooth alto, neutral accent, dry and confident, a hint of a smile, crisp delivery, close microphone. No shouting."
- A calm voice is funnier and stronger than an excited one. The damage supplies the drama.
- If a name is said wrong, give that beat a `speak` with a phonetic spelling. `say` stays on screen.
- Only clone or use a real person's voice with their permission, and label AI voices where the app asks.
