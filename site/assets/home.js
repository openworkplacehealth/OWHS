/* The home page's three things to try. Loaded with defer from site/index.html. Without this file each shows a still, complete state:
   the example record as accepted, a team of eight with its figure shown, and the email address as a plain link. */
(function () {
  /* Add the person's name: the record is rejected */
  var strip = document.getElementById("name-try");
  var sw = document.getElementById("name-switch");
  var card = document.getElementById("hero-card");
  var row = document.getElementById("hero-name-row");
  var verdict = document.getElementById("name-verdict");
  var said = document.getElementById("name-result");
  if (strip && sw && card && row && verdict && said) {
    sw.addEventListener("click", function () {
      var on = sw.getAttribute("aria-checked") !== "true";
      sw.setAttribute("aria-checked", on ? "true" : "false");
      row.hidden = !on;
      card.classList.toggle("is-rejected", on);
      verdict.classList.toggle("is-no", on);
      said.textContent = on ? "Rejected. Names are not allowed anywhere." : "Accepted";
    });
    strip.hidden = false;
  }

  /* People in the team: under five, the figure is withheld */
  var box = document.querySelector("[data-team]");
  var input = box && box.querySelector('input[type="range"]');
  if (input) {
    var out = box.querySelector("output");
    var people = box.querySelectorAll(".team svg");
    var result = box.querySelector(".result");
    var update = function () {
      var n = parseInt(input.value, 10);
      out.textContent = n;
      input.setAttribute("aria-valuetext", String(n));
      for (var i = 0; i < people.length; i++) people[i].classList.toggle("off", i >= n);
      var shown = n >= 5;
      result.classList.toggle("is-held", !shown);
      var text = shown ? "Average wellbeing score: 62 out of 100" : "Withheld. Fewer than five people.";
      if (result.textContent !== text) result.textContent = text;
    };
    input.addEventListener("input", update);
    input.addEventListener("change", update);
    input.hidden = false;
    update();
  }

  /* Tell us one thing that is wrong: "Send it" opens the visitor's email program with the text as the message */
  var text = document.getElementById("wrong-thing");
  var send = document.getElementById("send-it");
  if (text && send) {
    var to = "mailto:hello@openworkplacehealth.org";
    var build = function () {
      var t = text.value.trim();
      send.href = t ? to + "?body=" + encodeURIComponent(t) : to;
    };
    text.addEventListener("input", build);
    text.hidden = false;
    send.hidden = false;
    build();
  }
})();
