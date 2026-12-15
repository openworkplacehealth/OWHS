#!/usr/bin/env python3
"""The chart on the home page, "What the research shows so far": for each of the eight graded properties, how many graded instruments in
the current registry dataset are graded Moderate or High. Rewritten between the <!-- evidence --> markers in site/index.html.

    python tools/build_home_evidence.py            rewrite the block
    python tools/build_home_evidence.py --check    fail if the block is not a fresh render of the current dataset
    python tools/build_home_evidence.py --self-test

The counts are read from the dataset registry/build_registry_site.py names as DATASET (tools/site_data.py), never typed by hand. An
instrument counts when it is a parent record (not an item record) and is not on the watchlist, the registry's own counting rule. Bars are
sorted from most to fewest, then by the number graded High, then in the registry's property order. The chart is plain HTML and CSS: the
bars, the counts, the High and Moderate split shown on hover, and a CSS-only switch to the same counts as a table. No script.

The line under the chart is kept only while the data supports it: the top bar must be "The questions agree with each other" or "Agrees
with similar measures", and "Linked to absence, turnover or performance" must be among the three lowest. When it is not supported the
line is left out and the tool says so. The page's hand-written statements of how many instruments were graded ("We graded N surveys and
measures", "N surveys and measures, each graded") must equal the dataset's count; if they do not, the tool refuses and a person edits
the words. The tool also refuses, in write mode and in --check, and writes nothing, when a graded instrument lacks one of the eight
properties, when a grade is not one the rubric gives (High, Moderate, Low, Very low, Absent, Not-applicable), or when a bar would show
zero: each of those needs a person, not a quiet recount. Run before tools/stamp_canonical.py.
"""
import html, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import site_data as sd

PAGE = ROOT / "site" / "index.html"
BLOCK = re.compile(r"<!-- evidence -->\n.*?<!-- /evidence -->", re.S)
STATED = [re.compile(r"We graded (\d+) surveys and measures"), re.compile(r"(\d+) surveys and measures, each graded")]

# The eight graded properties, in the registry's order, with their plain names (round 3 copy deck, "the eight things graded").
PROPS = [
    ("structural_validity", "The questions fit together as designed"),
    ("convergent_discriminant_validity", "Agrees with similar measures"),
    ("criterion_validity_reference_standard", "Matches a recognised reference"),
    ("criterion_validity_organisational", "Linked to absence, turnover or performance"),
    ("internal_consistency", "The questions agree with each other"),
    ("test_retest_reliability", "Gives the same result when repeated"),
    ("measurement_invariance", "Works the same way across groups"),
    ("responsiveness_mic", "Picks up real change"),
]
TOP_OK = {"internal_consistency", "convergent_discriminant_validity"}
LOW_NEEDED = "criterion_validity_organisational"
LINE = "Most measures hold together well. Very few have good evidence linking them to absence, turnover or performance."
# Every grade the registry rubric gives (registry/build_registry_site.py GRADE_CLASS). Any other value stops the tool, so a change in the
# data's vocabulary cannot quietly become a wrong count.
KNOWN_GRADES = {"High", "Moderate", "Low", "Very low", "Absent", "Not-applicable"}


class DataProblem(ValueError):
    """The dataset cannot be counted as it stands; a person must look at it."""


def on_watchlist(r):
    props = [v for v in r.values() if isinstance(v, dict) and "evidence_state" in v]
    return bool(props) and all(p.get("evidence_state") == "not_assessed" for p in props)


def graded(d):
    return [r for r in d["records"] if not r.get("parent_id") and not on_watchlist(r)]


def counts(d):
    """(total graded, rows) where each row is (key, plain name, high, moderate), sorted for the chart. Refuses (DataProblem) when a graded
    instrument lacks one of the eight properties, when a grade is not one the rubric gives, or when a bar would show zero."""
    recs = graded(d)
    found = []
    for r in recs:
        rid = r.get("instrument_id", "?")
        for k, _ in PROPS:
            v = r.get(k)
            if not isinstance(v, dict):
                found.append(f"{rid}: the property {k} is missing")
            elif v.get("grade") not in KNOWN_GRADES:
                found.append(f"{rid}: {k} has the grade {v.get('grade')!r}, which is not one of {', '.join(sorted(KNOWN_GRADES))}")
    if found:
        raise DataProblem("the registry dataset cannot be counted for the home page chart:\n  " + "\n  ".join(found))
    rows = []
    for i, (k, name) in enumerate(PROPS):
        grades = [r[k]["grade"] for r in recs]
        rows.append((i, k, name, grades.count("High"), grades.count("Moderate")))
    zero = [name for _, _, name, h, m in rows if h + m == 0]
    if zero:
        raise DataProblem("a bar on the home page chart would show zero, which the page must not show; a person must decide what the chart "
                          "says instead: " + "; ".join(zero))
    rows.sort(key=lambda x: (-(x[3] + x[4]), -x[3], x[0]))
    return len(recs), [(k, name, h, m) for _, k, name, h, m in rows]


def line_supported(rows):
    return rows[0][0] in TOP_OK and LOW_NEEDED in [k for k, *_ in rows[-3:]]


def ticks(total):
    return [round(total * i / 3) for i in range(4)]


def split_text(h, m):
    """The High and Moderate split, for example "High 12, Moderate 9". A grade with no instruments is left out, so no zero is shown. Each
    grade keeps its number on the same line (a no-break space), so a narrow table cell breaks only after the comma."""
    return ", ".join(f"{g}&nbsp;{n}" for g, n in (("High", h), ("Moderate", m)) if n)


def block(total, rows):
    e = html.escape
    bars, trs = [], []
    for k, name, h, m in rows:
        split = split_text(h, m)
        bars.append(f'  <li class="bar-row"><span class="bar-name">{e(name)}</span><span class="plot" style="--v:{h + m}"><span class="bar"></span>'
                    f'<span class="bar-n">{h + m}<span class="visually-hidden"> of {total}.</span></span><span class="tip">{split}</span></span></li>')
        trs.append(f'    <tr><th scope="row">{e(name)}</th><td>{h + m}</td><td class="split">{split}</td></tr>')
    axis = "".join(f'<span style="left:calc((100% - var(--room)) * {v} / {total})">{v}</span>' for v in ticks(total))
    after = f'  <p id="chart1-line">{LINE}</p>\n' if line_supported(rows) else ""
    return ("<!-- evidence -->\n"
            f'<div class="chart-panel" id="chart1" style="--t:{total}">\n'
            '<input class="chart-toggle" type="checkbox" role="switch" id="chart1-switch" aria-controls="chart1-plot chart1-table">\n'
            '<div class="chart-plot" id="chart1-plot">\n'
            '<ol class="bars" aria-describedby="research-line">\n' + "\n".join(bars) + "\n</ol>\n"
            f'<div class="axis" aria-hidden="true"><div class="axis-in">{axis}</div></div>\n'
            "</div>\n"
            '<div class="chart-table-box" id="chart1-table">\n<table class="chart-table">\n'
            '  <thead><tr><th scope="col">Thing graded</th><th scope="col">Moderate or High</th><th scope="col">High and Moderate</th></tr></thead>\n'
            "  <tbody>\n" + "\n".join(trs) + "\n  </tbody>\n</table>\n</div>\n"
            '<div class="chart-foot"><label class="switch" for="chart1-switch"><span class="switch-track" aria-hidden="true"><span class="switch-knob"></span></span>'
            "<span>Show as a table</span></label></div>\n"
            "</div>\n"
            '<div class="chart-after">\n' + after +
            '  <a class="go" href="/instrument-registry/">Open the evidence library</a>\n'
            "</div>\n"
            "<!-- /evidence -->")


def stated_problems(text, total):
    found = []
    for rx in STATED:
        ms = rx.findall(text)
        if not ms:
            found.append(f'the page no longer says "{rx.pattern}"; this tool checks that number')
        for n in ms:
            if int(n) != total:
                found.append(f'the page says {n} where the dataset has {total} graded instruments ("{rx.pattern}"); a person must edit the words')
    return found


def render(text, d):
    if len(BLOCK.findall(text)) != 1:
        raise ValueError("the home page must carry exactly one <!-- evidence --> block")
    total, rows = counts(d)
    return BLOCK.sub(lambda m: block(total, rows), text)


def main(argv):
    if "--self-test" in argv:
        return self_test()
    d = sd.load_dataset()
    text = PAGE.read_text(encoding="utf-8")
    try:
        total, rows = counts(d)
    except DataProblem as err:
        print(f"PROBLEM {err}"); return 1
    found = stated_problems(text, total)
    if found:
        print("PROBLEM " + "\n  ".join(found)); return 1
    fresh = render(text, d)
    note = "" if line_supported(rows) else " (the line under the chart is left out: the counts no longer support it)"
    if "--check" in argv:
        if fresh != text:
            print("PROBLEM the home page's evidence chart differs from a fresh count of the dataset; run tools/build_home_evidence.py"); return 1
        print(f"ok: the home page's evidence chart is a fresh count of {sd.current_dataset_name()} ({total} graded instruments){note}")
        return 0
    PAGE.write_text(fresh, encoding="utf-8")
    print(("wrote the evidence chart" if fresh != text else "evidence chart unchanged") + note)
    return 0


def self_test():
    fails, ran = [], []
    def t(name, ok, detail=""):
        ran.append(name)
        if not ok:
            fails.append(f"{name} {detail}".strip())
    def refused(d, words):
        try:
            counts(d)
        except DataProblem as err:
            return words in str(err)
        return False
    def rec(rid, grades, parent=None, state="assessed"):
        r = {"instrument_id": rid}
        if parent:
            r["parent_id"] = parent
        for (k, _), g in zip(PROPS, grades):
            r[k] = {"grade": g, "evidence_state": state}
        return r
    H, M, L, A = "High", "Moderate", "Low", "Absent"
    d = {"records": [rec("a", [H, M, L, A, H, L, M, L]), rec("b", [M, H, M, L, H, A, A, M]), rec("c", [M, M, A, M, M, H, A, A]),
                     rec("a-item", [H] * 8, parent="a"), rec("w", [H] * 8, state="not_assessed")]}
    total, rows = counts(d)
    t("item records and the watchlist are not counted", total == 3, total)
    got = {k: (h, m) for k, _, h, m in rows}
    t("High and Moderate are counted per property", got["structural_validity"] == (1, 2) and got["internal_consistency"] == (2, 1)
      and got["criterion_validity_organisational"] == (0, 1), got)
    def changed(rid, key, value):
        out = {"records": [dict(r) for r in d["records"]]}
        for r in out["records"]:
            if r["instrument_id"] == rid:
                if value is None:
                    del r[key]
                else:
                    r[key] = {"grade": value, "evidence_state": "assessed"}
        return out
    t("a grade the rubric does not give is refused", refused(changed("b", "internal_consistency", "moderate"), "b: internal_consistency has the grade 'moderate'"))
    t("a graded instrument missing one of the eight properties is refused", refused(changed("a", "responsiveness_mic", None), "a: the property responsiveness_mic is missing"))
    t("a property missing from an item record or the watchlist is not refused", not refused(changed("w", "responsiveness_mic", None), "missing")
      and not refused(changed("a-item", "responsiveness_mic", None), "missing"))
    t("a bar that would show zero is refused", refused(changed("c", "criterion_validity_organisational", A), "would show zero")
      and refused(changed("c", "criterion_validity_organisational", A), "Linked to absence, turnover or performance"))
    saved, said, before = sd.load_dataset, [], PAGE.read_bytes()
    try:
        sd.load_dataset = lambda: changed("a", "responsiveness_mic", None)
        import contextlib, io
        for mode in ([], ["--check"]):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                said.append((main(mode), out.getvalue()))
    finally:
        sd.load_dataset = saved
    t("write mode and --check both exit non-zero with the reason, and write nothing", all(rc == 1 and "responsiveness_mic is missing" in o for rc, o in said)
      and PAGE.read_bytes() == before, said)
    t("sorted by total, then High, then registry order", [k for k, *_ in rows][:3] == ["internal_consistency", "structural_validity", "convergent_discriminant_validity"], rows)
    t("the line is kept when the data supports it", line_supported(rows) and LINE in block(total, rows))
    flipped = [("test_retest_reliability", "x", 9, 9)] + [r for r in rows if r[0] != "test_retest_reliability"]
    t("the line is dropped when the top bar is another property", not line_supported(flipped) and LINE not in block(total, flipped))
    t("ticks are a third of the total apart", ticks(27) == [0, 9, 18, 27], ticks(27))
    t("a grade with no instruments is left out of the split, so no zero is shown", split_text(12, 9) == "High&nbsp;12, Moderate&nbsp;9"
      and split_text(0, 7) == "Moderate&nbsp;7" and split_text(3, 0) == "High&nbsp;3" and not re.search(r"(High|Moderate)(&nbsp;| )0\b", block(total, rows)))
    t("a stated count that differs from the dataset is refused", stated_problems("We graded 26 surveys and measures. 27 surveys and measures, each graded", 27)
      and not stated_problems("We graded 27 surveys and measures. 27 surveys and measures, each graded", 27))
    page = "x<!-- evidence -->\n<!-- /evidence -->y"
    t("rendering is idempotent", render(render(page, d), d) == render(page, d))
    for bad in ("no block", "<!-- evidence -->\n<!-- /evidence --><!-- evidence -->\n<!-- /evidence -->"):
        try:
            render(bad, d); ok = False
        except ValueError:
            ok = True
        t(f"a page with {bad[:20]!r} is refused", ok)
    t("no script and no dash in the block", "<script" not in block(total, rows) and not re.search("[" + chr(0x2013) + chr(0x2014) + "]", block(total, rows)))
    real = PAGE.read_text(encoding="utf-8")
    t("the committed home page is a fresh render", render(real, sd.load_dataset()) == real)
    if fails:
        print(f"self-test FAILED ({len(fails)} of {len(ran)} cases):\n  " + "\n  ".join(fails)); return 1
    print(f"self-test ok: {len(ran)} cases (what counts, per-property counts, unknown grades, missing properties and zero bars refused in both "
          "modes, sort, the line kept and dropped, ticks, no zero in the split, stated counts, idempotence, marker contract, no script, committed page)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
