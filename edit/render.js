(function (root) {
  var PLAYER =
    '<div class="player">\n' +
    '              <button type="button" class="play" aria-label="Play">\n' +
    '                <svg class="icon-play" viewBox="0 0 40 40" aria-hidden="true"><polygon points="16.5,13 27,20 16.5,27"/></svg>\n' +
    '                <svg class="icon-pause" viewBox="0 0 40 40" aria-hidden="true"><rect x="14.5" y="13" width="3.2" height="14"/><rect x="22.3" y="13" width="3.2" height="14"/></svg>\n' +
    "              </button>\n" +
    '              <input class="seek" type="range" min="0" max="1000" value="0" step="1" aria-label="Seek" aria-valuemin="0" aria-valuemax="1000" aria-valuenow="0" aria-valuetext="0:00 of 0:00">\n' +
    '              <span class="time">0:00 / 0:00</span>\n' +
    '              <audio class="native-audio" preload="metadata" src="AUDIO_SRC"></audio>\n' +
    "            </div>";

  var LIGHTBOX =
    '  <dialog class="lightbox" aria-label="Larger view">\n' +
    '    <div class="lb-bar">\n' +
    '      <button type="button" data-close>Close</button>\n' +
    "    </div>\n" +
    "    <figure>\n" +
    '      <div class="lb-stage" data-stage></div>\n' +
    "      <figcaption>\n" +
    '        <span class="cap" data-cap-title></span>\n' +
    '        <span class="mat" data-cap-mat></span>\n' +
    '        <span class="cap-alt" data-cap-alt></span>\n' +
    "      </figcaption>\n" +
    "    </figure>\n" +
    '    <div class="lb-nav">\n' +
    '      <button type="button" data-prev>Previous</button>\n' +
    '      <button type="button" data-next>Next</button>\n' +
    "    </div>\n" +
    "  </dialog>\n";

  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function pad(n) {
    return (n < 10 ? "0" : "") + n;
  }

  function asset(path, prefix) {
    if (!path) return "";
    if (/^(https?:|mailto:|data:)/.test(path)) return path;
    if (path.charAt(0) === "/") return path;
    return prefix + path.replace(/^\.\.\//, "");
  }

  function head(title, cssHref, essay) {
    var icon = "  <link rel=\"icon\" href=\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='8' cy='8' r='2' fill='%23141414'/%3E%3C/svg%3E\">\n";
    var viewport = '  <meta name="viewport" content="width=device-width, initial-scale=1">\n';
    return (
      "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n" +
      '  <meta charset="utf-8">\n' +
      (essay ? viewport + icon : icon + viewport) +
      '  <meta name="robots" content="noindex">\n' +
      "  <title>" + esc(title) + "</title>\n" +
      '  <link rel="stylesheet" href="' + cssHref + '">\n' +
      "</head>\n"
    );
  }

  function roomsNav(current, prefix) {
    var rooms = [
      ["making", "Making"],
      ["writing", "Writing"],
      ["building", "Building"],
      ["now", "Now"],
      ["about", "About"]
    ];
    return rooms
      .map(function (room) {
        var currentAttr = room[0] === current ? ' aria-current="page"' : "";
        return '        <a href="' + prefix + room[0] + '/index.html"' + currentAttr + ">" + room[1] + "</a>";
      })
      .join("\n");
  }

  function shellStart(opts) {
    var prefix = opts.prefix;
    var backHref = opts.backHref;
    var backLabel = opts.backLabel;
    var sheetClass = opts.sheetClass ? ' class="sheet ' + opts.sheetClass + '"' : ' class="sheet"';
    return (
      "<body>\n" +
      "  <div" + sheetClass + ">\n" +
      '    <header class="top">\n' +
      '      <a class="back" href="' + backHref + '">' + backLabel + "</a>\n" +
      '      <nav class="rooms" aria-label="Rooms">\n' +
      roomsNav(opts.current, prefix) +
      "\n      </nav>\n" +
      "    </header>\n"
    );
  }

  function foot(prefix) {
    return (
      '    <footer class="foot">\n' +
      '      <a href="' + prefix + 'index.html">Back to the room</a>\n' +
      "    </footer>\n" +
      "  </div>\n"
    );
  }

  function trackHtml(track, index, prefix) {
    var n = pad(index + 1);
    var coverInner = track.cover
      ? '<img src="' + esc(asset(track.cover, prefix)) + '" alt="' + esc(track.alt || track.title) + '">'
      : '<span class="idx">' + n + "</span>";
    var audio = esc(asset(track.audio || "assets/audio/placeholder.wav", prefix));
    return (
      '        <article class="track">\n' +
      '          <div class="cover" aria-hidden="true">\n' +
      '            <span class="mat-frame"><span class="slot ratio-11">' + coverInner + "</span></span>\n" +
      "          </div>\n" +
      "          <div>\n" +
      "            <h3>" + esc(track.title) + "</h3>\n" +
      "            " + PLAYER.replace("AUDIO_SRC", audio) + "\n" +
      '            <p class="note">' + esc(track.note) + "</p>\n" +
      "          </div>\n" +
      "        </article>"
    );
  }

  function pieceHtml(piece, index, prefix) {
    var n = pad(index + 1);
    var ratio = piece.ratio || "11";
    var inner = piece.image
      ? '<img src="' +
        esc(asset(piece.image, prefix)) +
        '"' +
        (piece.width ? ' width="' + esc(piece.width) + '"' : "") +
        (piece.height ? ' height="' + esc(piece.height) + '"' : "") +
        ' alt="' +
        esc(piece.alt || piece.title) +
        '">'
      : '<span class="idx">' + n + "</span>";
    var materials = piece.materials
      ? '<span class="plate-meta">' + esc(piece.materials) + "</span>"
      : "";
    var attrs =
      ' data-piece data-title="' +
      esc(piece.title) +
      '"' +
      (piece.materials ? ' data-materials="' + esc(piece.materials) + '"' : "") +
      ' data-alt="' +
      esc(piece.alt || "") +
      '"';
    return (
      '          <button type="button" class="piece"' +
      attrs +
      ">\n" +
      '            <span class="mat-frame"><span class="slot ratio-' +
      esc(ratio) +
      '">' +
      inner +
      "</span></span>\n" +
      '            <span class="plate"><span class="plate-title">' +
      esc(piece.title) +
      "</span>" +
      materials +
      "</span>\n" +
      "          </button>"
    );
  }

  function renderMaking(data) {
    var prefix = "../";
    var making = data.making;
    var jumps = making.sections
      .map(function (section) {
        return '        <a href="#' + esc(section.id) + '">' + esc(section.heading) + "</a>";
      })
      .join("\n");
    var sections = making.sections
      .map(function (section) {
        var body;
        if (section.kind === "music") {
          body = (section.tracks || [])
            .map(function (track, i) {
              return trackHtml(track, i, prefix);
            })
            .join("\n");
        } else {
          var galleryClass = section.wide ? "gallery wide" : "gallery";
          body =
            '        <div class="' +
            galleryClass +
            '">\n' +
            (section.pieces || [])
              .map(function (piece, i) {
                return pieceHtml(piece, i, prefix);
              })
              .join("\n") +
            "\n        </div>";
        }
        return (
          '      <section class="section" id="' +
          esc(section.id) +
          '" aria-labelledby="' +
          esc(section.id) +
          '-heading">\n' +
          '        <h2 id="' +
          esc(section.id) +
          '-heading">' +
          esc(section.heading) +
          "</h2>\n" +
          body +
          "\n      </section>"
        );
      })
      .join("\n\n");

    return (
      head("Making", "../styles.css") +
      shellStart({
        prefix: prefix,
        backHref: "../index.html",
        backLabel: "Room",
        current: "making"
      }) +
      "    <main>\n" +
      "      <h1>Making</h1>\n" +
      '      <p class="lede">' +
      esc(making.lede) +
      "</p>\n" +
      '      <nav class="jump" aria-label="On this page">\n' +
      jumps +
      "\n      </nav>\n\n" +
      sections +
      "\n    </main>\n" +
      foot(prefix) +
      "\n" +
      LIGHTBOX +
      '  <script src="../site.js"></script>\n</body>\n</html>\n'
    );
  }

  function renderWriting(data) {
    var prefix = "../";
    var writing = data.writing;
    var rows = (writing.essays || [])
      .map(function (essay) {
        return (
          '        <li class="mono-row">\n' +
          '          <div class="rail">\n' +
          '            <span class="rail-no">' +
          esc(essay.number) +
          "</span>\n" +
          '            <span class="rail-meta">' +
          esc(essay.kind) +
          "</span>\n" +
          '            <span class="rail-meta">' +
          esc(essay.date) +
          "</span>\n" +
          '            <span class="rail-meta">' +
          esc(essay.topics) +
          "</span>\n" +
          "          </div>\n" +
          '          <a href="' +
          esc(essay.slug) +
          '/index.html">\n' +
          '            <span class="essay-title">' +
          esc(essay.title) +
          "</span>\n" +
          '            <span class="meta">' +
          esc(essay.author) +
          "</span>\n" +
          "          </a>\n" +
          "        </li>"
        );
      })
      .join("\n");
    return (
      head("Writing", "../styles.css") +
      shellStart({
        prefix: prefix,
        backHref: "../index.html",
        backLabel: "Room",
        current: "writing"
      }) +
      "    <main>\n" +
      "      <h1>Writing</h1>\n" +
      '      <p class="lede">' +
      esc(writing.lede) +
      "</p>\n" +
      '      <ul class="mono-list">\n' +
      rows +
      "\n      </ul>\n" +
      "    </main>\n" +
      foot(prefix) +
      '  <script src="../site.js"></script>\n</body>\n</html>\n'
    );
  }

  function markdownToHtml(src) {
    var lines = String(src || "").replace(/\r\n/g, "\n").split("\n");
    var html = [];
    var para = [];
    var quote = [];
    function flushPara() {
      if (!para.length) return;
      html.push("<p>" + inlineMd(para.join(" ")) + "</p>");
      para = [];
    }
    function flushQuote() {
      if (!quote.length) return;
      html.push("<blockquote>\n          <p>" + inlineMd(quote.join(" ")) + "</p>\n        </blockquote>");
      quote = [];
    }
    lines.forEach(function (line) {
      if (/^##\s+/.test(line)) {
        flushPara();
        flushQuote();
        html.push("<h2>" + inlineMd(line.replace(/^##\s+/, "")) + "</h2>");
      } else if (/^>\s?/.test(line)) {
        flushPara();
        quote.push(line.replace(/^>\s?/, ""));
      } else if (!line.trim()) {
        flushPara();
        flushQuote();
      } else {
        flushQuote();
        para.push(line.trim());
      }
    });
    flushPara();
    flushQuote();
    return html.join("\n        ");
  }

  function inlineMd(text) {
    return esc(text)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/\*(.+?)\*/g, "<em>$1</em>")
      .replace(/\[(.+?)\]\((https?:[^)]+)\)/g, '<a href="$2">$1</a>');
  }

  function essayBody(essay) {
    if (essay.bodyFormat === "markdown") {
      return markdownToHtml(essay.body || "");
    }
    return essay.bodyHtml || markdownToHtml(essay.body || "");
  }

  function renderEssay(data, slug) {
    var essay = (data.writing.essays || []).filter(function (item) {
      return item.slug === slug;
    })[0];
    if (!essay) return "";
    var prefix = "../../";
    return (
      head(essay.pageTitle || essay.title, "../../styles.css", true) +
      shellStart({
        prefix: prefix,
        backHref: "../index.html",
        backLabel: "Back to Writing",
        current: "writing",
        sheetClass: "essay-page"
      }) +
      "    <main>\n" +
      '      <p class="kicker">' +
      esc(essay.kicker || [essay.kind, essay.date, essay.topics].filter(Boolean).join(" · ")) +
      "</p>\n" +
      "      <h1>" +
      esc(essay.title) +
      "</h1>\n" +
      '      <p class="meta">' +
      esc(essay.author) +
      "</p>\n" +
      '      <div class="prose reader">\n        ' +
      essayBody(essay) +
      "\n      </div>\n" +
      "    </main>\n" +
      '    <nav class="essay-nav" aria-label="More essays">\n' +
      '      <a href="../index.html">Back to Writing</a>\n' +
      "    </nav>\n" +
      "  </div>\n" +
      '  <script src="../../site.js"></script>\n</body>\n</html>\n'
    );
  }

  function renderBuilding(data) {
    var prefix = "../";
    var building = data.building;
    var cards = (building.projects || [])
      .map(function (project) {
        var kicker = project.placeholder
          ? esc(project.number) + ' <span class="mark">[PLACEHOLDER]</span>'
          : esc(project.number);
        var link = project.href
          ? '<a class="code" href="' + esc(project.href) + '">Code ↗</a>'
          : '<span class="pending">Code</span>';
        return (
          '        <article class="spec" id="' +
          esc(project.id) +
          '">\n' +
          '          <div class="spec-id">\n' +
          '            <p class="kicker">' +
          kicker +
          "</p>\n" +
          "            <h2>" +
          esc(project.title) +
          "</h2>\n" +
          "            " +
          link +
          "\n          </div>\n" +
          '          <div class="body">\n' +
          "            <p>" +
          esc(project.summary) +
          "</p>\n" +
          '            <p class="meta">Role · ' +
          esc(project.role) +
          "</p>\n" +
          "          </div>\n" +
          "        </article>"
        );
      })
      .join("\n");
    return (
      head("Building", "../styles.css") +
      shellStart({
        prefix: prefix,
        backHref: "../index.html",
        backLabel: "Room",
        current: "building"
      }) +
      "    <main>\n" +
      "      <h1>Building</h1>\n" +
      '      <p class="lede">' +
      esc(building.lede) +
      "</p>\n" +
      '      <div class="specs">\n' +
      cards +
      "\n      </div>\n" +
      "    </main>\n" +
      foot(prefix) +
      '  <script src="../site.js"></script>\n</body>\n</html>\n'
    );
  }

  function renderNow(data) {
    var prefix = "../";
    var now = data.now;
    var rows = (now.rows || [])
      .map(function (row) {
        return (
          '        <article class="mono-row">\n' +
          '          <div class="rail">\n' +
          '            <span class="rail-no">' +
          esc(row.number) +
          "</span>\n" +
          '            <span class="rail-meta">' +
          esc(row.label) +
          "</span>\n" +
          "          </div>\n" +
          "          <p>" +
          esc(row.text) +
          "</p>\n" +
          "        </article>"
        );
      })
      .join("\n");
    return (
      head("Now", "../styles.css") +
      shellStart({
        prefix: prefix,
        backHref: "../index.html",
        backLabel: "Room",
        current: "now"
      }) +
      "    <main>\n" +
      "      <h1>Now</h1>\n" +
      '      <p class="lede">' +
      esc(now.lede) +
      "</p>\n" +
      '      <div class="now-sheet">\n' +
      '        <h2 class="sr-only">' +
      esc(now.heading || "This week") +
      "</h2>\n" +
      rows +
      "\n" +
      '        <p class="meta">' +
      esc(now.updated) +
      "</p>\n" +
      "      </div>\n" +
      "    </main>\n" +
      foot(prefix) +
      '  <script src="../site.js"></script>\n</body>\n</html>\n'
    );
  }

  function renderAbout(data) {
    var prefix = "../";
    var about = data.about;
    var rows = (about.links || [])
      .map(function (link) {
        var body;
        if (link.kind === "cv") {
          var href = esc(asset(link.href, prefix));
          body =
            '<p class="about-cv">\n' +
            '            <a href="' +
            href +
            '" target="_blank" rel="noopener">Open</a>\n' +
            '            <a href="' +
            href +
            '" download>Download</a>\n' +
            "          </p>";
        } else {
          body = '<p><a href="' + esc(link.href) + '">' + esc(link.text || link.href) + "</a></p>";
        }
        return (
          '        <li class="mono-row">\n' +
          '          <div class="rail"><span class="rail-meta">' +
          esc(link.label) +
          "</span></div>\n" +
          "          " +
          body +
          "\n        </li>"
        );
      })
      .join("\n");
    return (
      head("About", "../styles.css") +
      shellStart({
        prefix: prefix,
        backHref: "../index.html",
        backLabel: "Room",
        current: "about"
      }) +
      "    <main>\n" +
      '      <div class="about-grid">\n' +
      '        <figure class="portrait">\n' +
      '          <img src="' +
      esc(asset(about.portrait, prefix)) +
      '" alt="' +
      esc(about.portraitAlt) +
      '">\n' +
      "        </figure>\n" +
      "        <div>\n" +
      "          <h1>About</h1>\n" +
      '          <p class="lede">' +
      esc(about.name) +
      "</p>\n" +
      "        </div>\n" +
      "      </div>\n" +
      '      <ul class="mono-list about-links">\n' +
      rows +
      "\n      </ul>\n" +
      "    </main>\n" +
      foot(prefix) +
      '  <script src="../site.js"></script>\n</body>\n</html>\n'
    );
  }

  function pagesFrom(data, previous) {
    var files = {
      "making/index.html": renderMaking(data),
      "writing/index.html": renderWriting(data),
      "building/index.html": renderBuilding(data),
      "now/index.html": renderNow(data),
      "about/index.html": renderAbout(data)
    };
    var keep = {};
    (data.writing.essays || []).forEach(function (essay) {
      files["writing/" + essay.slug + "/index.html"] = renderEssay(data, essay.slug);
      keep[essay.slug] = true;
    });
    var deletes = [];
    ((previous && previous.writing && previous.writing.essays) || []).forEach(function (essay) {
      if (!keep[essay.slug]) deletes.push("writing/" + essay.slug + "/index.html");
    });
    return { files: files, deletes: deletes };
  }

  root.SiteRender = {
    esc: esc,
    renderMaking: renderMaking,
    renderWriting: renderWriting,
    renderEssay: renderEssay,
    renderBuilding: renderBuilding,
    renderNow: renderNow,
    renderAbout: renderAbout,
    pagesFrom: pagesFrom,
    markdownToHtml: markdownToHtml
  };
  if (typeof module !== "undefined" && module.exports) module.exports = root.SiteRender;
})(typeof globalThis !== "undefined" ? globalThis : this);
