# Elsewhere Atlas

Open [index.html](index.html) in a browser, or serve this directory at `/elsewhere/`. The entry point includes the walking scene, artwork, essay, and studio instruments in one file.

Choose **Enter on foot** to walk with WASD or the arrow keys. Drag to look around. Walk through a portal or press E near a doorway.

Open **World index → Portfolio editor** to add work. This edition stores additions in your browser. **Download updated atlas** exports an HTML file that includes your collection.

## Editing

The editable site lives in `source/dist/`. After making changes, run the following from this directory with Node.js installed.

```sh
cd source
npm run build
```

The build regenerates `../index.html` without installing dependencies. The optional `build:worker` script packages the server-backed edition. It uses the `BUCKET` storage binding and expects a private host that supplies the authenticated owner identity.

The Caveat typeface license is in [fonts/OFL.txt](../fonts/OFL.txt).
