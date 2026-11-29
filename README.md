# Notebook

A personal site. The homepage is a ballpoint doodle of a room on lined paper, and nothing else. Five parts of the drawing are links:

| Link | Page | What it holds |
| --- | --- | --- |
| Making | `/making/` | Music, pottery, clothing, jewellery, photography |
| Writing | `/writing/` | Essays |
| Building | `/building/` | Projects, code, startups |
| Now | `/now/` | What is happening right now |
| About | `/about/` | A short bio, and the CV |

Placeholder copy only. No name, contact details, or real work yet.

This draft is not published. Preview it on your own machine.

## Preview

From this directory:

```bash
python3 -m http.server 8741
```

Open [http://127.0.0.1:8741](http://127.0.0.1:8741).

## Versions

Annotated git tags, one per version: `v0-skeleton`, `v1`, then `v2`, and so on. Each tag has one line in `CHANGELOG.md`.

Tags and history are not rewritten or deleted. To look at an older version, check out its tag.

## Edit the words

The pages are static HTML, so they do not need a build. The files in `content/` are the source a later connector should read. Until that is wired, change the words in both places: the content file, and the matching page.

| Room | Page | Stub |
| --- | --- | --- |
| Making | `making/index.html` | `content/making.json` |
| Writing | `writing/index.html` | `content/writing/*.md` |
| Building | `building/index.html` | `content/building.json` |
| Now | `now/index.html` | `content/now.md` |
| About | `about/index.html` | `content/about.md` |

## Drop in files

- Audio: put a file in `assets/audio/`, point the `<audio src>` in `making/index.html` at it, and set the same path on the track in `content/making.json`. `assets/audio/placeholder.wav` is two seconds of silence so the player has something to load.
- Cover art and gallery images: put files in `assets/making/`. Swap a scribbled frame for an `<img>` with the `alt` text from `content/making.json`. Leave `image` or `cover` as `null` until then.
- CV: replace `assets/cv.pdf`. About already links to that path.

Empty frames are drawn on purpose. They are not broken images.

## Hidden hints

The homepage drawing has an empty layer for a few hand-picked doodles later. It is hidden, not a link, and not read aloud.

There are two groups, one in each drawing:

- `#hidden-hints` in the wide drawing, between `<!-- hidden-hints:wide:start -->` and `<!-- hidden-hints:wide:end -->`
- `#hidden-hints-stack` in the phone drawing, between `<!-- hidden-hints:stack:start -->` and `<!-- hidden-hints:stack:end -->`

Both use the class `hidden-hints` (`display: none` in `styles.css`) and `aria-hidden="true"`.

To add one:

1. Inside the group, add a few `<path class="ink" d="..." stroke-width="1.6">` strokes. Keep them sparse. No extra margin doodles.
2. Put the hint in both drawings if it should show on a phone and on a desktop.
3. When it should be seen, remove the class `hidden-hints` from that group. Remove `aria-hidden` only if the hint should be announced. It usually should not.
4. Do not wrap the strokes in an `<a>`.

`python3 scripts/doodle.py` rebuilds the room and keeps whatever is between those comments. Paths inside `.hidden-hints` are left out of the draw-in. After the class is removed, the next load draws them with the rest of the room.

## Motion

On a normal visit the desktop room sketches in: the lines wipe across, then the shading fills. A hovered label wiggles and gains an underline, and a click turns the page. `prefers-reduced-motion` shows the finished room at once and skips the page turn. `?drawn=1` does the same, for review.

## Room variants

`assets/room/variants.json` lists the desktop rooms, including the ink study. Each entry has a source image, a traced stroke drawing, the pixel size, a frame rectangle, and the five hotspots. The frame holds a graphite sketch of the painting (a man in a hat, a dog, a path, a few trees), drawn with the rest of the strokes. The colour file stays in `assets/about/painting.webp` and is not loaded on the homepage. One variant is chosen at random on each load, and the previous pick is skipped when there is another. The attic and the corner stay in the repo, with `"pool": false`, so they are not part of that rotation. To add another, drop its source image in `assets/room/sources/`, append an entry, and run `python3 scripts/strokes.py --variants assets/room/variants.json`.

`scripts/strokes.py` keeps contours and outlines, leaves some of them open, and limits shadow hatching to about 18 percent of the strokes. Tiny texture becomes a few marks. A handful of faint blue lines are the construction underdrawing. Colours live in the CSS variables at the top of `styles.css`.

## Type

Labels and headings use [Caveat](https://fonts.google.com/specimen/Caveat) (`fonts/caveat-latin.woff2`, see `fonts/OFL.txt`). Room text uses [Patrick Hand](https://fonts.google.com/specimen/Patrick+Hand) (`fonts/patrick-hand-latin.woff2`, see `fonts/OFL-PatrickHand.txt`). Both are under the SIL Open Font License.

The music player is drawn controls in the page. A native `audio` element sits underneath them and is what actually plays.
