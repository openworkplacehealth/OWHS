/* The status page (written by tools/build_status.py). Progressive enhancement: asks GitHub's public API for the latest run of each
   scheduled check and writes it beside the check: "Last run: 2 December 2026, finished" (or "didn't finish", "still running"). Nothing is sent but the request, nothing is stored; on any failure the page stays as it was. */
(function () {
  if (!window.fetch || !document.querySelectorAll) { return; }
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  var API = "https://api.github.com/repos/openworkplacehealth/OWHS/actions/workflows/{file}/runs?per_page=1&branch=main";
  Array.prototype.forEach.call(document.querySelectorAll("[data-wf]"), function (el) {
    var f = el.getAttribute("data-wf");
    fetch(API.replace("{file}", f), { headers: { "Accept": "application/vnd.github+json" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) {
        var run = j && j.workflow_runs && j.workflow_runs[0];
        if (!run || !run.created_at) { return; }
        var d = run.created_at.slice(0, 10).split("-");
        var result = run.status !== "completed" ? "still running" : (run.conclusion === "success" ? "finished" : "didn't finish");
        el.textContent = "Last run: " + parseInt(d[2], 10) + " " + MONTHS[parseInt(d[1], 10) - 1] + " " + d[0] + ", " + result;
      })
      .catch(function () {});
  });
})();
