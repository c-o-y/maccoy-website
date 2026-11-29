# Your Name

A bare skeleton for a personal site. Plain HTML and one stylesheet, with no framework and no build step.

The landing page is a hub. Five rooms hang off it: Music, Ceramics, Fashion, Jewellery, and Photography. About, Contact, and CV sit in the shared header and footer.

## Pages

| File | What it is |
| --- | --- |
| `index.html` | Hub. Name, one-line intro, and five tiles. |
| `music.html` | Room. Heading, intro, empty audio player area. |
| `ceramics.html` | Room. Heading, intro, empty close-up gallery. |
| `fashion.html` | Room. Heading, intro, empty lookbook. |
| `jewellery.html` | Room. Heading, intro, empty close-up gallery. |
| `photography.html` | Room. Heading, intro, empty full-bleed gallery. |
| `about.html` | Placeholder biography. |
| `contact.html` | Placeholder contact line. |
| `cv.html` | Placeholder CV sections. |
| `styles.css` | Shared layout and type. |

Header and footer markup is repeated on each page so the site stays static. Replace the “Your Name” placeholder, the intro lines, and the empty format blocks when there is real work to put in.

## Preview

From this directory:

```bash
python3 -m http.server 8741
```

Open [http://127.0.0.1:8741](http://127.0.0.1:8741).

Any static file server will do. The pages also open as files in a browser.
