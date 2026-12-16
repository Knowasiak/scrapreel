# Contributing

**A new scene** is the best first contribution. Write one function, `scene_<name>(b, t, u)`, in `skills/scrapreel/scripts/scenes.py`, add a row to `references/scenes.md`, and put a still in the pull request.

**A new voice effect** goes in `sound.py` as one more branch. Say in the pull request what word it acts out.

**A film that works well as a source** can go in the table in `references/footage-and-rights.md`. Include the archive.org item and its licence line.

Ground rules:
- A frame may depend only on time, never on the frame before it.
- No full-frame strobing.
- Only public-domain or CC0 pictures in the repository, with the source in `CREDITS.md`.
- Test from an empty folder: `sound.py`, then `render.py sheet look.jpg`, then look at it.
