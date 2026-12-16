# Footage, pictures and rights

This is practical guidance, not legal advice.

## Where to look
- **Prelinger Archives** on archive.org: industrial, school and advertising films, 1900s to 1960s. Pages marked "Public Domain" are the easy ones. `find_footage.py search` prints the licence line.
- **NASA**: its own film and photographs are generally free to use. Don't suggest NASA endorses you.
- **Wikimedia Commons** and **Openverse**: museum pictures marked CC0 or public domain. `find_images.py` shows only those.
- **US military bands** on Commons: whole orchestral pieces, public domain, good sound. The tune must be old as well as the recording.

## Reading a page
1. A public-domain or CC0 line: good. Write down the link.
2. No licence line: look at the year. In the US, films published before 1931 are out of copyright as of 2026, and the year moves on every January.
3. Neither: don't use it, or tell the user it is uncertain. Other countries count from the maker's death, so old US films are not free everywhere.
4. A modern restoration or colouring of an old film can carry its own rights. Use the plain old scan.

Faces are separate from copyright. People in old films did not agree to sell your product, so for a paid ad prefer drawings, hands, eyes and crowds, and have someone check.

## Films that work well
| archive.org item | What's in it |
|---|---|
| `6151_Human_Voice_The_01_15_58_16` | The Human Voice, 1921: a screaming mouth you fly into, singing heads |
| `HowtheEy1941` | eyes, irises, rays of light |
| `Designfo1956` | Technicolor dancers, fireworks, dream cars |
| `NewOrlea1941` | Mardi Gras crowds in colour |
| `MasterHa1936`, `MasterHa1936_2` | furnaces, gears and hands at work |
| `Hands1944` | hands: piano, tools, drawing |
| `annabelle-dances-and-dances-serpentine-and-butterfly-dances-1894-1897` | hand-coloured dancers, perfect for `melt` |

## Picking clips
- One big simple shape in the middle. The frame is tall, so a wide shot loses its sides.
- Movement that reads in a fifth of a second.
- Check the whole clip on the contact sheet: old films love to cut to a title card.
- Avoid war, injury and disaster as decoration.

## Cut-outs
`paper` for prints on plain paper, `dark` for a bright thing on black, `frame` for picture frames, `object` for everything else. Always look at the proof on the loud background: a bad edge is invisible on white. If `object` returns half of the thing (it once dropped the thumb from a photo of a thumb), try `dark` or another picture.
