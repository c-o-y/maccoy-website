(function () {
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var drawn = new URLSearchParams(location.search).has("drawn");
  var delays = {
    scene: 0.02,
    making: 0.12,
    writing: 0.34,
    building: 0.5,
    now: 0.68,
    about: 0.84
  };
  var labelDelays = {
    making: 0.5,
    writing: 0.72,
    building: 0.9,
    now: 1.05,
    about: 1.2
  };

  function arm(svg) {
    if (!svg || reduce || drawn || svg.dataset.armed) return;
    if (!svg.getClientRects().length) return;
    svg.dataset.armed = "1";
    svg.classList.add("is-drawing");
    svg.querySelectorAll(".ink").forEach(function (path) {
      if (path.closest(".hidden-hints")) return;
      var len = path.getTotalLength();
      if (!len) return;
      var group = (path.closest("[data-draw]") || {}).dataset;
      var name = group && group.draw ? group.draw : "scene";
      path.style.strokeDasharray = String(len);
      path.style.strokeDashoffset = String(len);
      path.style.animation = "draw 1s " + (delays[name] || 0) + "s ease forwards";
    });
    svg.querySelectorAll(".label").forEach(function (text) {
      var group = (text.closest("[data-draw]") || {}).dataset;
      var name = group && group.draw ? group.draw : "making";
      text.style.animationDelay = (labelDelays[name] || 0.4) + "s";
    });
    svg.querySelectorAll(".shade, .wash, .plate").forEach(function (el) {
      if (el.closest(".hidden-hints")) return;
      var group = (el.closest("[data-draw]") || {}).dataset;
      var name = group && group.draw ? group.draw : "scene";
      el.style.animationDelay = ((delays[name] || 0) + 0.72) + "s";
    });
  }

  function visibleRoom() {
    var wide = document.querySelector(".room-wide");
    var stack = document.querySelector(".room-stack");
    if (stack && stack.getClientRects().length) return stack;
    return wide;
  }

  var coarse = window.matchMedia("(hover: none), (pointer: coarse)").matches;

  function hitShape(spot) {
    var hit = spot.hit;
    if (spot.poly && !phoneScreen()) {
      var points = [];
      for (var i = 0; i < spot.poly.length; i += 2) {
        points.push(spot.poly[i] + "," + spot.poly[i + 1]);
      }
      return '<polygon class="hit" points="' + points.join(" ") + '"/>';
    }
    return '<rect class="hit" x="' + hit[0] + '" y="' + hit[1] + '" width="' + hit[2] + '" height="' + hit[3] + '"/>';
  }

  function renderSpot(spot) {
    return (
      '<a class="spot" data-draw="' + spot.id + '" href="' + spot.href + '" data-turn aria-label="' + spot.aria + '">' +
      hitShape(spot) +
      "</a>"
    );
  }

  function renderNames(variant) {
    return variant.hotspots.map(function (spot) {
      var x = spot.labelAt[0] / variant.width * 100;
      var y = spot.labelAt[1] / variant.height * 100;
      var place = spot.labelPlace || "above";
      var nudge = "translate(0, -120%)";
      if (place === "below") nudge = "translate(0, 8px)";
      if (place === "left") nudge = "translate(-105%, 0)";
      if (place === "right") nudge = "translate(8px, 0)";
      return '<span class="hover-name" data-draw="' + spot.id + '" style="left:' + x.toFixed(2) + "%;top:" + y.toFixed(2) + "%;transform:" + nudge + '">' +
        '<span class="tag">' + spot.label + "</span></span>";
    }).join("");
  }

  function showName(photo, name) {
    if (!photo) return;
    photo.dataset.pending = name || "";
    var ready = photo.dataset.drawn === "1";
    var active = ready ? (name || "") : "";
    if (active) photo.setAttribute("data-hot", active);
    else photo.removeAttribute("data-hot");
    photo.classList.toggle("is-solo", !!active);
    photo.querySelectorAll(".hover-name").forEach(function (el) {
      el.classList.toggle("is-on", !!name && el.getAttribute("data-draw") === name);
    });
    photo.querySelectorAll(".room-strokes path").forEach(function (path) {
      if (path.classList.contains("occlude")) return;
      if (!path.dataset.baseWidth) path.dataset.baseWidth = path.getAttribute("stroke-width") || "1.28";
      if (!path.dataset.baseStroke) path.dataset.baseStroke = path.getAttribute("stroke") || "#1E1E1E";
      var on = !!name && path.getAttribute("data-group") === name;
      if (on) {
        path.style.stroke = "#0C0C0C";
        path.style.strokeWidth = (parseFloat(path.dataset.baseWidth) + 0.25).toFixed(2);
      } else {
        path.style.stroke = "";
        path.style.strokeWidth = "";
      }
    });
  }

  function finishDraw(photo) {
    if (!photo) return;
    photo.dataset.drawn = "1";
    photo.classList.remove("is-drawing");
    showName(photo, photo.dataset.pending || "");
  }

  function bindSpots(photo) {
    photo.querySelectorAll(".spot").forEach(function (spot) {
      var name = spot.getAttribute("data-draw");
      spot.addEventListener("mouseenter", function () { showName(photo, name); });
      spot.addEventListener("mouseleave", function () {
        if (!spot.matches(":focus-visible")) showName(photo, "");
      });
      spot.addEventListener("focus", function () {
        if (spot.matches(":focus-visible")) showName(photo, name);
      });
      spot.addEventListener("blur", function () { showName(photo, ""); });
    });
  }

  function drawIndex(delay) {
    var nav = document.querySelector(".opening-index");
    if (!nav || nav.dataset.armed) return;
    var narrow = window.matchMedia("(max-width: 767px)").matches;
    if (!narrow) return;
    if (nav.hidden || getComputedStyle(nav).display === "none") return;
    nav.dataset.armed = "1";
    var paths = Array.prototype.slice.call(nav.querySelectorAll("path"));
    if (!paths.length) return;
    if (reduce || delay === 0) {
      paths.forEach(function (p) {
        p.style.strokeDasharray = "none";
        p.style.strokeDashoffset = "0";
      });
      return;
    }
    var t = delay;
    Array.prototype.forEach.call(nav.querySelectorAll("a"), function (word) {
      Array.prototype.forEach.call(word.querySelectorAll("path"), function (p, i) {
        var len = p.getTotalLength() || 1;
        p.style.strokeDasharray = String(len);
        p.style.strokeDashoffset = String(len);
        p.animate(
          [{ strokeDashoffset: len }, { strokeDashoffset: 0 }],
          { duration: 780, delay: (t + i * 0.008) * 1000, easing: "ease-in-out", fill: "forwards" }
        );
      });
      t += 0.42;
    });
    document.body.setAttribute("data-index-ms", String(Math.round((t + 0.78) * 1000)));
  }

  function playStrokes(svg) {
    var photo = svg.closest(".room-photo");
    var paths = Array.prototype.slice.call(svg.querySelectorAll("path.reveal"));
    if (!paths.length) return;
    if (reduce || drawn) {
      paths.forEach(function (p) {
        p.style.animation = "none";
        p.style.strokeDashoffset = "0";
      });
      finishDraw(photo);
      drawIndex(0);
      return;
    }
    if (photo) {
      photo.classList.remove("is-drawing");
      void photo.offsetWidth;
      photo.classList.add("is-drawing");
    }
    var structure = [];
    var objects = [];
    var picture = [];
    paths.forEach(function (p) {
      var kind = p.getAttribute("data-kind") || "";
      if (kind.indexOf("picture") === 0) picture.push(p);
      else if (kind === "structure") structure.push(p);
      else objects.push(p);
    });
    // Structure, then the objects, then the framed sketch. The whole
    // pass finishes just under four seconds, with strokes overlapping.
    function schedule(list, t0, t1) {
      if (!list.length) return [];
      var lengths = list.map(function (p) { return p.getTotalLength() || 1; });
      var maxL = lengths.reduce(function (m, n) { return n > m ? n : m; }, 1);
      var anims = [];
      list.forEach(function (p, i) {
        var rel = lengths[i] / maxL;
        var dur = 0.42 + rel * 0.78;
        var roomSpan = Math.max(0.2, t1 - t0);
        if (dur > roomSpan) dur = roomSpan;
        var latest = t1 - dur;
        var delay = list.length === 1 ? t0 : t0 + (i / (list.length - 1)) * Math.max(0, latest - t0);
        p.style.strokeDasharray = String(lengths[i]);
        p.style.strokeDashoffset = String(lengths[i]);
        anims.push(p.animate(
          [{ strokeDashoffset: lengths[i] }, { strokeDashoffset: 0 }],
          { duration: dur * 1000, delay: delay * 1000, easing: "ease-in-out", fill: "forwards" }
        ));
      });
      return anims;
    }
    var anims = schedule(structure, 0, 1.2).concat(schedule(objects, 0.7, 3.2)).concat(schedule(picture, 2.55, 3.95));
    drawIndex(2.55);
    document.body.setAttribute("data-anims", String(anims.length));
    var t0 = performance.now();
    var prev = t0;
    var worst = 0;
    var longFrames = 0;
    var frames = 0;
    function watch(now) {
      frames += 1;
      var dt = now - prev;
      prev = now;
      if (frames > 1) {
        if (dt > worst) worst = dt;
        if (dt > 24) longFrames += 1;
      }
      if (!document.body.getAttribute("data-draw-ms")) requestAnimationFrame(watch);
    }
    requestAnimationFrame(watch);
    Promise.all(anims.map(function (a) { return a.finished.catch(function () {}); })).then(function () {
      document.body.setAttribute("data-draw-ms", (performance.now() - t0).toFixed(0));
      document.body.setAttribute("data-long-frames", String(longFrames));
      document.body.setAttribute("data-worst-frame", worst.toFixed(1));
      document.body.setAttribute("data-frames", String(frames));
      finishDraw(photo);
    });
    var at = new URLSearchParams(location.search).get("t");
    if (at) {
      requestAnimationFrame(function () {
        photo.getAnimations({ subtree: true }).forEach(function (anim) {
          anim.pause();
          anim.currentTime = Number(at);
        });
      });
    }
  }

  function phoneScreen() {
    return window.matchMedia("(max-width: 767px)").matches;
  }

  function pathBox(path) {
    try { return path.getBBox(); } catch (err) { return null; }
  }

  function unionBox(a, b) {
    if (!a) return b;
    if (!b) return a;
    var x = Math.min(a.x, b.x);
    var y = Math.min(a.y, b.y);
    return {
      x: x,
      y: y,
      width: Math.max(a.x + a.width, b.x + b.width) - x,
      height: Math.max(a.y + a.height, b.y + b.height) - y
    };
  }

  function groupBox(group) {
    var box = null;
    group.querySelectorAll("path").forEach(function (path) {
      if (path.classList.contains("occlude")) return;
      if (path.classList.contains("hide-solo")) return;
      if (path.classList.contains("phone-hide")) return;
      var next = pathBox(path);
      if (next && next.width + next.height > 0) box = unionBox(box, next);
    });
    return box;
  }

  function lampBox(scene) {
    var box = null;
    scene.querySelectorAll("path").forEach(function (path) {
      var next = pathBox(path);
      if (!next || next.y > 640) return;
      box = unionBox(box, next);
    });
    return box;
  }

  function placeGroup(group, box, scale, x, y) {
    group.setAttribute(
      "transform",
      "translate(" + x.toFixed(2) + " " + y.toFixed(2) + ") scale(" + scale.toFixed(4) + ") translate(" + (-box.x).toFixed(2) + " " + (-box.y).toFixed(2) + ")"
    );
  }

  function layoutPhone(photo) {
    if (!photo || !phoneScreen()) return;
    var svg = photo.querySelector(".room-strokes svg");
    var variant = photo._variant;
    if (!svg || !variant) return;
    photo.classList.add("is-phone-room");
    svg.querySelectorAll("path.solo-only").forEach(function (path) {
      var d = path.getAttribute("d") || "";
      if (d.indexOf("M 404.5 427.5") === 0) path.classList.add("phone-hide");
    });
    svg.querySelectorAll("path[data-phone-trim]").forEach(function (path) {
      path.classList.add("phone-hide");
    });
    svg.querySelectorAll("g[data-room]").forEach(function (group) {
      group.removeAttribute("transform");
    });
    svg.querySelectorAll("path[data-phone-hide]").forEach(function (path) {
      path.style.display = "";
      path.removeAttribute("data-phone-hide");
    });

    var boxes = {};
    ["making", "writing", "building", "now", "about"].forEach(function (id) {
      var group = svg.querySelector('g[data-room="' + id + '"]');
      if (group) boxes[id] = groupBox(group);
    });
    var scene = svg.querySelector('g[data-room="scene"]');
    var lamp = null;
    if (scene && variant.id === "loft") {
      lamp = lampBox(scene);
      if (lamp && boxes.building) boxes.building = unionBox(boxes.building, lamp);
      scene.querySelectorAll("path").forEach(function (path) {
        var next = pathBox(path);
        if (next && next.y > 640) {
          path.style.display = "none";
          path.setAttribute("data-phone-hide", "1");
        }
      });
    } else if (scene) {
      scene.style.display = "none";
      scene.setAttribute("data-phone-hide", "1");
    }

    var ids = ["about", "now", "building", "writing", "making"];
    if (ids.some(function (id) { return !boxes[id]; })) return;

    var viewW = 1000;
    var pad = 28;
    var gap = 26;
    var stage = photo.querySelector(".room-stage");
    var stageW = (stage && stage.clientWidth) || photo.clientWidth || 360;
    var availH = Math.max(560, window.innerHeight - 24);
    var viewH = viewW * availH / stageW;

    var row1w = boxes.about.width + boxes.now.width + gap;
    var row1h = Math.max(boxes.about.height, boxes.now.height);
    var stackW = Math.max(row1w, boxes.building.width, boxes.writing.width, boxes.making.width);
    var stackH = row1h + boxes.building.height + boxes.writing.height + boxes.making.height + gap * 3;
    var scale = Math.min((viewW - pad * 2) / stackW, (viewH - pad * 2) / stackH);
    if (!isFinite(scale) || scale <= 0) return;

    var y = pad;
    var aboutX = (viewW - row1w * scale) / 2;
    var nowX = aboutX + (boxes.about.width + gap) * scale;
    var row1Top = y;
    placeGroup(svg.querySelector('g[data-room="about"]'), boxes.about, scale, aboutX, row1Top + (row1h - boxes.about.height) * scale / 2);
    placeGroup(svg.querySelector('g[data-room="now"]'), boxes.now, scale, nowX, row1Top + (row1h - boxes.now.height) * scale / 2);
    y += row1h * scale + gap * scale;

    var placed = {
      about: { x: aboutX, y: row1Top + (row1h - boxes.about.height) * scale / 2, w: boxes.about.width * scale, h: boxes.about.height * scale },
      now: { x: nowX, y: row1Top + (row1h - boxes.now.height) * scale / 2, w: boxes.now.width * scale, h: boxes.now.height * scale }
    };

    ["building", "writing", "making"].forEach(function (id) {
      var box = boxes[id];
      var x = (viewW - box.width * scale) / 2;
      placeGroup(svg.querySelector('g[data-room="' + id + '"]'), box, scale, x, y);
      if (id === "building" && scene && variant.id === "loft" && lamp) {
        placeGroup(scene, box, scale, x, y);
      }
      placed[id] = { x: x, y: y, w: box.width * scale, h: box.height * scale };
      y += box.height * scale + gap * scale;
    });

    var usedH = y - gap * scale + pad;
    var viewBox = "0 0 " + viewW + " " + usedH.toFixed(1);
    svg.setAttribute("viewBox", viewBox);
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    var ui = photo.querySelector(".room-ui");
    if (ui) ui.setAttribute("viewBox", viewBox);
    if (stage) stage.style.aspectRatio = viewW + " / " + usedH.toFixed(1);

    if (ui) {
      variant.hotspots.forEach(function (spot) {
        var hit = ui.querySelector('.spot[data-draw="' + spot.id + '"] .hit');
        var slot = placed[spot.id];
        if (!hit || !slot) return;
        if (hit.tagName.toLowerCase() !== "rect") {
          var rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
          rect.setAttribute("class", "hit");
          hit.parentNode.replaceChild(rect, hit);
          hit = rect;
        }
        var padHit = 10;
        hit.setAttribute("x", (slot.x - padHit).toFixed(1));
        hit.setAttribute("y", (slot.y - padHit).toFixed(1));
        hit.setAttribute("width", (slot.w + padHit * 2).toFixed(1));
        hit.setAttribute("height", (slot.h + padHit * 2).toFixed(1));
      });
    }
    photo.querySelectorAll(".hover-name").forEach(function (el) {
      var slot = placed[el.getAttribute("data-draw")];
      if (!slot) return;
      el.style.left = ((slot.x + slot.w / 2) / viewW * 100).toFixed(2) + "%";
      el.style.top = (slot.y / usedH * 100).toFixed(2) + "%";
      el.style.transform = "translate(-50%, -120%)";
    });
    photo._phonePlaced = placed;
  }

  function restoreDesktop(photo) {
    if (!photo || !photo._variant) return;
    var variant = photo._variant;
    var svg = photo.querySelector(".room-strokes svg");
    photo.classList.remove("is-phone-room");
    if (svg) {
      svg.querySelectorAll("g[data-room]").forEach(function (group) {
        group.removeAttribute("transform");
      });
      svg.querySelectorAll("path.phone-hide").forEach(function (path) {
        path.classList.remove("phone-hide");
      });
      svg.querySelectorAll("[data-phone-hide]").forEach(function (node) {
        node.style.display = "";
        node.removeAttribute("data-phone-hide");
      });
      svg.setAttribute("viewBox", "0 0 " + variant.width + " " + variant.height);
      svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    }
    var stage = photo.querySelector(".room-stage");
    if (stage) stage.style.aspectRatio = variant.width + " / " + variant.height;
    var ui = photo.querySelector(".room-ui");
    if (ui) {
      ui.setAttribute("viewBox", "0 0 " + variant.width + " " + variant.height);
      var front = { making: 0, building: 1, writing: 2, now: 3, about: 4 };
      var spots = variant.hotspots.slice().sort(function (a, b) {
        return (front[a.id] || 0) - (front[b.id] || 0);
      });
      ui.innerHTML = spots.map(renderSpot).join("");
    }
    var names = photo.querySelector(".hover-names");
    if (names) names.innerHTML = renderNames(variant);
    bindSpots(photo);
    photo._phonePlaced = null;
  }

  function syncRoomLayout() {
    var photo = document.querySelector(".room-photo");
    if (!photo || !photo.querySelector(".room-strokes svg")) return;
    if (phoneScreen()) layoutPhone(photo);
    else if (photo.classList.contains("is-phone-room")) restoreDesktop(photo);
  }

  function loadStrokes(photo, url) {
    var host = photo.querySelector(".room-strokes");
    if (!host) return;
    fetch(url)
      .then(function (res) { return res.text(); })
      .then(function (markup) {
        host.innerHTML = markup;
        var svg = host.querySelector("svg");
        if (svg) {
          layoutPhone(photo);
          playStrokes(svg);
        } else drawIndex(0.2);
      })
      .catch(function () { drawIndex(0.2); });
  }

  function applyVariant(variant) {
    var photo = document.querySelector(".room-photo");
    if (!photo) return;
    photo._variant = variant;
    var stage = photo.querySelector(".room-stage");
    if (stage) stage.style.aspectRatio = variant.width + " / " + variant.height;
    photo.setAttribute("data-variant", variant.id);
    var svg = photo.querySelector(".room-ui");
    if (svg) {
      svg.setAttribute("viewBox", "0 0 " + variant.width + " " + variant.height);
      var front = { making: 0, building: 1, writing: 2, now: 3, about: 4 };
      var spots = variant.hotspots.slice().sort(function (a, b) {
        return (front[a.id] || 0) - (front[b.id] || 0);
      });
      svg.innerHTML = spots.map(renderSpot).join("");
    }
    var names = photo.querySelector(".hover-names");
    if (names) names.innerHTML = renderNames(variant);
    bindSpots(photo);
    var hoverName = new URLSearchParams(location.search).get("hover");
    if (hoverName) showName(photo, hoverName);
    if (variant.strokes) loadStrokes(photo, variant.strokes);
  }

  var photo = document.querySelector(".room-photo");
  if (photo && (reduce || drawn)) {
    photo.classList.remove("is-drawing");
  }
  if (photo) fetch("assets/room/variants.json")
    .then(function (res) { return res.json(); })
    .then(function (data) {
      var list = data.variants || [];
      if (!list.length) return;
      var params = new URLSearchParams(location.search);
      var forced = params.get("variant");
      var pick = null;
      if (forced) {
        list.forEach(function (variant) {
          if (variant.id === forced) pick = variant;
        });
      }
      if (!pick) {
        var last = "";
        try { last = sessionStorage.getItem("room-variant") || ""; } catch (err) {}
        var pool = list.filter(function (variant) {
          return variant.pool !== false && variant.id !== last;
        });
        if (!pool.length) pool = list;
        pick = pool[Math.floor(Math.random() * pool.length)];
      }
      try { sessionStorage.setItem("room-variant", pick.id); } catch (err) {}
      applyVariant(pick);
    })
    .catch(function () {});

  arm(visibleRoom());
  var mq = window.matchMedia("(max-width: 860px)");
  if (mq.addEventListener) {
    mq.addEventListener("change", function () {
      var svg = visibleRoom();
      if (svg && !svg.dataset.armed && !reduce && !drawn) arm(svg);
    });
  }
  var phoneMq = window.matchMedia("(max-width: 767px)");
  if (phoneMq.addEventListener) phoneMq.addEventListener("change", syncRoomLayout);
  var resizeTimer = 0;
  window.addEventListener("resize", function () {
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(syncRoomLayout, 80);
  });

  var turning = false;
  document.addEventListener("click", function (event) {
    var link = event.target.closest("a[data-turn]");
    if (!link) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
    if (coarse && link.dataset.ready !== "1") {
      event.preventDefault();
      document.querySelectorAll(".spot").forEach(function (spot) { delete spot.dataset.ready; });
      link.dataset.ready = "1";
      showName(link.closest(".room-photo"), link.getAttribute("data-draw"));
      return;
    }
    if (reduce || drawn || turning) return;
    event.preventDefault();
    turning = true;
    var veil = document.createElement("div");
    veil.className = "veil";
    veil.setAttribute("aria-hidden", "true");
    document.body.classList.add("turning");
    document.body.appendChild(veil);
    var go = function () {
      window.location.href = link.getAttribute("href");
    };
    veil.addEventListener("animationend", go, { once: true });
    window.setTimeout(go, 420);
  });

  function fmt(seconds) {
    if (!isFinite(seconds) || seconds < 0) seconds = 0;
    var whole = Math.floor(seconds);
    var m = Math.floor(whole / 60);
    var s = whole % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  document.querySelectorAll(".player").forEach(function (root) {
    var audio = root.querySelector("audio");
    var btn = root.querySelector(".play");
    var seek = root.querySelector(".seek");
    var time = root.querySelector(".time");
    if (!audio || !btn || !seek) return;
    var dragging = false;

    function duration() {
      return isFinite(audio.duration) ? audio.duration : 0;
    }

    function paint() {
      var d = duration();
      var c = audio.currentTime || 0;
      if (!dragging && d) seek.value = String(Math.round((c / d) * 1000));
      if (time) time.textContent = fmt(c) + " / " + fmt(d);
      seek.setAttribute("aria-valuenow", seek.value);
      seek.setAttribute("aria-valuetext", fmt(c) + " of " + fmt(d));
      var playing = !audio.paused && !audio.ended;
      btn.classList.toggle("is-playing", playing);
      btn.setAttribute("aria-label", playing ? "Pause" : "Play");
    }

    btn.addEventListener("click", function () {
      if (audio.paused || audio.ended) {
        var pending = audio.play();
        if (pending && pending.catch) pending.catch(function () {});
      } else {
        audio.pause();
      }
    });
    seek.addEventListener("pointerdown", function () { dragging = true; });
    window.addEventListener("pointerup", function () { dragging = false; });
    seek.addEventListener("input", function () {
      var d = duration();
      if (!d) return;
      audio.currentTime = (Number(seek.value) / 1000) * d;
      paint();
    });
    ["timeupdate", "loadedmetadata", "durationchange", "play", "pause", "ended"].forEach(function (name) {
      audio.addEventListener(name, paint);
    });
    paint();
  });

  var pieces = Array.prototype.slice.call(document.querySelectorAll("[data-piece]"));
  var dialog = document.querySelector(".lightbox");
  if (!pieces.length || !dialog) return;

  var titleEl = dialog.querySelector("[data-cap-title]");
  var matEl = dialog.querySelector("[data-cap-mat]");
  var altEl = dialog.querySelector("[data-cap-alt]");
  var stage = dialog.querySelector("[data-stage]");
  var index = 0;
  var lastTrigger = null;

  function fill(i) {
    index = (i + pieces.length) % pieces.length;
    var piece = pieces[index];
    var title = piece.getAttribute("data-title") || "";
    var materials = piece.getAttribute("data-materials") || "";
    var alt = piece.getAttribute("data-alt") || "";
    titleEl.textContent = title;
    matEl.textContent = materials;
    altEl.textContent = alt;
    if (stage) {
      stage.innerHTML = "";
      var img = piece.querySelector("img");
      var slot = piece.querySelector(".slot");
      if (img) {
        var big = img.cloneNode(true);
        big.alt = alt || title;
        stage.appendChild(big);
      } else if (slot) {
        var frame = slot.cloneNode(true);
        frame.classList.add("is-large");
        stage.appendChild(frame);
      }
    }
    dialog.setAttribute("aria-label", title + (materials ? ", " + materials : ""));
  }

  function openAt(i, trigger) {
    lastTrigger = trigger || null;
    fill(i);
    if (!dialog.open) dialog.showModal();
    var close = dialog.querySelector("[data-close]");
    if (close) close.focus();
  }

  pieces.forEach(function (piece, i) {
    piece.addEventListener("click", function () {
      openAt(i, piece);
    });
  });

  dialog.addEventListener("close", function () {
    if (lastTrigger) lastTrigger.focus();
  });

  dialog.addEventListener("click", function (event) {
    if (event.target === dialog) {
      dialog.close();
      return;
    }
    var button = event.target.closest("button");
    if (!button) return;
    if (button.hasAttribute("data-close")) dialog.close();
    if (button.hasAttribute("data-prev")) fill(index - 1);
    if (button.hasAttribute("data-next")) fill(index + 1);
  });

  dialog.addEventListener("keydown", function (event) {
    if (event.key === "ArrowRight") {
      event.preventDefault();
      fill(index + 1);
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      fill(index - 1);
    }
  });
})();
