# A room that draws itself

A personal website drawn as a pencil sketch. On each load the room sketches itself in, stroke by stroke, and a refresh picks a different room.

The homepage is only the drawing. Five objects are doors into the rest of the site: Making, Writing, Building, Now, and About. Nothing is labelled until you hover or focus an object. The name then fades in, in script, inside a small pencil thought-cloud.

![Window room](docs/window.png)

![Base room](docs/base.png)

![Loft room](docs/loft.png)

## How the drawing works

The rooms start as clean line art. A Python tracer turns each sheet into centerlines: the ink is skeletonized, walked into strokes, and fit as one continuous cubic path per stroke. Those paths are the SVG the page loads.

Each stroke is hidden with `stroke-dashoffset` equal to its length, then revealed with the Web Animations API. The easing is ease-in-out, so a stroke glides instead of popping on. Several strokes move at once. Longer contours get a little more time than short marks. The furniture finishes in about 3.7 seconds. The sketch inside the frame is drawn last and finishes at about 4.5 seconds. In Chromium that pass holds 60 fps.

Hover does not change the drawing. It only fades in the name, set in La Belle Aurore, inside a hand-drawn cloud with a paper fill and two small puffs toward the object.

There is no backend. The CSS, JavaScript, fonts, and room SVGs can be inlined into a single HTML file that opens from disk.

## Stack

- Static HTML, CSS, and vanilla JavaScript. No framework, no build step for the site itself.
- Room drawings are SVG. `scripts/strokes.py` traces the line art (Pillow, NumPy, SciPy, scikit-image).
- Fonts, all under the SIL Open Font License: Caveat and Patrick Hand for the pages, La Belle Aurore for the hover clouds. Files are in `fonts/`.

## Run locally

From this directory:

```bash
python3 -m http.server 8741
```

Open http://127.0.0.1:8741. Reload for another room. Add `?variant=window`, `?variant=base`, or `?variant=loft` to pick one. Add `?drawn=1` to skip the animation and show the finished drawing.

## Project structure

| Path | What it is |
| --- | --- |
| `index.html` | The room |
| `site.js` | Room choice, stroke timing, hover clouds, page turns |
| `styles.css` | Paper, type, the cloud |
| `making/`, `writing/`, `building/`, `now/`, `about/` | The five rooms |
| `assets/room/` | Traced SVGs, line art, and `variants.json` |
| `scripts/strokes.py` | Line art to SVG |
| `fonts/` | Self-hosted faces and their licenses |
| `docs/` | Still frames of the three rooms in rotation |

The rotation is the window, base, and loft rooms. Older rooms stay in the repo with `"pool": false`.

## Version history

Annotated tags. The site itself is not deployed.

- v0-skeleton: Grey hub-and-rooms placeholder pages.
- v1: Notebook draft. Scratchy room drawing, five rooms, content stubs.
- v2: Rougher centred room drawing, handwritten room text, sketch audio player.
- v3: One room with a floor and wall corner, a larger shelf, lighter gallery frames.
- v4: Wall brackets on the shelf, clearer labels, a sturdier chair turned toward the desk.
- v5: Finer pencil room: making table, paper-covered desk, monitor desk, framed painting.
- v6: Desktop homepage uses the pencil illustration, with the painting in the frame.
- v7: Four more rooms — window, loft, corner, attic — on the grey, with the painting in each frame.
- v8: Rooms draw themselves stroke by stroke, as a loose study.
- v9: Strokes join into smooth, tapered gestures, each object keeps an outline, and the frame holds a graphite sketch of the painting.
- v10: Smoother strokes, a figure in the frame, and the attic and corner left out of the rotation.
- v11: Clean line-art rooms, the painting traced into each frame, and names only on hover.
- v12: The original line art, traced closely enough to read, with labels on the objects.
- v13: The room draws in about four seconds, each stroke gliding, and the door is gone.
- v14: A script name in a pencil cloud on hover, and the window wall left plain.
- v15: Recruiter README and stills for the public source backup.
