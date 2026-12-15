/* The phone Menu button in the shared header (written by tools/stamp_canonical.py). Without this file the button stays hidden and the
   menu links simply show. With it, the links fold behind the button on narrow screens; the button, a link, or Escape closes them. */
(function () {
  var head = document.querySelector(".site-head");
  var btn = head && head.querySelector(".site-menu-btn");
  var nav = document.getElementById("site-nav");
  if (!btn || !nav) return;
  function set(open) {
    head.classList.toggle("menu-open", open);
    btn.setAttribute("aria-expanded", open ? "true" : "false");
  }
  head.classList.add("has-menu");
  btn.hidden = false;
  btn.addEventListener("click", function () { set(!head.classList.contains("menu-open")); });
  nav.addEventListener("click", function (e) { if (e.target.closest("a")) set(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && head.classList.contains("menu-open")) { set(false); btn.focus(); }
  });
})();
