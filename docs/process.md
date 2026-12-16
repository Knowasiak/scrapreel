# How it was made, step by step

Scrapreel began as one 33-second vertical film, ["We Interrupt"](https://www.instagram.com/reel/DhBnLoZyAFq/), made to launch [Knowasiak](https://knowasiak.com). This is the whole process behind it, with the tools, the numbers and what went wrong. The skill is this process with the one-off parts taken out.

## Everything used

| Job | Tool |
|---|---|
| Agent | Claude Code |
| Footage | Internet Archive (Prelinger Archives and other public-domain films) |
| Pictures | Wikimedia Commons, The Met and Smithsonian open access, Openverse |
| Music | *1812 Overture*, United States Marine Band, public domain |
| Voice | Qwen3-TTS VoiceDesign, run locally with mlx-audio. The public version also supports Kokoro, which runs on any computer |
| Word timing | faster-whisper, small.en |
| Sound | Python: numpy, scipy, librosa, soundfile |
| Cut-outs | rembg (isnet-general-use), OpenCV |
| Picture | Python: numpy, OpenCV, Pillow. No editor, no After Effects, no video model |
| Type | Gasoek One, Shrikhand |
| Assembly | ffmpeg |

## 1. One idea
Maximalism needs a reason. The reason here: the feed is the villain, and it damages the voice while she is talking about it. That gave the script, the sound and the picture the same list of verbs: speed up, slow down, chop, bury, cut off.

## 2. The script
74 words in 18 short lines, read in 26 seconds. Hook, stake, damage, silence, turn, answer, finale, loop. Each damaged line ends on the word that carries the effect.

## 3. The voice
Ten full takes: two descriptions of the voice, five temperatures. Each was transcribed. The chosen take was the quickest one, and every word in it was heard correctly except the brand name. The script was recorded whole, never line by line.

## 4. The footage
Sixteen films were opened as contact sheets, one picture every few seconds, before anything was downloaded. The best find was a 1921 school film about the voice box, with a painted mouth that the camera flies into. It became frame one. About 40 clips were cut from nine films.

## 5. The pictures
Seventeen pictures were downloaded, and the best became twelve cut-outs. Plain-paper prints were cut out by colour distance, photographs by a background-removal model, and frames by flood fill, then repainted in gold. Every cut-out was checked on a purple background.

## 6. The music map
The recording is 12.5 minutes long. Energy under 70 Hz shows where the cannons are. The loudest run starts at 681.0 s, so the finale was placed there and the whole film was timed backwards from it.

## 7. The glitches
All from the same take:
- **stutter:** five slices of 40 to 75 ms, each with a different sample rate and bit depth, thrown left and right
- **speed:** playback speed climbs from 1 to 2.15, then the phrase repeats at 2.3, 3, 4 and 5 times speed
- **slow:** speed falls to a third
- **chop:** slices on a 105 ms grid, some moved up or down in pitch
- **bury:** a low-pass filter slides from 9,000 to 210 Hz
- **cut:** 26 ms holes, a 35 ms loop, then nothing for 0.8 s
- **choir:** copies a fourth, third, fifth and octave away, then the last vowel stretched six times

The music gets the same treatment at the same moment. The final mix sits at about -13.6 LUFS.

## 8. The clock
The sound script writes a cue file: when every word starts, when every slice lands, when every cannon fires. The picture reads all its timing from that file, so nothing is ever synced by hand.

## 9. The collage engine
Each frame is a function of time, so different parts of the film can be rendered at the same time. Black-and-white film is printed in five inks with halftone dots, which hides that the scans are only 480 lines tall. The letters are poster type with a block shadow and appear on the word.

## 10. Look, fix, look
Stills first, at 12 to 20 moments, then a strip of the whole film at 6 pictures per second. What that caught:
- the opening face was cropped so tightly nobody could tell it was a face
- the background remover had deleted the thumb from a photo of a thumb
- shadows wrapped round and drew lines across the screen
- the finale stayed on one picture for seven seconds, so fast cuts were added between the cannons
- two moments strobed, so frame-by-frame inversions were replaced with slides and tears

## 11. Check
Length, loudness, peak level, a decode test, a transcription of the finished mix, and a count of fast light changes. The film still flashes, so it carries a warning.

## 12. Turn it into a skill
The film's code only knew one script. It was rewritten so that one settings file describes any film, then tested from an empty folder with a different script, a different voice and different scenes. That test found about a dozen faults, from a missing key to a download that stalled forever. Those are fixed.
