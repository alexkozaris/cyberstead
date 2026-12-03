/*
 * BannerSwap "Make It Worse": randomise the banner form controls only.
 *
 * Picks from the options already rendered in the form, so values are always
 * valid. Never touches the banner title or the tagline, and never submits.
 * The Webmaster must still press Save BannerSwap.
 */
(function () {
  var form = document.getElementById("bannerswap-form");
  var button = document.getElementById("banner-make-it-worse");
  if (!form || !button) { return; }

  var SELECTS = ["banner_background", "banner_font", "banner_icon", "banner_layout", "banner_cta", "banner_animation"];
  var SWATCHES = ["banner_colour_bg", "banner_colour_text"];

  function pick(list) { return list[Math.floor(Math.random() * list.length)]; }

  button.addEventListener("click", function () {
    SELECTS.forEach(function (id) {
      var select = document.getElementById(id);
      if (!select || !select.options.length) { return; }
      select.selectedIndex = Math.floor(Math.random() * select.options.length);
    });
    SWATCHES.forEach(function (name) {
      var radios = form.querySelectorAll('input[type="radio"][name="' + name + '"]');
      if (radios.length) { pick(Array.prototype.slice.call(radios)).checked = true; }
    });
    if (window.CybersteadBannerPreview) { window.CybersteadBannerPreview.notify(); }
  });
})();
