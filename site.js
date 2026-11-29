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

  function renderSpot(spot) {
    var hit = spot.hit;
    var at = spot.labelAt;
    return (
      '<a class="spot" data-draw="' + spot.id + '" href="' + spot.href + '" data-turn aria-label="' + spot.aria + '">' +
      "<title>" + spot.aria + "</title>" +
      '<rect class="hit" x="' + hit[0] + '" y="' + hit[1] + '" width="' + hit[2] + '" height="' + hit[3] + '"/>' +
      '<path class="arrow" d="' + spot.arrow + '"/>' +
      '<g class="spot-label" transform="translate(' + at[0] + " " + at[1] + ") rotate(" + spot.rotate + ')">' +
      '<text class="label" x="0" y="0">' + spot.label + "</text>" +
      '<path class="underline" pathLength="1" d="' + spot.underline + '"/>' +
      "</g></a>"
    );
  }

  function placePainting(photo, variant) {
    var paint = photo.querySelector(".room-painting");
    var frame = variant.frame;
    if (!paint || !frame || !variant.width || !variant.height) return;
    paint.style.left = (frame[0] / variant.width * 100) + "%";
    paint.style.top = (frame[1] / variant.height * 100) + "%";
    paint.style.width = (frame[2] / variant.width * 100) + "%";
    paint.style.height = (frame[3] / variant.height * 100) + "%";
  }

  function playStrokes(svg) {
    var photo = svg.closest(".room-photo");
    var paint = photo ? photo.querySelector(".room-painting") : null;
    var paths = Array.prototype.slice.call(svg.querySelectorAll("path"));
    if (!paths.length) return;
    if (reduce || drawn || (photo && !photo.classList.contains("is-drawing"))) {
      paths.forEach(function (p) {
        p.style.animation = "none";
        p.style.strokeDashoffset = "0";
      });
      if (paint) paint.style.opacity = "1";
      return;
    }
    var lengths = paths.map(function (p) { return p.getTotalLength() || 1; });
    var totalLen = lengths.reduce(function (sum, n) { return sum + n; }, 0);
    var budget = 5.1;
    var hands = 4;
    var cursor = 0;
    var last = 0;
    paths.forEach(function (p, i) {
      var dur = Math.max(0.11, (lengths[i] / totalLen) * budget * hands);
      var delay = cursor;
      cursor += dur / hands;
      last = Math.max(last, delay + dur);
      p.style.strokeDasharray = String(lengths[i]);
      p.style.strokeDashoffset = String(lengths[i]);
      p.style.animation = "draw " + dur.toFixed(3) + "s " + delay.toFixed(3) + "s linear forwards";
    });
    if (paint) {
      paint.style.opacity = "0";
      paint.style.animation = "ink-in 0.7s " + Math.max(0, last - 0.35).toFixed(3) + "s ease forwards";
    }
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

  function loadStrokes(photo, url) {
    var host = photo.querySelector(".room-strokes");
    if (!host) return;
    fetch(url)
      .then(function (res) { return res.text(); })
      .then(function (markup) {
        host.innerHTML = markup;
        var svg = host.querySelector("svg");
        if (svg) playStrokes(svg);
      })
      .catch(function () {});
  }

  function applyVariant(variant) {
    var photo = document.querySelector(".room-photo");
    if (!photo) return;
    photo.setAttribute("data-variant", variant.id);
    var svg = photo.querySelector(".room-ui");
    if (svg) {
      svg.setAttribute("viewBox", "0 0 " + variant.width + " " + variant.height);
      svg.innerHTML = variant.hotspots.map(renderSpot).join("");
    }
    var shade = photo.querySelector(".room-shade");
    var lines = photo.querySelector(".room-lines");
    if (!shade || !lines) return;
    var got = {};
    function ready(which) {
      got[which] = true;
      if (!got.shade || !got.lines) return;
      if (reduce || drawn) {
        photo.classList.remove("is-drawing");
        return;
      }
      photo.classList.remove("is-drawing");
      void photo.offsetWidth;
      photo.classList.add("is-drawing");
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
    shade.onload = function () { ready("shade"); };
    lines.onload = function () { ready("lines"); };
    shade.src = variant.image;
    lines.src = variant.lines;
    if (shade.complete) ready("shade");
    if (lines.complete) ready("lines");
  }

  var photo = document.querySelector(".room-photo");
  if (photo && (reduce || drawn)) {
    photo.classList.remove("is-drawing");
  }
  var hoverName = new URLSearchParams(location.search).get("hover");
  if (hoverName) {
    var hovered = document.querySelector('.spot[data-draw="' + hoverName + '"]');
    if (hovered) hovered.classList.add("is-hover");
  }
  fetch("assets/room/variants.json")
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
        var pool = list.filter(function (variant) { return variant.id !== last; });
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

  var turning = false;
  document.addEventListener("click", function (event) {
    var link = event.target.closest("a[data-turn]");
    if (!link) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
    if (reduce || drawn || turning) return;
    event.preventDefault();
    turning = true;
    var leaf = document.createElement("div");
    leaf.className = "leaf";
    leaf.setAttribute("aria-hidden", "true");
    document.body.classList.add("turning");
    document.body.appendChild(leaf);
    var go = function () {
      window.location.href = link.href;
    };
    leaf.addEventListener("animationend", go, { once: true });
    window.setTimeout(go, 700);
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
