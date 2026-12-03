/*
 * BannerSwap live preview.
 *
 * The page loads with the saved banner already shown (iframe src). This script
 * posts the unsaved form to the preview endpoint, which validates and renders
 * it through the public banner macro, and shows the result via srcdoc.
 * Nothing is saved and Bedrock is never called.
 *
 *   window.CybersteadBannerPreview.refresh()  re-render now
 *   window.CybersteadBannerPreview.notify()   debounced refresh
 */
(function () {
  var form = document.getElementById("bannerswap-form");
  var frame = document.getElementById("bannerswap-preview-frame");
  if (!form || !frame || !window.fetch) { return; }

  var url = frame.getAttribute("data-preview-url");
  var status = document.getElementById("banner-preview-status");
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
        if (mine !== serial) { return; }
        frame.srcdoc = html;
        setStatus(response.ok
          ? "Preview updated. Nothing has been saved."
          : "Some choices are not valid, so a default banner is shown. Save to see details.");
      });
    }).catch(function () {
      if (mine === serial) { setStatus("Could not update the preview. Try Preview Banner."); }
    });
  }

  function schedule() {
    window.clearTimeout(timer);
    timer = window.setTimeout(refresh, 300);
  }

  form.addEventListener("input", schedule);
  form.addEventListener("change", schedule);

  var button = document.getElementById("banner-preview-refresh");
  if (button) {
    button.addEventListener("click", function (event) {
      event.preventDefault();
      refresh();
    });
  }

  window.CybersteadBannerPreview = { refresh: refresh, notify: schedule };
})();
