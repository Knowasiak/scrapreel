<p align="center"><img src="media/logo-wide.svg" width="560" alt="Scrapreel: a torn film frame with a shouting mouth, next to the word Scrapreel"></p>

<p align="center"><b>Old films in. New film out.</b><br>
An agent skill that turns public-domain archive footage and one glitching voice into a vertical film for Reels, TikTok and YouTube Shorts.</p>

<p align="center">
<a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-150a2b" alt="MIT licence"></a>
<img src="https://img.shields.io/badge/works%20with-Claude%20Code-ff2a1f" alt="Works with Claude Code">
<img src="https://img.shields.io/badge/runs-on%20your%20computer-ffc21a" alt="Runs locally">
<img src="https://img.shields.io/badge/video%20API-none-1a3cff" alt="No video API">
</p>

<p align="center"><a href="https://www.instagram.com/reel/DhBnLoZyAFq/"><img src="media/we-interrupt.webp" width="720" alt="We Interrupt, a vertical film for Knowasiak: a screaming 1921 mouth, a business page inside a gold frame, plaster hands, gilded doors and a collage finale"></a></p>

<p align="center"><a href="https://www.instagram.com/reel/DhBnLoZyAFq/"><b>Watch "We Interrupt" on Instagram, sound on</b></a> (33 seconds, contains fast flashing images)</p>

"We Interrupt" is the launch film for [Knowasiak](https://knowasiak.com), and the film this skill was built from. The feed speeds the voice up, slows it down, chops it up, buries it and cuts it off. Then it comes back clean. No video model, no stock library, no editor. [How it was made, step by step](docs/process.md).

## What it does

When the voice says **"it slows you down"**, the tape runs down, the picture melts and the letters drip. When it says **"it chops you up"**, the voice, the music and the picture are all cut on the same beat. Every effect means something, which is why it doesn't feel like a filter.

- **Glitch voice effects, on cue:** stutter, tape speed-up, tape stop, chop, underwater, signal loss, choir. All made from one clean take.
- **Sixteen collage scenes:** kaleidoscopes, slit-scan, a swiping thumb, gilded doors, a shrine that pulls back on every cannon shot.
- **Cuts that land on the music.** It finds the real hits in the recording and puts the finale there.
- **Word-by-word captions** as poster lettering, inside the area the apps leave free.
- **Finds its own material:** searches the Internet Archive, Wikimedia Commons and Openverse, shows the licence, and keeps the credits.
- **Runs on your computer** with Python and ffmpeg. The voice model is local too.

<p align="center"><img src="media/scenes.jpg" width="900" alt="Twelve scenes from the 27-second demo: face, medallion, hands, rush, melt, slices, pile, signal, reveal, doors, dial and altar"></p>

## Install

**Any agent that reads skills** (Claude Code, Cursor, Codex and others):

```bash
npx skills add Knowasiak/scrapreel
```

**Claude Code, as a plugin:**

```text
/plugin marketplace add Knowasiak/scrapreel
/plugin install scrapreel@scrapreel
```

**By hand:** copy `skills/scrapreel` into `~/.claude/skills/`.

You also need [ffmpeg](https://ffmpeg.org/download.html) and Python 3.10 to 3.12. The skill installs the rest into its own folder the first time.

## Use it

Ask in plain words:

> Make a 25-second launch video for my bakery from old archive footage. The voice should glitch when it talks about the algorithm.

> Use scrapreel to turn this script into a Reel. Calm woman's voice, 1812 Overture, end on our website.

> I want a vertical collage film, maximalist, nothing modern in it. Here is my logo.

You get the script first, then a sheet of stills, then the film.

## Make the demo yourself

<p align="center"><img src="media/preview.webp" width="560" alt="The Scrapreel demo film: a screaming mouth, turning plaster arms and a collage finale"></p>

This 27-second demo comes from [one settings file](examples/demo/film.json), so you can rebuild it and then change the words. [Watch it with sound](https://github.com/Knowasiak/scrapreel/releases/latest/download/scrapreel-demo.mp4) (contains fast flashing images).

```bash
git clone https://github.com/Knowasiak/scrapreel && cd scrapreel
S=$PWD/skills/scrapreel/scripts
bash $S/setup.sh
P=~/.cache/scrapreel/venv/bin/python
mkdir -p ~/my-film && cp examples/demo/film.json ~/my-film && cd ~/my-film

$P $S/find_images.py get "1812 Overture - United States Marine Band.opus" music/1812.opus
$P $S/find_images.py get "Triumph of St. Ignatius of Loyola, ceiling fresco by Andrea Pozzo.jpg" pictures/ceiling_wide.jpg
$P $S/find_footage.py grab                 # clips from the Internet Archive
$P $S/voice.py takes && $P $S/voice.py use audio/take2.wav
$P $S/sound.py                             # voice, glitches, music, timing
$P $S/render.py sheet look.jpg             # look first
$P $S/render.py film film.mp4
```

The render took 83 seconds on a 12-core MacBook. Change the words in `film.json` and run the last five lines again.

## How a film is made, step by step

1. **Write** 45 to 75 words in which every line is something a voice can do to itself.
2. **Find** old footage with one big simple shape in it: a mouth, an eye, a hand, a dancer.
3. **Cut out** prints, flowers and frames from museum pictures. Twelve come with the skill.
4. **Map the music** and find the second where the biggest hit lands.
5. **Join them** in `film.json`: each line gets a voice effect and a scene.
6. **Record** the whole script in one take.
7. **Build the sound.** The timing of the sound decides the timing of the picture.
8. **Look** at a sheet of stills and fix what reads badly.
9. **Render**, then check length, loudness and flashing.

The long version, with every tool, number and mistake, is in [docs/process.md](docs/process.md).

## Questions

**What can it make? Is there a real example?**
Launch films, promos, hooks and teasers. The main example is ["We Interrupt"](https://www.instagram.com/reel/DhBnLoZyAFq/), a 33-second launch film for Knowasiak.

**What is Scrapreel?**
A free, open-source agent skill that makes short vertical videos from public-domain archive footage, cut-out pictures and a glitching voiceover. You describe the film, and an AI coding agent such as Claude Code runs the steps.

**Does it use AI video generation?**
No. Every picture is real old film or a real museum print. AI is used for the voice (if you don't record your own) and for writing down when each word is spoken.

**Is it free?**
Yes. The code is MIT, and there is no API key to buy. Your agent may have its own subscription.

**Can I use the videos commercially?**
The code and the bundled cut-outs allow it. The footage is up to you: the skill searches public-domain sources and prints each licence, but you should check the ones without a licence line, and be careful with recognisable faces in paid ads. This is not legal advice.

**Can I use my own voice, footage or logo?**
Yes. `voice.py use my-recording.m4a` takes any recording. Put your clips in `footage/` and your screenshots in the `frame` scene.

**Does it work on Windows and Linux?**
It is written for Mac, Linux and Windows through WSL, but has only been tested on a Mac with Apple silicon. Please [open an issue](https://github.com/Knowasiak/scrapreel/issues) if something breaks.

**Is it only for Claude?**
No. It is a folder with a `SKILL.md` and Python scripts. Any agent that reads skills can use it, and you can run the scripts by hand.

**How long does a film take?**
Rendering takes about three seconds per second of film. Choosing footage and fixing stills takes longer, and it is worth it.

**The film flashes. Is that a problem?**
For some people, yes. `render.py check` tells you where. Put "Flashing images" at the start of the caption.

## What's inside

| Path | What it is |
|---|---|
| [`skills/scrapreel/SKILL.md`](skills/scrapreel/SKILL.md) | the instructions the agent follows |
| [`references/`](skills/scrapreel/references) | script and voice, every setting, all scenes, rights, posting, lessons |
| [`scripts/`](skills/scrapreel/scripts) | search, cut-outs, voice, sound, collage engine, render |
| [`assets/`](skills/scrapreel/assets) | twelve cut-outs, two typefaces, an example film |

## Help make it better

New scenes are the most useful thing you can add, and each is one Python function. See [CONTRIBUTING.md](CONTRIBUTING.md). If you make a film, [show it](https://github.com/Knowasiak/scrapreel/issues/new?template=show-your-film.md).

If Scrapreel saves you an evening, a star helps other people find it.

## Credits

Footage in the demo: *The Human Voice* (Bray Studios, 1921), *Master Hands* (1936), *How the Eye Functions* (1941), *New Orleans Carnival Week* (1941), *Hands* (US Army, 1944), *Design for Dreaming* (1956) and the hand-coloured serpentine dances of the 1890s, all from the [Internet Archive](https://archive.org/details/prelinger). "We Interrupt" also uses the Apollo 11 launch (NASA, 1969) and *Times Square in 1945 and 1969*. Music: Tchaikovsky, *1812 Overture*, United States Marine Band. Pictures: see [CREDITS.md](skills/scrapreel/assets/cutouts/CREDITS.md). Typefaces: Gasoek One and Shrikhand (SIL Open Font License). Voice: [Kokoro](https://github.com/thewh1teagle/kokoro-onnx). Word timing: [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

Code: [MIT](LICENSE). Bundled cut-outs: CC0.
