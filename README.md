# A room that draws itself

A personal website drawn as a pencil sketch. On each load the room sketches itself in, stroke by stroke, and a refresh picks a different room.

The homepage is only the drawing. Five objects are doors into the rest of the site: Making, Writing, Building, Now, and About. Nothing is labelled until you hover or keyboard-focus an object. The name then fades in, in a small neutral-black label.

![Base room](docs/base.png)

![Loft room](docs/loft.png)

![Studio room](docs/studio.png)

## How the drawing works

The rooms in rotation are the base, loft, and studio line-art studies. `scripts/trace_rooms.py` turns each sheet into centerlines: denoise, threshold, drop speckles, prune short spurs, join lines that continue smoothly, then fit each stroke. Ornate frames are replaced with a thin gallery frame. The sketch inside is the traced painting, and the hat is blue pencil.

Each stroke is hidden with `stroke-dashoffset` equal to its length, then revealed with the Web Animations API. The easing is ease-in-out, so a stroke glides instead of popping on. Several strokes move at once. The room structure draws first, then the objects, then the sketch in the frame. The pass finishes in about four seconds. In Chromium it holds 60 fps.

Hover does not change the drawing. It only fades in the name, set in Inter, inside a small paper tag. Keyboard focus does the same, and keeps a visible outline.

There is no backend. The CSS, JavaScript, fonts, and room SVGs can be inlined into a single HTML file that opens from disk.

## Stack

- Static HTML, CSS, and vanilla JavaScript. No framework, no build step for the site itself.
- Room drawings are SVG. `scripts/trace_rooms.py` traces the line art. `scripts/strokes.py` is the older tracer.
- Type is Inter, self-hosted, under the SIL Open Font License. Files are in `fonts/`.

## Run locally

From this directory:

```bash
python3 -m http.server 8741
```

Open http://127.0.0.1:8741. Reload for another room. Add `?variant=base`, `?variant=loft`, or `?variant=studio` to pick one. Add `?drawn=1` to skip the animation and show the finished drawing.

## Private editor

Page content lives in `content/site.json`. Desktop and phone share the same HTML pages, so one save updates both.

The editor is at `/edit/`. It is not linked from the public pages. On the live site, saving commits to `main` through the GitHub API. Only a GitHub account that can push to this repository can save. The token stays in the browser tab and is never committed.

One-time setup:

1. Create a fine-grained GitHub token for only `maccoy-website`.
2. Give it Contents: Read and write.
3. Open `/edit/`, paste the token, and save.

For a local preview of the editor:

```bash
python3 scripts/preview_server.py
```

Open http://127.0.0.1:8741/edit/. Local saves write files on this machine.

## Project structure

| Path | What it is |
| --- | --- |
| `index.html` | The room |
| `site.js` | Room choice, stroke timing, hover clouds, page turns |
| `styles.css` | Paper, type, the cloud |
| `making/`, `writing/`, `building/`, `now/`, `about/` | The five rooms |
| `content/site.json` | Page content used by the editor |
| `edit/` | Private editor |
| `assets/room/` | Traced SVGs, line art, and `variants.json` |
| `scripts/trace_rooms.py` | Traces the rooms in rotation |
| `fonts/` | Self-hosted Inter and its license |
| `docs/` | Still frames of the three rooms in rotation |

The rotation is the base, loft, and studio rooms. Older rooms stay in the repo with `"pool": false`.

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
- v16: Neutral black type, gallery hover labels, cleaned study drawings, and quieter room pages. Keyboard focus stays visible.
- v17: Line-art rooms again (base, loft, studio), the painting traced into a plain frame with a blue hat, and fuller placeholder pages.
