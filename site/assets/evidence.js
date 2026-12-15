/* Evidence library pages (written by registry/build_registry_site.py).
   Everything works without this file: each section is a native <details>, every link is a real link.
   With it: a link to a section opens that section, Open all and Close all, everything open for print,
   link marks copy their address, the contents list marks where you are, the "Scroll sideways" note
   shows only when a table really overflows, and the size filter shows on wide screens. */
(function () {
  "use strict";
  var root = document.documentElement;
  root.classList.add("js-on");

  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  ready(function () {
    var rec = document.querySelector(".evrec");
    var lib = document.querySelector(".evlib");
    var live = document.getElementById("ev-live");

    function say(msg) {
      if (!live) return;
      live.textContent = "";
      window.setTimeout(function () { live.textContent = msg; }, 50);
    }

    /* Open whatever holds the target of a #link: the property's own details, and any details around it */
    function openFor(id) {
      if (!id) return null;
      var el;
      try { el = document.getElementById(decodeURIComponent(id)); } catch (e) { el = document.getElementById(id); }
      if (!el) return null;
      if (el.tagName === "DETAILS") el.open = true;
      var prop = el.closest(".prop");
      if (prop) {
        var more = prop.querySelector("details.prop-more");
        if (more && el.closest("details.prop-more") !== more && el !== more) {
          /* a link to the property heading opens its studies */
          more.open = true;
        }
      }
      var d = el.parentElement ? el.parentElement.closest("details") : null;
      while (d) { d.open = true; d = d.parentElement ? d.parentElement.closest("details") : null; }
      return el;
    }

    function fromHash() {
      var h = window.location.hash.slice(1);
      var el = openFor(h);
      if (el) window.requestAnimationFrame(function () { el.scrollIntoView(); });
    }
    if (rec || lib) {
      fromHash();
      window.addEventListener("hashchange", fromHash);
    }

    /* A click on an in-page link opens its target first, so the browser scrolls to something visible */
    document.addEventListener("click", function (ev) {
      var a = ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a || a.classList.contains("anchor")) return;
      openFor(a.getAttribute("href").slice(1));
    });

    /* Open all and Close all */
    var controls = document.querySelectorAll(".ev-controls");
    Array.prototype.forEach.call(controls, function (c) { c.hidden = false; });
    function all(open) {
      var ds = document.querySelectorAll(".evrec details.prop-more");
      Array.prototype.forEach.call(ds, function (d) { d.open = open; });
      say(open ? "All " + ds.length + " sections opened." : "All sections closed.");
    }
    document.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest("button[data-ev]") : null;
      if (!b) return;
      all(b.getAttribute("data-ev") === "open-all");
    });

    /* Print: everything open, then back as it was */
    var wasOpen = null;
    window.addEventListener("beforeprint", function () {
      var ds = document.querySelectorAll(".evrec details, .evlib details, details.history");
      wasOpen = [];
      Array.prototype.forEach.call(ds, function (d) { wasOpen.push([d, d.open]); d.open = true; });
    });
    window.addEventListener("afterprint", function () {
      if (!wasOpen) return;
      wasOpen.forEach(function (p) { p[0].open = p[1]; });
      wasOpen = null;
    });

    /* Link marks: copy the section's address and put it in the address bar */
    document.addEventListener("click", function (ev) {
      var a = ev.target.closest ? ev.target.closest("a.anchor") : null;
      if (!a) return;
      var id = a.getAttribute("href").slice(1);
      var url = window.location.href.split("#")[0] + "#" + id;
      if (navigator.clipboard && window.isSecureContext) {
        ev.preventDefault();
        if (window.history && history.pushState) history.pushState(null, "", "#" + id);
        openFor(id);
        navigator.clipboard.writeText(url).then(function () {
          a.setAttribute("data-copied", "");
          say("Link copied.");
          window.setTimeout(function () { a.removeAttribute("data-copied"); }, 1600);
        }, function () { window.location.hash = id; });
      }
    });

    /* Contents list: mark the section in view */
    var toc = document.querySelector(".evrec .toc");
    if (toc && "IntersectionObserver" in window) {
      var links = {};
      Array.prototype.forEach.call(toc.querySelectorAll('a[href^="#"]'), function (a) { links[a.getAttribute("href").slice(1)] = a; });
      var current = null;
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (!e.isIntersecting) return;
          var a = links[e.target.id];
          if (!a || a === current) return;
          if (current) current.removeAttribute("aria-current");
          a.setAttribute("aria-current", "true");
          current = a;
        });
      }, { rootMargin: "-20% 0px -70% 0px" });
      Object.keys(links).forEach(function (id) { var t = document.getElementById(id); if (t) io.observe(t); });
    }

    /* "Scroll sideways to see the whole table." only where the table is wider than its box */
    function checkScroll() {
      var notes = document.querySelectorAll(".evrec .scroll-note");
      Array.prototype.forEach.call(notes, function (n) {
        var box = n.nextElementSibling;
        if (!box) return;
        n.classList.toggle("overflows", box.scrollWidth > box.clientWidth + 1);
      });
      var line = document.querySelector(".evlib .scroll-line"), grid = document.querySelector(".evlib .grid-box");
      if (line && grid) line.classList.toggle("overflows", grid.scrollWidth > grid.clientWidth + 1);
    }
    checkScroll();
    window.addEventListener("resize", checkScroll);
    document.addEventListener("toggle", checkScroll, true);

    /* Index: the size filter is open on wide screens, behind "More filters" on phones */
    var more = document.getElementById("more-filters");
    if (more && window.matchMedia) {
      var wide = window.matchMedia("(min-width: 700px)");
      var checkedInside = function () { return !!more.querySelector("input:checked:not(#f-all)"); };
      var sync = function () { more.open = wide.matches || checkedInside(); };
      sync();
      if (wide.addEventListener) wide.addEventListener("change", sync);
    }
  });
})();
