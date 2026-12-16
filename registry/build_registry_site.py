#!/usr/bin/env python3
"""Generate the OWHS Instrument Registry site section from the canonical dataset.

Source of truth: DATASET below (31 records: 27 instruments, 4 ONS-4 item records),
schema 0.7 (rubric 1.6; three-value indirectness flag with population-naming basis; absence_type on ungraded cells; population-tagged precondition_evidence on High cells, archived in previous; relations between records). Static HTML, no JS for content, OWHS house style. Robots posture, canonical links, footer line and visit counting are applied afterwards by tools/stamp_canonical.py, never here.
A build-time neutrality gate fails the build if internal framing or vendor names
appear in output. External links open in a new tab; internal navigation does not.
"""
import html, json, re
from pathlib import Path

import os, sys
sys.dont_write_bytecode = True      # the build and the check leave no bytecode in the source tree
HERE = Path(__file__).resolve().parent            # registry/: the dataset versions, rubrics, admission policy, gate
ROOT = HERE.parent                                 # repository root
sys.path.insert(0, str(ROOT / "tools"))
import site_data as sd                              # shared wording of a licence position, short names, record titles and descriptions
SITE_ROOT = Path(os.environ.get("OWHS_SITE_DIR", ROOT / "site"))   # overridable so --check can build into a copy
SITE = SITE_ROOT / "instrument-registry"
SITE.mkdir(parents=True, exist_ok=True)
DATASET = "instrument-evidence-base-v0.9.0.json"
# Every earlier dataset, rubric and admission version is copied to the site unchanged, at a stable URL for citation.
PREVIOUS = sorted((p.name for p in HERE.glob("instrument-evidence-base-v*.json") if p.name != DATASET), reverse=True)
ARCHIVED_DOCS = sorted(p.name for p in list(HERE.glob("RUBRIC-v*.md")) + list(HERE.glob("ADMISSION-v*.md")))
RUBRIC_MD = HERE / "RUBRIC-v1.6.md"
ADMISSION_MD = HERE / "ADMISSION-v1.1.md"
D = json.loads((HERE / DATASET).read_text(encoding="utf-8"))
RATER = D.get("rater_disclosure", {})
LIC_CLASSES = D.get("licence_classes", {})
LIC_LABEL = {"open": "open licence", "free-no-permission": "free, no permission needed",
             "free-non-commercial": "free for non-commercial use only", "free-with-registration": "free with registration",
             "fee-bearing": "fee-bearing", "no-formal-licence": "no formal licence", "unverified": "licence unverified"}
RECORDS = D["records"]
BY_ID = {r["instrument_id"]: r for r in RECORDS}
PARENTS = [r for r in RECORDS if not r.get("parent_id")]
# Counting rule: graded and watchlist instruments are counted separately, never summed.
# A parent is on the watchlist when every property is still not_assessed; none is in this version.
def _on_watchlist(r):
    props = [v for v in r.values() if isinstance(v, dict) and "evidence_state" in v]
    return bool(props) and all(p.get("evidence_state") == "not_assessed" for p in props)
WATCHLIST = [r for r in PARENTS if _on_watchlist(r)]
GRADED = [r for r in PARENTS if not _on_watchlist(r)]
# Organisational criterion validity, counted live so the statement stays true as instruments are added.
def _org_grade(r):
    return (r.get("criterion_validity_organisational") or {}).get("grade", "Absent")
ORG_ABSENT = sum(1 for r in GRADED if _org_grade(r) == "Absent")
ORG_THIN = sum(1 for r in GRADED if _org_grade(r) in ("Very low", "Low"))
# These counters describe the current registered assessments. They do not establish
# a field-wide ranking of measurement properties, instrument use or practitioners' beliefs.
def _trt(r): return ((r.get("test_retest_reliability") or {}).get("grade")) or "Absent"
TRT_HIGH = sum(1 for r in GRADED if _trt(r) == "High")
TRT_WEAK = sum(1 for r in GRADED if _trt(r) in ("Absent", "Very low", "Low"))
TRT_ABSENT = sum(1 for r in GRADED if _trt(r) == "Absent")
REVIEW_DATE = D.get("generated", "2026-07-12")
CONFIRMED = "2026-09-03"   # grade_last_confirmed across the dataset (rubric 1.6 re-read before first publication)
FROZEN = str(RATER.get("frozen_since", "from first publication"))
FROZEN_PHRASE = f"frozen {FROZEN}" if FROZEN.startswith("from") else f"frozen since {FROZEN}"

# Purpose statement. Rendered on the index, the how-to-read page and the README.
PURPOSE = ("The evidence library brings together the published research on questionnaires used to measure health and wellbeing at work. "
           "For each one it records what it measures, how well, for which groups and languages, and on what licence terms. "
           "Every claim has a reference. It is free to use.")
SYNTHESIS_EDGE = ("It isn't a systematic review. We read the published studies and reviews we found and say what they show, including where "
                  "they disagree. We don't combine their results into new statistics, and our searches don't meet systematic-review standard. "
                  "Where a review using the COSMIN method exists, we cite it and summarise it. Where there isn't one, we say so and grade what we found. "
                  "The places we search and the search terms are published, so anyone can check them.")

# Relations (schema 0.4, corresponds-with added in 0.5): recorded forward only on the source record; the inverse is computed here.
REL_LABEL = {"item-of": "item of", "short-form-of": "short form of", "screens-for": "screens for", "embeds": "embeds",
             "corresponds-with": "corresponds with"}
REL_INVERSE = {"item-of": "has item", "short-form-of": "has short form", "screens-for": "screened for by", "embeds": "embedded in",
               "corresponds-with": "corresponded with by"}
def relations_of(rec):
    """(label, target_id or None, target_text, evidence, note) for forward and inverse relations of a record."""
    out = []
    for rel in rec.get("relations") or []:
        tid = rel.get("target")
        out.append((REL_LABEL.get(rel["type"], rel["type"]), tid,
                    BY_ID[tid]["display_name"] if tid else rel.get("target_external", ""), rel.get("evidence", ""), rel.get("note")))
    for other in RECORDS:
        for rel in other.get("relations") or []:
            if rel.get("target") == rec["instrument_id"]:
                out.append((REL_INVERSE.get(rel["type"], rel["type"]), other["instrument_id"], other["display_name"], rel.get("evidence", ""), rel.get("note")))
    return out
SINGLE_ITEMS = [r for r in PARENTS if r["instrument_type"] == "single-item"]

def size_class(rec):
    """Item-count band for the matrix filter (a filter, never a sort)."""
    if rec["instrument_type"] == "single-item": return "n-single"
    if rec["instrument_type"] == "item-set": return "n-set"
    m = re.match(r"^(\d+)", str(rec["identity"].get("item_count") or "").strip())
    if not m: return "n-set"
    return "n-short" if int(m.group(1)) <= 10 else "n-long"

QB = json.loads((SITE_ROOT / "question-bank" / "question-bank.json").read_text(encoding="utf-8"))
QB_ITEMS = QB["items"]
# registry instrument -> question bank source keys
SRC_MAP = {"who-5": ["WHO5"], "csps-wellbeing": ["CSPS"], "eurofound-ewcs": ["EWCS6", "EQLS4"],
           "fcs-maps": ["FINCAP"], "perma": ["PERMA"]}
def bank_links_for(rid):
    rec = BY_ID[rid]
    if rec.get("question_bank_ref"):
        ref = rec["question_bank_ref"]
        it = next((i for i in QB_ITEMS if i["id"] == ref["item_id"]), None)
        return [(it["id"], it["topic"], it["group"])] if it else []
    keys = SRC_MAP.get(rid, [])
    return [(i["id"], i["topic"], i["group"]) for i in QB_ITEMS if i["source_key"] in keys]

PROPS = [
    ("structural_validity", "Structural validity"),
    ("convergent_discriminant_validity", "Convergent and discriminant validity"),
    ("criterion_validity_reference_standard", "Criterion validity: reference standard"),
    ("criterion_validity_organisational", "Criterion validity: organisational"),
    ("internal_consistency", "Internal consistency"),
    ("test_retest_reliability", "Test-retest reliability"),
    ("measurement_invariance", "Measurement invariance"),
    ("responsiveness_mic", "Responsiveness and MIC"),
]
MATRIX_COLS = [("structural_validity", "Structural"), ("convergent_discriminant_validity", "Convergent"),
               ("criterion_validity_reference_standard", "Criterion: reference"),
               ("criterion_validity_organisational", "Criterion: organisational"),
               ("internal_consistency", "Internal consistency"), ("test_retest_reliability", "Test-retest"),
               ("measurement_invariance", "Invariance"), ("responsiveness_mic", "Responsiveness")]

def neutral_voice(t):
    """Presentation-level voice normalization for public pages.

    The dataset prose was written as a research log (first-person voice,
    'this session'). The dataset stays verbatim; pages render in neutral
    registry voice. The first-person pattern requires a following lowercase
    word so author initials ('Schonfeld I.'), 'Part I:', 'I-squared' and
    title-case quotes ('How Am I Doing?') are never touched.
    """
    t = re.sub(r"([.:] )I (?=[a-z])", r"\1The maintainers ", t)   # after a semicolon or comma the rule below gives lower case
    t = re.sub(r"^I (?=[a-z])", "The maintainers ", t)
    t = re.sub(r"\bI (?=[a-z])", "the maintainers ", t)
    t = t.replace("the maintainers was ", "the maintainers were ")
    t = t.replace("The maintainers was ", "The maintainers were ")
    # The three phrasings that the general rule below would garble ("in when this record was researched", "researched's"), first.
    t = t.replace(" in this session's searches", " in the searches for this record")
    t = t.replace(" in this session's retrieval", " in the retrieval for this record")
    t = t.replace(" in this session", " when this record was researched")
    t = t.replace(" this session", " when this record was researched")   # the research, not the later AI checks
    # record_notes are not rendered, so a page never points at them
    t = t.replace(" (see record_notes)", "").replace("subgrades and record_notes", "subgrades")
    return t

def esc(s):
    s = neutral_voice(str(s if s is not None else ""))
    s = html.escape(s, quote=False)
    return s.replace(chr(8211), "-").replace(chr(8212), "-")

def md(s):
    """Escape then convert [text](url) markdown links."""
    s = esc(s)
    return re.sub(r"\[([^\]]+)\]\((https?://(?:\([^()\s]*\)|[^()\s])+)\)", r'<a href="\2">\1</a>', s)

GRADE_CLASS = {"High": "g-high", "Moderate": "g-mod", "Low": "g-low", "Very low": "g-vlow",
               "Absent": "g-absent", "Not-applicable": "g-na"}
def grade_cell(prop):
    g = prop.get("grade")
    state = prop.get("evidence_state")
    if state == "not_assessed" or (g is None and state != "not_applicable"):
        return '<td class="g-unassessed"><span role="img" aria-label="Not yet assessed: a gap in the registry, not a finding about the literature">not assessed</span></td>'
    cls = GRADE_CLASS.get(g, "g-low")
    if g == "Not-applicable":
        return f'<td class="{cls}"><span role="img" aria-label="Not applicable: a category difference, not a gap">n/a</span></td>'
    if g == "Absent":
        return f'<td class="{cls}"><span role="img" aria-label="{esc(ABSENCE_LONG.get(prop.get("absence_type"), ABSENCE_LONG["population-general"]))}">Absent</span></td>'
    st = prop.get("status") or ""
    mark = {"contested": " *", "thin": " ~"}.get(st, "")
    due = ' <span class="due" title="citation added since the grade was last confirmed; review due">&#9679;</span>' if prop.get("review_due") else ""
    return f'<td class="{cls}"><span aria-label="grade {esc(g)}, status {esc(st)}">{esc(g)}{mark}</span>{due}</td>'

def grade_chip(prop):
    g = prop.get("grade"); cls = GRADE_CLASS.get(g, "g-low")
    if prop.get("evidence_state") == "not_assessed" or g is None:
        return '<span class="grade g-unassessed">Not yet assessed</span>'
    label = {"Not-applicable": "Not applicable (category difference)",
             "Absent": "Absent (" + ABSENCE_SHORT.get(prop.get("absence_type"), "none found in a web search that was not systematic") + ")"}.get(g, g)
    return f'<span class="grade {cls}">{esc(label)}</span>'

def status_chip(st):
    if not st: return ""
    cls = {"well-established": "st-well", "contested": "st-contested", "thin": "st-thin", "untested": "st-untested"}.get(st, "st-thin")
    return f'<span class="stat {cls}">{esc(st)}</span>'

def ef_chip(ef):
    return f'<span class="ef">evidence form: {esc(ef)}</span>' if ef else ""

# Absence types (schema 0.6 R4, unchanged at 0.7): every Absent or Not-applicable cell says why nothing is graded. Two values from 0.6:
# evidence that exists only in other populations is graded indirect, never recorded as Absent.
ABSENCE_SHORT = {"population-general": "none found in a web search that was not systematic",
                 "category-error": "the property does not apply to this construct"}
ABSENCE_LONG = {"population-general": "Absent: none found in a web search that was not systematic",
                "category-error": "Absent: the property does not apply to this construct"}

def ind_head(ind):
    """Three-value indirectness flag (rubric 1.2 onward): direct / general / indirect, or None."""
    low = str(ind or "").strip().lower()
    for h in ("indirect", "direct", "general"):
        if low.startswith(h): return h
    return None

def ind_chip(ind, basis=None):
    if not ind: return ""
    t = str(ind).strip()
    head = ind_head(t)
    note = t[len(head):].lstrip(";, ") if head else t
    out = f'<span class="ind ind-{head or "note"}">{esc(head or "indirectness")}</span>'
    if note: out += f' <span class="indnote">{esc(note)}</span>'
    if basis:
        out += ' <span class="indnote">(flag basis: ' + esc("; ".join(basis) if isinstance(basis, list) else str(basis)) + ')</span>'
    return out

CSS = """
:root{--ink:#101418;--body:#33393f;--muted:#5c646c;--line:#e3e6e9;--accent:#0b6e5f;--accent-soft:#e6f2f0;--paper:#ffffff;--wash:#f6f7f8;--mono:'IBM Plex Mono',monospace;--amber:#8a6d1f;--amber-soft:#f4f0e6;--red:#8a2b2b;--red-soft:#f6ecec}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Inter',system-ui,sans-serif;color:var(--body);background:var(--paper);line-height:1.7;font-size:16.5px}
.wrap{max-width:880px;margin:0 auto;padding:0 24px 30px}
a{color:var(--accent);text-decoration:underline;text-underline-offset:3px}
a:hover{color:var(--ink)}
h1,h2,h3{color:var(--ink);line-height:1.25}
h1{font-size:clamp(26px,4.5vw,38px);font-weight:700;letter-spacing:-0.02em;margin:8px 0 10px}
h2{font-size:21px;font-weight:700;margin:36px 0 12px}
h3{font-size:16px;font-weight:600;margin:20px 0 6px}
p,li{margin:12px 0}ul,ol{padding-left:20px;max-width:760px}
.lede{font-size:18.5px;color:var(--body);margin:8px 0 18px;max-width:760px}
.meta{font-family:var(--mono);font-size:12.5px;color:var(--muted);overflow-wrap:anywhere}
a{overflow-wrap:anywhere}
p,li,td,.findings,.licok,.licbad,.callout{overflow-wrap:anywhere}
.status-chip{display:inline-flex;gap:8px;font-family:var(--mono);font-size:12.5px;color:var(--accent);background:var(--accent-soft);padding:5px 12px;border-radius:4px;margin-bottom:16px}
.callout{background:var(--wash);border-left:4px solid var(--accent);padding:14px 18px;margin:16px 0;max-width:780px}
.caveat{background:var(--amber-soft);border-left:4px solid var(--amber);padding:14px 18px;margin:16px 0;max-width:780px}
.caveat b{color:var(--amber)}
.licbad{background:var(--amber-soft);border-left:4px solid var(--amber);padding:12px 16px;margin:12px 0;max-width:780px;font-size:14.5px}
.licok{background:var(--accent-soft);border-left:4px solid var(--accent);padding:12px 16px;margin:12px 0;max-width:780px;font-size:14.5px}
.grade{display:inline-block;font-family:var(--mono);font-size:12px;font-weight:600;border-radius:4px;padding:2px 9px;vertical-align:middle}
.g-high{background:#dff0e9;color:#0b5c46}.g-mod{background:#e6efdb;color:#4a6318}
.g-low{background:#f4f0e6;color:#8a6d1f}.g-vlow{background:#f6ecec;color:#8a2b2b}
.g-absent{background:#f0e6e6;color:#7a1f1f}.g-na{background:#eef0f2;color:#5c646c}
.g-unassessed{background:#ffffff;color:#8a93a0;border:1px dashed #b8c0c8}
td.g-unassessed{background:repeating-linear-gradient(45deg,#fafbfc,#fafbfc 4px,#f0f2f4 4px,#f0f2f4 8px);color:#8a93a0;font-style:italic}
.due{color:var(--amber);font-size:9px;vertical-align:middle}
.cellmeta{font-family:var(--mono);font-size:11px;color:var(--muted);margin:2px 0 6px}
.cellmeta .rd{color:var(--amber);font-weight:600}
.freeze{background:#fbf7ea;border:1px solid #e6d9a8;border-radius:8px;padding:12px 16px;margin:14px 0 18px;font-size:14px;max-width:820px}
.freeze b{color:var(--amber)}
.verdict{border:2px solid var(--ink);border-radius:10px;padding:18px 22px;margin:18px 0 26px;max-width:820px;background:var(--paper)}
.verdict h2{margin:0 0 8px;font-size:17px;text-transform:uppercase;letter-spacing:.06em}
.verdict p{margin:8px 0;font-size:16px;color:var(--ink)}
.verdict .facts,.si .facts{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0 6px}
.verdict .chip,.si .chip{font-family:var(--mono);font-size:11.5px;background:var(--wash);border:1px solid var(--line);border-radius:4px;padding:3px 8px}
.verdict .chip.c-high,.si .chip.c-high{background:#dff0e9;color:#0b5c46}.verdict .chip.c-mod,.si .chip.c-mod{background:#e6efdb;color:#4a6318}
.verdict .chip.c-low,.si .chip.c-low{background:#f4f0e6;color:#8a6d1f}.verdict .chip.c-vlow,.si .chip.c-vlow{background:#f6ecec;color:#8a2b2b}
.verdict .chip.c-absent,.si .chip.c-absent{background:#f0e6e6;color:#7a1f1f}.verdict .chip.c-na,.si .chip.c-na{color:#8a93a0}
.verdict .chip.c-lic{background:var(--accent-soft);color:var(--accent)}
.si .facts{margin-top:4px}
.verdict .caveat-line{font-size:13.5px;color:var(--muted);margin-top:10px}
.licclass{display:inline-block;font-family:var(--mono);font-size:11.5px;border-radius:4px;padding:2px 8px;background:var(--paper);border:1px solid var(--line);margin-right:6px}
.rubric h2{margin-top:30px}.rubric table{border-collapse:collapse;width:100%;font-size:14px;margin:12px 0}
.rubric th,.rubric td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
.rubric th{background:var(--wash)}.rubric code{font-family:var(--mono);font-size:12.5px;background:var(--wash);padding:0 4px}
.rubric .tblwrap{overflow-x:auto}
.stat{display:inline-block;font-family:var(--mono);font-size:11px;border-radius:999px;padding:2px 9px;margin-left:6px;vertical-align:middle}
.st-well{background:var(--accent-soft);color:var(--accent)}
.st-contested{background:#7a1f1f;color:#ffffff;font-weight:700}
.st-thin{background:var(--amber-soft);color:var(--amber)}
.st-untested{background:#eef0f2;color:var(--muted)}
.ef{display:inline-block;font-family:var(--mono);font-size:11px;color:var(--muted);margin-left:8px}
.ind{display:inline-block;font-family:var(--mono);font-size:11px;border-radius:4px;padding:1px 7px;margin-left:6px}
.ind-direct{background:var(--accent-soft);color:var(--accent)}
.ind-indirect{background:var(--amber-soft);color:var(--amber)}
.ind-general{background:#e9eef6;color:#2f5480}
.purpose{max-width:760px;font-size:17px;border-left:3px solid var(--accent);padding:4px 0 4px 16px;margin:6px 0 18px}
.rels{max-width:800px}.rels li{margin:8px 0}.relnote{color:var(--muted);font-size:14.5px}
.filter{margin:6px 0 0}.filterlabel{font-family:var(--mono);font-size:12.5px;color:var(--muted);margin-right:6px}
.filter>input{position:absolute;opacity:0;width:0;height:0}
.filter>label{display:inline-block;font-size:13px;padding:3px 10px;border:1px solid var(--line);border-radius:999px;margin:0 4px 6px 0;cursor:pointer;color:var(--body)}
.filter>input:checked+label{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);font-weight:600}
.filter>input:focus-visible+label{outline:2px solid var(--accent);outline-offset:2px}
#f-single:checked~.matrixwrap tbody tr:not(.n-single){display:none}
#f-short:checked~.matrixwrap tbody tr:not(.n-short){display:none}
#f-long:checked~.matrixwrap tbody tr:not(.n-long){display:none}
#f-set:checked~.matrixwrap tbody tr:not(.n-set){display:none}
.si{border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:14px 0;max-width:820px}
.si h3{margin-top:0}
.ind-note{background:#eef0f2;color:var(--muted)}
.indnote{font-size:12.5px;color:var(--muted)}
.prop{border:1px solid var(--line);border-radius:8px;padding:14px 18px;margin:14px 0}
.prop h3{margin:2px 0 8px}
.prophead{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;margin:2px 0 8px}
.prophead h3{margin:0}
.prophead .stat,.prophead .ef{margin-left:0}
.answer{font-size:17px}
.findings{font-size:14.5px;max-width:780px}
.matrixwrap{overflow-x:auto;margin:18px 0;border:1px solid var(--line);border-radius:8px}
table.matrix{border-collapse:collapse;font-size:12.5px;min-width:980px;width:100%}
table.matrix th{position:sticky;top:0;background:var(--wash);text-align:left;padding:8px 9px;border-bottom:2px solid var(--ink);font-size:11.5px;color:var(--ink)}
table.matrix td{padding:7px 9px;border-bottom:1px solid var(--line);vertical-align:top;white-space:nowrap;font-family:var(--mono);font-size:11.5px}
table.matrix td:first-child{position:sticky;left:0;background:var(--paper);white-space:normal;min-width:170px;font-family:'Inter',sans-serif;font-size:13px}
table.matrix th:first-child{position:sticky;left:0;z-index:2;background:var(--wash)}
td.g-high{background:#dff0e9;color:#0b5c46}td.g-mod{background:#e6efdb;color:#4a6318}
td.g-low{background:#f4f0e6;color:#8a6d1f}td.g-vlow{background:#f6ecec;color:#8a2b2b}
td.g-absent{background:#f0e6e6;color:#7a1f1f;font-weight:600}
td.g-na{background:#eef0f2;color:#8a93a0;font-style:italic}
.legend{font-size:12.5px;color:var(--muted);max-width:820px;margin:10px 0}
.trwrap{overflow-x:auto;margin:10px 0;max-width:780px}
table.tr{border-collapse:collapse;width:100%;font-size:13px;min-width:520px}
table.tr th{text-align:left;padding:7px 9px;border-bottom:2px solid var(--ink);font-size:11.5px;color:var(--ink)}
table.tr td{padding:7px 9px;border-bottom:1px solid var(--line);vertical-align:top}
.refs{font-size:13px;color:var(--muted);max-width:800px}
.refs li{margin:6px 0}
.idgrid{font-size:14px;max-width:780px}
.idgrid b{color:var(--ink)}
header.owhs{border-bottom:1px solid var(--line);padding:18px 0}
.navbar{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;max-width:1160px;margin:0 auto;padding:0 24px}
.mark{font-weight:700;font-size:18px;color:var(--ink);text-decoration:none;display:flex;align-items:center;gap:10px}
.mark .dot{width:12px;height:12px;border-radius:50%;background:var(--accent);display:inline-block}
.nav-links{display:flex;gap:20px;font-size:15px;flex-wrap:wrap}
.nav-links a{text-decoration:none;color:var(--body)}
.nav-links a:hover{color:var(--accent)}
.nav-links a.here{color:var(--accent);font-weight:600}
article{padding:40px 0 20px}
footer.owhs{border-top:1px solid var(--line);padding:28px 0 52px;font-size:14px;color:var(--muted)}
footer.owhs p{max-width:800px}
.subnav{border-bottom:1px solid var(--line);background:var(--wash)}
.subnav .wrap{padding:9px 24px;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
.subnav a{color:var(--muted);text-decoration:none}
.subnav a:hover,.subnav a.here{color:var(--accent);font-weight:600}
.banklink{background:var(--accent-soft);border-radius:6px;padding:10px 14px;font-size:14px;max-width:780px;margin:12px 0}
@media (max-width:640px){ body{font-size:15.5px} .wrap{padding:0 16px 24px} }
"""

def page(title, body, desc="", here="", wide=False, css_extra=""):
    """One registry page. wide=True gives the evidence library's wider column (index and record pages); every registry page loads the
    small evidence-library script (/assets/evidence.js, deferred), which only adds to what the page already does without it."""
    def lk(href, label, key):
        cls = ' class="here"' if key == here else ''
        return f'<a href="{href}"{cls}>{label}</a>'
    sub = "".join([lk("index.html", "Overview", "index"),
                   lk("how-to-read.html", "How to read a record", "how"),
                   lk("single-items.html", "Single questions", "single"),
                   lk("admission.html", "How one gets in", "admission"),
                   lk("rubric.html", "Grading rules", "rubric"),
                   lk("corrections.html", "Corrections", "corrections"),
                   lk("downloads.html", "Downloads", "downloads")])
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex, nofollow">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>{CSS}{css_extra}</style>
<script src="/assets/evidence.js" defer></script>
</head>
<body>
<header class="owhs"><div class="navbar">
  <a class="mark" href="../index.html"><span class="dot"></span>OWHS</a>
  <nav class="nav-links">
    <a href="../index.html">Home</a>
    <a href="../why.html">The case</a>
    <a href="../how-it-works.html">How it works</a>
    <a href="../standard.html">Inside the standard</a>
    <a href="../question-bank/index.html">Question bank</a>
    <a href="index.html" class="here">Instrument registry</a>
    <a href="../methods.html">How we grade</a>
    <a href="../governance.html">Governance</a>
    <a href="../review.html">Open review</a>
    <a href="../changelog.html">Changelog</a>
    <a href="../search.html">Search</a>
  </nav>
</div></header>
<div class="subnav reg-subnav"><div class="wrap">{sub}</div></div>
<article><div class="wrap{' wide' if wide else ''}">
{body}
</div></article>
<footer class="owhs"><div class="wrap">
  <p>OWHS Instrument Registry, dataset version {esc(D['version'])} (schema {esc(D.get('schema_version',''))}), generated {esc(REVIEW_DATE)};
  grades last confirmed {esc(CONFIRMED)} under <a href="rubric.html">rubric v{esc(D.get('rubric', {}).get('version', ''))}</a>. A resource maintained under the
  Open Workplace Health Standard, distinct from the normative specification. Grades are editorial assessments of published
  evidence for a working-adult audience in any country; they are not part of the standard and change through the registry's public
  corrections process, not by RFC. Grades are single-rater and {esc(FROZEN_PHRASE)} until independent raters join
  (see <a href="how-to-read.html#raters">who graded this</a>).</p>
  <p>Registry text CC BY 4.0 &middot; dataset structure Apache 2.0 &middot; no instrument item text is reproduced anywhere in this
  registry. See <a href="how-to-read.html">how to read this registry</a>. Stewarded by
  <a href="https://www.alltoogether.com">Alltoogether</a> · early open specification.</p>
</div></footer>
</body></html>
"""

def drafting_cleanup(text):
    """Presentation-level removal of research-log references from licence and findings prose on record pages. The rule
    numbers point at research prompts that are not published, so the pages drop them; the dataset stays verbatim."""
    t = str(text)
    t = re.sub(r"Per schema rule 7, (\w)", lambda m: m.group(1).upper(), t)
    t = t.replace(" under rule 7", "")
    t = t.replace(" (schema v0.2 rule 4)", "")
    t = t.replace(" from the founder's session", "")
    return t

def licence_display(text):
    """Presentation-level cleanup of licence prose for public pages.

    The dataset's licence_status fields were written as research-session notes
    (first-person voice, 'this session', bracketed [Previously: ...] history).
    The dataset stays verbatim; the page rewrites session-log phrasing to a
    neutral registry voice and drops the inline history (the corrections and
    verifications log is the public home for history).
    """
    t = drafting_cleanup(text)
    t = re.sub(r"\s*\[Previously:.*?\]", "", t, flags=re.S)
    t = t.replace("I was unable to reach a primary steward licence page this session.",
                  "a primary steward licence page could not be reached at the last verification attempt.")
    t = t.replace("could NOT be read this session", "could not be read at the last verification attempt")
    t = t.replace("Not verified this session.", "Not yet verified against the steward's current distribution terms.")
    t = t.replace("Not confirmed this session", "Not yet confirmed against the steward's current distribution terms")
    t = t.replace("Rule 7 requires", "The registry's licence-currency rule requires")
    t = t.replace("this session", "at the last verification attempt")
    return t

def archived_links(ident):
    urls = ident.get("licence_page_archived_url") or []
    if not urls: return ""
    links = " &middot; ".join(f'<a href="{esc(u)}">archived copy {i+1}</a>' for i, u in enumerate(urls))
    return f'<br><span class="meta">Steward page as read, Internet Archive: {links}</span>'

def class_line(ident):
    cls = ident.get("licence_class")
    if not cls: return ""
    note = ident.get("licence_class_note", "")
    return (f'<span class="licclass">{esc(cls)}</span><b>{esc(LIC_LABEL.get(cls, cls))}</b> for employer or vendor use. '
            f'{md(note)}<br>')

def timed(text):
    """Wrap each ISO date in already-escaped text in a <time> element so the date is machine-readable."""
    return re.sub(r"(\d{4}-\d{2}-\d{2})", r'<time datetime="\1">\1</time>', text)

def licence_block(rec):
    ident = rec["identity"]
    lic = licence_display(ident.get("licence_status", ""))
    date = ident.get("licence_verified_date")
    src = drafting_cleanup(ident.get("licence_source", ""))
    unverified = str(lic).lower().startswith(("not verified", "not yet verified", "not yet confirmed")) or ident.get("licence_class") == "unverified"
    if unverified:
        # the bold label already states the position; drop a duplicate leading sentence
        lic = re.sub(r"^Not yet (verified|confirmed) against the steward's current distribution terms\.\s*", "", lic)
        # a date reads "attempted 2026-07-12"; a sentence needs a colon
        att_sep = " " if re.match(r"\d{4}-", str(date or "")) else ": "
        inner = (class_line(ident) + f'<b>Licence status: not yet verified against current steward terms.</b> {md(lic)}'
                 + (f'<br><span class="meta">Verification attempted{att_sep}{esc(date)}; steward source: {md(src)}</span>' if src else "")
                 + archived_links(ident))
        return f'<div class="licbad">{inner}</div>'
    inner = (class_line(ident) + f'<b>Licence status</b> (verified {timed(esc(date))}): {md(lic)}'
             + (f'<br><span class="meta">Source: {md(src)}</span>' if src else "")
             + archived_links(ident)
             + '<br><span class="meta">The registry records the licence class and the steward\'s page, never a price: fees change without notice and the archived page is the record of what was read.</span>')
    return f'<div class="licok">{inner}</div>'

def prop_block(rec, key, label):
    p = rec.get(key)
    if not isinstance(p, dict): return ""
    head = (f'<div class="prophead"><h3>{esc(label)}</h3>{grade_chip(p)}{status_chip(p.get("status"))}'
            f'{ef_chip(p.get("evidence_form"))}</div>')
    ind = f'<p style="margin:4px 0">{ind_chip(p.get("indirectness"), p.get("indirectness_basis"))}</p>' if p.get("indirectness") else ""
    if p.get("grade") in ("Absent", "Not-applicable") and p.get("absence_type"):
        ind += f'<p style="margin:4px 0"><span class="ind ind-note">absence type: {esc(p["absence_type"])}</span> <span class="indnote">{esc(ABSENCE_SHORT.get(p["absence_type"], ""))}</span></p>'
    if p.get("inherited_from"):
        src = BY_ID.get(p["inherited_from"])
        ind += (f'<p class="cellmeta">Grade and flag inherited from the parent record '
                f'<a href="{esc(p["inherited_from"])}.html">{esc(src["display_name"] if src else p["inherited_from"])}</a>; the evidence is the parent\'s.</p>')
    meta = []
    if p.get("evidence_state"): meta.append(f'state: {esc(p["evidence_state"])}')
    if p.get("rubric_version"): meta.append(f'rubric v{esc(p["rubric_version"])}')
    if p.get("as_of"): meta.append(f'literature as of {esc(p["as_of"])}')
    if p.get("grade_last_confirmed"): meta.append(f'grade confirmed {esc(p["grade_last_confirmed"])}')
    if p.get("review_due"): meta.append('<span class="rd">review due: a citation was added after the grade was last confirmed; the grade is unchanged until a rater confirms it</span>')
    for line in previous_lines(p):
        meta.append(line)
    ind += f'<p class="cellmeta">{" &middot; ".join(meta)}</p>' if meta else ""
    body = ""
    if key == "test_retest_reliability":
        f = p.get("findings")
        if isinstance(f, list) and f:
            rows = "".join(
                "<tr>" + "".join(f"<td>{md(x.get(c,''))}</td>" for c in
                                 ("coefficient", "coefficient_type", "interval", "sample_n", "population", "evidence_form"))
                + "</tr>" for x in f)
            body += ('<div class="trwrap"><table class="tr"><thead><tr><th>Coefficient</th><th>Type</th><th>Interval</th>'
                     '<th>Sample</th><th>Population</th><th>Evidence form</th></tr></thead><tbody>'
                     + rows + "</tbody></table></div>")
        if p.get("summary"):
            body += f'<p class="findings">{md(p["summary"])}</p>'
        elif isinstance(f, str) and f:
            body += f'<p class="findings">{md(f)}</p>'
    else:
        f = p.get("findings")
        if isinstance(f, str) and f:
            body += f'<p class="findings">{md(drafting_cleanup(f))}</p>'
        if p.get("summary"):
            body += f'<p class="findings">{md(p["summary"])}</p>'
    if p.get("subgrades"):
        subs = p["subgrades"]
        items = ""
        if isinstance(subs, list):
            for sgv in subs: items += f"<li>{md(sgv if isinstance(sgv, str) else json.dumps(sgv))}</li>"
        elif isinstance(subs, dict):
            for sk, sv in subs.items(): items += f"<li><b>{esc(sk)}:</b> {md(sv if isinstance(sv, str) else json.dumps(sv))}</li>"
        body += f'<p style="margin-bottom:2px"><b>Sub-grades (evidence differs by subgroup):</b></p><ul class="findings">{items}</ul>'
    if p.get("grade") == "High" and p.get("precondition_evidence"):
        tagged = any("population" in x for x in p["precondition_evidence"])   # population-sensitive property (rubric 1.6 section 3)
        rows = "".join("<tr>" + "".join(f"<td>{md(x.get(c, ''))}</td>" for c in ("citation", "n", "statistic"))
                       + (f'<td>{esc(x.get("population", ""))}</td>' if tagged else "")
                       + (f'<td style="white-space:nowrap"><a href="https://doi.org/{esc(x["doi"])}" target="_blank" rel="noopener">{esc(x["doi"])}</a></td>' if x.get("doi") else "<td></td>")
                       + "</tr>" for x in p["precondition_evidence"])
        body += ('<p style="margin-bottom:2px"><b>High precondition (rubric 1.6):</b> the cited studies that meet the High precondition, each with a sample size and a statistic of this property'
                 + ('; on this population-sensitive property at least one is working-adults or general.' if tagged else '.') + '</p>'
                 '<div class="trwrap"><table class="tr"><thead><tr><th>Study</th><th>Sample</th><th>Statistic</th>'
                 + ('<th>Population</th>' if tagged else '') + '<th>DOI</th></tr></thead><tbody>'
                 + rows + "</tbody></table></div>")
    if p.get("confidence_note"):   # legacy pilot-pass note (rubric 1.6 section 1): never the basis of a grade or a flag
        body += f'<p class="findings"><b>Confidence note (legacy, first pass; not the basis of the grade):</b> {md(p["confidence_note"])}</p>'
    return f'<div class="prop">{head}{ind}{body}</div>'

# Which correction moved a cell off a given rubric version (rubric 1.0 -> C-0004 at v0.4.0; rubric 1.1 -> C-0005 at v0.5.0; rubric 1.2 -> C-0006 at v0.6.0; rubric 1.3 -> C-0007 at v0.7.0; rubric 1.4 -> C-0008 at v0.8.0; rubric 1.5 -> C-0009 at v0.9.0).
CORRECTION_FOR_RUBRIC = {"1.0": "C-0004", "1.1": "C-0005", "1.2": "C-0006", "1.3": "C-0007", "1.4": "C-0008", "1.5": "C-0009"}
PREV_KEYS = ("grade", "status", "evidence_form", "evidence_state", "indirectness", "absence_type", "precondition_evidence")
def previous_lines(p):
    """One meta line per prior state of a cell, oldest last; each names what changed and the correction that changed it."""
    out, cur, prev = [], p, p.get("previous")
    while isinstance(prev, dict):
        diffs = []
        for k in PREV_KEYS:
            a, b = prev.get(k), cur.get(k)
            if k == "indirectness":
                a, b = ind_head(a) or ("unflagged" if a is None else "flagged"), ind_head(b) or ("unflagged" if b is None else "flagged")
            if k == "precondition_evidence":   # schema 0.7: the archived High evidence; shown as a count, the entries stay in the dataset
                a = None if a is None else f"{len(a)} entries"
                b = "none" if b is None else f"{len(b)} entries"
            if prev.get(k) is None and b is not None:
                continue   # a field the older schema did not carry, filled in: not a change of state
            if a != b:
                diffs.append(f'{k.replace("_", " ")} {esc(str(a))} &rarr; {esc(str(b))}')
        rv = str(prev.get("rubric_version", "1.0"))
        corr = CORRECTION_FOR_RUBRIC.get(rv, "a logged correction")
        out.append(f'under rubric v{esc(rv)}: ' + ("; ".join(diffs) if diffs else f'{esc(prev.get("grade"))}, no change of state')
                   + f' (re-read before first publication, correction {corr})')
        cur, prev = prev, prev.get("previous")
    return out

TYPE_PHRASE = {"multi-item-scale": "multi-item scale", "item-set": "item set whose items are separate records",
               "single-item": "single item"}
SHORT = {"structural_validity": "Structural validity", "convergent_discriminant_validity": "Convergent validity",
         "criterion_validity_reference_standard": "Criterion (reference standard)",
         "criterion_validity_organisational": "Criterion (organisational)", "internal_consistency": "Internal consistency",
         "test_retest_reliability": "Test-retest", "measurement_invariance": "Invariance", "responsiveness_mic": "Responsiveness"}
LOWER = {"structural_validity": "structural validity", "convergent_discriminant_validity": "convergent and discriminant validity",
         "criterion_validity_reference_standard": "criterion validity against a reference standard",
         "criterion_validity_organisational": "criterion validity against organisational outcomes (absence, turnover, performance)",
         "internal_consistency": "internal consistency", "test_retest_reliability": "test-retest reliability",
         "measurement_invariance": "measurement invariance", "responsiveness_mic": "responsiveness to change"}

def first_sentence(t, limit=260):
    t = re.split(r"(?<=[.;])\s", str(t or "").strip())[0].rstrip(".;")
    if len(t) > limit:
        t = t[:limit].rsplit(" ", 1)[0] + " ..."
    return t

def item_phrase(count):
    c = str(count or "").strip()
    m = re.match(r"^(\d+)\s*items?\b", c)
    if m: return f'{m.group(1)} item{"s" if m.group(1) != "1" else ""}'
    m = re.match(r"^(\d+)\s+([a-z]+)", c)
    if m: return f"{m.group(1)} {m.group(2)}"
    m = re.match(r"^(\d+)", c)
    if m: return f'{m.group(1)} item{"s" if m.group(1) != "1" else ""}'
    return ""

def join_list(items):
    items = list(items)
    if not items: return ""
    if len(items) == 1: return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]

def freeze_banner():
    if not RATER.get("grade_moves_frozen"): return ""
    return (f'<div class="freeze"><b>Who graded this.</b> Every grade in this registry was assigned by one rater employed by the steward '
            f'({RATER.get("raters_total", 1)} rater, {RATER.get("independent_raters", 0)} independent), with AI assistance in literature retrieval and drafting. '
            f'Grades and statuses are single-rater and <b>{esc(FROZEN_PHRASE)}</b>; they will not move until two named psychometric raters '
            f'who are not employees of the steward have joined. Until then, automated sweeps add citations and flag cells for review; corrections of fact '
            f'are made in public; no grade changes. <a href="how-to-read.html#raters">Why, and how to volunteer</a>.</div>')

# What a grade means, shown under the grade chips on every record: the rubric's own definition (section 2), in plain words.
GRADE_MEANING = ("A grade says how much confidence the published evidence gives that the property holds for working adults. "
                 "It does not describe the size of the result. A measure can show strong figures and still get a lower grade when "
                 "the studies are few or were not done with people at work.")

# ---------------------------------------------------------------------------------------------------------------------------------
# Evidence library layout (approved 15 December 2026): the answer first, the studies behind each grade on demand, every section linkable.
# Nothing below changes a grade or a word of the dataset; it decides only where the dataset's own text sits on the page.

# The eight properties in plain words, each with its technical name kept beside it as a tag, and a stable id for its section.
PLAIN = {"structural_validity": "The questions fit together as designed",
         "convergent_discriminant_validity": "Agrees with similar measures",
         "criterion_validity_reference_standard": "Matches a recognised reference",
         "criterion_validity_organisational": "Linked to absence, turnover or performance",
         "internal_consistency": "The questions agree with each other",
         "test_retest_reliability": "Gives the same result when repeated",
         "measurement_invariance": "Works the same way across groups",
         "responsiveness_mic": "Picks up real change"}
PROP_ID = {"structural_validity": "structural-validity", "convergent_discriminant_validity": "convergent-validity",
           "criterion_validity_reference_standard": "criterion-reference", "criterion_validity_organisational": "criterion-organisational",
           "internal_consistency": "internal-consistency", "test_retest_reliability": "test-retest",
           "measurement_invariance": "invariance", "responsiveness_mic": "responsiveness"}

# The licence hold list, its label and its line live in tools/site_data.py (LICENCE_HOLD), so every output that states a licence
# answer (these pages, their titles and descriptions, the structured data, llms.txt, llms-full.txt and the PDF) holds the same records.
LICENCE_HOLD, HOLD_LABEL, HOLD_LINE, on_hold = sd.LICENCE_HOLD, sd.HOLD_LABEL, sd.HOLD_LINE, sd.on_hold
# What the grid's "Free for employers?" column says for each licence class of a record that is not held.
EMPLOYER_USE = {"open": ("Yes", "Free to use."),
                "free-no-permission": ("Yes", "Free to use, no permission needed."),
                "free-non-commercial": ("Ask first", "Free for research. An employer needs the owner's permission."),
                "fee-bearing": ("Paid", "A licence is sold by the owner."),
                "no-formal-licence": ("Yes", "A general question. There is nothing to license.")}
USE_KEY = {"Yes": "yes", "Ask first": "ask", "Paid": "paid", HOLD_LABEL: "checking"}

def employer_use(rec):
    """(label, line) for the grid and the record's answer. A class with no label is refused unless the record is held."""
    if on_hold(rec):
        return HOLD_LABEL, HOLD_LINE
    cls = rec["identity"].get("licence_class")
    if cls not in EMPLOYER_USE:
        raise SystemExit(f"{rec['instrument_id']}: licence class {cls!r} has no employer-use label and the record is not on LICENCE_HOLD")
    label, line = EMPLOYER_USE[cls]
    if cls == "no-formal-licence" and rec["instrument_type"] != "single-item":
        line = sd.sentence_case(sd.LICENCE_ANSWER[cls]) + "."   # "A general question" is true only of a single question
    return label, line

LINK_SVG = ('<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round"><path d="M8.5 11.5a3.5 3.5 0 0 0 5 0l3-3a3.5 3.5 0 0 0-5-5l-1 1"/>'
            '<path d="M11.5 8.5a3.5 3.5 0 0 0-5 0l-3 3a3.5 3.5 0 0 0 5 5l1-1"/></svg>')

def heading(level, hid, inner, label, cls="hd"):
    """A heading with a stable id and a small link mark that copies the section's address."""
    return (f'<div class="{cls}"><h{level} id="{hid}">{inner}</h{level}>'
            f'<a class="anchor" href="#{hid}" aria-label="Copy a link to {html.escape(label)}">{LINK_SVG}</a></div>')

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
def long_date(iso):
    """'2026-09-01' as '<time datetime="2026-09-01">1 September 2026</time>'; anything that is not one ISO date is returned escaped."""
    s = str(iso or "")
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if not m:
        return esc(s)
    return f'<time datetime="{s}">{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}</time>'

# Sentence ends, found on the raw text so that the pieces join back to exactly the original. A full stop ends a sentence only
# outside brackets and links, after a word that is not a common abbreviation or an initial, and before a capital letter.
ABBREV = {"e.g", "i.e", "al", "cf", "vs", "approx", "fig", "figs", "no", "nos", "st", "dr", "mr", "ms", "mrs", "prof", "ca", "c",
          "p", "pp", "vol", "ed", "eds", "inc", "ltd", "co", "u.s", "u.k", "etc", "resp", "sd", "n"}
def sentence_spans(t):
    """Split t into sentences; ' '.join(result) == t whenever t has single spaces after its sentence ends."""
    t = str(t or "")
    out, start, depth, i = [], 0, 0, 0
    while i < len(t):
        ch = t[i]
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif ch in ".?!" and depth == 0 and i + 2 < len(t) and t[i + 1] == " ":
            nxt = t[i + 2]
            nxt2 = t[i + 3] if i + 3 < len(t) else ""
            starts = nxt.isupper() or (nxt in "'\"([" and nxt2.isupper())
            word = re.search(r"([A-Za-z.]+)$", t[start:i])
            w = word.group(1).lower() if word else ""
            initial = bool(re.search(r"(^|[\s(])[A-Z]$", t[start:i]))
            if starts and ch != "." or (starts and w not in ABBREV and not initial):
                out.append(t[start:i + 1])
                start = i + 2
                i += 2
                continue
        i += 1
    if start < len(t):
        out.append(t[start:])
    return out

def split_first(t):
    """(first sentence, the rest) of a text; the rest is '' for a one-sentence text."""
    parts = sentence_spans(t)
    return (parts[0], " ".join(parts[1:])) if parts else ("", "")

def paragraphs(t, limit=120):
    """A long paragraph broken at sentence ends into pieces of about limit words; no word changes."""
    parts, out, cur, n = sentence_spans(t), [], [], 0
    for s in parts:
        w = len(s.split())
        if cur and n + w > limit:
            out.append(" ".join(cur)); cur, n = [], 0
        cur.append(s); n += w
    if cur:
        out.append(" ".join(cur))
    return out

def norm_link(u):
    u = str(u or "").strip().lower()
    u = re.sub(r"^https?://(dx\.)?doi\.org/", "", u)
    return u.rstrip("/")

def ref_map(rec):
    """{normalised DOI or address: (anchor id, citation)} for a record's reference list; ids are stable, built from the citation key."""
    out, used = {}, set()
    for c in rec.get("citations") or []:
        base = re.sub(r"[^a-z0-9-]+", "-", str(c.get("key") or "").lower()).strip("-")
        if not base:
            first = re.split(r"[ ,]", str(c.get("authors") or "ref").strip())[0]
            base = re.sub(r"[^a-z0-9-]+", "-", (first + str(c.get("year") or "")).lower()).strip("-") or "ref"
        rid, k = "ref-" + base, 2
        while rid in used:
            rid = f"ref-{base}-{k}"; k += 1
        used.add(rid)
        c["_anchor"] = rid
        for link in (c.get("doi"), c.get("url")):
            if link and norm_link(link) not in out:
                out[norm_link(link)] = (rid, c)
    return out

MD_LINK = re.compile(r"\[([^\]]+)\]\((https?://(?:\([^()\s]*\)|[^()\s])+)\)")
def md_cite(s, refs):
    """md(), except that a link to a study in the record's own reference list points at that reference on the page (where its DOI is
    shown in full); any other link keeps its outside address."""
    s = esc(s)
    def sub(m):
        hit = refs.get(norm_link(html.unescape(m.group(2))))
        if hit:
            return f'<a class="cite" href="#{hit[0]}">{m.group(1)}</a>'
        return f'<a href="{m.group(2)}">{m.group(1)}</a>'
    return MD_LINK.sub(sub, s)

def cited_in(text, refs, acc):
    """Append (label, href) for each study cited in raw text, in order, once each."""
    for m in MD_LINK.finditer(str(text or "")):
        hit = refs.get(norm_link(m.group(2)))
        href = "#" + hit[0] if hit else m.group(2)
        if href not in [h for _, h in acc]:
            acc.append((m.group(1), href))

TERM_WORDS = ("well-established", "contested", "thin", "untested", "direct", "general", "indirect",
              "canonical", "derivative", "parent", "mixed", "population-general", "category-error")

def term(word, kind="term"):
    """A status word linked to its meaning on How to read a record."""
    w = str(word)
    if w not in TERM_WORDS:
        return f'<span class="{kind}">{esc(w)}</span>'
    return f'<a class="{kind}" href="how-to-read.html#term-{re.sub(r"[^a-z0-9]+", "-", w.lower()).strip("-")}">{esc(w)}</a>'

MARKS = [("contested", "*", "contested: credible published disagreement"),
         ("thin", "~", "thin: few studies, small samples, or narrow settings"),
         ("due", "&#9679;", "a sweep added a citation after the grade was last confirmed (review due, grade unchanged)")]

def tile(p, short=False):
    """A grade as a tile: the word, the marks, and their meaning for a screen reader."""
    g = p.get("grade"); state = p.get("evidence_state")
    if state == "not_assessed" or (g is None and state != "not_applicable"):
        return '<span class="g g-unassessed"><span class="g-word">Not yet assessed</span></span>'
    if g == "Not-applicable":
        return '<span class="g g-na"><span class="g-word">Does not apply</span></span>'
    if g == "Absent" and p.get("absence_type") == "category-error":
        # The property has no target for this construct (no reference standard exists): it shows as Does not apply, like a type
        # error. The grade the dataset records stays in the screen-reader text here and in the property's opened section.
        return ('<span class="g g-na"><span class="g-word">Does not apply</span><span class="visually-hidden"> (recorded grade: Absent, '
                + esc(ABSENCE_SHORT["category-error"]) + ')</span></span>')
    if g == "Absent":
        return ('<span class="g g-abs"><span class="g-word">Absent</span><span class="visually-hidden">: '
                + esc(ABSENCE_SHORT.get(p.get("absence_type"), ABSENCE_SHORT["population-general"])) + '</span></span>')
    cls = GRADE_CLASS.get(g, "g-low")
    out = f'<span class="g {cls}"><span class="g-word">{esc(g)}</span>'
    st = p.get("status")
    for key, sym, meaning in MARKS:
        if (key == "due" and p.get("review_due")) or (key != "due" and st == key):
            out += f'<span class="mk" aria-hidden="true">{sym}</span><span class="visually-hidden"> ({meaning})</span>'
    return out + '</span>'

def marks_used(props):
    used = []
    for key, sym, meaning in MARKS:
        if any((key == "due" and p.get("review_due")) or (key != "due" and p.get("status") == key and p.get("grade") not in ("Absent", "Not-applicable", None))
               for p in props):
            used.append((sym, meaning))
    return used

def verdict_summary(rec):
    """The generated plain-English summary of the record's grades (the 'In plain English' box before this layout), and its caveat."""
    cols = [(k, rec[k]) for k, _ in MATRIX_COLS if isinstance(rec.get(k), dict)]
    def of(grade): return [LOWER[k] for k, p in cols if p.get("grade") == grade]
    high, mod, low, vlow = of("High"), of("Moderate"), of("Low"), of("Very low")
    contested = [LOWER[k] for k, p in cols if p.get("status") == "contested"]
    graded = [(k, p) for k, p in cols if p.get("grade") in ("High", "Moderate", "Low", "Very low")]
    indirect = [k for k, p in graded if ind_head(p.get("indirectness")) == "indirect"]
    general = [k for k, p in graded if ind_head(p.get("indirectness")) == "general"]
    absent_pg = [LOWER[k] for k, p in cols if p.get("grade") == "Absent" and p.get("absence_type") in (None, "population-general")]
    absent_ce = [LOWER[k] for k, p in cols if p.get("grade") == "Absent" and p.get("absence_type") == "category-error"]
    parts = []
    if high: parts.append(f'The published evidence is strongest for {join_list(high)}')
    if mod: parts.append(('moderate' if high else 'The published evidence is moderate') + f' for {join_list(mod)}')
    if low or vlow:
        parts.append(('limited' if (high or mod) else 'The published evidence is limited') + f' for {join_list(low + vlow)}')
    p2 = "; ".join(parts) + "." if parts else "No property of this record has yet been graded on located evidence."
    if absent_pg:
        p2 += f' We found no published evidence for {join_list(absent_pg)}. The web search was not systematic, so there may be studies we missed. Unless one turns up, this questionnaire has no evidence for {"that property" if len(absent_pg) == 1 else "those properties"}.'
    if absent_ce:
        p2 += f' {join_list(absent_ce)[0].upper() + join_list(absent_ce)[1:]} {"does" if len(absent_ce) == 1 else "do"} not apply here, because there is no reference standard for what this measures.'
    if contested:
        p2 += f' Published studies disagree about {join_list(contested)}.'
    if graded and indirect:
        n = len(indirect); m = len(graded)
        head = ("The one graded property rests" if m == 1 else f"All {m} graded properties rest" if n == m else f"{n} of the {m} graded properties rest")
        p2 += f' {head} on evidence from clinical, student or other non-working samples. Where it matters who was studied, that evidence cannot earn a High grade. Each cell below gives the reason.'
    if graded and general:
        n = len(general); m = len(graded)
        p2 += (f' {"The one graded property rests" if m == 1 else ("All " + str(m) + " graded properties rest") if n == m else (str(n) + " of the " + str(m) + " graded properties rest")}'
               ' on samples of adults in general, not of working adults. The flag on each cell says so.')
    return (f'<div class="verdict"><p>{p2}</p>'
            '<p class="caveat-line">These grades are about the published evidence for this questionnaire only. Don\'t compare them with the grades '
            'of another one, and don\'t read them as a recommendation. Whether it suits your own staff is for you to judge. '
            'This summary is generated from the record\'s data.</p></div>')

def sweep_pages():
    """(page file name, page name, visible text) for each sweep report in the site copy being built."""
    out = []
    for f in sorted((SITE_ROOT / "sweeps").glob("*.html")):
        raw = f.read_text(encoding="utf-8")
        m = re.search(r"<title>(.*?)</title>", raw, re.S)
        text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", raw, flags=re.S)))
        out.append((f.name, " ".join(m.group(1).split()).split(" | ")[0].split(" \u00b7 ")[0] if m else f.stem, text))
    return out

COMMON_KEYS = (("evidence_state", "state: {}"), ("rubric_version", "rubric v{}"), ("as_of", "literature as of {}"),
               ("grade_last_confirmed", "grade confirmed {}"))

def common_values(props):
    """The value most properties of a record share for each field that every property used to repeat; said once, in About this record."""
    out = {}
    for k, _ in COMMON_KEYS:
        vals = [str(p.get(k)) for p in props if p.get(k)]
        if vals:
            out[k] = max(sorted(set(vals)), key=vals.count)
    return out

# What a property says with its section closed: only the record's own sentences, whole and in order. The first sentence, and the
# second as well when it turns or qualifies the first (it starts with However, But, Yet or Although, or contains "however", "more
# contested", "more nuanced" or "is contested"). SUMMARY_LENGTH names the cells where that rule still misleads, each read in place
# (review of 15 December 2026), with the number of leading sentences to show, never more than four. A name that does not match a
# record and one of its properties stops the build (check_summary_length).
TURN_START = re.compile(r"^(However|But|Yet|Although)\b")
TURN_WORDS = ("however", "more contested", "more nuanced", "is contested")
SUMMARY_LENGTH = {
    ("wemwbs", "structural-validity"): 2,          # single factor, then "more nuanced under stricter modelling"
    ("wemwbs", "criterion-reference"): 2,          # no reference standard, then what the Low grade rests on
    ("gad-7", "structural-validity"): 4,           # the competing two-factor structure is the fourth sentence
    ("olbi", "structural-validity"): 2,            # "However, the separability of the two factors is contested"
    ("uwes-9", "convergent-validity"): 2,          # "Discriminant validity is more contested."
    ("mbi", "structural-validity"): 3,             # the bifactor reanalysis is the third sentence
    ("mbi", "responsiveness"): 2,                  # no minimal important change located
    ("tis-6", "structural-validity"): 3,           # "not universal across languages, however" is the third sentence
    ("single-fatigue", "responsiveness"): 2,       # no formal responsiveness study located
    ("k10", "criterion-reference"): 2,             # the first sentence alone names no evidence
    ("eurofound-ewcs", "criterion-reference"): 3,  # no standard for the job-quality sets; the grade rests on the embedded WHO-5
    ("copsoq-iii", "test-retest"): 3,              # "essentially Absent", then the parent-form studies the Low grade rests on
    ("single-stress", "convergent-validity"): 2,   # "The best-evidenced property." names no evidence
    ("single-stress", "criterion-organisational"): 2,  # "Present and, for one hard outcome, prospective." names no study
}

def summary_count(rid, pid, parts):
    if (rid, pid) in SUMMARY_LENGTH:
        return SUMMARY_LENGTH[(rid, pid)]
    if len(parts) > 1 and (TURN_START.match(parts[1]) or any(w in parts[1].lower() for w in TURN_WORDS)):
        return 2
    return 1

def check_summary_length():
    pid_key = {v: k for k, v in PROP_ID.items()}
    bad = []
    for (rid, pid), n in SUMMARY_LENGTH.items():
        key = pid_key.get(pid)
        if rid not in BY_ID or key is None or not isinstance(BY_ID[rid].get(key), dict):
            bad.append(f"{rid} / {pid}: no such record and property")
        elif not 1 <= n <= 4:
            bad.append(f"{rid} / {pid}: {n} sentences (one to four)")
    if bad:
        raise SystemExit("SUMMARY_LENGTH names cells that do not exist:\n  " + "\n  ".join(bad))

def authors_text(c):
    """A citation's authors as plain text: character references held in the dataset (such as &#xe4;) decoded, so esc() escapes once."""
    return html.unescape(str(c.get("authors") or ""))

def short_study(c):
    """A short study name from a citation: the first author's surname, '& surname' for two authors or 'et al' for more, and the year.
    Authors are split on ';' as well as ','; trailing initials are dropped."""
    names = [a.strip() for a in re.split(r"[;,]", authors_text(c)) if a.strip()]
    etal = any(re.search(r"\bet al\.?$", a) for a in names)
    names = [re.sub(r"\s*\bet al\.?$", "", a).strip() for a in names]
    names = [n for n in names if n]
    def surname(a):
        tokens = a.split()
        while len(tokens) > 1 and tokens[-1].replace(".", "").replace("-", "").isupper() and len(tokens[-1].replace(".", "")) <= 4:
            tokens.pop()
        return " ".join(tokens)
    if not names:
        return str(c.get("year", ""))
    if len(names) == 1 and not etal:
        lead = surname(names[0])
    elif len(names) == 2 and not etal:
        lead = f"{surname(names[0])} & {surname(names[1])}"
    else:
        lead = f"{surname(names[0])} et al"
    return f"{lead} {c.get('year', '')}".strip()

def prop_section(rec, key, label, refs, common, plain=None, pid=None, graded=True):
    """One property: an always-visible row (plain name, technical tag, grade, the first sentence of its text, the studies behind it)
    and a closed section with everything else the record holds for it. Nothing is said twice and nothing is dropped."""
    p = rec.get(key)
    if not isinstance(p, dict):
        return ""
    plain = plain or PLAIN.get(key, label); pid = pid or PROP_ID.get(key, key.replace("_", "-"))
    inner_head = f'<span class="pn">{esc(plain)}</span>' + (f' <span class="tag">{esc(label)}</span>' if label != plain else "")
    # The text, in the order the record page has always shown it.
    if key == "test_retest_reliability":
        f = p.get("findings")
        texts = [p["summary"]] if p.get("summary") else ([f] if isinstance(f, str) and f else [])
    elif key in ("populations_languages_norms",):
        texts = [p.get("findings") or p.get("summary")] if (p.get("findings") or p.get("summary")) else []
    else:
        f = p.get("findings")
        texts = ([drafting_cleanup(f)] if isinstance(f, str) and f else []) + ([p["summary"]] if p.get("summary") else [])
    first, rest_texts = "", []
    if texts:
        parts = sentence_spans(texts[0])
        n = summary_count(rec["instrument_id"], pid, parts)
        first, rest = " ".join(parts[:n]), " ".join(parts[n:])
        rest_texts = ([rest] if rest else []) + texts[1:]
    # Studies behind the grade: the High precondition studies where the cell has them, otherwise every study its text cites.
    studies = []
    if p.get("grade") == "High" and p.get("precondition_evidence"):
        for x in p["precondition_evidence"]:
            hit = refs.get(norm_link(x.get("doi"))) if x.get("doi") else None
            href = "#" + hit[0] if hit else (f'https://doi.org/{x["doi"]}' if x.get("doi") else "")
            if href and href not in [h for _, h in studies]:
                studies.append((esc(x.get("citation", "")), href))
    else:
        for t in texts:
            cited_in(t, refs, studies)
        if key == "test_retest_reliability" and isinstance(p.get("findings"), list):
            for x in p["findings"]:
                c = next((c for c in rec.get("citations") or [] if c.get("key") and c.get("key") == x.get("citation_key")), None)
                if c and "#" + c["_anchor"] not in [h for _, h in studies]:
                    studies.append((esc(short_study(c)), "#" + c["_anchor"]))
    # Why the grade is what it is, on the closed row: an indirect or general flag with its basis, the sub-grades in one line, the
    # parent the grade is inherited from, and a review-due note. The verdict's "stated on each cell below" rests on this.
    notes, body = [], []
    if p.get("indirectness"):
        ind = str(p["indirectness"]).strip(); head = ind_head(ind)
        note = ind[len(head):].lstrip(";, ") if head else ind
        basis = p.get("indirectness_basis")
        basis = "; ".join(basis) if isinstance(basis, list) else str(basis or "")
        if head in ("indirect", "general"):
            notes.append(f'<p class="row-note"><a class="flag-word" href="how-to-read.html#term-{head}">{head.capitalize()} evidence</a>'
                         + (f': {esc(note)}' if note else "") + (f' (flag basis: {esc(basis)})' if basis else "") + '</p>')
        else:
            line = (term(head, "flag-word") if head else '<span class="flag-word">indirectness</span>') + (f' {esc(note)}' if note else "")
            body.append(f'<p class="flag">{line}' + (f' (flag basis: {esc(basis)})' if basis else "") + '</p>')
    subs = p.get("subgrades")
    sub_pairs = [(x.get("subgroup"), x.get("grade")) for x in subs if isinstance(x, dict) and x.get("subgroup") and x.get("grade")] if isinstance(subs, list) else []
    if sub_pairs:
        notes.append('<p class="row-note"><b>Sub-grades:</b> ' + "; ".join(f'{esc(sd.sentence_case(str(s)))}: {esc(g)}' for s, g in sub_pairs) + '.</p>')
    if p.get("inherited_from"):
        src = BY_ID.get(p["inherited_from"])
        notes.append(f'<p class="row-note">Grade and flag inherited from the parent record '
                     f'<a href="{esc(p["inherited_from"])}.html">{esc(src["display_name"] if src else p["inherited_from"])}</a>; the evidence is the parent\'s.</p>')
    if p.get("review_due"):
        notes.append('<p class="row-note rd"><b>Review due:</b> a citation was added after the grade was last confirmed; the grade is unchanged until a rater confirms it.</p>')
    row = f'<div class="prop-head">{heading(3, pid, inner_head, plain, "hd prop-hd")}'
    if graded:
        row += f'<div class="prop-grade">{tile(p)}</div>'
    if first:
        row += f'<p class="prop-sum">{md_cite(first, refs)}</p>'
    row += "".join(notes)
    if studies:
        lis = "".join(f'<li><a class="cite" href="{h}">{lbl}</a></li>' for lbl, h in studies)
        row += f'<div class="cites"><span class="cites-label" id="cl-{pid}">Studies:</span> <ul aria-labelledby="cl-{pid}">{lis}</ul></div>'
    row += '</div>'
    # The closed part
    if p.get("grade") in ("Absent", "Not-applicable") and p.get("absence_type"):
        rec_grade = "Recorded grade: Absent. " if p.get("grade") == "Absent" and p["absence_type"] == "category-error" else ""
        body.append(f'<p class="flag">{rec_grade}<span class="flag-word">absence type: {term(p["absence_type"])}</span> {esc(ABSENCE_SHORT.get(p["absence_type"], ""))}</p>')
    meta = []
    if p.get("status"): meta.append(term(p["status"]))
    if p.get("evidence_form"): meta.append(f'evidence form: {term(p["evidence_form"])}')
    for k, fmt in COMMON_KEYS:   # said once in About this record; kept here only where this property differs
        if p.get(k) and str(p.get(k)) != common.get(k):
            meta.append(esc(fmt.format(p[k])))
    meta += previous_lines(p)
    if meta:
        body.append(f'<p class="meta">{" &middot; ".join(meta)}</p>')
    if key == "test_retest_reliability" and isinstance(p.get("findings"), list) and p["findings"]:
        rows = "".join("<tr>" + "".join(f"<td>{md_cite(x.get(c, ''), refs)}</td>" for c in
                                         ("coefficient", "coefficient_type", "interval", "sample_n", "population", "evidence_form")) + "</tr>"
                       for x in p["findings"])
        body.append(table_box(f"Retest coefficients: {plain}",
                              '<table class="studies"><thead><tr><th scope="col">Coefficient</th><th scope="col">Type</th><th scope="col">Interval</th>'
                              '<th scope="col">Sample</th><th scope="col">Population</th><th scope="col">Evidence form</th></tr></thead><tbody>' + rows + "</tbody></table>"))
    for t in rest_texts:
        for para in paragraphs(t):
            body.append(f'<p>{md_cite(para, refs)}</p>')
    if subs:
        items = ""
        if isinstance(subs, list):
            for sgv in subs:
                if isinstance(sgv, dict) and (sgv.get("subgroup"), sgv.get("grade")) in sub_pairs:
                    # the subgroup and its grade are on the closed row; its note, and anything else the entry holds, are here
                    rest = {k: v for k, v in sgv.items() if k not in ("subgroup", "grade", "note")}
                    if sgv.get("note") or rest:
                        items += (f'<li><b>{esc(sd.sentence_case(str(sgv["subgroup"])))}:</b> {md_cite(sgv.get("note", ""), refs)}'
                                  + (f' {md_cite(json.dumps(rest), refs)}' if rest else "") + '</li>')
                else:
                    items += f"<li>{md_cite(sgv if isinstance(sgv, str) else json.dumps(sgv), refs)}</li>"
        elif isinstance(subs, dict):
            for sk, sv in subs.items(): items += f"<li><b>{esc(sk)}:</b> {md_cite(sv if isinstance(sv, str) else json.dumps(sv), refs)}</li>"
        if items:
            body.append(f'<p class="tbl-intro"><b>Sub-grades (evidence differs by subgroup):</b></p><ul class="subgrades">{items}</ul>')
    if p.get("grade") == "High" and p.get("precondition_evidence"):
        tagged = any("population" in x for x in p["precondition_evidence"])
        rows = ""
        for x in p["precondition_evidence"]:
            hit = refs.get(norm_link(x.get("doi"))) if x.get("doi") else None
            study = f'<a class="cite" href="#{hit[0]}">{esc(x.get("citation", ""))}</a>' if hit else md_cite(x.get("citation", ""), refs)
            rows += ("<tr>" + f'<th scope="row">{study}</th>' + "".join(f"<td>{md_cite(x.get(c, ''), refs)}</td>" for c in ("n", "statistic"))
                     + (f'<td>{esc(x.get("population", ""))}</td>' if tagged else "")
                     + (f'<td><a class="url" href="https://doi.org/{esc(x["doi"])}">{esc(x["doi"])}</a></td>' if x.get("doi") else "<td></td>")
                     + "</tr>")
        body.append('<p class="tbl-intro"><b>High precondition (rubric 1.6):</b> the cited studies that meet the High precondition, each with a sample size and a statistic of this property'
                    + ('; on this population-sensitive property at least one is working-adults or general.' if tagged else '.') + '</p>')
        body.append(table_box(f"Studies behind the grade: {plain}",
                              '<table class="studies"><thead><tr><th scope="col">Study</th><th scope="col">Sample</th><th scope="col">Statistic</th>'
                              + ('<th scope="col">Population</th>' if tagged else '') + '<th scope="col">DOI</th></tr></thead><tbody>' + rows + "</tbody></table>"))
    if p.get("confidence_note"):
        body.append(f'<p class="conf"><b>Confidence note (legacy, first pass; not the basis of the grade):</b> {md_cite(p["confidence_note"], refs)}</p>')
    out = f'<section class="prop" aria-labelledby="{pid}">{row}'
    if body:
        word = "studies" if studies else "detail"
        out += (f'<details class="prop-more" id="d-{pid}"><summary><span class="s-closed">Show the {word}</span><span class="s-open">Hide the {word}</span>'
                '<svg class="chev" viewBox="0 0 22 22" aria-hidden="true" focusable="false"><path d="M6.5 9l4.5 4.5L15.5 9" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></summary>'
                f'<div class="prop-body">{"".join(body)}</div></details>')
    return out + '</section>'

def table_box(label, table):
    """A studies table in its own sideways-scrolling box, with the line that says so above it (shown only when the table overflows)."""
    return (f'<p class="scroll-note">Scroll sideways to see the whole table.</p>'
            f'<div class="tbl-box" role="region" aria-label="{html.escape(label)}" tabindex="0">{table}</div>')

def correction_banner(rec):
    """A visible notice on a record that a logged correction names: its own date, its own words up to a full stop, and a link to it."""
    out = []
    for c in D.get("corrections", []):
        if c.get("instrument_id") != rec["instrument_id"] or not c.get("description"):
            continue
        first, _ = split_first(c["description"])
        out.append(f'<div class="banner" role="note"><svg viewBox="0 0 28 28" width="28" height="28" aria-hidden="true" focusable="false"><circle cx="14" cy="14" r="12" fill="#ffffff" stroke="#3b1a4a" stroke-width="2.5"/>'
                   '<path d="M14 8v7" stroke="#3b1a4a" stroke-width="2.8" stroke-linecap="round"/><circle cx="14" cy="19.5" r="1.7" fill="#3b1a4a"/></svg>'
                   f'<p><strong>Corrected on {long_date(c.get("date"))}:</strong> {md(first)} <a href="corrections.html#{esc(c["id"])}">See the correction.</a></p></div>')
    return "".join(out)

def related_items(rec):
    """The related links (question-bank topic groups, records sharing them, the rules in force, sweep reports, the whole registry)."""
    rid = rec["instrument_id"]; items = []
    groups = {}
    for iid, topic, g in bank_links_for(rid):
        groups.setdefault(g, topic)
    gnames = {g["id"]: g["name"] for g in QB["groups"]}
    if groups:
        links = " &middot; ".join(f'<a href="../question-bank/group-{esc(g)}.html">{esc(gnames.get(g, g))}</a>' for g in groups)
        items.append(f'<li><b>Question-bank topic groups for this instrument:</b> {links}</li>')
        mates = [r for r in PARENTS if r["instrument_id"] not in (rid, rec.get("parent_id"))
                 and any(g in groups for _, _, g in bank_links_for(r["instrument_id"]))]
        if mates:
            links = " &middot; ".join(f'<a href="{esc(r["instrument_id"])}.html">{esc(sd.short_name(r))}</a>' for r in mates)
            items.append(f'<li><b>Other registry records with items in the same topic groups:</b> {links}</li>')
    rv = esc(D.get("rubric", {}).get("version", ""))
    av = re.search(r"v(\d+(?:\.\d+)*)\.md$", ADMISSION_MD.name).group(1)
    items.append(f'<li><b>How this record was graded and admitted:</b> <a href="rubric.html">grading rubric v{rv}</a> &middot; '
                 f'<a href="admission.html">admission rule v{esc(av)}</a> &middot; <a href="how-to-read.html">how to read a record</a> &middot; '
                 f'<a href="corrections.html">corrections and right of reply</a></li>')
    names = {sd.short_name(rec), rec["display_name"]}
    hits = [(fn, nm) for fn, nm, txt in sweep_pages() if any(len(n) >= 3 and re.search(r"(?<![A-Za-z0-9-])" + re.escape(n) + r"(?![A-Za-z0-9-])", txt) for n in names)]
    if hits:
        links = " &middot; ".join(f'<a href="../sweeps/{esc(fn)}">{esc(nm)}</a>' for fn, nm in hits)
        items.append(f'<li><b>Evidence sweep reports that name this instrument:</b> {links}</li>')
    items.append('<li><b>The whole registry:</b> <a href="index.html">the grade matrix</a> &middot; <a href="downloads.html">the data as JSON, CSV and PDF</a></li>')
    return "".join(items)

def slug(text):
    t = html.unescape(re.sub(r"<[^>]+>", "", str(text))).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "section"

def with_toc(body, extra=(), after=None):
    """Give every h2 and h3 a stable id (an id already set is kept) and put an 'On this page' list of the h2s after the page's opening
    paragraph. extra: further (id, label) entries for the end of the list, such as a closed section at the foot of the page.
    after: a marker in the body (such as the h2 that opens a page's full text); the list then holds only the h2s after it and sits
    just after it."""
    used = set(re.findall(r'\bid="([^"]+)"', body))
    entries = []
    if after is not None:
        if body.count(after) != 1:
            raise SystemExit(f"with_toc: the marker {after!r} is not in the body exactly once")
        cut = body.index(after) + len(after)
        head, tail = body[:cut], body[cut:]
        head = re.sub(r"<h([23])((?:\s[^>]*)?)>(.*?)</h\1>", lambda m: m.group(0) if 'id="' in (m.group(2) or "") else
                      f'<h{m.group(1)}{m.group(2) or ""} id="{slug(m.group(3))}">{m.group(3)}</h{m.group(1)}>', head, flags=re.S)
        listed = with_toc("<h1></h1>" + tail, extra)
        return head + listed[len("<h1></h1>"):]
    def fix(m):
        lvl, attrs, inner = m.group(1), m.group(2) or "", m.group(3)
        idm = re.search(r'\bid="([^"]+)"', attrs)
        if idm:
            hid = idm.group(1)
        else:
            base = slug(inner); hid, k = base, 2
            while hid in used:
                hid = f"{base}-{k}"; k += 1
            used.add(hid); attrs += f' id="{hid}"'
        if lvl == "2":
            entries.append((hid, re.sub(r"<[^>]+>", "", inner)))
        return f"<h{lvl}{attrs}>{inner}</h{lvl}>"
    body = re.sub(r"<h([23])((?:\s[^>]*)?)>(.*?)</h\1>", fix, body, flags=re.S)
    entries += list(extra)
    if len(entries) < 2:
        return body
    toc = ('<nav class="toc onpage" aria-labelledby="toc-title"><h2 id="toc-title">On this page</h2><ol>'
           + "".join(f'<li><a href="#{h}">{t}</a></li>' for h, t in entries) + '</ol></nav>')
    m = re.search(r'<p class="lede">.*?</p>', body, re.S) or re.search(r"</h1>", body)
    return body[:m.end()] + "\n" + toc + body[m.end():]

WHO_GRADED = ("Graded by one person, who works for the project's steward, with AI used for searching, drafting and checking. "
              "No one outside the project has checked the grades yet. Grades are frozen until two outside raters join.")
WHO_LINKS = ('<a class="go" href="how-to-read.html#raters">How the grading works</a> '
             '<a class="go" href="how-to-read.html#raters">Volunteer as a rater</a>')

def record_page(rec):
    rid = rec["instrument_id"]; ident = rec["identity"]; is_item = bool(rec.get("parent_id"))
    refs = ref_map(rec)
    props = [rec[k] for k, _ in PROPS if isinstance(rec.get(k), dict)]
    common = common_values(props)
    name = rec["display_name"]
    # Summary card: the three answers (two on an item record, whose evidence is held on its set)
    ip = item_phrase(ident.get("item_count")) if rec["instrument_type"] != "single-item" else ""
    tagtext = TYPE_PHRASE.get(rec["instrument_type"], rec["instrument_type"]) + (f" &middot; {esc(ip)}" if ip else "")
    claim = first_sentence(rec.get("constructs_claimed"))
    label, line = employer_use(rec)
    if on_hold(rec):
        lic_answer = f'<strong class="answer-word">{esc(HOLD_LABEL)}.</strong> {esc(HOLD_LINE)}'
    else:
        answer, when = sd.licence_answer(rec)
        # The date written out on the card ("Checked 12 July 2026."); where the record gives prose after the date, the card says the basis is on the record.
        raw = ident.get("licence_verified_date")
        if when and sd.strict_date(raw):
            when = f"Checked {long_date(sd.strict_date(raw))}."
        elif when and sd.leading_date(raw):
            when = f"Checked {long_date(sd.leading_date(raw))}; the basis is stated on the record."
        lic_answer = (f'<strong class="answer-word">{esc(label)}.</strong> {esc(sd.sentence_case(answer))}.' if answer else esc(line)) + (f' {when}' if when else "")
    ans = [f'<div class="ans">{heading(2, "what-it-measures", "What it measures", "What it measures")}<p>{esc(claim)}{"" if claim.endswith("...") else "."}</p></div>',
           f'<div class="ans">{heading(2, "can-an-employer-use-it", "Can an employer use it?", "Can an employer use it?")}<p>{lic_answer}</p>'
           '<a class="go" href="#licence">Licence detail</a></div>']
    if not is_item:
        chips = "".join(f'<li><a class="chip" href="#{PROP_ID[k]}"><span class="chip-name">{esc(PLAIN[k])}</span>{tile(rec[k])}</a></li>'
                        for k, _ in MATRIX_COLS if isinstance(rec.get(k), dict))
        mk = marks_used([rec[k] for k, _ in MATRIX_COLS if isinstance(rec.get(k), dict)])
        marks = ('<dl class="marks">' + "".join(f'<div><dt aria-hidden="true">{s}</dt><dd>{m}</dd></div>' for s, m in mk) + '</dl>') if mk else ""
        ans.append(f'<div class="ans ans-ev">{heading(2, "how-good-is-the-evidence", "How good is the evidence?", "How good is the evidence?")}'
                   f'<ul class="strip">{chips}</ul><p class="meaning">{GRADE_MEANING}</p>{marks}</div>')
    card_line = ""
    if is_item:
        par = BY_ID[rec["parent_id"]]
        card_line = f'<p class="card-line">An item record of the <a href="{esc(par["instrument_id"])}.html">{esc(par["display_name"])}</a> item set. Graded evidence is held at the set level.</p>'
    lr = rec.get("last_reviewed") or REVIEW_DATE
    top = (f'<nav aria-label="Breadcrumb"><ol class="crumbs"><li><a href="../index.html">Home</a></li><li><a href="index.html">Evidence library</a></li>'
           f'<li><span aria-current="page">{esc(sd.short_name(rec))}</span></li></ol></nav>'
           f'<section class="card{" card-item" if is_item else ""}" aria-labelledby="page-title"><div class="card-head"><h1 id="page-title">{esc(name)}</h1>'
           f'<span class="tag tag-lg">{tagtext}</span></div><div class="answers{" two" if len(ans) == 2 else ""}">{"".join(ans)}</div>{card_line}</section>'
           f'<p class="card-foot">Last reviewed {long_date(lr)}. <a class="go" href="../cite.html#registry">How to cite this record</a></p>'
           + correction_banner(rec))
    # About this measure
    about = [heading(2, "about-this-measure", "About this measure", "About this measure"), '<dl class="facts">']
    for k, lbl in [("current_version", "Version"), ("item_count", "Structure"), ("original_citation", "Original citation"),
                   ("steward_publisher", "Steward / publisher")]:
        if ident.get(k): about.append(f'<div><dt>{lbl}</dt><dd>{md(ident[k])}</dd></div>')
    about.append("</dl>")
    if rec.get("items"):
        links = " &middot; ".join(f'<a href="{esc(i)}.html">{esc(BY_ID[i]["display_name"])}</a>' for i in rec["items"])
        about.append(f'<p class="items-line"><b>Item set.</b> The items are first-class records: {links}</p>')
    if rec.get("constructs_claimed"):
        about.append(heading(3, "constructs-claimed", "Constructs claimed", "Constructs claimed"))
        about += [f'<p>{md_cite(x, refs)}</p>' for x in paragraphs(rec["constructs_claimed"])]
    bl = bank_links_for(rid)
    if bl:
        about.append('<p class="qb">In the question bank:</p><ul class="qb-list">'
                     + "".join(f'<li><a href="../question-bank/group-{g}.html#{i}">{esc(t)}</a></li>' for i, t, g in bl) + '</ul>')
    rels = relations_of(rec)
    if rels:
        lis = ""
        for rl, tid, tname, evidence, note in rels:
            tgt = f'<a href="{esc(tid)}.html">{esc(tname)}</a>' if tid else f'{esc(tname)} <span class="meta-inline">(no registry record yet)</span>'
            lis += f'<li><span class="tag">{esc(rl)}</span> {tgt}. {md(evidence)}' + (f' <span class="relnote">{md(note)}</span>' if note else "") + '</li>'
        about.append(heading(3, "relations-to-other-records", "Relations to other records", "Relations to other records"))
        about.append(f'<ul class="rel">{lis}</ul><p class="small">A relation is published fact about the literature, with the study it rests on. It never says which form an implementer should use.</p>')
    pop = rec.get("populations_languages_norms")
    if isinstance(pop, dict) and (pop.get("findings") or pop.get("summary")):
        about.append(prop_section(rec, "populations_languages_norms", "Populations, languages and norms", refs, common,
                                  plain="Populations, languages and norms", pid="populations-languages-and-norms", graded=False)
                     .replace('class="prop"', 'class="prop prop-pop"', 1))
    elif isinstance(pop, str) and pop:
        about.append(heading(3, "populations-languages-and-norms", "Populations, languages and norms", "Populations, languages and norms"))
        about += [f'<p>{md_cite(x, refs)}</p>' for x in paragraphs(pop)]
    # Licence
    lic = [heading(2, "licence", "Licence", "Licence")]
    if on_hold(rec):
        lic.append(f'<div class="lic-held"><p class="lic-hold"><b>{esc(HOLD_LABEL)}.</b> {esc(HOLD_LINE)} The detail recorded so far:</p>{licence_block(rec)}</div>')
    else:
        lic.append(licence_block(rec))
    # The evidence
    ev = ['<div class="ev-top">' + heading(2, "evidence", "The evidence, property by property", "The evidence, property by property")
          + '<div class="ev-controls" hidden><div class="ctl-btns"><button type="button" class="ctl" data-ev="open-all">Open all</button>'
          '<button type="button" class="ctl" data-ev="close-all">Close all</button></div><p class="ctl-hint">Searching the page? Open all first.</p></div></div>']
    if not is_item:
        ev.append(verdict_summary(rec))
    if rec.get("deployment_context_caveat"):
        ev.append(f'<p class="caveat"><b>Deployment context caveat.</b> {md_cite(rec["deployment_context_caveat"], refs)} <span class="meta-inline">(applies to every property below)</span></p>')
    ev.append('<div class="props">' + "".join(prop_section(rec, k, lbl, refs, common) for k, lbl in PROPS) + '</div>')
    secs = [("about-this-measure", "About this measure", "".join(about)), ("licence", "Licence", "".join(lic)),
            ("evidence", "The evidence, property by property", "".join(ev))]
    crit = rec.get("criticisms_controversies")
    ctext = (crit.get("findings") or crit.get("summary")) if isinstance(crit, dict) else crit
    if ctext:
        secs.append(("criticisms-and-cautions", "Criticisms and cautions",
                     heading(2, "criticisms-and-cautions", "Criticisms and cautions", "Criticisms and cautions")
                     + "".join(f'<p>{md_cite(x, refs)}</p>' for x in paragraphs(ctext))))
    cits = rec.get("citations") or []
    if cits:
        lis = ""
        for c in cits:
            link = c.get("doi") or c.get("url") or ""
            txt = f'{esc(authors_text(c))} ({esc(c.get("year",""))}). {esc(html.unescape(str(c.get("title",""))))}'
            if c.get("source"): txt += f'. {esc(c["source"])}'
            if link:
                if not str(link).startswith("http"): link = "https://doi.org/" + str(link)
                txt += f' <a class="url" href="{esc(link)}">{esc(link)}</a>'
            lis += f'<li id="{c["_anchor"]}">{txt}</li>'
        secs.append(("references", "References", heading(2, "references", "References", "References") + f'<ol class="refs">{lis}</ol>'))
    # About this record
    lvd = str(ident.get("licence_verified_date") or "")
    lvd_disp = long_date(lvd) if re.match(r"^\d{4}-\d{2}-\d{2}$", lvd) else "not yet verified"
    facts = [("Record type", esc(rec["instrument_type"])),
             ("Dataset version", f'v{esc(D["version"])} (schema {esc(D.get("schema_version", ""))})'),
             ("Rubric version", esc(D.get("rubric", {}).get("version", ""))),
             ("Literature last searched", long_date(lr)),
             ("Grades last confirmed", long_date(CONFIRMED)),
             ("Licence checked", lvd_disp)]
    due = [k for k, _ in PROPS if isinstance(rec.get(k), dict) and rec[k].get("review_due")]
    if due:
        facts.append(("Review due", " &middot; ".join(f'<a href="#{PROP_ID[k]}">{esc(PLAIN[k])}</a>' for k in due)))
    if common:
        differs = any(p.get(k) and str(p.get(k)) != common.get(k) for p in props for k, _ in COMMON_KEYS)
        facts.append(("Every property", " &middot; ".join(esc(fmt.format(common[k])) for k, fmt in COMMON_KEYS if k in common)
                      + (", unless its section notes otherwise" if differs else "")))
    arec = (heading(2, "about-this-record", "About this record", "About this record") + f'<div class="freeze"><p>{WHO_GRADED}</p></div><dl class="facts">'
            + "".join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in facts) + '</dl>'
            '<ul class="rec-links"><li><a class="go" href="how-to-read.html#raters">How the grading works</a></li>'
            '<li><a class="go" href="how-to-read.html#raters">Volunteer as a rater</a></li>'
            '<li><a class="go" href="corrections.html">Corrections</a></li><li><a class="go" href="downloads.html">Download this record</a></li></ul>'
            + heading(3, "related", "Related", "Related") + f'<ul class="rels">{related_items(rec)}</ul>')
    secs.append(("about-this-record", "About this record", arec))
    # Contents list, matching the headings word for word
    toc = []
    for sid, title, _ in secs:
        sub = ""
        if sid == "evidence":
            sub = "<ol>" + "".join(f'<li><a href="#{PROP_ID[k]}">{esc(PLAIN[k])}</a></li>' for k, _ in PROPS if isinstance(rec.get(k), dict)) + "</ol>"
        toc.append(f'<li><a href="#{sid}">{esc(title)}</a>{sub}</li>')
    body = (f'<div class="evrec">{top}<div class="body-grid"><nav class="toc" aria-labelledby="toc-title"><h2 id="toc-title">On this page</h2>'
            f'<ol>{"".join(toc)}</ol></nav><div class="doc-main">'
            + "".join(f'<section class="sec{" sec-ev" if sid == "evidence" else ""}" aria-labelledby="{sid}">{content}</section>' for sid, _, content in secs)
            + '</div></div><p class="visually-hidden" id="ev-live" aria-live="polite"></p></div>')
    title = sd.record_title(rec)   # both apply the licence hold
    desc = sd.record_description(rec, on_watchlist=_on_watchlist(rec))
    (SITE / f"{rid}.html").write_text(record_wording(rid, page(title, body, desc, wide=True)), encoding="utf-8")

def index_cell(p):
    return f'<td>{tile(p)}</td>'

def build_index():
    sizes = {"n-single": 0, "n-short": 0, "n-long": 0, "n-set": 0}
    rows, combos = "", set()
    for r in PARENTS:
        label, line = employer_use(r)
        ukey = USE_KEY[label]
        sizes[size_class(r)] += 1
        combos.add((ukey, size_class(r)))
        cells = "".join(index_cell(r[k]) for k, _ in MATRIX_COLS)
        rid = esc(r["instrument_id"])
        rows += (f'<tr class="{size_class(r)} l-{ukey}"><th scope="row" class="stick"><a href="{rid}.html">{esc(r["display_name"])}</a></th>'
                 f'<td class="lic-td"><span class="lic lic-{ukey}" tabindex="0" aria-describedby="lt-{rid}">{esc(label)}</span>'
                 f'<span class="lic-tip" role="tooltip" id="lt-{rid}">{esc(line)}</span></td>{cells}</tr>\n')
    # An empty table is never shown: where no measure matches both filters, one row says so.
    empty = [(u, s) for u in ("yes", "ask", "paid") for s in sizes if (u, s) not in combos]
    css_extra = "".join(f".evlib:has(#l-{u}:checked):has(#f-{s[2:]}:checked) tr.nomatch{{display:table-row}}" for u, s in empty)
    heads = "".join(f'<th scope="col"><span class="h-plain">{esc(PLAIN[k])}</span><span class="tag">{esc(h)}</span></th>' for k, h in MATRIX_COLS)
    nparents = len(PARENTS)
    watch = f", {len(WATCHLIST)} on the watchlist" if WATCHLIST else ""
    body = f"""<div class="evlib">
<p class="stamp">Data version {esc(D["version"])}</p>
<h1>Evidence library</h1>
<p class="title-line">{len(GRADED)} surveys and measures, each graded on eight things. Pick one to see the studies behind its grades.</p>
<div class="filters">
<div class="filter-row" role="group" aria-labelledby="f-lic-label"><span class="f-label" id="f-lic-label">Show:</span>
<input type="radio" name="lic" id="l-all" checked><label for="l-all">All</label>
<input type="radio" name="lic" id="l-yes"><label for="l-yes">Free for employers</label>
<input type="radio" name="lic" id="l-ask"><label for="l-ask">Ask first</label>
<input type="radio" name="lic" id="l-paid"><label for="l-paid">Paid</label>
</div>
<details class="more-filters" id="more-filters"><summary>More filters</summary>
<div class="filter-row" role="group" aria-label="Filter the matrix by instrument length. A filter, never a sort: rows keep their order.">
<input type="radio" name="size" id="f-all" checked><label for="f-all">all {nparents}</label>
<input type="radio" name="size" id="f-single"><label for="f-single">single items ({sizes["n-single"]})</label>
<input type="radio" name="size" id="f-short"><label for="f-short">2 to 10 items ({sizes["n-short"]})</label>
<input type="radio" name="size" id="f-long"><label for="f-long">more than 10 items ({sizes["n-long"]})</label>
<input type="radio" name="size" id="f-set"><label for="f-set">item sets and surveys ({sizes["n-set"]})</label>
</div>
</details>
</div>
<div class="key" id="grade-key">
<ul class="key-grades" aria-label="Grades and marks"><li><span class="g g-high">High</span></li><li><span class="g g-mod">Moderate</span></li><li><span class="g g-low">Low</span></li><li><span class="g g-vlow">Very low</span></li><li><span class="g g-abs">Absent</span></li><li><span class="g g-na">Does not apply</span></li><li class="key-mark"><span class="mk" aria-hidden="true">*</span> contested</li><li class="key-mark"><span class="mk" aria-hidden="true">~</span> thin</li><li class="key-mark"><span class="mk due" aria-hidden="true">&#9679;</span> review due</li></ul>
<p class="key-line">A grade says how much confidence the published evidence gives for working adults. It is not the size of the result.</p>
<details class="how"><summary>How to read the grid</summary>
<p>Grades run from High to Very low, and are given under <a href="rubric.html">rubric v{esc(D.get("rubric", {}).get("version", ""))}</a>.</p>
<ul>
<li><b>Absent</b> means no published evidence was found in the web search run so far. That search was not systematic, so evidence may exist that it missed.</li>
<li><b>Does not apply</b> means the property can't apply to this questionnaire, or there is no trusted test to compare it with.</li>
<li><b>*</b> means published studies disagree.</li>
<li><b>~</b> means there are few studies, small samples or narrow settings.</li>
<li><span class="due">&#9679;</span> means a search has added a study since the grade was last confirmed. The grade hasn't changed.</li>
</ul>
<p>A hatched cell would mean we hadn't searched yet. There are none in this version. On a small screen, scroll the grid sideways.</p>
</details>
</div>
<p class="scroll-line">Scroll sideways for all eight grades.</p>
<div class="grid-box" role="region" aria-labelledby="grid-caption" tabindex="0">
<table class="evgrid">
<caption id="grid-caption" class="visually-hidden">Evidence library: {nparents} measures, whether an employer may use each free, and its eight grades</caption>
<colgroup><col class="c-name"><col class="c-lic"><col span="8"></colgroup>
<thead><tr><th scope="col" class="stick corner"><span class="visually-hidden">Instrument</span></th><th scope="col" class="h-lic"><span class="h-plain">Free for employers?</span></th>{heads}</tr></thead>
<tbody>
{rows}<tr class="nomatch"><td colspan="10">No measure matches both filters.</td></tr>
</tbody>
</table>
</div>
<p class="legend">Choose a questionnaire to see the studies behind its grades. Grades are about working adults, so evidence from patients, students
or teenagers is flagged as indirect, and where it matters who was studied it can't earn a High grade. Country and language never lower a grade. The single questions have <a href="single-items.html">their own page</a>.
The full method is in <a href="how-to-read.html">how to read this registry</a>.</p>
<aside class="who-box" aria-labelledby="who-title">
<p><strong id="who-title">Who graded this.</strong> {WHO_GRADED} {WHO_LINKS}</p>
</aside>
<nav class="support" aria-label="About the evidence library"><ul>
<li><a href="how-to-read.html">How to read a record</a></li><li><a href="rubric.html">The grading rules</a></li><li><a href="admission.html">What gets in</a></li><li><a href="corrections.html">Corrections</a></li><li><a href="downloads.html">Downloads</a></li>
</ul></nav>
<div class="lib-about">
<p class="meta">OWHS v0.2 draft &middot; resource, not the normative spec &middot; {len(GRADED)} instruments graded, {len(RECORDS)} records{watch} &middot; initial instrument set &middot; dataset v{esc(D["version"])}</p>
<p>The library grades the published research on questionnaires used to measure health and wellbeing at work. Each record shows where its grades come from
and what we know about its licence. It never reproduces the questions, and it doesn't cover research on whether support or treatment works. It is kept alongside the standard and isn't part of its rules.</p>
<p class="meta"><a href="../cite.html">How to cite this registry</a>: the version, the date, the licence and the note that one person did the grading. There is no DOI yet.</p>
<div class="callout"><b>Two gaps in the evidence.</b> For test-retest reliability, which is whether a questionnaire gives the same result when repeated, {TRT_WEAK} of the {len(GRADED)} are Absent, Very low or Low. The number graded High is {TRT_HIGH}.
For links to absence, turnover or performance, {ORG_ABSENT} are Absent and {ORG_THIN} more are Low or Very low.
These counts describe the grades in this library. They don't rank the questionnaires or show how widely each one is used.</div>
<p class="legend"><b>What being listed means.</b> A record sets out the evidence and the licence position. It doesn't mean that Alltoogether, which runs OWHS, uses, recommends or endorses
the questionnaire. Some records are for clinical symptom questionnaires that can come up in occupational health. Those need different safeguards from a workplace wellbeing survey, and their scores are read differently.
A grade can't tell you whether a questionnaire suits a general staff survey.</p>
<h2 id="the-field-in-stages">What is covered, and what comes next</h2>
<p>The aim is to cover every questionnaire on workplace health and wellbeing that has published research on how well it works in people of working age, in any country, as long as it measures something on the standard's <a href="../codelists/index.html#construct-domain">list of health topics</a>. Records are added one at a time.</p>
<p><b>The first set.</b> These {len(GRADED)} include measures used in the OWHS question bank. They are a starting selection. They don't show what UK employers use, and they don't cover all the research.</p>
<p><b>The next set.</b> Questionnaires about working conditions that have been tested against recorded outcomes in long-running studies. The Job Content Questionnaire
and the Effort-Reward Imbalance questionnaire come first, then the short demand-control forms and the organisational-justice scales. We also plan to add single questions that have been tested against a longer questionnaire on the same subject.</p>
<p><b>After that.</b> Anyone can propose a questionnaire, and the steward's own proposals go through the same public route. A proposal says what the questionnaire measures, cites two studies of how well it
works in people of working age, and gives the licence position. Once checked, it joins a watchlist and stays ungraded until a rater grades it. If we turn one down, we publish the reason.
<a href="admission.html">How a questionnaire gets in</a></p>
<h2 id="related-resources">Related pages</h2>
<p>The <a href="../question-bank/index.html">question bank</a> lists single survey questions, with the source and licence of each. Where a questionnaire appears in both, the two records link to each other.
Corrections to any record are on the <a href="corrections.html">corrections page</a>.</p>
</div>
</div>
"""
    (SITE / "index.html").write_text(page("Instrument evidence registry: licences and graded evidence | OWHS", body,
        f"Graded psychometric evidence and the recorded employer or vendor licence position for {len(GRADED)} instruments used to measure workplace health and wellbeing, with provenance, citations and a public corrections log.",
        here="index", wide=True, css_extra=css_extra), encoding="utf-8")


# Render-time wording corrections. The v0.9.0 dataset is a published release and stays verbatim (the JSON download is
# byte-identical to it); these change only how its text reads on the pages. Every pass described in the dataset was a
# review pass carried out by an AI system, Claude Science, with the one human rater deciding what to change; none was
# independent or external (RUBRIC-v1.6.md, "On the word check").
# Each replacement must find its text, so a change to the dataset's wording refuses the build rather than rendering it uncorrected.
RATER_NOTE_WORDING = [("the second independent check", "the second review pass"), ("the third independent check", "the third review pass"),
                      ("the fourth independent check", "the fourth review pass"), ("the fifth independent check", "the fifth review pass"),
                      ("the independent check", "the first review pass")]
DATASET_CHANGELOG_WORDING = [("external-review reconciliation", "review-pass reconciliation"),
                            (" per schema rule 7", ""), (" per schema v0.2 rule 4", "")]
VERIFICATION_WORDING = [("performed at ingest by the maintaining thread", "performed at ingest by the maintainers")]
# The same rule for the findings on the record pages: wording only, with no grade, figure, study or claim changed. {record: [(old, new), ...]}
RECORD_WORDING = {
    "who-5": [("Importantly, this criterion evidence", "This criterion evidence")],
    "wemwbs": [("The picture is more nuanced under stricter modelling.", "Stricter modelling gives a less clear-cut result.")],
    "uwes-9": [("crucially, UWES scores were NOT associated", "UWES scores were not associated"),
               ("The thinness of a replicated UWES-9 test-retest base is itself the finding.", "The replicated test-retest evidence for the UWES-9 is thin.")],
    "phq-9": [("A crucial nuance is reference-standard dependence: sensitivity", "The result depends on the reference standard used: sensitivity"),
              ("diagnostic-accuracy literature, and this asymmetry is itself the finding.", "diagnostic-accuracy literature.")],
    "gad-7": [("The absence of a consistent, short-interval, well-sampled retest estimate is itself the finding.", "No consistent, short-interval, well-sampled retest estimate was located."),
              ("longitudinal invariance was NOT established", "longitudinal invariance was not established")],
    "k10": [("Critically, neither the", "Neither the")],
    "cbi": [("The absence of a reported retest coefficient is itself the finding: temporal stability", "With no retest coefficient reported, temporal stability")],
    "wpai": [("This is an important and honestly-reported gap:", "This is an important gap:"),
             ("The absence of objectively-anchored organisational criterion evidence is itself the finding.", "No objectively anchored organisational criterion evidence was located.")],
    "eurofound-ewcs": [("Absence of retest evidence for these item sets is the finding.", "No retest evidence was located for these item sets.")],
    "isi": [("against organisational endpoints is the finding, and it matters directly", "against organisational endpoints matters directly")],
    "single-fatigue": [(" This absence is the finding.", "")],
    "miss": [("The absence is total and is the finding: the MISS", "The MISS"), ("is itself the finding and is a material gap", "is a material gap")],
    "tis-6": [("Four honest limitations stand out.", "There are four main limitations.")],
    "csps-wellbeing": [("Absence of retest evidence is itself the finding for this item-set.", "No retest evidence was located for this item set.")],
    "fcs-maps": [("Absence of retest evidence is the finding for this item set.", "No retest evidence was located for this item set.")],
    "single-job-satisfaction": [("is itself the finding and a real gap", "is a real gap")],
}

def record_wording(rid, page_html):
    for old, new in RECORD_WORDING.get(rid, []):
        if old not in page_html:
            raise SystemExit(f"{rid}: {old!r} is no longer on the record page; the render-time wording must be re-reviewed")
        page_html = page_html.replace(old, new)
    return page_html

REVIEWER_NOTE = ("Corrections C-0005 to C-0009 came from checks by an AI system, Claude Science, which the project ran in September 2026. "
                 "It read no cited papers in the first check and only abstracts in the other four. Where those entries mention a reviewer, they "
                 "mean this AI system. Zak Fenton, who does the grading, decided what to change. No outside person has reviewed the grades.")
# The erratum definition the corrections page has always printed, word for word (registry text, not in the dataset).
ERRATUM_DEFINITION = ("An erratum is a statement of an error in a published version that could have misled a reader, filed here on discovery "
                      "and linked from the correction that fixes it.")

# The words for the evidence library's plain pages (admission, corrections, downloads): body text at 16px or more, captions at 15px.
PLAIN_CSS = """
.steps-plain{margin:14px 0 14px 22px}
.steps-plain li{margin:8px 0}
.actions-plain{display:flex;flex-wrap:wrap;align-items:center;gap:12px 18px;margin:22px 0 8px}
.actions-plain .small{font-size:15px}
.entry{border:0;border-bottom:1px solid var(--line);border-radius:0;background:none;box-shadow:none;padding:18px 0;margin:0;max-width:880px}
.entry h3{margin:0 0 6px}
.entry .prophead{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 14px}
.entry .prophead h3{margin:0}
.entry .plain{margin:6px 0 0;font-size:16px}
.entry details{margin-top:8px;padding:0;border:0;border-radius:0;background:none;box-shadow:none}
.entry details summary{cursor:pointer;font-family:var(--font-body);font-size:16px;font-weight:700;min-height:24px}
.entry .prop{border:0;border-radius:0;background:none;box-shadow:none;padding:4px 0 0;margin:0}
.entry .prop .findings{margin:8px 0}
.dl-list li{margin:8px 0;font-size:16px}
.small-print{font-size:15px;color:var(--muted)}
details.policy{margin:14px 0;padding:12px 16px;max-width:880px}
details.policy summary{cursor:pointer;font-size:16px}
details.policy p{font-size:16px}
.entry details .findings{font-size:16px}
.entry details .meta{font-size:15px}
.who{margin:18px 0}
.freeze{font-size:15px}
.dl-table{max-width:880px}
.dl-table td,.dl-table th,.dl-table td:first-child{font-size:16px}
details.older{margin:12px 0;padding:12px 16px;max-width:880px}
details.older summary{cursor:pointer;font-size:16px}
@media print{.entry details::details-content,details.older::details-content,details.policy::details-content{content-visibility:visible;display:block}}
"""

PLAIN_SENTENCE_END = re.compile(r"\.\s+(?=\(\d+\)\s)")

def entry_first_sentence(t):
    """An entry's own first sentence, word for word. A numbered list item that follows a full stop ('... R5). (1) The six ...')
    starts a new sentence too."""
    first, _ = split_first(t)
    m = PLAIN_SENTENCE_END.search(first)
    return first[:m.start() + 1] if m else first

GRADE_MOVES = re.compile(r"\b(\d+) grade (moves|move)\b(?! reversed)")

def grades_moved(cid):
    """The number of grades a correction moved, when the dataset's own log line for it gives one number ('11 grade moves'); else None.
    A log line that gives none, or more than one (C-0005: '6 grade moves reversed, 6 High grades to Moderate'), gives None."""
    line = next((c.get("summary", "") for c in D.get("corrections_log", []) if c.get("id") == cid), "") or ""
    found = GRADE_MOVES.findall(line)
    if len(found) != 1 or re.search(r"grade moves? reversed", line):
        return None
    return int(found[0][0])

TICKET = re.compile(r"\s*\((?:[^()]*\b)?T-\d+\b[^()]*\)")   # an internal ticket code in brackets, "(T-283 step 1)"
CODES_ONLY = re.compile(r"Rubric [\d.]+(?: and schema [\d.]+)?(?: \(C-\d{4}\))?(?:; schema [\d.]+ unchanged)?\.")

def plain_sentence(text):
    """An entry's first sentence for its plain line, without internal ticket codes; "" when it is only version and correction codes."""
    s = TICKET.sub("", entry_first_sentence(text)).strip()
    return "" if CODES_ONLY.fullmatch(s) else s

def correction_by_id(cid):
    log = next((c for c in D.get("corrections_log", []) if c.get("id") == cid), {}) or {}
    full = next((c for c in D.get("corrections", []) if c.get("id") == cid), {}) or {}
    return (log.get("summary") or ""), (full.get("description") or "")

def plain_fixed(cid):
    """The two corrections whose plain line is written out: C-0004's six moves, and C-0005 moving them back. Each line is checked
    against both entries' own words; if the dataset ever says otherwise, the build stops rather than print it."""
    s4, d4 = correction_by_id("C-0004")
    s5, d5 = correction_by_id("C-0005")
    ok = ("6 grade moves" in s4 and "6 grades moved" in d4 and "6 grade moves reversed" in s5 and "The six C-0004 grade moves are reversed" in d5
          and "6 High grades to Moderate" in s5 and "6 drop to Moderate" in d5)
    if cid in ("C-0004", "C-0005") and not ok:
        raise SystemExit("corrections: C-0004 and C-0005 no longer say what their plain lines state; re-review the lines")
    return {"C-0004": "6 grades moved. C-0005 moved them back.",
            "C-0005": "The 6 grades moved in C-0004 were moved back. 6 other High grades went down to Moderate."}.get(cid)

def plain_line(cid, text):
    fixed = plain_fixed(cid) if cid else None
    if fixed:
        return fixed
    n = grades_moved(cid) if cid else None
    if n is not None and n > 0:
        when = ", before first publication" if "before first publication" in text else ""
        return f"{n} grade{'s' if n != 1 else ''} moved{when}."
    return md(plain_sentence(text))

def all_moves_before_publication():
    """True when every correction that moved a grade says it came before first publication, the latest dataset entry says grades are frozen
    from first publication, and no correction is dated after it."""
    last = (D.get("changelog") or [{}])[-1]
    moved = [c for c in D.get("corrections", []) if (grades_moved(c.get("id")) or 0) > 0 or c.get("id") in ("C-0004", "C-0005")]
    dates = [c.get("date") or "" for c in D.get("corrections", [])] + [c.get("date") or "" for c in D.get("corrections_log", [])]
    return (bool(moved) and all("before first publication" in (c.get("description") or "") for c in moved)
            and "Grades frozen from first publication" in (last.get("change") or "") and last.get("version") == D.get("version")
            and all(d <= (last.get("date") or "") for d in dates))

def reworded(text, pairs, what):
    t = str(text)
    for old, new in pairs:
        if t.count(old) != 1:
            raise SystemExit(f"{what}: {old!r} not found exactly once; the render-time wording no longer matches the dataset and must be re-reviewed")
        t = t.replace(old, new)
    return t

def rater_note_display(note):
    """The dataset's rater_disclosure.note, with the five review passes called review passes, not independent checks."""
    t = reworded(note, RATER_NOTE_WORDING, "rater_disclosure.note")
    last = "is listed in the correction's note."   # the sentence listing the passes ends the note's account of C-0009
    if not t.rstrip().endswith(last):
        raise SystemExit("rater_disclosure.note no longer ends with the C-0009 sentence; the added sentence must be re-placed")
    return t.rstrip() + " Those passes were carried out by an AI system, Claude Science, and not by a second person."

LICENCE_CLASS_WORDING = [("requires the steward's permission and may be charged", "needs the steward's permission, and the steward sets the terms")]

def licence_class_display(text):
    """A licence class definition from the dataset; the free-non-commercial class no longer says 'may be charged'."""
    t = str(text)
    for old, new in LICENCE_CLASS_WORDING:
        t = t.replace(old, new)
    return t

def verification_note(v):
    """A verification note, with the research-log name for the maintainers replaced; each phrase must sit in exactly one note."""
    notes = [x.get("note", "") for x in D.get("verifications", [])]
    for old, _ in VERIFICATION_WORDING:
        if sum(n.count(old) for n in notes) != 1:
            raise SystemExit(f"verifications: {old!r} not found exactly once; the render-time wording must be re-reviewed")
    t = v.get("note", "")
    for old, new in VERIFICATION_WORDING:
        t = t.replace(old, new)
    return t

def source_display(source):
    """A correction or verification source, with each unpublished review file marked as such."""
    return "; ".join(s + " (not published)" if s.startswith("external-review/") else s for s in str(source).split("; "))

def build_how():
    for old, _ in LICENCE_CLASS_WORDING:
        if sum(v.count(old) for v in LIC_CLASSES.values()) != 1:
            raise SystemExit(f"licence_classes: {old!r} not found exactly once; the render-time wording must be re-reviewed")
    body = f"""
<h1>How to read this registry</h1>
<p class="lede">What the grades, labels and flags on each record mean, and the rules behind them.</p>
<p class="purpose">{PURPOSE}</p>
<p>{SYNTHESIS_EDGE}</p>

<h2 id="the-grade-scale">The grades</h2>
<p>Each property we grade gets <span class="grade g-high">High</span> <span class="grade g-mod">Moderate</span>
<span class="grade g-low">Low</span> or <span class="grade g-vlow">Very low</span>. Two other marks are used where there is no grade:</p>
<ul>
<li><span class="grade g-absent">Absent</span> We searched the web and found no published evidence. The search was not systematic, so evidence may exist that it missed.</li>
<li><span class="grade g-na">Not applicable</span> The property can't apply to this kind of questionnaire. For example, internal consistency is about whether several questions agree, so it can't apply to a single question.</li>
</ul>
<p>Absent means we found no research. Not applicable means there is nothing to look for. The data also gives a reason for every cell without a grade:</p>
<ul>
<li><b>population-general</b> We searched and found nothing for any group of people.</li>
<li><b>category-error</b> The property does not apply, either because of the type of questionnaire or because there is no trusted test for what it measures. These cells show as <span class="grade g-na">Does not apply</span> on the grid and the record pages. The grade recorded in the dataset stays in the cell's detail.</li>
</ul>
<p>If the only evidence comes from other groups of people, the cell is not marked Absent. It is graded and flagged as indirect. A cell without a grade has no flag.</p>

<h2 id="evidence-states-what-the-registry-did-not-what-the-literature-says">What we have done for each cell</h2>
<ul>
<li><b>assessed</b> We searched and gave a grade.</li>
<li><b>assessed_absent</b> We searched and found no published evidence.</li>
<li><b>not_assessed</b> We haven't searched yet, so this says nothing about the research. New questionnaires start here until a rater grades them.</li>
<li><b>not_applicable</b> The property does not apply.</li>
</ul>
<p>Each cell also records the version of the rules it was graded under, when the research was last searched and when a person last confirmed the grade.
It is marked as due for review whenever a search adds a study after that. The full rules are in the <a href="rubric.html">grading rubric</a>.</p>

<h2 id="raters">Who graded this, and the freeze</h2>
<p>One person, who works for Alltoogether, the company that runs OWHS, gave or confirmed every grade. Grades and statuses are frozen. We still correct mistakes of fact, but no grade moves until two
named specialists who don't work for Alltoogether have joined and the rubric's rules for comparing raters are in use.</p>
<p>We're looking for those two people: psychometricians or measurement researchers with no financial interest in the questionnaires they would grade.
If you wrote a questionnaire you can review its record, but you can't grade it. Write to <a href="mailto:hello@openworkplacehealth.org">hello@openworkplacehealth.org</a>.</p>
<details class="passes"><summary>What each review pass changed, as the dataset records it</summary>
<p>{esc(rater_note_display(RATER.get("note", "")))} Unfreeze condition: {esc(RATER.get("unfreeze_condition", ""))}</p>
</details>

<h2 id="the-four-status-tokens">The four statuses</h2>
<p>The grade says how strong the evidence is. The status describes the research behind it, because a Moderate grade can come from many studies that disagree or from only a few studies.</p>
<ul>
<li><span class="stat st-well">well-established</span> There are many studies, repeated by several research groups.</li>
<li><span class="stat st-contested">contested</span> Credible published studies disagree.</li>
<li><span class="stat st-thin">thin</span> There are few studies, small samples or narrow settings.</li>
<li><span class="stat st-untested">untested</span> We found no study that directly examined the claim for this questionnaire. Any evidence comes from similar cases.</li>
</ul>

<h2 id="indirectness-who-the-grade-is-for">Who the evidence comes from</h2>
<p>Grades are about working adults. Every grade has a flag that says who was studied, with the reason for the flag:</p>
<ul>
<li><span class="ind ind-direct">direct</span> Working adults, in any country and any language.</li>
<li><span class="ind ind-general">general</span> Adults in general. The sample includes people who work but doesn't separate them out.</li>
<li><span class="ind ind-indirect">indirect</span> Patients, students, teenagers, older adults or other people who aren't working.</li>
</ul>
<p>The flag limits the grade only where it matters who was studied: convergent validity, both kinds of criterion validity, responsiveness, and populations and languages.
For those, a High grade needs direct or general evidence, and indirect evidence can reach Moderate at most. For example, a cut-off score
tested in a clinic, where the condition is common, may not work in a workforce, where it is rare.</p>
<p>For the properties about the questionnaire's own structure (internal consistency, structural validity, invariance and test-retest) the flag is shown but doesn't affect the grade.
The flag and the grade are recorded separately, and a grade never moves just because a flag has moved.</p>
<p>Each flag names the groups it is based on, using the cell's own findings. A sample size or a country isn't enough. If the studies we cite don't describe who took part,
the flag says so and uses the people the questionnaire is meant for.</p>
<p>Country and language never lower a grade. We record where the research was done, and whether a questionnaire works the same way in different languages is graded separately, as measurement invariance.</p>
<h3 id="what-a-high-grade-needs">What a High grade needs</h3>
<ul>
<li>At least two cited studies, each with a sample size and a statistic for the property being graded. The cell lists them.</li>
<li>Where it matters who was studied, at least one of those must be of working adults or adults in general.</li>
<li>For populations, languages and norms, at least one must give a norm, a cut-off, a prevalence or a reference value.</li>
</ul>
<p>A cell that can't show these is Moderate at most. The figures behind each grade, with their intervals and sample sizes, are in the cell's findings.</p>
<p>Some records have a caveat at the top of the evidence section. It covers anything that affects every grade on the page, such as a questionnaire made for clinics being used at work.</p>

<h2 id="relations-between-records">Links between records</h2>
<p>When a published study connects two questionnaires, both records show the link and the study. A link can say that:</p>
<ul>
<li>a question belongs to a set</li>
<li>a single question or short form was taken from a longer questionnaire</li>
<li>a single question has been shown to screen for a longer questionnaire's result, with its sensitivity and specificity reported</li>
<li>a single question corresponds with a longer questionnaire, which means only that a correlation was reported</li>
<li>a survey includes another questionnaire word for word.</li>
</ul>
<p>A link without a study behind it isn't recorded. A link isn't a recommendation to use one form over another, and we never give a score at which an employer should act.
The single questions have <a href="single-items.html">their own page</a>.</p>

<h2 id="evidence-form-provenance">Which version was studied</h2>
<p>Questionnaires are often shortened or reworded, so every grade says which version the evidence is about:</p>
<ul>
<li><b>canonical</b> The version named on the record.</li>
<li><b>derivative</b> A named short or reworded version.</li>
<li><b>parent</b> The longer questionnaire it came from.</li>
<li><b>mixed</b> More than one of these.</li>
</ul>

<h2 id="criterion-validity-is-two-properties-never-one">Why criterion validity has two grades</h2>
<p>A questionnaire can agree well with a trusted test, such as a clinical interview, and have no published evidence that it predicts absence, turnover or performance.
One combined grade would hide that from an employer. So the two are always graded separately, and the dataset's format requires it.</p>

<h2 id="organisational-outcomes">What counts as predicting an outcome at work</h2>
<p>This grade is about whether scores have been shown to relate to things an organisation records: sickness absence, return to work, occupational health
referrals, adjustments put in place, use of benefits, people leaving, performance that is measured or rated by someone else, and safety incidents. For {ORG_ABSENT} of the current {len(GRADED)} questionnaires it is Absent.</p>
<p><b>What counts.</b> The outcome has to be something the organisation recorded, something taken from a register, or performance judged by someone other than the person who filled in the questionnaire.
What people say about themselves doesn't count, even when it is about work. If a score goes with someone's own report that they intend to leave, or of how productive or able to work they feel, that is
two self-reports agreeing. We grade it as convergent validity.</p>
<p><b>What we record.</b> Each finding gives the outcome and where it was recorded, the type of study, any follow-up period, the size and direction of the effect, who was studied and
which version of the questionnaire was used. In this version of the dataset the findings are written as text. The next version will hold them as separate fields, so you can filter by outcome.</p>
<p><b>What it can't tell you.</b> The evidence comes from particular groups in particular places, so it can't tell you that a questionnaire will predict anything in your organisation.
We don't rank questionnaires on this or anything else. We also don't cover whether measuring something, or offering support, changes it.</p>

<h2 id="test-retest-is-structured-not-prose">How repeat results are recorded</h2>
<p>For each study that gave a questionnaire twice, the data has separate fields for the coefficient, its type, the gap between the two, the sample and who was studied. That way a figure for
internal consistency can't be mistaken for one about repeat results. Across the current {len(GRADED)} questionnaires, test-retest reliability has {TRT_HIGH} High grades and {TRT_ABSENT} Absent cells.</p>

<h2 id="licence-currency">How we check licences</h2>
<p>We check the licence against the owner's current terms and show the date we did it. The original paper about a questionnaire, or a review of the research, is never accepted as the source for its licence.
We learned that from a mistake of our own (correction C-0001), and the dataset's format now enforces it. If we couldn't confirm the terms, the record says so and gives no settled licence status.</p>

<h2 id="licence-classes">Licence classes</h2>
<p>The class on each record is for an employer, or a company acting for one:</p>
<ul>
{"".join(f"<li><b>{esc(k)}</b> {esc(licence_class_display(v).rstrip('.'))}.</li>" for k, v in LIC_CLASSES.items())}
</ul>
<p>We record the class, the owner's page and an archived copy of that page. We don't record prices.</p>

<h2 id="the-corrections-policy-errata-and-right-of-reply">Corrections and replies</h2>
<p>If a published record is wrong or disputed, we check it and fix it in public. Each correction shows the old value, the new value and the source that settled it, on the <a href="corrections.html">corrections page</a>.
Anyone who wrote, owns or holds the copyright in a questionnaire can reply. The reply is published next to the record, dated and unedited, with our answer.</p>

<h2 id="what-the-automation-does-and-does-not-do">What AI does here</h2>
<p>AI helps to find, sort and read papers and to draft text, and it runs the monthly searches. It doesn't give grades, statuses, versions or flags. A person has to review and merge every change
before it reaches the dataset. <a href="../automation.html">What AI may do, and what has gone wrong</a></p>

<h2 id="what-this-registry-is-not">What this doesn't cover</h2>
<p>This library is separate from the standard's own rules. It doesn't recommend questionnaires, tell you what to measure or reproduce any questions. It covers research on
questionnaires, and leaves out research on whether support or treatment works. There is a separate page on <a href="admission.html">how a questionnaire gets in</a>.</p>
"""
    # Record pages link each status word to its meaning here (term() above), so the word's first
    # definition on this page carries a stable id. A word that loses its definition fails the build.
    for w in TERM_WORDS:
        body, n = re.subn(rf'<(span class="(?:stat|ind) [^"]+"|b)>{re.escape(w)}</',
                          lambda m: f'<{m.group(1)} id="term-{w}">{w}</', body, count=1)
        if n != 1:
            raise SystemExit(f"how-to-read: no definition of {w!r} to anchor term-{w}")
    body = with_toc(body)
    (SITE / "how-to-read.html").write_text(page("How to read this registry | OWHS", body,
        "The registry's method: grade scale, status tokens, indirectness, evidence-form provenance, licence currency, corrections policy.",
        here="how", css_extra="details.passes{margin:14px 0;padding:12px 16px;max-width:880px}details.passes summary{cursor:pointer;font-size:16px}"), encoding="utf-8")

def build_single_items():
    cards = ""
    for r in SINGLE_ITEMS:
        claim = first_sentence(r.get("constructs_claimed"))
        rels = [x for x in relations_of(r) if x[0] in ("screens for", "corresponds with", "short form of")]
        if rels:
            lis = ""
            for label, tid, tname, evidence, note in rels:
                tgt = f'<a href="{esc(tid)}.html">{esc(tname)}</a>' if tid else f'{esc(tname)} <span class="relnote">(no registry record yet)</span>'
                lis += f'<li><b>{esc(label)}</b> {tgt}. {md(evidence)}' + (f' <span class="relnote">{md(note)}</span>' if note else "") + '</li>'
            relhtml = f'<ul class="rels">{lis}</ul>'
        else:
            relhtml = '<p class="findings">No published correspondence with a multi-item instrument has been recorded for this item yet.</p>'
        graded = []
        for k, lbl in [("test_retest_reliability", "test-retest"), ("criterion_validity_reference_standard", "criterion, reference standard"),
                       ("criterion_validity_organisational", "criterion, organisational"), ("convergent_discriminant_validity", "convergent")]:
            p = r.get(k) or {}
            g = p.get("grade")
            if g:
                c = {"High": "c-high", "Moderate": "c-mod", "Low": "c-low", "Very low": "c-vlow", "Absent": "c-absent"}.get(g, "")
                graded.append(f'<span class="chip {c}">{esc(lbl)}: {esc(g)}</span>')
        chips = "".join(graded)
        cards += (f'<div class="si"><h2><a href="{esc(r["instrument_id"])}.html">{esc(r["display_name"])}</a></h2>'
                  f'<p class="findings"><b>What it claims to measure:</b> {esc(claim)}{"" if claim.endswith("...") else "."}</p>'
                  f'{relhtml}<div class="facts">{chips}</div></div>')
    body = f"""
<span class="status-chip">{len(SINGLE_ITEMS)} single-item records &middot; dataset v{esc(D["version"])}</span>
<h1>Single-item measures</h1>
<p class="lede">Some things can be measured with one question, which is easier to ask often. This page lists every single question in
the library and what published studies say about how it compares with a longer questionnaire.</p>
<p>Internal consistency and structural validity need several questions, so they are marked as not applicable here. A single question can be graded on whether it gives the same result when repeated,
whether it agrees with a trusted test, whether it predicts outcomes at work and whether it agrees with a longer questionnaire on the same subject.</p>
<p>Where a published study compares the two, the entry says how:</p>
<ul>
<li><b>screens for</b> The study reports sensitivity and specificity against the longer questionnaire's threshold.</li>
<li><b>corresponds with</b> The study reports a correlation only, which doesn't show that the question works for screening.</li>
<li><b>short form of</b> The question was taken from the longer questionnaire.</li>
</ul>
<div class="callout">We don't say that you should use a single question in place of the full questionnaire, and we never give a score at which an employer should act.</div>
{cards}
<h2>Single items still to enter</h2>
<p>Two more are planned: a single question on burnout, tested against the Maslach emotional-exhaustion scale, and a single question on
work engagement, tested against the UWES. Both have to meet the same <a href="admission.html">admission rules</a> as everything else.</p>
<p class="meta">The four ONS-4 questions are asked as a set, so their evidence is on the <a href="ons-4.html">ONS-4</a> record.</p>
"""
    body = with_toc(body)
    (SITE / "single-items.html").write_text(page("Single-item measures | OWHS", body,
        "Every single-item measure in the registry, what each has been shown to screen for, and the published correspondence with the full instrument.",
        here="single"), encoding="utf-8")

def md_to_html(text):
    """Small markdown subset for the rubric: headings, paragraphs, pipe tables, lists, bold, code, links."""
    out, para, table, lst = [], [], [], None
    def flush_para():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>"); para.clear()
    def flush_table():
        nonlocal table
        if table:
            head, rows = table[0], [r for r in table[2:]]
            th = "".join(f"<th>{inline(c)}</th>" for c in head)
            trs = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="tblwrap"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
            table = []
    def flush_list():
        nonlocal lst
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>"); lst = None
    def inline(t):
        t = esc(t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        t = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"<i>\1</i>", t)
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        t = re.sub(r"doi:(10\.(?:\([^()\s]*\)|[^\s(),])+?)(?=[),\s])", r'<a href="https://doi.org/\1">doi:\1</a>', t)
        t = re.sub(r"\[([^\]]+)\]\(((?:\([^()\s]*\)|[^()\s])+)\)", r'<a href="\2">\1</a>', t)
        return t
    def cells(line): return [c.strip() for c in line.strip().strip("|").split("|")]
    for line in text.splitlines():
        st = line.strip()
        if st.startswith("|"):
            flush_para(); flush_list(); table.append(cells(st)); continue
        flush_table()
        if not st:
            flush_para(); flush_list(); continue
        if st == "---": flush_para(); flush_list(); out.append("<hr>"); continue
        m = re.match(r"^(#+)\s+(.*)", st)
        if m:
            flush_para(); flush_list(); lvl = min(len(m.group(1)), 3)
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>"); continue
        m = re.match(r"^(\d+)\.\s+(.*)", st)
        if m:
            flush_para()
            if not lst or lst[0] != "ol": flush_list(); lst = ("ol", [])
            lst[1].append(m.group(2)); continue
        if st.startswith("- "):
            flush_para()
            if not lst or lst[0] != "ul": flush_list(); lst = ("ul", [])
            lst[1].append(st[2:]); continue
        para.append(st)
    flush_para(); flush_table(); flush_list()
    return "\n".join(out)

def build_rubric():
    text = RUBRIC_MD.read_text(encoding="utf-8")
    text = re.sub(r"^# .*\n", "", text, count=1)          # page supplies the h1
    # The version history (every "**Version 1.x" paragraph and its list) moves from the top of the
    # page to a closed section at the end, words unchanged. The rubric file itself is not edited.
    hist_start = text.find("**Version ")
    hist_end = text.find("Every graded cell in the registry names the rubric version")
    if hist_start < 0 or hist_end < hist_start or text.count("Every graded cell in the registry names the rubric version") != 1:
        raise SystemExit("rubric: version history not found where expected; the move to the end must be re-reviewed")
    history, text = text[hist_start:hist_end], text[:hist_start] + text[hist_end:]
    body = f"""
<h1>Grading rubric, version {esc(D.get("rubric", {}).get("version", ""))}</h1>
<p class="lede">The reference a reader, a reviewer or a second rater needs to reproduce a cell or to argue with it. Every graded
cell names the rubric version it was graded under; grades move only under a published version, through the public corrections
process, by a human.</p>
{freeze_banner()}
<div class="rubric">{md_to_html(text)}</div>
<details class="history" id="version-history"><summary>Version history</summary>
<div class="rubric">{md_to_html(history)}</div></details>
<p class="meta">Source: <a href="RUBRIC-v{esc(D.get("rubric", {}).get("version", ""))}.md">RUBRIC-v{esc(D.get("rubric", {}).get("version", ""))}.md</a> in the dataset bundle. CC BY 4.0.</p>
"""
    body = with_toc(body, extra=[("version-history", "Version history")])
    (SITE / "rubric.html").write_text(page("Grading rubric | OWHS", body,
        "The registry's grading rubric: grade scale, status tokens, evidence states, indirectness, how a cell is derived, what may move a grade, the role of AI.",
        here="rubric"), encoding="utf-8")

def build_admission():
    text = ADMISSION_MD.read_text(encoding="utf-8")
    text = re.sub(r"^# .*\n", "", text, count=1)          # page supplies the h1
    text = re.sub(r"\n---\n\n\*Maintained under.*$", "\n", text, flags=re.S)   # page footer carries this
    text = text.replace("set out in the grading rubric.", "set out in the [grading rubric](rubric.html).")
    # Dated editorial clarification of current explanatory text. ADMISSION-v1.1.md is the published
    # policy source and is never rewritten here; if its wording moves, this refuses rather than
    # silently rendering an uncorrected scope description.
    _before = '**Stage one, the instruments in common UK use.** The first 27 records: the instruments the OWHS question bank draws items from, so that every published item has an evidence record behind it, and the instruments UK employers and vendors most often field. Chosen for use, not for evidence, which is why the founding finding reads as it does.'
    if text.count(_before) != 1:
        raise SystemExit("admission scope paragraph not found exactly once in ADMISSION source; "
                         "the clarification below no longer matches and must be re-reviewed")
    text = text.replace(_before, '**Stage one, the initial instrument set.** The initial set contains 27 instruments, including measures represented in the OWHS question bank. It is a bounded selection of the field, not a survey of UK employer usage or a census of measurement evidence.', 1)
    body = f"""
<h1>How a questionnaire gets into the library</h1>
<p class="lede">Anyone can suggest one, from any country and in any language. Getting in says nothing about how good it is. That is what the grades are for.</p>
<h2 id="short-version">The short version</h2>
<ol class="steps-plain">
<li>You fill in a <a href="https://github.com/openworkplacehealth/OWHS/issues/new?template=5-registry-instrument-proposal.yml">public form</a>. Give the questionnaire's name, what it measures, two published studies that tested it on people of working age, its licence and any interest you have in it.</li>
<li>We check that the studies are real and tested what you say, and that we can tell what the licence is. We don't judge quality at this point.</li>
<li>It goes on a waiting list with nothing graded.</li>
<li>It isn't graded until two outside specialists have joined and its turn comes.</li>
</ol>
<p>Two other ways in: a questionnaire whose questions are in our question bank gets a record automatically, and the monthly search can put one forward for the same checks.</p>
<p>If we say no, we publish the reason. Questionnaires that Alltoogether's products use are graded last in their group.</p>
<h2 id="the-full-rule">The full rule</h2>
<div class="callout"><b>Clarification, 7 September 2026.</b> The stage-one description below has been corrected. The initial set does not establish which instruments UK employers and vendors most often field or support a field-wide conclusion about measurement evidence. The <a href="ADMISSION-v1.1.md">dated policy source</a> is retained as published. Admission criteria, grading order and the independent-rater condition are unchanged.</div>
<div class="callout"><b>Clarification, 18 December 2026.</b> This rule says it was drafted with external review. The reviewer was an AI system, Claude Science, run by the project. No person outside the project reviewed it.</div>
{freeze_banner()}
<div class="rubric">{md_to_html(text)}</div>
<p class="meta">Source: <a href="{esc(ADMISSION_MD.name)}">{esc(ADMISSION_MD.name)}</a> in the dataset bundle. CC BY 4.0.
Registry text; the construct-domain admission rule for the standard itself is decided by RFC under the
<a href="../governance.html">governance page</a>, not here.</p>
"""
    body = with_toc(body, after='<h2 id="the-full-rule">The full rule</h2>')
    (SITE / "admission.html").write_text(page("How a questionnaire gets into the library | OWHS", body,
        "Anyone can suggest a questionnaire, from any country and in any language. Getting in says nothing about how good it is. The short version, then the full rule.",
        here="admission", css_extra=PLAIN_CSS), encoding="utf-8")

def build_corrections():
    # Two parallel arrays carry the same nine ids. corrections_log holds only id, date and summary for
    # the entries from C-0004 on, so rendering from it alone left every grade-moving correction on the
    # page with an empty description and empty Was and Now. Merge by id and take the fuller record.
    merged = {c.get("id"): dict(c) for c in D.get("corrections_log", [])}
    for c in D.get("corrections", []):
        base = merged.setdefault(c.get("id"), {})
        for k, v in c.items():
            if v not in (None, "", []) and not base.get(k): base[k] = v
    entries = []
    # Stable per-correction anchors, so a public notice can cite C-0007 directly. The ids must be
    # unique and well formed before they become link targets that other pages depend on.
    ids = [c.get("id") for c in merged.values()]
    assert all(isinstance(i, str) and re.fullmatch(r"C-[0-9]{4}", i) for i in ids), f"correction ids malformed: {ids}"
    assert len(ids) == len(set(ids)), f"duplicate correction ids: {ids}"
    for c in sorted(merged.values(), key=lambda x: x.get("id", ""), reverse=True):
        # heading and one plain line on view; the entry itself, word for word, in a closed details. The correction's id sits inside the
        # details, so a link to #C-0007 opens it in browsers that open a closed details for a link (and evidence.js does elsewhere).
        when = f'<span class="meta">{timed(esc(c.get("date")))}</span>' if c.get("date") else ""
        line = plain_line(c.get("id"), c.get("description", ""))
        entries.append(f"""<div class="entry"><div class="prophead">
<h3>{esc(c.get("id"))} &middot; {(f'<a href="{esc(c.get("instrument_id"))}.html">{esc(BY_ID.get(c.get("instrument_id"), {}).get("display_name", c.get("instrument_id")))}</a>' if c.get("instrument_id") else "every record")}</h3>{when}</div>
{f'<p class="plain">{line}</p>' if line else ""}
<details><summary>Full entry</summary><div class="prop" id="{esc(c.get("id"))}">
<p class="findings">{md(c.get("description", ""))}</p>
<p class="findings"><b>Was:</b> {md(c.get("old_value", ""))}</p>
<p class="findings"><b>Now:</b> {md(c.get("new_value", ""))}</p>
{f'<p class="meta">Source: {md(source_display(c.get("source","")))}</p>' if c.get("source") else ""}
</div></details>
</div>""")
    ver = []
    for v in D.get("verifications", []):
        note = verification_note(v)
        ver.append(f"""<div class="entry">
<h3>{esc(v.get("id"))} &middot; <a href="{esc(v.get("record"))}.html">{esc(BY_ID.get(v.get("record"), {}).get("display_name", v.get("record")))}</a> <span class="meta">{esc(v.get("date",""))}</span></h3>
{f'<p class="plain">{md(plain_sentence(note))}</p>' if plain_sentence(note) else ""}
<details><summary>Full entry</summary><div class="prop">
<p class="findings">{md(note)} Field: <code style="font-family:var(--mono);font-size:12px">{esc(v.get("field",""))}</code></p>
{f'<p class="meta">Source: {md(source_display(v.get("source","")))}</p>' if v.get("source") else ""}
</div></details>
</div>""")
    chg = []
    changes = [c.get("change", "") for c in D.get("changelog", [])]
    for old, _ in DATASET_CHANGELOG_WORDING:   # each phrase sits in exactly one entry of the dataset changelog
        if sum(t.count(old) for t in changes) != 1:
            raise SystemExit(f"dataset changelog: {old!r} not found exactly once; the render-time wording no longer matches the dataset and must be re-reviewed")
    for c in reversed(D.get("changelog", [])):
        change = c.get("change", "")
        for old, new in DATASET_CHANGELOG_WORDING:
            change = change.replace(old, new)
        line = plain_sentence(change)
        chg.append(f'<div class="entry"><div class="prophead"><h3>Dataset {esc(c.get("version"))}</h3><span class="meta">{timed(esc(c.get("date")))}</span></div>'
                   + (f'<p class="plain">{md(line)}</p>' if line else "") +
                   f'<details><summary>Full entry</summary><div class="prop"><p class="findings">{md(change)}</p></div></details></div>')
    errata = D.get("errata") or []
    err = "".join(f'<div class="entry"><div class="prophead"><h3>{esc(e.get("id"))}</h3><span class="meta">{timed(esc(e.get("date","")))}</span></div>'
                  f'<p class="plain">{md(plain_sentence(e.get("description","")))}</p>'
                  f'<details><summary>Full entry</summary><div class="prop"><p class="findings">{md(e.get("description",""))}</p></div></details></div>' for e in errata)
    ror = D.get("right_of_reply") or {}
    replies = ror.get("responses") or []
    rr = "".join(f'<div class="entry"><h3><a href="{esc(x.get("instrument_id"))}.html">{esc(BY_ID.get(x.get("instrument_id"), {}).get("display_name", x.get("instrument_id")))}</a> <span class="meta">{esc(x.get("date",""))} &middot; from {esc(x.get("from",""))}</span></h3>'
                 f'<p class="plain">{md(plain_sentence(x.get("response","")))}</p>'
                 f'<details><summary>Full entry</summary><div class="prop"><p class="findings">{md(x.get("response",""))}</p><p class="findings"><b>Registry reply:</b> {md(x.get("registry_reply",""))}</p></div></details></div>' for x in replies)
    policy = ror.get("policy") or ""
    if not policy:
        raise SystemExit("corrections: the dataset carries no right-of-reply policy to print")
    err_html = f'<h2 id="errata-list">Errata</h2>\n{err}' if errata else ""
    rr_html = f'<h2 id="replies">Replies</h2>\n{rr}' if replies else ""
    reply_line = ('<p id="right-of-reply">If you own, look after or wrote a questionnaire in the library, you can '
                  '<a href="https://github.com/openworkplacehealth/OWHS/issues/new?template=4-registry-correction.yml">reply to its record</a>. '
                  'We publish replies unedited, next to the record.</p>\n'
                  f'<details class="policy" id="errata"><summary>How replies and errata work</summary>\n<p>{esc(policy)}</p>\n<p>{esc(ERRATUM_DEFINITION)}</p>\n</details>')
    body = f"""
<h1>Corrections</h1>
<p class="lede">When a record is wrong, we change it and log the old value, the new value and the source here. Newest first.</p>
<p class="actions-plain"><a class="btn primary" href="https://github.com/openworkplacehealth/OWHS/issues/new?template=4-registry-correction.yml">Report a mistake</a> <span class="small">or <a href="mailto:hello@openworkplacehealth.org">email us</a></span></p>
<p>Mistakes of fact come before other work. Reporting one doesn't change a grade by itself, because the grades are frozen until two outside specialists join.</p>
<h2 id="corrections">Corrections</h2>
<p class="who"><b>Who found C-0005 to C-0009.</b> {REVIEWER_NOTE}</p>
{"<p>All the grade changes below were made before the grades were first published. None has moved since.</p>" if all_moves_before_publication() else ""}
{''.join(entries)}
{err_html}
{rr_html}
<h2 id="verifications">Verifications</h2>
{''.join(ver)}
<h2 id="dataset-changes">Dataset changes</h2>
{''.join(chg)}
{reply_line}
"""
    body = with_toc(body)
    (SITE / "corrections.html").write_text(page("Corrections | OWHS", body,
        "When a record in the evidence library is wrong, we change it and log the old value, the new value and the source. Newest first.",
        here="corrections", css_extra=PLAIN_CSS), encoding="utf-8")

def build_downloads():
    rv = esc(D.get("rubric", {}).get("version", ""))
    body = f"""
<h1>Download the evidence library</h1>
<p class="lede">Everything in the library is free to download and reuse.</p>
<ul class="dl-list">
<li><a href="instrument-evidence-matrix-full.csv">Every grade in a spreadsheet</a> (CSV): one row for each questionnaire</li>
<li><a href="instrument-registry.pdf">A printable summary</a> (PDF)</li>
<li><a href="{DATASET}">The full data</a> (JSON), for software: every finding, study, licence and correction. It also records how questionnaires are related, such as a short form and its long form.</li>
<li><a href="RUBRIC-v{rv}.md">The grading rules</a> (Markdown)</li>
<li><a href="{esc(ADMISSION_MD.name)}">The rule for getting in</a> (Markdown)</li>
</ul>
<p>One person gave these grades, and no outside specialist has checked them yet. Don't use them to rank questionnaires.</p>
<h2 id="licensing">Using it</h2>
<p>Our words are <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> and the data structure is <a href="https://www.apache.org/licenses/LICENSE-2.0">Apache 2.0</a>. You can use both, including in something you sell, under their terms.</p>
<p>The questionnaires themselves belong to their owners. Check each one's licence on its page.</p>
<p class="small-print">Registry text is licensed <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; the dataset structure is
licensed <a href="https://www.apache.org/licenses/LICENSE-2.0">Apache 2.0</a>. Instrument item text is never reproduced in
this registry; each instrument's own licence status is recorded on its page, verified against the steward's current terms
where possible.</p>
<p id="how-to-cite"><a href="../cite.html">How to cite it</a></p>
<h2 id="previous-versions">Older versions</h2>
<details class="older"><summary>Earlier dataset files</summary>
<p>Earlier dataset files stay at their URLs so that citations resolve: {", ".join(f'<a href="{v}">{v}</a>' for v in PREVIOUS)}.</p>
</details>
<p>What changed between versions is on the <a href="corrections.html">corrections page</a> under dataset changes.</p>
"""
    (SITE / "downloads.html").write_text(page("Download the evidence library | OWHS", body,
        "Everything in the evidence library is free to download and reuse: a spreadsheet of every grade, a printable summary and the full data.",
        here="downloads", css_extra=PLAIN_CSS), encoding="utf-8")

def build_pdf():
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1x", parent=styles["Heading1"], fontSize=16, spaceAfter=4, textColor=colors.HexColor("#3b1a4a"))
    h2 = ParagraphStyle("h2x", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#3b1a4a"), spaceBefore=8, spaceAfter=2)
    small = ParagraphStyle("s", parent=styles["BodyText"], fontSize=7.5, leading=9.5, textColor=colors.HexColor("#5c4568"))
    cell = ParagraphStyle("c", parent=styles["BodyText"], fontSize=6.6, leading=8, textColor=colors.HexColor("#3b1a4a"))
    doc = SimpleDocTemplate(str(SITE / "instrument-registry.pdf"), pagesize=landscape(A4),
                            leftMargin=14*mm, rightMargin=14*mm, topMargin=12*mm, bottomMargin=12*mm,
                            title="OWHS Instrument Registry")
    story = [Paragraph("OWHS Instrument Registry", h1),
             Paragraph(f"Dataset v{D['version']}, reviewed {REVIEW_DATE}. A resource maintained under the Open Workplace Health "
                       "Standard, distinct from the normative specification. Absent = none found in a web search that was not systematic; "
                       "Does not apply = the property has no target for this instrument. * contested, ~ thin. Grades assigned by a single "
                       f"rater employed by the steward under rubric v{D.get('rubric', {}).get('version', '')}; {FROZEN_PHRASE} "
                       "until independent raters join.", small),
             Spacer(1, 6)]
    data = [["Instrument"] + [h for _, h in MATRIX_COLS]]
    for r in PARENTS:
        row = [Paragraph(r["display_name"], cell)]
        for k, _ in MATRIX_COLS:
            p = r[k]; g = p.get("grade")
            txt = "Does not apply" if g == "Not-applicable" or (g == "Absent" and p.get("absence_type") == "category-error") else {None: ""}.get(g, g)
            if g not in ("Not-applicable", "Absent", None):
                txt += {"contested": " *", "thin": " ~"}.get(p.get("status"), "")
            row.append(Paragraph(txt or "", cell))
        data.append(row)
    t = Table(data, colWidths=[62*mm] + [24.5*mm]*8, repeatRows=1)
    t.setStyle(TableStyle([("FONTSIZE", (0,0), (-1,0), 7), ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#e9dff4")),
                           ("TEXTCOLOR", (0,0), (-1,0), colors.HexColor("#3b1a4a")),
                           ("LINEBELOW", (0,0), (-1,0), 1, colors.HexColor("#3b1a4a")),
                           ("LINEBELOW", (0,1), (-1,-1), 0.25, colors.HexColor("#d9c9e8")),
                           ("VALIGN", (0,0), (-1,-1), "TOP")]))
    story += [t, Spacer(1, 10), Paragraph("Record summaries", h2)]
    for r in PARENTS:
        ident = r["identity"]
        lic = str(ident.get("licence_status", ""))
        if on_hold(r):
            licline = f"Licence for employer use: {HOLD_LABEL.lower()}. {HOLD_LINE}"
        else:
            licline = "Licence not yet verified against current steward terms." if lic.lower().startswith("not verified") \
                      else f"Licence verified {ident.get('licence_verified_date')}."
        def _word(c):   # the same words as the matrix above
            na = c.get("grade") == "Not-applicable" or (c.get("grade") == "Absent" and c.get("absence_type") == "category-error")
            return "Does not apply" if na else c.get("grade")
        grades = "; ".join(f"{h}: {_word(r[k])}" for k, h in MATRIX_COLS)
        story.append(Paragraph(f"<b>{r['display_name']}</b> ({r['instrument_type']}). {licline} {grades}.", small))
    doc.build(story)

# CONFORMANCE GATE (schema 0.7 rule 24; rubric 1.6). registry_gate.gate() is the one code path: migrate_v0.9.py runs it
# before it writes and the build runs it before it publishes, so a rule the rubric states and the dataset breaks fails both.
sys.path.insert(0, str(HERE))
import registry_gate as _G
POP_SENSITIVE = _G.POP_SENSITIVE

def conformance_gate():
    problems, counts = _G.gate(BY_ID)
    for rec in RECORDS:
        rid = rec["instrument_id"]
        for rel in rec.get("relations") or []:
            if rel.get("type") not in REL_LABEL: problems.append(f"{rid}: unknown relation type {rel.get('type')!r}")
    if problems:
        raise SystemExit("CONFORMANCE GATE FAILED:\n  " + "\n  ".join(problems))
    print(f"gate: conformance clean ({counts['graded']} graded cells of {counts['cells']}, {counts['high']} High with precondition_evidence, "
          f"{counts['population_tagged_entries']} population-tagged entries, {counts['mixed_cells']} mixed cells naming a second form, "
          f"{counts['fallback_cells']} fallback flags)")

def write_matrix_csv():
    """Grade matrix CSV generated from the dataset (never hand-maintained): one row per parent instrument, one grade column
    per property with the flag or absence type beside it. Columns are in schema order; nothing is sorted on a grade."""
    import csv, io
    cols = [("structural_validity", "structural"), ("convergent_discriminant_validity", "convergent"),
            ("criterion_validity_reference_standard", "crit_reference"), ("criterion_validity_organisational", "crit_organisational"),
            ("internal_consistency", "internal_consistency"), ("test_retest_reliability", "test_retest"),
            ("measurement_invariance", "invariance"), ("responsiveness_mic", "responsiveness"), ("populations_languages_norms", "populations")]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["instrument_id", "display_name", "type"] + [c for _, c in cols for c in (c, c + "_flag")]
               + ["licence_class", "licence_verified", "n_citations", "dataset_version", "rubric_version"])
    for r in PARENTS:
        row = [r["instrument_id"], r["display_name"], r["instrument_type"]]
        for k, _ in cols:
            p = r.get(k) or {}
            g = p.get("grade") or ("not assessed" if p.get("evidence_state") == "not_assessed" else "")
            flag = ind_head(p.get("indirectness")) or p.get("absence_type") or ""
            row += [g, flag]
        ident = r.get("identity", {})
        row += [ident.get("licence_class", ""), ident.get("licence_verified_date", ""), len(r.get("citations") or []),
                D["version"], D.get("rubric", {}).get("version", "")]
        w.writerow(row)
    (SITE / "instrument-evidence-matrix-full.csv").write_text(buf.getvalue(), encoding="utf-8")

def check():
    """Regenerate into a temporary copy of site/ whose instrument-registry directory starts empty, apply the stamping
    tool to it, and fail if any generated file differs from the committed one or if a committed file was not produced
    (the PDF excepted: its bytes carry a build date, so this check does not verify PDF reproducibility). Nothing in the
    real tree is written. CI reports a failure so a change to the dataset, the rubric or this generator is visible
    without the pages that show it."""
    import shutil, subprocess, tempfile, filecmp
    committed = ROOT / "site" / "instrument-registry"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_site = Path(tmp) / "site"
        shutil.copytree(ROOT / "site", tmp_site)
        shutil.rmtree(tmp_site / "instrument-registry")      # start empty: every file the check accepts must be produced by this build
        (tmp_site / "instrument-registry").mkdir()
        env = dict(os.environ, OWHS_SITE_DIR=str(tmp_site), PYTHONDONTWRITEBYTECODE="1")   # the check writes nothing in the real tree, not even bytecode
        r = subprocess.run([sys.executable, str(Path(__file__).resolve())], env=env, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("[check] build failed:\n" + r.stdout + r.stderr)
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "stamp_canonical.py")], env=env, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("[check] stamp failed:\n" + r.stdout + r.stderr)
        fresh = tmp_site / "instrument-registry"
        names = sorted(p.name for p in fresh.iterdir() if p.suffix != ".pdf")
        stale = [n for n in names if not (committed / n).exists() or not filecmp.cmp(fresh / n, committed / n, shallow=False)]
        orphan = sorted(p.name for p in committed.iterdir() if p.suffix != ".pdf" and p.name not in names)
        if stale or orphan:
            sys.exit("site/instrument-registry does not match a fresh build; run registry/build_registry_site.py then tools/stamp_canonical.py\n"
                     + "".join(f"  differs: {n}\n" for n in stale) + "".join(f"  committed but not generated by this build: {n}\n" for n in orphan))
        print(f"up to date: site/instrument-registry ({len(names)} generated files match the source)")

def self_test():
    """Voice normalisation never garbles a sentence; short study names split authors on ';' and ','. Link conversion keeps a URL whole when it contains balanced parentheses (DOIs such as 10.1016/s0140-6736(16)31279-x)
    and still stops at the closing parenthesis of the citation, a comma or whitespace; a URL without parentheses is unchanged."""
    cases = [
        (md, "change ([West C. 2016](https://doi.org/10.1016/s0140-6736(16)31279-x)). However",
         'change (<a href="https://doi.org/10.1016/s0140-6736(16)31279-x">West C. 2016</a>). However'),
        (md, "see [a](https://example.org/p) and [b](https://example.org/q).",
         'see <a href="https://example.org/p">a</a> and <a href="https://example.org/q">b</a>.'),
        (md_to_html, "text ([Bastien 2001](https://doi.org/10.1016/s1389-9457(00)00065-4)). Next",
         '<p>text (<a href="https://doi.org/10.1016/s1389-9457(00)00065-4">Bastien 2001</a>). Next</p>'),
        (md_to_html, "(doi:10.1016/s1389-9457(00)00065-4, and doi:10.1002/mpr.145)",
         '<p>(<a href="https://doi.org/10.1016/s1389-9457(00)00065-4">doi:10.1016/s1389-9457(00)00065-4</a>, and <a href="https://doi.org/10.1002/mpr.145">doi:10.1002/mpr.145</a>)</p>'),
        # the voice normalisation never garbles a sentence
        (neutral_voice, "No canonical K10 was located in this session's searches.", "No canonical K10 was located in the searches for this record."),
        (neutral_voice, "Outcomes were not located in this session's retrieval; the review", "Outcomes were not located in the retrieval for this record; the review"),
        (neutral_voice, "was not located for the WAI in this session. Several", "was not located for the WAI when this record was researched. Several"),
        (neutral_voice, "was located this session. The", "was located when this record was researched. The"),
        # short study names: authors split on ';' and ','; initials dropped; '&' for two authors, 'et al' for more
        (short_study, {"authors": "Phang JK; Kwan YH; Fong W; Tan CS; Lui NL; Thumboo J et al", "year": 2020}, "Phang et al 2020"),
        (short_study, {"authors": "Thorsen SV, Bjorner JB", "year": 2010}, "Thorsen & Bjorner 2010"),
        (short_study, {"authors": "Baka Ł.; Basińska B.", "year": 2016}, "Baka & Basińska 2016"),
        (short_study, {"authors": "Schougaard, Laurberg, Lomborg, et al.", "year": 2022}, "Schougaard et al 2022"),
        (short_study, {"authors": "Kinnunen U, N&#xe4;tti J", "year": 2005}, "Kinnunen & Nätti 2005"),
        (authors_text, {"authors": "J&#xe4;&#xe4;skel&#xe4;inen A"}, "Jääskeläinen A"),
    ]
    failures = []
    for fn, given, want in cases:
        got = fn(given)
        if got != want:
            failures.append(f"{fn.__name__}({given!r})\n  got  {got!r}\n  want {want!r}")
    if failures:
        print("self-test FAILED"); print("\n".join(failures)); sys.exit(1)
    print(f"self-test ok: {len(cases)} cases (parenthesised DOIs whole, plain links unchanged, voice normalisation, short study names)")


def main():
    if "--check" in sys.argv:
        return check()
    if "--self-test" in sys.argv:
        return self_test()
    conformance_gate()
    check_summary_length()
    build_index(); build_how(); build_admission(); build_rubric(); build_corrections(); build_downloads(); build_single_items()
    for r in RECORDS: record_page(r)
    # data files into site
    for fn in [DATASET] + PREVIOUS:
        (SITE / fn).write_text((HERE / fn).read_text(encoding="utf-8"), encoding="utf-8")
    for fn in ARCHIVED_DOCS:      # includes the current rubric and admission policy
        (SITE / fn).write_text((HERE / fn).read_text(encoding="utf-8"), encoding="utf-8")
    write_matrix_csv()
    build_pdf()

    # external links in new tabs
    for f in SITE.glob("*.html"):
        t = f.read_text(encoding="utf-8")
        t = t.replace('<a href="http', '<a target="_blank" rel="noopener" href="http')
        f.write_text(t, encoding="utf-8")

    # NEUTRALITY GATE: internal framing and vendor names must not appear in output.
    # Internal framing never appears in output. Vendor and product names are checked against an optional local
    # word list (OWHS_NEUTRALITY_TERMS, one regular expression per line) that the steward keeps outside this
    # repository, so the public build cannot itself name what it guards against. Absent the list, only the
    # generic terms are checked.
    FORBIDDEN = [r"IP boundary", r"boundary note"]
    extra = os.environ.get("OWHS_NEUTRALITY_TERMS")
    if extra and Path(extra).exists():
        FORBIDDEN += [l.strip() for l in Path(extra).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    hits = []
    for f in sorted(list(SITE.glob("*.html")) + [SITE / RUBRIC_MD.name, SITE / ADMISSION_MD.name, SITE / DATASET]):
        t = f.read_text(encoding="utf-8")
        for pat in FORBIDDEN:
            if re.search(pat, t, re.I):
                hits.append(f"{f.name}: {pat}")
    if hits:
        raise SystemExit("NEUTRALITY GATE FAILED:\n  " + "\n  ".join(hits))
    # em/en dash gate on output
    # (the dataset is exempt: citation titles are verbatim and two carry the publisher's en dash)
    dash = [f.name for f in list(SITE.glob("*.html")) + [SITE / RUBRIC_MD.name, SITE / ADMISSION_MD.name]
            if chr(8212) in f.read_text(encoding="utf-8") or chr(8211) in f.read_text(encoding="utf-8")]
    if dash:
        raise SystemExit("DASH GATE FAILED: " + ", ".join(dash))
    # FILTER-NEVER-SORT GATE: filter-only presentation, no ordering or composite score based on grades. The registry may let a reader
    # filter on what evidence exists; it may never order instruments on a grade. No sort
    # control, no sortable attribute, no composite or overall score anywhere in output.
    RANKING = [r"data-sort", r"\bsortable\b", r"class=\"[^\"]*\bsort", r"onclick=\"[^\"]*sort",
               r"registry (composite|overall|total) score", r"league table", r"leaderboard",
               r"ranked by", r"strongest evidence overall", r"top instruments"]
    # (plain "composite score" / "aggregate score" are legitimate psychometric phrases in
    #  findings text, e.g. the ONS-4 record, so the gate targets registry-level ranking only)
    rank_hits = []
    for f in sorted(SITE.glob("*.html")):
        t = f.read_text(encoding="utf-8")
        for pat in RANKING:
            if re.search(pat, t, re.I):
                rank_hits.append(f"{f.name}: {pat}")
    if rank_hits:
        raise SystemExit("FILTER-NEVER-SORT GATE FAILED:\n  " + "\n  ".join(rank_hits))
    # TEXT GATE: the voice normalisation never garbles a sentence ("in when this record was researched", "researched's"), and a
    # character reference held in the dataset (such as &#xe4; in an author's name) is decoded before it is escaped, never shown raw.
    GARBLED = [r"in when this record", r"researched's", r"&amp;#x", r"&amp;#\d"]
    text_hits = [f"{f.name}: {pat}" for f in sorted(SITE.glob("*.html")) for pat in GARBLED if re.search(pat, f.read_text(encoding="utf-8"))]
    if text_hits:
        raise SystemExit("TEXT GATE FAILED:\n  " + "\n  ".join(text_hits))
    # LICENCE HOLD GATE: a held record's page states no licence answer outside its Licence section's held block, and the registry
    # index row says Being checked. tools/site_data.py --self-test checks the other outputs (llms, search, the PDF and the rest).
    held = sd.held_answer_problems(SITE_ROOT, only_registry=True)
    if held:
        raise SystemExit("LICENCE HOLD GATE FAILED:\n  " + "\n  ".join(held))
    print("gates: neutrality clean, dashes clean, no sort or composite score, no garbled text, held licences hold")
    print(f"site built: {len(list(SITE.glob('*.html')))} pages + JSON/CSV/PDF")

if __name__ == "__main__":
    main()
