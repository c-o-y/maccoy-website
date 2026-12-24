(function () {
  var OWNER = "c-o-y";
  var REPO = "maccoy-website";
  var BRANCH = "main";
  var TOKEN_KEY = "maccoy-editor-token";
  var state = {
    data: null,
    original: null,
    tab: "making",
    uploads: {},
    previews: {},
    token: "",
    login: ""
  };

  var panel = document.getElementById("panel");
  var saveStatus = document.getElementById("save-status");
  var authStatus = document.getElementById("auth-status");
  var tokenInput = document.getElementById("token");
  var forgetBtn = document.getElementById("forget");

  function localPreview() {
    return location.hostname === "127.0.0.1" || location.hostname === "localhost";
  }

  function livePages() {
    return location.hostname === "c-o-y.github.io";
  }

  function setStatus(el, text) {
    el.textContent = text || "";
  }

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function slugify(text) {
    return String(text || "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "")
      .slice(0, 60) || "untitled";
  }

  function field(label, value, attrs) {
    attrs = attrs || {};
    var tag = attrs.area ? "textarea" : "input";
    var extra = attrs.area ? ' class="' + (attrs.className || "") + '"' : ' type="' + (attrs.type || "text") + '"';
    return (
      '<label class="edit-field"><span>' +
      SiteRender.esc(label) +
      "</span><" +
      tag +
      extra +
      ' data-path="' +
      SiteRender.esc(attrs.path) +
      '">' +
      (attrs.area ? SiteRender.esc(value) : "") +
      "</" +
      tag +
      ">" +
      "</label>"
    );
  }

  function fileField(label, path, current, kind) {
    var preview = "";
    var pending = state.previews[path];
    if (kind === "image" && (pending || current)) {
      preview = '<img class="edit-thumb" src="' + SiteRender.esc(pending || ("../" + current)) + '" alt="">';
    }
    var accept = kind === "audio" ? "audio/*,.wav,.mp3" : kind === "pdf" ? "application/pdf,.pdf" : "image/*";
    return (
      '<div class="edit-field"><span>' +
      SiteRender.esc(label) +
      "</span>" +
      preview +
      '<input type="file" accept="' + accept + '" data-file="' +
      SiteRender.esc(path) +
      '">' +
      (current ? '<p class="edit-help">' + SiteRender.esc(current) + "</p>" : "") +
      "</div>"
    );
  }

  function getPath(path) {
    return path.split(".").reduce(function (acc, key) {
      return acc == null ? acc : acc[key];
    }, state.data);
  }

  function setPath(path, value) {
    var parts = path.split(".");
    var last = parts.pop();
    var target = parts.reduce(function (acc, key) {
      return acc[key];
    }, state.data);
    target[last] = value;
  }

  function renderMaking() {
    var making = state.data.making;
    var html = field("Lede", making.lede, { path: "making.lede", area: true });
    making.sections.forEach(function (section, s) {
      html += '<section class="edit-card"><h2>' + SiteRender.esc(section.heading) + "</h2>";
      html += field("Heading", section.heading, { path: "making.sections." + s + ".heading" });
      if (section.kind === "music") {
        (section.tracks || []).forEach(function (track, t) {
          var base = "making.sections." + s + ".tracks." + t;
          html += '<article class="edit-card"><h3>Track ' + (t + 1) + "</h3>";
          html += field("Title", track.title, { path: base + ".title" });
          html += field("Note", track.note, { path: base + ".note", area: true });
          html += fileField("Cover image", base + ".cover", track.cover, "image");
          html += fileField("Audio file", base + ".audio", track.audio, "audio");
          html += '<button type="button" class="quiet" data-remove="' + base + '">Remove track</button></article>';
        });
        html += '<button type="button" class="edit-add" data-add="track" data-section="' + s + '">Add track</button>';
      } else {
        (section.pieces || []).forEach(function (piece, p) {
          var base = "making.sections." + s + ".pieces." + p;
          html += '<article class="edit-card"><h3>Piece ' + (p + 1) + "</h3>";
          html += field("Title", piece.title, { path: base + ".title" });
          html += field("Materials", piece.materials, { path: base + ".materials" });
          html += field("Alt text", piece.alt, { path: base + ".alt" });
          html += field("Frame ratio", piece.ratio, { path: base + ".ratio" });
          html += fileField("Photo", base + ".image", piece.image, "image");
          html += '<button type="button" class="quiet" data-remove="' + base + '">Remove piece</button></article>';
        });
        html += '<button type="button" class="edit-add" data-add="piece" data-section="' + s + '">Add piece</button>';
      }
      html += "</section>";
    });
    html += '<button type="button" class="edit-add" data-add="section">Add section</button>';
    return html;
  }

  function renderWriting() {
    var writing = state.data.writing;
    var html = field("Lede", writing.lede, { path: "writing.lede", area: true });
    writing.essays.forEach(function (essay, i) {
      var base = "writing.essays." + i;
      html += '<article class="edit-card"><h2>' + SiteRender.esc(essay.title || "Essay") + "</h2>";
      html += field("Number", essay.number, { path: base + ".number" });
      html += field("Kind", essay.kind, { path: base + ".kind" });
      html += field("Date", essay.date, { path: base + ".date" });
      html += field("Topics", essay.topics, { path: base + ".topics" });
      html += field("Title", essay.title, { path: base + ".title" });
      html += field("Browser title", essay.pageTitle || essay.title, { path: base + ".pageTitle" });
      html += field("Author", essay.author, { path: base + ".author" });
      html += field("Slug", essay.slug, { path: base + ".slug" });
      html += field("Kicker", essay.kicker, { path: base + ".kicker" });
      if (essay.bodyFormat === "markdown") {
        html += field("Body", essay.body || "", { path: base + ".body", area: true, className: "essay-body" });
        html += '<p class="edit-help">Blank lines make paragraphs. Start a line with ## for a heading, or > for a quote.</p>';
      } else {
        html += field("Body HTML", essay.bodyHtml || "", { path: base + ".bodyHtml", area: true, className: "essay-body" });
      }
      html += '<button type="button" class="quiet" data-remove="' + base + '">Remove essay</button></article>';
    });
    html += '<button type="button" class="edit-add" data-add="essay">Add essay</button>';
    return html;
  }

  function renderBuilding() {
    var building = state.data.building;
    var html = field("Lede", building.lede, { path: "building.lede", area: true });
    building.projects.forEach(function (project, i) {
      var base = "building.projects." + i;
      html += '<article class="edit-card"><h2>' + SiteRender.esc(project.title || "Project") + "</h2>";
      html += field("Number", project.number, { path: base + ".number" });
      html += field("Title", project.title, { path: base + ".title" });
      html += field("Id", project.id, { path: base + ".id" });
      html += field("Summary", project.summary, { path: base + ".summary", area: true });
      html += field("Role", project.role, { path: base + ".role" });
      html += field("Code link", project.href || "", { path: base + ".href" });
      html +=
        '<label class="edit-field"><span>Placeholder</span><select data-path="' +
        base +
        '.placeholder"><option value="false"' +
        (!project.placeholder ? " selected" : "") +
        '>No</option><option value="true"' +
        (project.placeholder ? " selected" : "") +
        ">Yes</option></select></label>";
      html += '<button type="button" class="quiet" data-remove="' + base + '">Remove project</button></article>';
    });
    html += '<button type="button" class="edit-add" data-add="project">Add project</button>';
    return html;
  }

  function renderNow() {
    var now = state.data.now;
    var html = field("Lede", now.lede, { path: "now.lede", area: true });
    html += field("Hidden heading", now.heading, { path: "now.heading" });
    now.rows.forEach(function (row, i) {
      var base = "now.rows." + i;
      html += '<article class="edit-card"><h3>Row ' + (i + 1) + "</h3>";
      html += field("Number", row.number, { path: base + ".number" });
      html += field("Label", row.label, { path: base + ".label" });
      html += field("Text", row.text, { path: base + ".text", area: true });
      html += '<button type="button" class="quiet" data-remove="' + base + '">Remove row</button></article>';
    });
    html += field("Last updated", now.updated, { path: "now.updated" });
    html += '<button type="button" class="edit-add" data-add="now-row">Add row</button>';
    return html;
  }

  function renderAbout() {
    var about = state.data.about;
    var html = field("Name", about.name, { path: "about.name" });
    html += field("Portrait alt text", about.portraitAlt, { path: "about.portraitAlt" });
    html += fileField("Portrait", "about.portrait", about.portrait, "image");
    about.links.forEach(function (link, i) {
      var base = "about.links." + i;
      html += '<article class="edit-card"><h3>' + SiteRender.esc(link.label) + "</h3>";
      html += field("Label", link.label, { path: base + ".label" });
      if (link.kind === "cv") {
        html += fileField("CV PDF", base + ".href", link.href, "pdf");
      } else {
        html += field("Link", link.href, { path: base + ".href" });
        html += field("Link text", link.text, { path: base + ".text" });
      }
      html += "</article>";
    });
    return html;
  }

  function fillInputs() {
    panel.querySelectorAll("[data-path]").forEach(function (el) {
      var value = getPath(el.getAttribute("data-path"));
      if (el.tagName === "SELECT") el.value = value ? "true" : "false";
      else el.value = value == null ? "" : value;
    });
  }

  function render() {
    var html = "";
    if (state.tab === "making") html = renderMaking();
    if (state.tab === "writing") html = renderWriting();
    if (state.tab === "building") html = renderBuilding();
    if (state.tab === "now") html = renderNow();
    if (state.tab === "about") html = renderAbout();
    panel.innerHTML = html;
    fillInputs();
  }

  function bindPanel() {
    panel.addEventListener("input", function (event) {
      var el = event.target;
      var path = el.getAttribute("data-path");
      if (!path) return;
      var value = el.value;
      if (el.tagName === "SELECT") value = value === "true";
      if (path.slice(-5) === ".href" && value === "") value = null;
      setPath(path, value);
    });
    panel.addEventListener("change", function (event) {
      var el = event.target;
      var filePath = el.getAttribute("data-file");
      if (filePath && el.files && el.files[0]) readUpload(filePath, el.files[0]);
      var path = el.getAttribute("data-path");
      if (path && el.tagName === "SELECT") setPath(path, el.value === "true");
    });
    panel.addEventListener("click", function (event) {
      var add = event.target.getAttribute("data-add");
      var remove = event.target.getAttribute("data-remove");
      if (add) addItem(add, event.target.getAttribute("data-section"));
      if (remove) removeItem(remove);
    });
  }

  function addItem(kind, sectionIndex) {
    if (kind === "track") {
      state.data.making.sections[sectionIndex].tracks.push({
        title: "Untitled",
        note: "",
        audio: "assets/audio/placeholder.wav",
        cover: null,
        alt: ""
      });
    } else if (kind === "piece") {
      state.data.making.sections[sectionIndex].pieces.push({
        title: "Untitled",
        materials: "",
        alt: "",
        image: null,
        width: null,
        height: null,
        ratio: "32"
      });
    } else if (kind === "section") {
      var n = state.data.making.sections.length + 1;
      state.data.making.sections.push({
        id: "section-" + n,
        heading: "New section",
        kind: "gallery",
        wide: true,
        tracks: [],
        pieces: []
      });
    } else if (kind === "essay") {
      var count = state.data.writing.essays.length + 1;
      state.data.writing.essays.push({
        slug: "untitled-" + count,
        number: (count < 10 ? "0" : "") + count,
        kind: "Essay",
        date: "",
        topics: "",
        title: "Untitled",
        pageTitle: "Untitled",
        author: "MacCoy Weil",
        kicker: "Essay",
        bodyFormat: "markdown",
        body: ""
      });
    } else if (kind === "project") {
      var p = state.data.building.projects.length + 1;
      state.data.building.projects.push({
        id: "project-" + p,
        number: (p < 10 ? "0" : "") + p,
        title: "Untitled project",
        href: null,
        summary: "",
        role: "",
        placeholder: true
      });
    } else if (kind === "now-row") {
      var r = state.data.now.rows.length + 1;
      state.data.now.rows.push({
        number: (r < 10 ? "0" : "") + r,
        label: "Note",
        text: ""
      });
    }
    render();
  }

  function removeItem(path) {
    var parts = path.split(".");
    var index = Number(parts.pop());
    var list = parts.reduce(function (acc, key) {
      return acc[key];
    }, state.data);
    list.splice(index, 1);
    render();
  }

  function readUpload(path, file) {
    var reader = new FileReader();
    reader.onload = function () {
      var ext = (file.name.split(".").pop() || "bin").toLowerCase();
      var safe = slugify(file.name.replace(/\.[^.]+$/, "")) + "-" + Date.now() + "." + ext;
      var folder = file.type === "application/pdf" ? "assets" : file.type.indexOf("audio/") === 0 ? "assets/audio" : "assets/uploads";
      var dest = folder + "/" + safe;
      state.uploads[dest] = {
        base64: String(reader.result).split(",")[1],
        type: file.type
      };
      state.previews[path] = reader.result;
      setPath(path, dest);
      if (file.type.indexOf("image/") === 0) {
        var img = new Image();
        img.onload = function () {
          var parent = path.split(".").slice(0, -1).join(".");
          if (path.slice(-6) === ".image") {
            setPath(parent + ".width", img.naturalWidth);
            setPath(parent + ".height", img.naturalHeight);
            if (!getPath(parent + ".alt")) setPath(parent + ".alt", file.name);
          }
          render();
        };
        img.src = reader.result;
      } else {
        render();
      }
    };
    reader.readAsDataURL(file);
  }

  function collectFiles() {
    var rendered = SiteRender.pagesFrom(state.data, state.original);
    var files = [{ path: "content/site.json", text: JSON.stringify(state.data, null, 2) + "\n" }];
    Object.keys(rendered.files).forEach(function (path) {
      files.push({ path: path, text: rendered.files[path] });
    });
    Object.keys(state.uploads).forEach(function (path) {
      files.push({ path: path, base64: state.uploads[path].base64 });
    });
    return { files: files, deletes: rendered.deletes };
  }

  function saveLocal(payload) {
    return fetch("/__save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    }).then(function (res) {
      return res.json().then(function (body) {
        if (!res.ok || !body.ok) throw new Error(body.error || "Local save failed");
        return body;
      });
    });
  }

  function gh(path, options) {
    options = options || {};
    return fetch("https://api.github.com" + path, {
      method: options.method || "GET",
      headers: {
        Accept: "application/vnd.github+json",
        Authorization: "Bearer " + state.token,
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json"
      },
      body: options.body ? JSON.stringify(options.body) : undefined
    }).then(function (res) {
      return res.json().then(function (body) {
        if (!res.ok) throw new Error(body.message || "GitHub request failed");
        return body;
      });
    });
  }

  function connect() {
    var token = tokenInput.value.trim() || state.token;
    if (!token) {
      setStatus(authStatus, "Paste a GitHub token first.");
      return Promise.resolve();
    }
    state.token = token;
    return gh("/user")
      .then(function (user) {
        return gh("/repos/" + OWNER + "/" + REPO).then(function (repo) {
          if (!repo.permissions || !repo.permissions.push) {
            throw new Error("This GitHub account cannot push to the repository.");
          }
          state.login = user.login;
          try { sessionStorage.setItem(TOKEN_KEY, token); } catch (err) {}
          tokenInput.value = "";
          forgetBtn.hidden = false;
          setStatus(authStatus, "Connected as " + user.login + ". Saves will commit to main.");
        });
      })
      .catch(function (err) {
        state.token = "";
        setStatus(authStatus, err.message);
      });
  }

  function saveGitHub(payload) {
    if (!state.token) return Promise.reject(new Error("Connect GitHub before saving."));
    return gh("/repos/" + OWNER + "/" + REPO + "/git/ref/heads/" + BRANCH)
      .then(function (ref) {
        return gh("/repos/" + OWNER + "/" + REPO + "/git/commits/" + ref.object.sha).then(function (commit) {
          return { commit: commit, sha: ref.object.sha };
        });
      })
      .then(function (head) {
        var blobJobs = payload.files.map(function (file) {
          var body = file.base64
            ? { content: file.base64, encoding: "base64" }
            : { content: file.text, encoding: "utf-8" };
          return gh("/repos/" + OWNER + "/" + REPO + "/git/blobs", { method: "POST", body: body }).then(function (blob) {
            return { path: file.path, mode: "100644", type: "blob", sha: blob.sha };
          });
        });
        payload.deletes.forEach(function (path) {
          blobJobs.push(Promise.resolve({ path: path, mode: "100644", type: "blob", sha: null }));
        });
        return Promise.all(blobJobs).then(function (tree) {
          return gh("/repos/" + OWNER + "/" + REPO + "/git/trees", {
            method: "POST",
            body: { base_tree: head.commit.tree.sha, tree: tree }
          }).then(function (newTree) {
            return gh("/repos/" + OWNER + "/" + REPO + "/git/commits", {
              method: "POST",
              body: {
                message: "Update site content from the editor",
                tree: newTree.sha,
                parents: [head.sha]
              }
            });
          });
        });
      })
      .then(function (commit) {
        return gh("/repos/" + OWNER + "/" + REPO + "/git/refs/heads/" + BRANCH, {
          method: "PATCH",
          body: { sha: commit.sha }
        }).then(function () {
          return commit;
        });
      });
  }

  function save() {
    var payload = collectFiles();
    setStatus(saveStatus, "Saving…");
    var job;
    if (localPreview()) job = saveLocal(payload);
    else if (livePages()) job = saveGitHub(payload);
    else job = Promise.reject(new Error("Open the editor on the live site or the local preview to save."));
    job
      .then(function () {
        state.original = clone(state.data);
        state.uploads = {};
        state.previews = {};
        setStatus(saveStatus, localPreview()
          ? "Saved in this preview. Open Making, Writing, and the other pages to check desktop and phone."
          : "Saved to GitHub. The live pages update after Pages rebuilds, usually within a minute.");
      })
      .catch(function (err) {
        setStatus(saveStatus, err.message);
      });
  }

  document.getElementById("tabs").addEventListener("click", function (event) {
    var tab = event.target.getAttribute("data-tab");
    if (!tab) return;
    state.tab = tab;
    document.querySelectorAll("#tabs button").forEach(function (btn) {
      if (btn.getAttribute("data-tab") === tab) btn.setAttribute("aria-current", "page");
      else btn.removeAttribute("aria-current");
    });
    render();
  });

  document.getElementById("save").addEventListener("click", save);
  document.getElementById("connect").addEventListener("click", function () {
    connect();
  });
  forgetBtn.addEventListener("click", function () {
    state.token = "";
    state.login = "";
    try { sessionStorage.removeItem(TOKEN_KEY); } catch (err) {}
    forgetBtn.hidden = true;
    setStatus(authStatus, "Token forgotten.");
  });

  if (localPreview()) {
    document.getElementById("auth").hidden = true;
  }

  try { state.token = sessionStorage.getItem(TOKEN_KEY) || ""; } catch (err) {}
  if (state.token) {
    forgetBtn.hidden = false;
    connect();
  }

  bindPanel();
  fetch("../content/site.json")
    .then(function (res) { return res.json(); })
    .then(function (data) {
      state.data = data;
      state.original = clone(data);
      render();
    })
    .catch(function () {
      setStatus(saveStatus, "Could not load content/site.json.");
    });
})();
