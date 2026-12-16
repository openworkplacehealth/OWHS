/* The status page (written by tools/build_status.py). Progressive enhancement: asks GitHub's public API for the latest run of each
   scheduled check and writes it beside the check. Nothing is sent but the request, nothing is stored; on any failure the page stays as it was. */
(function () {
  if (!window.fetch || !document.querySelectorAll) { return; }
  var API = "https://api.github.com/repos/openworkplacehealth/OWHS/actions/workflows/{file}/runs?per_page=1&branch=main";
  Array.prototype.forEach.call(document.querySelectorAll("[data-wf]"), function (el) {
    var f = el.getAttribute("data-wf");
    fetch(API.replace("{file}", f), { headers: { "Accept": "application/vnd.github+json" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) {
        var run = j && j.workflow_runs && j.workflow_runs[0];
        if (!run || !run.created_at) { return; }
        var result = run.status === "completed" ? (run.conclusion || "finished") : run.status;
        el.textContent = "Last run on GitHub: " + run.created_at.slice(0, 10) + ", " + String(result).replace(/_/g, " ") + ".";
      })
      .catch(function () {});
  });
})();
