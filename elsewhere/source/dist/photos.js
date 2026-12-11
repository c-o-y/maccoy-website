// Canon RAWs contain a camera-rendered JPEG as well as the sensor data.
// All parsing, decoding and re-encoding happens on the visitor's device.
function tiffOrientation(bytes, start) {
  if (start < 0 || start + 8 > bytes.length) return 0;
  const view = new DataView(bytes.buffer, bytes.byteOffset + start, bytes.length - start);
  const order = view.getUint16(0);
  if (order !== 0x4949 && order !== 0x4d4d) return 0;
  const le = order === 0x4949;
  if (view.getUint16(2, le) !== 42) return 0;
  const first = view.getUint32(4, le);
  if (first + 2 > view.byteLength) return 0;
  const count = view.getUint16(first, le);
  for (let i = 0; i < count; i++) {
    const at = first + 2 + i * 12;
    if (at + 12 > view.byteLength) break;
    if (view.getUint16(at, le) === 274 && view.getUint16(at + 2, le) === 3 && view.getUint32(at + 4, le) === 1) {
      const value = view.getUint16(at + 8, le);
      return value >= 1 && value <= 8 ? value : 0;
    }
  }
  return 0;
}

function outerOrientation(bytes) {
  // CR2 is TIFF. CR3 stores its TIFF IFD0 in the CMT1 box.
  const cr2 = tiffOrientation(bytes, 0);
  if (cr2) return cr2;
  const header = bytes.subarray(0, 2 * 1024 * 1024);
  for (let at = header.indexOf(67); at !== -1; at = header.indexOf(67, at + 1)) {
    if (header[at + 1] === 77 && header[at + 2] === 84 && header[at + 3] === 49) {
      const value = tiffOrientation(bytes, at + 4);
      if (value) return value;
    }
  }
  return 1;
}

function jpegFrame(bytes, start) {
  let p = start + 2, width = 0, height = 0, orientation = 0;
  while (p < bytes.length && bytes[p] === 255) {
    while (bytes[p] === 255) p++;
    const marker = bytes[p++];
    if (marker === 217) return width && height ? {start, end:p, width, height, orientation} : null;
    if (marker === 216 || !marker || p + 2 > bytes.length) return null;
    const size = bytes[p] * 256 + bytes[p + 1];
    if (size < 2 || p + size > bytes.length) return null;
    if ([192,193,194].includes(marker) && size >= 8) {
      height = bytes[p + 3] * 256 + bytes[p + 4];
      width = bytes[p + 5] * 256 + bytes[p + 6];
    }
    if (marker === 225 && size > 16 && bytes[p + 2] === 69 && bytes[p + 3] === 120 && bytes[p + 4] === 105 && bytes[p + 5] === 102) {
      orientation = tiffOrientation(bytes, p + 8);
    }
    p += size;
    if (marker === 218) {
      if (!width || !height) return null;
      // Skip escaped FF bytes and restart markers between progressive scans.
      while (p < bytes.length) {
        p = bytes.indexOf(255, p);
        if (p === -1) return null;
        while (bytes[p + 1] === 255) p++;
        const code = bytes[p + 1];
        if (code !== 0 && !(code >= 208 && code <= 215)) break;
        p += 2;
      }
    }
  }
  return null;
}

function rawFrames(bytes) {
  const frames = [];
  for (let at = bytes.indexOf(255); at !== -1; at = bytes.indexOf(255, at + 1)) {
    if (bytes[at + 1] !== 216 || bytes[at + 2] !== 255) continue;
    const frame = jpegFrame(bytes, at);
    if (frame) {
      frames.push(frame);
      at = frame.end - 1;
    }
  }
  return frames.sort((a, b) => b.width * b.height - a.width * a.height);
}

async function renderJPEG(blob, orientation = 1) {
  const src = URL.createObjectURL(blob);
  try {
    const image = new Image();
    image.src = src;
    await image.decode();
    const scale = Math.min(1, 2200 / Math.max(image.naturalWidth, image.naturalHeight));
    const w = Math.max(1, Math.round(image.naturalWidth * scale));
    const h = Math.max(1, Math.round(image.naturalHeight * scale));
    const canvas = document.createElement('canvas');
    const swapped = orientation >= 5;
    canvas.width = swapped ? h : w;
    canvas.height = swapped ? w : h;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    const transforms = {2:[-1,0,0,1,w,0],3:[-1,0,0,-1,w,h],4:[1,0,0,-1,0,h],5:[0,1,1,0,0,0],6:[0,1,-1,0,h,0],7:[0,-1,-1,0,h,w],8:[0,-1,1,0,0,w]};
    if (transforms[orientation]) ctx.setTransform(...transforms[orientation]);
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(image, 0, 0, w, h);
    return await new Promise((resolve, reject) => canvas.toBlob(result => result ? resolve(result) : reject(new Error('Could not create the photo preview.')), 'image/jpeg', 0.9));
  } finally { URL.revokeObjectURL(src); }
}

export async function preparePhoto(file) {
  if (!/\.(cr2|cr3)$/i.test(file.name)) return renderJPEG(file);
  const bytes = new Uint8Array(await file.arrayBuffer());
  const orientation = outerOrientation(bytes);
  for (const frame of rawFrames(bytes)) {
    try {
      const jpeg = file.slice(frame.start, frame.end, 'image/jpeg');
      // Browser decoders already apply the JPEG's own EXIF orientation.
      return await renderJPEG(jpeg, frame.orientation ? 1 : orientation);
    } catch { /* Try the next camera preview if a decoder rejects this one. */ }
  }
  throw new Error('This RAW file has no readable embedded preview. Export a JPEG from Lightroom or Photos and add that instead.');
}
