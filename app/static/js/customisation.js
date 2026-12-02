/* Editor: fill the colour pickers when a palette preset is chosen. */
(function () {
  var select = document.getElementById("palette");
  if (!select) { return; }
  var palettes = JSON.parse(select.getAttribute("data-palettes") || "{}");
  select.addEventListener("change", function () {
    var palette = palettes[select.value];
    if (!palette) { return; }
    Object.keys(palette).forEach(function (key) {
      var input = document.getElementById("colour_" + key);
      if (input) { input.value = palette[key]; }
    });
  });
})();
