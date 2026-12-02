/*
 * Editor live preview.
 *
 * Posts the (unsaved) editor form to the server-side preview endpoint, which
 * validates and renders it through the public Homestead template, and shows
 * the result in a sandboxed iframe via srcdoc. Nothing is saved.
 *
 * Public API for other editor scripts (e.g. Make It Worse):
 *   window.CybersteadPreview.refresh()  re-render now (returns a Promise)
 *   window.CybersteadPreview.schedule() debounced refresh
 *   window.CybersteadPreview.notify()   alias of schedule(); call after
 *                                       programmatically changing controls
 */
(function () {
  var form = document.getElementById("editor-form");
  var frame = document.getElementById("preview-frame");
  if (!form || !frame || !window.fetch) { return; }

  var url = frame.getAttribute("data-preview-url");
  var status = document.getElementById("preview-status");
  var timer = null;
  var serial = 0;

  function setStatus(text) { if (status) { status.textContent = text; } }

  function refresh() {
    var mine = ++serial;
    setStatus("Updating preview...");
    return fetch(url, {
      method: "POST",
      body: new FormData(form),
      credentials: "same-origin",
      headers: { "X-Requested-With": "XMLHttpRequest" }
    }).then(function (response) {
      return response.text().then(function (html) {
        if (mine !== serial) { return; }  // a newer request superseded this one
        frame.srcdoc = html;
        setStatus(response.ok
          ? "Preview updated. This is a draft: nothing has been saved."
          : "Some choices are not valid, so the default look is shown. Save to see details.");
      });
    }).catch(function () {
      if (mine === serial) { setStatus("Could not update the preview. Try Refresh Preview."); }
    });
  }

  function schedule() {
    window.clearTimeout(timer);
    timer = window.setTimeout(refresh, 300);
  }

  form.addEventListener("input", schedule);
  form.addEventListener("change", schedule);

  var button = document.getElementById("preview-refresh");
  if (button) { button.addEventListener("click", refresh); }

  window.CybersteadPreview = { refresh: refresh, schedule: schedule, notify: schedule };
})();
