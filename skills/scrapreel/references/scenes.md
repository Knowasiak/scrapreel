# The sixteen scenes

| Scene | What you see | Clips it wants |
|---|---|---|
| `face` | a huge cut-out face on a sunburst, flowers pouring from its head, camera flies into the mouth | 1: one big face or mouth. 2 (optional): a busy crowd for the background |
| `medallion` | a new mirrored world every fifth of a second, a round picture in a gold rosette | 3 to 6 with clear shapes |
| `hands` | a turning wheel of plaster arms round a gilded oval frame | 2 to 6, one shown every .24 s |
| `feed` | the last picture shrinks into a post; one thumb swipes it away | none: it uses every clip in the film |
| `rush` | a column of posts that runs away from you | none |
| `melt` | every row of the picture comes from a different moment; the letters drip | 1 with large soft movement (a dancer, water, smoke), 7 s or longer |
| `slices` | the picture is cut into strips on every chop of the voice | 1 main, then 3 to cut in |
| `pile` | framed pictures fall until the first one is gone, then it all sinks | 1: the thing being buried |
| `signal` | blocks, tears, then a television switching off | 2 to 5 |
| `reveal` | one quiet full-frame picture | 1. The calmest, most human shot you have |
| `frame` | your product or page in a gold frame, with ornaments arriving | none; give `images` |
| `sign` | the words in light bulbs | 1 with sparks, lights or fireworks |
| `doors` | two gilded doors swing open | 1 splendid thing to find behind them |
| `dial` | a volume dial that goes past ten | 1 spinning or burning |
| `altar` | the finale: a shrine of everything, pulled back on each hit, with fast cuts in between | 1: middle of the frame. 2: background. 3 to 7: the round choir. 8 and up: more for the fast cuts |
| `outro` | the first face again, small, growing back into second 0 | none |

Put loud and quiet next to each other. A good order is loud, loud, quicker, slower, broken, **silent, calm**, opening, climbing, loudest, small.

## Your own scene

Put a `scenes.py` in the project folder. Every function in `collage.py` is already there.

```python
def scene_moon(b, t, u):
    """b: the beat. t: film time. u: seconds since this beat began. Return a float picture, 1920 x 1080 x 3."""
    x = kaleido(raw(b, 0, u), 8, rot=u, zoom=.9)          # the beat's first clip, folded eight times
    paste(x, 'rosette_gold', CX, 700, 900 * back(u / .3), ang=u, sh=20)
    pair(x, 'jellyfish_blue', 120, 320, 520, .35, sh=16)  # left, and mirrored right
    if since(t, 'hit') < .05:                              # something just landed in the sound
        x = split(x, 24)
    return caption(x, b, t)
```

Then use `"scene": "moon"`.

Useful pieces: `raw` (clip in colour or palette), `inks` (grey clip), `tone` (five-ink print with dots), `fit`, `mirror`, `kaleido`, `rays`, `paste`, `pair`, `oval`, `disc`, `card`, `arms`, `corners`, `butterflies`, `confetti`, `tear`, `blocks`, `slices`, `split`, `rush`, `camera`, `caption`, `since`, `count`.

Two habits keep it working: make every frame depend only on `t` and `u` (frames are rendered in parallel, so there is no "previous frame"), and use `rnd(...)` instead of `random`.
