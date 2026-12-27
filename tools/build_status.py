#!/usr/bin/env python3
"""site/status.html: is this project maintained, in plain words, generated from committed data only.

    python tools/build_status.py            write site/status.html
    python tools/build_status.py --check    fail if the committed page differs from a fresh build (stamped like every page)
    python tools/build_status.py --self-test

Everything the page states is read from the repository: the schedules from .github/workflows/*.yml (the cron lines, turned into words), the last
month with a complete search on record from evidence/watermarks.json (its cycle and last_complete_to, the last day of publication it covered), the
reports and the missed months from the sweep report pages under site/sweeps/, how much of what the latest complete search listed has been read from
that month's report (its "Reading done" line), any earlier report that says nothing it listed was read, and the feed addresses from
tools/build_feeds.py. Nothing is dated "today", so the page changes only when those files do. If the watermark file is empty the page says that no
month has a complete search on record; it never infers one from a report. When a later month is recorded, the page names it, links its report and
says what that report says about reading: nothing read, the titles of N of M read (only when the report gives both numbers), or no record of reading.

One small external script, site/assets/status.js, is progressive enhancement. It asks GitHub's public API (api.github.com, nothing else) for the
latest run of each workflow and writes "Last run: 2 December 2026, finished" (or "didn't finish", "still running") beside the job. It sends no token, stores nothing, and on any failure leaves the
page exactly as generated. The privacy page says so; --check fails if this page contacts GitHub and the privacy page does not say it.
"""
import html, json, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import yaml
import site_pages as sp
import build_feeds as bf

GITHUB = "https://github.com/openworkplacehealth/OWHS"
ORD = {1: "1st", 2: "2nd", 3: "3rd"}
DAYS = {"0": "Sundays", "1": "Mondays", "2": "Tuesdays", "3": "Wednesdays", "4": "Thursdays", "5": "Fridays", "6": "Saturdays", "7": "Sundays"}

# What each scheduled job is for, in the words of the workflow's own header comment. The keys must be exactly the workflows that have a schedule
# (the self-test refuses a new scheduled workflow with no entry here, and an entry for a workflow that no longer has one). "issues" is the
# open-issues filter that shows what the job raised (a label, or words of the issue title the workflow writes); the self-test checks that the
# workflow still uses it.
JOBS = {
    "harvest.yml": {"name": "New research", "what": "Looks for new papers on every questionnaire in the library and lists them for someone to read. It can't change a grade.",
                    "issues": ("label", "evidence-sweep")},
    "retraction-watch.yml": {"name": "Corrections and retractions", "what": "Checks whether any paper we cite has been corrected or withdrawn.",
                             "issues": ("title", "Retraction watch")},
    "tripwire.yml": {"name": "Did the search finish?", "what": "Checks that the month's search finished. If it didn't, it raises a public issue.",
                     "issues": ("title", "No verified evidence sweep for")},
    "licence-watch.yml": {"name": "Licences", "what": "Checks whether the terms for using a questionnaire have changed. A person then has to read any change.",
                          "issues": ("label", "licence")},
}
# The feeds in the words the page uses, keyed by build_feeds' tab (None is the feed of everything). The self-test refuses a feed with no word here.
FEED_WORDS = {None: "everything", "registry": "evidence library", "specification": "standard", "site": "website", "sweeps": "monthly reports"}
COUNT_WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}


def cron_words(cron):
    """'0 6 1 * *' -> 'Monthly, on the 1st, from 06:00 UTC'; '0 7 * * 1' -> 'Weekly, on Mondays, from 07:00 UTC'. Any other shape is refused."""
    m = re.fullmatch(r"(\d{1,2}) (\d{1,2}) (\d{1,2}|\*) \* (\d|\*)", cron.strip())
    if not m:
        raise SystemExit(f"tool error: cron {cron!r} is not a monthly or weekly shape this page can put into words")
    minute, hour, dom, dow = m.groups()
    clock = f"{int(hour):02d}:{int(minute):02d} UTC"
    if dom != "*" and dow == "*":
        n = int(dom)
        if not 1 <= n <= 28:
            raise SystemExit(f"tool error: day of month {n} is not a day every month has")
        return f"Monthly, on the {ORD.get(n, str(n) + 'th')}, from {clock}"
    if dow != "*" and dom == "*":
        return f"Weekly, on {DAYS[dow]}, from {clock}"
    raise SystemExit(f"tool error: cron {cron!r} mixes day of month and day of week")


def when_words(cron):
    """'0 6 1 * *' -> 'Monthly, on the 1st'; the planned day only, as the page gives it (the time of day is in cron_words)."""
    return cron_words(cron).split(", from ")[0]


def schedules(root=ROOT):
    """{workflow file: cron} for every workflow with exactly one schedule; a workflow with more is refused rather than half described."""
    out = {}
    for f in sorted((root / ".github" / "workflows").glob("*.yml")):
        y = yaml.safe_load(f.read_text(encoding="utf-8"))
        on = y.get(True, y.get("on")) or {}
        sch = on.get("schedule") if isinstance(on, dict) else None
        if sch:
            if len(sch) != 1:
                raise SystemExit(f"tool error: {f.name} has {len(sch)} schedules; this page describes one each")
            out[f.name] = sch[0]["cron"]
    return out


def order_key(item):
    """Monthly jobs by day of the month, then weekly ones."""
    cron = item[1].split()
    return (0, int(cron[2])) if cron[2] != "*" else (1, int(cron[4]))


def watermark_cycle(root=ROOT):
    """The cycle id (for example 2026-11) of the entry with the latest date, when it records one in the form YYYY-MM."""
    w = json.loads((root / "evidence" / "watermarks.json").read_text(encoding="utf-8"))
    es = [e for e in (w.get("entries") or {}).values() if isinstance(e, dict) and e.get("last_complete_to")]
    if not es: return None
    c = max(es, key=lambda e: e["last_complete_to"]).get("cycle_id")
    return c if isinstance(c, str) and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", c) else None


def watermark_latest(root=ROOT):
    """The entry with the latest date searched up to, or None when the file has none."""
    w = json.loads((root / "evidence" / "watermarks.json").read_text(encoding="utf-8"))
    es = [e for e in (w.get("entries") or {}).values() if isinstance(e, dict) and e.get("last_complete_to")]
    return max(es, key=lambda e: e["last_complete_to"]) if es else None


READING = re.compile(r"Titles read for ([\d,]+)\. Abstracts read for ([\d,]+)\. Full texts read for ([\d,]+)\.")
# the number listed, only where the reading line gives it as one figure ("Listed 3,812 candidates."); a line that splits it across runs gives none
LISTED = re.compile(r"Reading done:\s*Listed ([\d,]+) candidates\.")


def sweep_reports(root=ROOT):
    """Each sweep report page: its month, its own meta line, its filing date, whether it says no verified sweep exists, and the issue it links."""
    out = []
    for f in sorted((root / "site" / "sweeps").glob("*.html")):
        t = f.read_text(encoding="utf-8")
        title = re.search(r"<title>(.*?)</title>", t, re.S).group(1).split(" | ")[0]
        meta = re.search(r'<p class="meta">(.*?)</p>', t, re.S)
        meta = " ".join(html.unescape(re.sub(r"<[^>]+>", "", meta.group(1))).split()) if meta else ""
        issue = re.search(r'href="(https://github\.com/openworkplacehealth/OWHS/issues/\d+)"[^>]*>(?:issue )?(#\d+)', t)
        filed = re.search(r"filed (\d{1,2} [A-Z][a-z]+ \d{4})", meta)
        plain = " ".join(re.sub(r"<[^>]+>", "", t).split())
        read = READING.search(plain)
        listed = LISTED.search(plain)
        num = lambda s: int(s.replace(",", ""))
        out.append({"file": f.name, "month": f.stem, "title": title.replace("Evidence sweep, ", ""), "meta": meta, "missed": "no verified sweep" in meta,
                    "issue": issue.groups() if issue else None, "filed": filed.group(1) if filed else None,
                    # None when the report gives no reading line; True when it says no title, abstract or full text was read
                    "unread": (all(num(n) == 0 for n in read.groups()) if read else None),
                    "titles": num(read.group(1)) if read else None, "listed": num(listed.group(1)) if listed else None})
    return out


def month_name(ym):
    names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    y, m = ym.split("-")
    return f"{names[int(m) - 1]} {y}"


def long_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {month_name(iso[:7]).split()[0]} {y}"


def day_month(iso, cycle):
    """'19 November' when the day falls in the cycle's year, else the full date."""
    return long_date(iso) if not cycle or iso[:4] != cycle[:4] else long_date(iso).rsplit(" ", 1)[0]


SCRIPT_FILE = "assets/status.js"
SCRIPT_TAG = '<script src="/assets/status.js" defer></script>'

CSS = """
main.plain .qcard .when{font-size:.9375rem;color:var(--muted)}
main.plain .qcard .live{font-size:.9375rem;color:var(--muted)}
main.plain .qcard .live:empty{display:none}
@media (min-width:900px){main.plain .qcards.jobs{grid-template-columns:repeat(2,minmax(0,1fr))}}
main.plain details.small-print{margin:28px 0 0;padding:14px 18px;max-width:760px}
main.plain details.small-print summary{cursor:pointer;min-height:24px}
main.plain details.small-print p{font-size:.9375rem;margin:10px 0 0}"""


def reading_state(cycle, reports):
    """The report for the cycle, and whether it says nobody has read what the search listed (None: no report, or no reading line)."""
    rep = next((r for r in reports if r["month"] == cycle), None) if cycle else None
    return rep, (rep["unread"] if rep else None)


def reading_line(rep):
    """What the latest month's report says about reading, in the page's words; None when it gives some reading but not both numbers."""
    if not rep or rep["unread"] is None:
        return "There's no record yet of anyone reading the papers it listed."
    if rep["unread"]:
        return "Nobody has read the papers it listed yet."
    if rep["titles"] and rep["listed"]:
        return f"People have read the titles of {rep['titles']:,} of the {rep['listed']:,} papers it listed."
    return None


def earlier_unread(cycle, reports):
    """Earlier months whose own report says nothing it listed was read, oldest first."""
    return [r for r in reports if cycle and r["month"] < cycle and r["unread"] is True]


def months_words(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def render_body(root=ROOT):
    sched = schedules(root)
    reports = sweep_reports(root)
    latest = watermark_latest(root)
    cycle = watermark_cycle(root)
    rep, unread = reading_state(cycle, reports)
    n = COUNT_WORDS.get(len(sched), str(len(sched)))
    lede = f"{n} automatic checks run on a schedule. They find things for a person to read. This page shows what has run, what was missed and what still needs reading."
    jobs = []
    for f, cron in sorted(sched.items(), key=order_key):
        j = JOBS[f]
        kind, val = j["issues"]
        q = f"label%3A{val}" if kind == "label" else f"%22{val.replace(' ', '+')}%22+in%3Atitle"   # the title words, quoted
        issues = f"{GITHUB}/issues?q=is%3Aissue+is%3Aopen+{q}"
        jobs.append(f"""<div class="card qcard">
  <h3>{sp.esc(j['name'])}</h3>
  <p class="when">{sp.esc(when_words(cron))}</p>
  <p>{sp.esc(j['what'])}</p>
  <p class="live" data-wf="{f}"></p>
  <p class="qlinks"><a href="{GITHUB}/actions/workflows/{f}">Run history on GitHub</a><span aria-hidden="true"> · </span><a href="{issues}">Open issues it raised</a></p>
</div>""")
    if latest and cycle:
        day = latest["last_complete_to"]
        link = f' <a href="sweeps/{rep["file"]}">Read the report</a>' if rep else ""
        full = (f'<p>The last month with a complete search on record is <strong>{month_name(cycle)}</strong>, covering papers up to {day_month(day, cycle)}.{link}</p>')
        line = reading_line(rep)
        if line:
            full += f"\n<p>{line}</p>"
        older = earlier_unread(cycle, reports)
        if older:
            full += f"\n<p>Papers from {months_words([month_name(r['month']) for r in older])} are still unread too.</p>"
    elif latest:
        full = f"<p>A complete search is on record up to {long_date(latest['last_complete_to'])}.</p>"
    else:
        full = "<p>No month has a complete search on record yet.</p>"
    missed = [r for r in reports if r["missed"]]
    missed_html = ""
    if missed:
        items = []
        for r in missed:
            extra = f'<span aria-hidden="true"> · </span><a href="{r["issue"][0]}">The issue it raised</a>' if r["issue"] else ""
            items.append(f'<li><strong>{month_name(r["month"])}.</strong> The search didn\'t finish. <a href="sweeps/{r["file"]}">What happened</a>{extra}</li>')
        missed_html = f"""
<section>
<h2 id="missed">What was missed</h2>
<ul>{"".join(items)}</ul>
<p>A missed month means we didn't search properly. It doesn't mean nothing was published.</p>
<p>A missed month is listed here once its report is written.</p>
</section>
"""
    report_items = "".join(f'<li><a href="sweeps/{r["file"]}">{sp.esc(month_name(r["month"]))}</a>{", filed " + sp.esc(r["filed"]) if r["filed"] else ""}</li>' for r in reversed(reports))
    feeds = '<span aria-hidden="true"> · </span>'.join(f'<a href="{f["file"]}">{sp.esc(FEED_WORDS[f["tab"]])}</a>' for f in bf.FEEDS)
    return f"""<h1>Is it maintained?</h1>
<p class="lede">{lede}</p>

<section>
<h2 id="last-verified">The latest full month</h2>
{full}
</section>

<section>
<h2 id="what-runs">What runs, and when</h2>
<div class="qcards jobs">
{"".join(jobs)}
</div>
<p class="small">These are the planned days. GitHub sometimes starts a check late.</p>
</section>
{missed_html}
<section>
<h2 id="reports">Every report</h2>
<ul class="reports">{report_items}</ul>
</section>

<section>
<h2 id="follow">Follow what changes</h2>
<p>There's no email list. You can:</p>
<ul>
  <li>read <a href="changelog.html">what's new</a></li>
  <li>follow a feed, if you use a feed reader: {feeds}</li>
  <li>watch <a href="{GITHUB}">the project on GitHub</a></li>
</ul>
<details class="small-print" id="live"><summary>How the last-run dates get here</summary>
<p>When you open this page, your browser asks GitHub for the date of each check's last run. GitHub sees your IP address, as any website you visit does. We don't send or store anything. If GitHub doesn't answer, the dates don't appear. A last run may be one someone started by hand. <a href="privacy.html">Privacy</a></p>
</details>
<p><a href="automation.html">How the search works, and what went wrong</a></p>
</section>"""


def build(root=ROOT):
    return sp.plain_shell("Is it maintained? | OWHS",
                          "Automatic checks look after the evidence library. What has run, the last month with a complete search on record, what was missed and how to follow changes.",
                          render_body(root), css=CSS, tail=SCRIPT_TAG + "\n")


def privacy_problems(root=ROOT):
    page = (root / "site" / "status.html").read_text(encoding="utf-8") if (root / "site" / "status.html").exists() else build(root)
    return privacy_problems_of(page, root)


def privacy_problems_of(page, root=ROOT):
    priv = (root / "site" / "privacy.html").read_text(encoding="utf-8")
    js_path = root / "site" / SCRIPT_FILE
    js = js_path.read_text(encoding="utf-8") if js_path.exists() else ""
    out = []
    if SCRIPT_TAG not in page:
        return out + [f"the status page does not load {SCRIPT_FILE}"]
    if not js:
        return out + [f"site/{SCRIPT_FILE} is missing"]
    if "api.github.com" in js and "api.github.com" not in priv:
        out.append("the status page contacts api.github.com and the privacy page does not say so")
    inline = [x for x in re.findall(r"<script>(.*?)</script>", page, re.S) if "data-wf" in x or "fetch(" in x]   # not the managed visit-counting one
    if inline:
        out.append("the status page carries an inline script of its own; it belongs in " + SCRIPT_FILE)
    hosts = set(re.findall(r"https?://([a-z0-9.-]+)", js))
    if hosts != {"api.github.com"}:
        out.append(f"the status script names hosts {sorted(hosts)}; it may name api.github.com and nothing else")
    if "data-wf" not in js:
        out.append("the status script does not read the jobs' data-wf lines")
    vj = json.loads((root / "vercel.json").read_text(encoding="utf-8"))
    for h in vj.get("headers", []):
        for kv in h.get("headers", []):
            if kv.get("key", "").lower() == "content-security-policy" and "api.github.com" not in kv.get("value", ""):
                out.append("vercel.json sets a Content-Security-Policy that would block api.github.com")
    if "Content-Security-Policy" in page:
        out.append("a page-level Content-Security-Policy is present and has not been checked against api.github.com")
    return out


def write():
    (sp.SITE_ROOT / "status.html").write_text(build(), encoding="utf-8")
    print("wrote status.html")


def check():
    sp.check_built(Path(__file__).resolve(), ["status.html"], "the status page")
    bad = privacy_problems()
    if bad:
        sys.exit("status page and privacy page disagree:\n" + "".join(f"  {b}\n" for b in bad))
    print("up to date: the privacy page says what the status page contacts")


def self_test():
    fails = []
    def t(name, ok, detail=""):
        if not ok:
            fails.append(f"{name} {detail}".strip())
    sched = schedules()
    t("the scheduled workflows are exactly the ones this page describes", set(sched) == set(JOBS), f"{sorted(sched)} vs {sorted(JOBS)}")
    t("cron lines become words", cron_words("0 6 1 * *") == "Monthly, on the 1st, from 06:00 UTC" and cron_words("0 8 3 * *") == "Monthly, on the 3rd, from 08:00 UTC"
      and cron_words("0 7 * * 1") == "Weekly, on Mondays, from 07:00 UTC", cron_words("0 7 * * 1"))
    t("the four schedules read as the maintenance cycle describes them",
      [cron_words(c) for _, c in sorted(sched.items(), key=order_key)] == ["Monthly, on the 1st, from 06:00 UTC", "Monthly, on the 2nd, from 07:00 UTC", "Monthly, on the 3rd, from 08:00 UTC", "Weekly, on Mondays, from 07:00 UTC"],
      [cron_words(c) for c in sched.values()])
    for bad in ("0 6 1,15 * *", "*/5 * * * *", "0 6 1 1 *", "0 6 31 * *", "0 6 1 * 1"):
        try:
            cron_words(bad); t(f"an unsupported cron {bad!r} is refused", False)
        except SystemExit:
            pass
    for f, j in JOBS.items():
        kind, val = j["issues"]
        text = (ROOT / ".github" / "workflows" / f).read_text(encoding="utf-8")
        t(f"{f}: the issue filter names something the workflow uses", (f"--label {val}" in text) if kind == "label" else (val in text), val)
    t("every feed has a word on the page", all(f["tab"] in FEED_WORDS for f in bf.FEEDS), [f["tab"] for f in bf.FEEDS])
    page = build()
    t("the page loads its one script from site/assets and it names no host but api.github.com", page.count("<script") == 1 and SCRIPT_TAG in page and not privacy_problems(), privacy_problems())
    t("an inline copy of the script is refused", any("inline script" in x for x in privacy_problems_of(page.replace(SCRIPT_TAG, SCRIPT_TAG + '<script>fetch("https://api.github.com/x")</script>'))))
    t("the page has no form and sends no credentials", "<form" not in page and "Authorization" not in page and "token" not in page.lower())
    t("every job has a live line and a link to its run history", all(f'data-wf="{f}"' in page and f"/actions/workflows/{f}" in page for f in JOBS))
    t("the planned days read as the copy gives them", [when_words(c) for _, c in sorted(sched.items(), key=order_key)] == ["Monthly, on the 1st", "Monthly, on the 2nd", "Monthly, on the 3rd", "Weekly, on Mondays"])
    t("the missed month is found from its report and linked with its issue", any(r["missed"] and r["month"] == "2026-10" for r in sweep_reports()) and "sweeps/2026-10.html" in page and "/issues/63" in page)
    t("every report is listed with its filing date", all(f'href="sweeps/{r["file"]}"' in page and (r["filed"] is None or f", filed {r['filed']}" in page) for r in sweep_reports()))
    t("the page names no em dash", "—" not in page and "–" not in page)
    t("the page does not promise an email sign-up", "There's no email list" in page and "subscribe" not in page.lower())
    reps = {r["month"]: r for r in sweep_reports()}
    if watermark_cycle() == "2026-11":
        t("the committed record names November, the last day its search covered and its report",
          "<strong>November 2026</strong>, covering papers up to 19 November." in page and 'href="sweeps/2026-11.html">Read the report' in page)
        t("the nobody-read line follows the November report's own count", reps["2026-11"]["unread"] is True and "Nobody has read the papers it listed yet." in page)
    t("the lede is the one sentence set, with no plain yes", "They find things for a person to read. This page shows what has run, what was missed and what still needs reading." in page
      and "Yes." not in page and "people read what they find" not in page)
    t("the tripwire's issues are found by the title it writes", "%22No+verified+evidence+sweep+for%22+in%3Atitle" in page and "label%3Amaintenance" not in page)
    t("a missed month is said to be listed once its report is written", "A missed month is listed here once its report is written." in page)
    # the page moves on by itself when a later month is recorded; the nobody-read line comes from that month's report, never fixed text
    import tempfile, shutil
    def report(root, month, reading):
        (root / "site" / "sweeps" / f"{month}.html").write_text(
            f'<html><head><title>Evidence sweep, {month_name(month)} | OWHS</title></head><body><p class="meta">cycle {month} · filed 20 December 2026</p>'
            f'{reading}</body></html>', encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        r2 = Path(tmp)
        for d in (".github/workflows", "evidence", "site/sweeps"):
            shutil.copytree(ROOT / d, r2 / d)
        shutil.copy(ROOT / "vercel.json", r2 / "vercel.json")
        (r2 / "site" / "sweeps" / "2026-12.html").unlink(missing_ok=True)   # the cases below write their own December report
        wm = r2 / "evidence" / "watermarks.json"
        wm.write_text(json.dumps({"entries": {}}), encoding="utf-8")
        body = render_body(r2)
        t("an empty watermark file: no month is named and nobody-read is not claimed", "No month has a complete search on record yet." in body and "Nobody has read" not in body and "<strong>November 2026</strong>" not in body)
        wm.write_text(json.dumps({"entries": {"a" * 64: {"last_complete_to": "2026-12-20", "cycle_id": "2026-12", "advanced_on": "2026-12-20"}}}), encoding="utf-8")
        body = render_body(r2)
        nov_unread = reps.get("2026-11", {}).get("unread") is True
        still = "Papers from November 2026 are still unread too."
        t("December recorded with no report yet: December is named, with no report link, no record of reading, and November still unread if its report says so",
          "<strong>December 2026</strong>, covering papers up to 20 December." in body and "sweeps/2026-12.html" not in body and "Nobody has read" not in body
          and "There's no record yet of anyone reading the papers it listed." in body and "<strong>November 2026</strong>" not in body and ((still in body) == nov_unread))
        report(r2, "2026-12", "<p><strong>Reading done:</strong> Listed 3,000 candidates. Titles read for 0. Abstracts read for 0. Full texts read for 0. Not read: all of them.</p>")
        body = render_body(r2)
        t("December's report says nothing was read: the line and the link follow it", "Nobody has read the papers it listed yet." in body and 'href="sweeps/2026-12.html">Read the report' in body
          and "There's no record yet" not in body and ((still in body) == nov_unread))
        report(r2, "2026-12", "<p><strong>Reading done:</strong> Listed 3,000 candidates. Titles read for 1,204. Abstracts read for 300. Full texts read for 0.</p>")
        body = render_body(r2)
        t("December's report gives titles read and the number listed: the line says both", "People have read the titles of 1,204 of the 3,000 papers it listed." in body
          and "Nobody has read" not in body and "There's no record yet" not in body and "Yes." not in body)
        report(r2, "2026-12", "<p><strong>Reading done:</strong> Listed 1,000 candidates in one run and 2,000 in another. Titles read for 1,204. Abstracts read for 300. Full texts read for 0.</p>")
        body = render_body(r2)
        t("titles read but no single number listed: no reading line is claimed", "People have read" not in body and "Nobody has read" not in body and "There's no record yet" not in body)
        report(r2, "2026-12", "<p>No reading line in this report.</p>")
        body = render_body(r2)
        t("a report without a reading line: no record of reading, and nobody-read is not claimed", "Nobody has read" not in body and "There's no record yet of anyone reading the papers it listed." in body)
        report(r2, "2026-11", "<p>No reading line in this report.</p>")
        t("an earlier report with no reading line is not called unread", "still unread too" not in render_body(r2))
        report(r2, "2026-09", "<p><strong>Reading done:</strong> Titles read for 0. Abstracts read for 0. Full texts read for 0.</p>")
        report(r2, "2026-11", "<p><strong>Reading done:</strong> Titles read for 0. Abstracts read for 0. Full texts read for 0.</p>")
        t("two earlier unread months are named together", "Papers from September 2026 and November 2026 are still unread too." in render_body(r2))
        wm.write_text(json.dumps({"entries": {"a" * 64: {"last_complete_to": "2027-01-03", "cycle_id": "2026-12", "advanced_on": "2027-01-05"}}}), encoding="utf-8")
        t("the day given is the last day searched, not the day recorded, with the year when it differs", "covering papers up to 3 January 2027." in render_body(r2))
        (r2 / ".github" / "workflows" / "harvest.yml").write_text("on:\n  schedule:\n    - cron: '0 6 1 * *'\n    - cron: '0 6 2 * *'\n", encoding="utf-8")
        try:
            schedules(r2); t("a workflow with two schedules is refused", False)
        except SystemExit:
            pass
    if fails:
        print("self-test FAILED:\n  " + "\n  ".join(fails)); sys.exit(1)
    print("self-test ok: cron wording, the jobs match the workflows, one external script naming no host but api.github.com, no form, one lede, the latest complete"
          " month and its reading line from the data (now, with an empty record, and when December is recorded with and without its report: nothing read, titles"
          " read, no single number listed, no reading line), earlier unread months, the missed month, every report, no sign-up promise")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    elif "--check" in sys.argv:
        check()
    else:
        write()
