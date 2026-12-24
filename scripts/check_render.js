#!/usr/bin/env node
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..");
const context = { console, module: { exports: {} } };
context.globalThis = context;
vm.runInNewContext(fs.readFileSync(path.join(root, "edit/render.js"), "utf8"), context);
const render = context.SiteRender;
const data = JSON.parse(fs.readFileSync(path.join(root, "content/site.json"), "utf8"));

function text(html) {
  return html
    .replace(/<script[\s\S]*?<\/script>/g, "")
    .replace(/<style[\s\S]*?<\/style>/g, "")
    .replace(/<[^>]+>/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/\s+/g, " ")
    .trim();
}

const pages = {
  "making/index.html": render.renderMaking(data),
  "writing/index.html": render.renderWriting(data),
  "writing/moral-luck/index.html": render.renderEssay(data, "moral-luck"),
  "building/index.html": render.renderBuilding(data),
  "now/index.html": render.renderNow(data),
  "about/index.html": render.renderAbout(data)
};

let failed = false;
for (const [rel, generated] of Object.entries(pages)) {
  const current = fs.readFileSync(path.join(root, rel), "utf8");
  const a = text(current);
  const b = text(generated);
  if (a !== b) {
    failed = true;
    console.log("TEXT DIFF", rel);
    const min = Math.min(a.length, b.length);
    let i = 0;
    while (i < min && a[i] === b[i]) i += 1;
    console.log(" current:", a.slice(Math.max(0, i - 40), i + 80));
    console.log(" render :", b.slice(Math.max(0, i - 40), i + 80));
  } else {
    console.log("text ok", rel);
  }
  const need = ["styles.css", "site.js"];
  for (const token of need) {
    if (!generated.includes(token)) {
      failed = true;
      console.log("missing", token, "in", rel);
    }
  }
}

if (failed) process.exit(1);
console.log("render check passed");
