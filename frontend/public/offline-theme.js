/* The offline page follows the theme picked in the app (light / dark), else the device setting. */
try {
  var t = localStorage.getItem("cg_theme");
  if (t === "light" || t === "dark") document.documentElement.setAttribute("data-theme", t);
} catch (e) {
  /* ignore */
}
