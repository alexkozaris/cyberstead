/*
 * Make It Worse: randomise the VISUAL editor controls only.
 *
 * Never touches the title, Markdown, marquee text or extras, and never
 * submits the form. Values come from the catalogue JSON blob, so they are
 * always valid. "Revert to saved" restores the values captured at page load.
 */
(function () {
  var form = document.getElementById("editor-form");
  var blob = document.getElementById("catalogue-data");
  var worse = document.getElementById("make-it-worse");
  var revert = document.getElementById("revert-to-saved");
  if (!form || !blob || !worse) { return; }

  var cat = JSON.parse(blob.textContent);
  var opts = cat.options;
  var limits = cat.limits;
  var COLOUR_KEYS = ["background", "text", "heading", "link", "visited"];
  var SELECTS = ["background", "font", "banner", "divider", "counter", "palette"];

  function pick(list) { return list[Math.floor(Math.random() * list.length)]; }
  function hex2() { var n = Math.floor(Math.random() * 256).toString(16); return n.length < 2 ? "0" + n : n; }
  function randomColour() { return "#" + hex2() + hex2() + hex2(); }

  function shuffle(list) {
    var a = list.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  function el(id) { return document.getElementById(id); }

  function setChecks(name, chosen) {
    var boxes = form.querySelectorAll('input[type="checkbox"][name="' + name + '"]');
    Array.prototype.forEach.call(boxes, function (box) { box.checked = chosen.indexOf(box.value) !== -1; });
  }

  function randomise() {
    ["background", "font", "banner", "divider"].forEach(function (key) {
      var s = el(key);
      if (s) { s.value = pick(opts[key]); }
    });
    var counter = el("counter");
    if (counter) { counter.value = pick(opts.counter); }

    // Often a historical palette, otherwise fully random (often unreadable).
    var palette = el("palette");
    var names = Object.keys(cat.palettes);
    if (Math.random() < 0.4) {
      var chosen = pick(names);
      if (palette) { palette.value = chosen; }
      COLOUR_KEYS.forEach(function (k) { var i = el("colour_" + k); if (i) { i.value = cat.palettes[chosen][k]; } });
    } else {
      if (palette) { palette.value = ""; }
      COLOUR_KEYS.forEach(function (k) { var i = el("colour_" + k); if (i) { i.value = randomColour(); } });
    }

    // Excess is the point: usually most or all of the allowed maximum.
    var nDec = Math.max(1, limits.decorations - Math.floor(Math.random() * 3));
    var nBad = Math.max(1, limits.badges - Math.floor(Math.random() * 3));
    setChecks("decorations", shuffle(opts.decorations).slice(0, nDec));
    setChecks("badges", shuffle(opts.badges).slice(0, nBad));

    if (window.CybersteadPreview) { window.CybersteadPreview.notify(); }
  }

  // Snapshot of the visual controls as rendered by the server.
  function snapshot() {
    var snap = { values: {}, checks: {} };
    SELECTS.forEach(function (k) { var e = el(k); if (e) { snap.values[k] = e.value; } });
    COLOUR_KEYS.forEach(function (k) { var e = el("colour_" + k); if (e) { snap.values["colour_" + k] = e.value; } });
    ["decorations", "badges"].forEach(function (name) {
      snap.checks[name] = Array.prototype.map.call(
        form.querySelectorAll('input[type="checkbox"][name="' + name + '"]:checked'),
        function (b) { return b.value; });
    });
    return snap;
  }

  var saved = snapshot();

  function restore() {
    Object.keys(saved.values).forEach(function (id) { var e = el(id); if (e) { e.value = saved.values[id]; } });
    setChecks("decorations", saved.checks.decorations);
    setChecks("badges", saved.checks.badges);
    if (window.CybersteadPreview) { window.CybersteadPreview.refresh(); }
  }

  worse.addEventListener("click", randomise);
  if (revert) { revert.addEventListener("click", restore); }
})();
