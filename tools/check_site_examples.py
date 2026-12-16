#!/usr/bin/env python3
"""What "Inside the standard" and "How it works" show is what the validator and the data say.

Usage:
  python tools/check_site_examples.py             check site/standard.html and site/how-it-works.html
  python tools/check_site_examples.py --self-test the check refuses a wrong result, a wrong checker line and a wrong count

1. "Try to break it" on site/standard.html. The page holds one AbsenceEpisode record (#brk-rec) and seven changes to it
   (#brk-list), each with the change written into its data attributes (data-op none, add, set or remove; data-field; data-value
   as JSON), a verdict word and the checker's own line. This check reads the record out of the page, makes each change exactly as
   its attributes describe, runs every one of the seven through tools/validate.py against schemas/v0.2/AbsenceEpisode.json and
   compares: the word (Accepted or Refused) with the validator's exit code, and the line shown with the validator's output, line
   for line. There must be exactly seven changes; the first must leave the record as it is; the record as written and the change
   the page marks as wrongly accepted (data-verdict "missed") must both be accepted, the second because a name hidden in a
   permitted value is a mistake the checker can't catch. Only change 1 is plainly accepted and only the episodeId change is
   "missed". Every change that sets or removes a field names a line of the record that carries that field as its data-key. The
   label and the explanation of every change are pinned below (CHANGES_PINNED), so neither can be edited without the other and
   without this file. The record is read from its lines without their // comments, so a // inside a value is kept as written.
   Change 3 says a staff number padded out to look like a code would pass; PADDED is such a number, and it must be accepted.

2. The counts. Every element on either page carrying data-count shows the figure the repository gives now: record-types (the
   record schemas in schemas/v0.2/), code-lists (codelists/_registry.json), questionnaires (top-level records in the current
   registry dataset), being-checked (those whose licence answer is held, tools/site_data.py LICENCE_HOLD, which must also be the
   number of rows the evidence library's own index page marks "Being checked"), survey-questions and shown-wording (the
   question bank's items, and those whose wording it shows). A figure may be written as a word ("Sixteen"). Each page must carry
   the counts its copy uses, so removing a marker fails too, and every number in How it works' row of figures (.stats .v) must
   carry a data-count.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGE = ROOT / "site" / "standard.html"
HOW = ROOT / "site" / "how-it-works.html"
LIBRARY = ROOT / "site" / "instrument-registry" / "index.html"
SCHEMA = ROOT / "schemas" / "v0.2" / "AbsenceEpisode.json"
VALIDATOR = ROOT / "tools" / "validate.py"
sys.path.insert(0, str(ROOT / "tools"))
sys.dont_write_bytecode = True

CHANGES = 7
# (op, field, value as JSON or None, label, explanation, data-verdict) for each change, in order. Edit the page and this together.
CHANGES_PINNED = [
    ("none", None, None, "Nothing. Leave it as it is",
     "Every field is one the standard knows, and the dates are in order.", "accepted"),
    ("add", "name", '"Jane Smith"', "Add the person's name",
     "There is no field for a name, so the whole record is turned away.", "refused"),
    ("set", "pseudonymId", '"EMP-004512"', "Use their staff number instead of a code",
     "A staff number isn't in the right form for a code. But the checker only sees the form. A staff number padded out to look "
     "like a code would pass, so the organisation has to scramble it properly.", "refused"),
    ("set", "reasonCode", '"bad back"', "Describe the reason in your own words",
     "The reason has to come from the agreed list, so that figures from different employers can be compared.", "refused"),
    ("remove", "sourceProvenance", None, "Leave out where the record came from",
     "An absence record has to say what kind of system it came from.", "refused"),
    ("set", "endDate", '"2026-02-27"', "Finish the absence before it starts",
     "An absence can't end before it starts.", "refused"),
    ("set", "episodeId", '"abs-jane-smith"', "Hide the name inside the record's own ID",
     "The checker looks at the shape of a record, not at what the words mean. It can't spot a name typed into a field that is "
     "allowed. The organisation holding the data has to make sure that never happens.", "missed"),
]
PADDED = "owhs:pseudo:0000000000004512"   # a staff number (4512) padded out to the code's form; change 3 says it would pass
NEEDS = {"standard.html": {"record-types"},
         "how-it-works.html": {"record-types", "code-lists", "questionnaires", "being-checked", "survey-questions", "shown-wording"}}
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
         "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Reader(HTMLParser):
    """The record's lines, the seven changes and every data-count element, read from a page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.lines, self.keys, self.items, self.counts, self.stat_values = [], [], [], [], []
        self.open = []          # [kind, depth, buffer] for every element being captured
        self.rec = self.lst = self.comment = self.stats = None

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        self.depth += 1
        a = dict(attrs)
        cls = set((a.get("class") or "").split())
        if a.get("id") == "brk-rec":
            self.rec = self.depth
        if self.rec and tag == "span" and "ln" in cls and not any(k == "line" for k, _, _ in self.open):
            self.open.append(["line", self.depth, []])
            self.keys.append(a.get("data-key"))
        if self.rec and tag == "span" and "c" in cls and self.comment is None:
            self.comment = self.depth       # a // comment in the record: not part of the JSON
        if "stats" in cls and self.stats is None:
            self.stats = self.depth
        if self.stats and "v" in cls:
            self.stat_values.append("data-count" in a)
        if a.get("id") == "brk-list":
            self.lst = self.depth
        if self.lst and tag == "li" and self.depth == self.lst + 1:
            self.items.append({"attrs": a, "change": "", "word": "", "why": "", "says": "", "verdict": None})
        if self.lst and self.items:
            for kind in ("brk-change", "brk-word", "brk-why", "brk-says"):
                if kind in cls:
                    self.open.append([kind, self.depth, []])
            if "brk-res" in cls:
                self.items[-1]["verdict"] = a.get("data-verdict")
        if "data-count" in a:
            self.open.append(["count:" + a["data-count"], self.depth, []])

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        for entry in [e for e in self.open if e[1] == self.depth]:
            kind, _, buf = entry
            text = "".join(buf)
            if kind == "line":
                self.lines.append(text)
            elif kind.startswith("count:"):
                self.counts.append((kind[6:], text.strip()))
            else:
                self.items[-1][kind[4:]] = " ".join(text.split())
            self.open.remove(entry)
        if self.rec == self.depth:
            self.rec = None
        if self.comment == self.depth:
            self.comment = None
        if self.stats == self.depth:
            self.stats = None
        if self.lst == self.depth:
            self.lst = None
        self.depth -= 1

    def handle_data(self, data):
        for kind, _, buf in self.open:
            if kind == "line" and self.comment is not None:
                continue
            buf.append(data)


def read(text):
    r = Reader()
    r.feed(text)
    r.close()
    return r


def validate(record):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(record, f)
        path = f.name
    try:
        out = subprocess.run([sys.executable, str(VALIDATOR), str(SCHEMA), path], capture_output=True, text=True)
    finally:
        os.unlink(path)
    return out.returncode, [ln for ln in out.stdout.strip().splitlines() if ln.strip()]


def changed(record, attrs):
    """The record with one change made exactly as the page's data attributes describe it."""
    op, field = attrs.get("data-op"), attrs.get("data-field")
    r = json.loads(json.dumps(record))
    if op == "none":
        return r
    if not field:
        raise ValueError(f"a {op} change names no field")
    if op in ("add", "set"):
        if op == "add" and field in r:
            raise ValueError(f"the add change names {field}, which the record already has")
        if op == "set" and field not in r:
            raise ValueError(f"the set change names {field}, which the record does not have")
        r[field] = json.loads(attrs["data-value"])
        return r
    if op == "remove":
        if field not in r:
            raise ValueError(f"the remove change names {field}, which the record does not have")
        del r[field]
        return r
    raise ValueError(f"unknown change {op!r}")


def record_of(page):
    """The record as JSON, from its lines with the // comments left out (a // inside a value stays)."""
    return json.loads("\n".join(page.lines))


def tool_problems(page_text, padded=PADDED):
    page = read(page_text)
    if not page.lines:
        return ["the page has no record to try (#brk-rec with its lines)"]
    try:
        record = record_of(page)
    except json.JSONDecodeError as e:
        return [f"the record on the page is not JSON: {e}"]
    found = []
    keys = {k for k in page.keys if k}
    for n, it in enumerate(page.items, 1):
        a = it["attrs"]
        if a.get("data-op") in ("set", "remove") and a.get("data-field") not in keys:
            found.append(f"change {n} ({it['change']}): no line of the record carries data-key {a.get('data-field')!r}")
        if n <= len(CHANGES_PINNED):
            op, field, value, label, why, verdict = CHANGES_PINNED[n - 1]
            shown = (a.get("data-op"), a.get("data-field"), a.get("data-value"), it["change"], it["why"], it["verdict"])
            if shown != (op, field, value, label, why, verdict):
                found.append(f"change {n}: the page's change, label, explanation or verdict differs from CHANGES_PINNED in this check:\n"
                             f"  page:   {shown}\n  pinned: {(op, field, value, label, why, verdict)}")
    plain = [n for n, it in enumerate(page.items, 1) if it["verdict"] == "accepted"]
    missed = [it["attrs"].get("data-field") for it in page.items if it["verdict"] == "missed"]
    if page.items and plain != [1]:
        found.append(f"only change 1 may be plainly accepted; the page marks changes {plain} accepted")
    if page.items and missed != ["episodeId"]:
        found.append(f"only the episodeId change may be marked as wrongly accepted; the page marks {missed}")
    rc, lines = validate(dict(record, pseudonymId=padded))
    if rc != 0:
        found.append(f"change 3 says a padded staff number would pass, but the validator refuses {padded!r}: " + " | ".join(lines))
    if len(page.items) != CHANGES:
        found.append(f"the page offers {len(page.items)} changes, not {CHANGES}")
    if page.items and page.items[0]["attrs"].get("data-op") != "none":
        found.append("the first change must leave the record as it is")
    for n, it in enumerate(page.items, 1):
        try:
            rc, lines = validate(changed(record, it["attrs"]))
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            found.append(f"change {n} ({it['change']}): {e}")
            continue
        word, verdict = it["word"], it["verdict"]
        says = [it["says"]] if it["says"] else []
        if rc not in (0, 1):
            found.append(f"change {n} ({it['change']}): the validator could not run: {lines}")
            continue
        accepted = rc == 0
        if accepted != word.startswith("Accepted") or (not accepted) != word.startswith("Refused"):
            found.append(f"change {n} ({it['change']}): the page says {word!r}, but the validator {'accepts' if accepted else 'refuses'} it")
        if (verdict in ("accepted", "missed")) != accepted:
            found.append(f"change {n} ({it['change']}): data-verdict {verdict!r} does not match the validator's {'acceptance' if accepted else 'refusal'}")
        if says != lines:
            found.append(f"change {n} ({it['change']}): the checker line shown differs from the validator's output:\n  shown:  "
                         + " | ".join(says) + "\n  actual: " + " | ".join(lines))
    if page.items and not any(it["verdict"] == "missed" for it in page.items):
        found.append("no change is marked as the one the checker wrongly accepts (data-verdict missed)")
    return found


def facts(library=None):
    """The figures the repository gives now, and a problem if the library page disagrees with the dataset about Being checked."""
    import site_data as sd
    top = [r for r in sd.load_dataset()["records"] if not r.get("parent_id")]
    bank = sd.load_bank()["items"]
    f = {
        "record-types": len(list((ROOT / "schemas" / "v0.2").glob("*.json"))),
        "code-lists": len(json.loads((ROOT / "codelists" / "_registry.json").read_text(encoding="utf-8"))["lists"]),
        "questionnaires": len(top),
        "being-checked": sum(1 for r in top if sd.on_hold(r)),
        "survey-questions": len(bank),
        "shown-wording": sum(1 for i in bank if i.get("render")),
    }
    library = LIBRARY.read_text(encoding="utf-8") if library is None else library
    shown = len(re.findall(r'<span class="lic lic-checking"', library))
    problems = [] if shown == f["being-checked"] else [
        f"the evidence library's index page marks {shown} rows Being checked, but the dataset holds {f['being-checked']} on hold"]
    return f, problems


def as_number(text):
    t = text.strip().lower()
    if t.isdigit():
        return int(t)
    return WORDS.index(t) if t in WORDS else None


def count_problems(pages, figures):
    """pages: {name: text}. Every data-count element shows its figure, each page carries the counts its copy uses, and every
    number in a row of figures (.stats .v) carries a data-count."""
    found = []
    for name, text in pages.items():
        seen = set()
        page = read(text)
        bare = page.stat_values.count(False)
        if bare:
            found.append(f"{name}: {bare} number(s) in the row of figures carry no data-count")
        for key, shown in page.counts:
            seen.add(key)
            if key not in figures:
                found.append(f"{name}: data-count {key!r} is not a count this check knows")
            elif as_number(shown) != figures[key]:
                found.append(f"{name}: shows {shown!r} for {key}, but the repository gives {figures[key]}")
        for key in sorted(NEEDS.get(name, set()) - seen):
            found.append(f"{name}: no element carries data-count {key!r}, which the page's copy uses")
    return found


def all_problems(std=None, how=None, figures=None):
    std = PAGE.read_text(encoding="utf-8") if std is None else std
    how = HOW.read_text(encoding="utf-8") if how is None else how
    found = tool_problems(std)
    if figures is None:
        figures, p = facts()
        found += p
    found += count_problems({"standard.html": std, "how-it-works.html": how}, figures)
    return found


def self_test():
    std, how = PAGE.read_text(encoding="utf-8"), HOW.read_text(encoding="utf-8")
    figures, _ = facts()
    off = dict(figures, **{"survey-questions": figures["survey-questions"] + 1})
    cases = [
        ("the committed pages pass", {}, False),
        ("a field the schema does not declare, in the record, is refused",
         {"std": std.replace('<span class="k">"fitNoteFlag"</span>', '<span class="k">"fitNoteProvided"</span>', 1)}, True),
        ("an altered checker line is refused",
         {"std": std.replace("'sourceProvenance' is a required property", "'sourceProvenance' is recommended", 1)}, True),
        ("a wrong verdict word is refused (the hidden name called Refused)",
         {"std": std.replace("Accepted, and it shouldn't be.", "Refused.", 1)}, True),
        ("a change whose value no longer gives the line shown is refused",
         {"std": std.replace('data-value="&quot;EMP-004512&quot;"', 'data-value="&quot;EMP-004513&quot;"', 1)}, True),
        ("an end date after the start, so the record passes, is refused",
         {"std": std.replace('data-value="&quot;2026-02-27&quot;"', 'data-value="&quot;2026-03-27&quot;"', 1)}, True),
        ("a hidden name that the validator refuses is refused (the page says Accepted)",
         {"std": std.replace('data-value="&quot;abs-jane-smith&quot;"', 'data-value="&quot;&quot;"', 1)}, True),
        ("a missing change is refused", {"std": re.sub(r'\s*<li data-op="set" data-field="episodeId".*?</li>', "", std, count=1, flags=re.S)}, True),
        ("a missing record is refused", {"std": std.replace('id="brk-rec"', 'id="brk-record"', 1)}, True),
        ("a count changed on How it works is refused",
         {"how": how.replace('data-count="survey-questions">85<', 'data-count="survey-questions">86<', 1)}, True),
        ("a count word changed on Inside the standard is refused",
         {"std": std.replace('data-count="record-types">Sixteen<', 'data-count="record-types">Seventeen<', 1)}, True),
        ("a count marker removed is refused",
         {"how": how.replace('data-count="being-checked"', 'data-was="being-checked"')}, True),
        ("a change in the data (one more survey question than the pages say) is refused", {"figures": off}, True),
        ("change 1 marked as the wrongly accepted one is refused",
         {"std": std.replace('data-verdict="accepted"', 'data-verdict="missed"', 1)}, True),
        ("the hidden name marked plainly accepted is refused",
         {"std": std.replace('data-verdict="missed"', 'data-verdict="accepted"', 1)}, True),
        ("a change whose field no line of the record carries as data-key is refused",
         {"std": std.replace('data-key="reasonCode"', 'data-key="reason"', 1)}, True),
        ("a number in the row of figures without data-count is refused",
         {"how": how.replace('<div class="stats">', '<div class="stats">\n    <div class="stat"><div class="v">5</div><div class="k">x</div></div>', 1)}, True),
        ("a change's label edited without its explanation is refused",
         {"std": std.replace('<p class="brk-change">Leave out where the record came from</p>', '<p class="brk-change">Leave out the source</p>', 1)}, True),
        ("a change's explanation edited without its label is refused",
         {"std": std.replace('An absence record has to say what kind of system', 'A record has to say what kind of system', 1)}, True),
    ]
    failures = 0
    for label, change, expect_problem in cases:
        got = all_problems(change.get("std", std), change.get("how", how), change.get("figures", figures))
        ok = bool(got) == expect_problem
        failures += not ok
        print(("ok  " if ok else "FAIL"), label, "" if ok else got)
    # the library page and the dataset are held to each other: a page marking one row fewer is named
    lib = LIBRARY.read_text(encoding="utf-8")
    for label, text, expect_problem in (("the evidence library's Being checked rows match the dataset", lib, False),
                                        ("a library page marking one row fewer Being checked is refused",
                                         lib.replace('<span class="lic lic-checking"', '<span class="lic lic-held"', 1), True)):
        got = facts(text)[1]
        ok = bool(got) == expect_problem
        failures += not ok
        print(("ok  " if ok else "FAIL"), label, "" if ok else got)
    # a // inside a value is kept: the record is read without its comments, not by cutting at //
    slashed = std.replace('<span class="v">"musculoskeletal"</span>', '<span class="v">"muscle//skeletal"</span>', 1)
    try:
        ok = record_of(read(slashed)).get("reasonCode") == "muscle//skeletal" and slashed != std
    except json.JSONDecodeError:
        ok = False
    failures += not ok
    print(("ok  " if ok else "FAIL"), "a // inside a value is read as part of the value")
    # change 3's claim: a padded staff number passes; a number not padded to the code's form does not
    for label, padded, expect_problem in (("the padded staff number passes, as change 3 says", PADDED, False),
                                          ("a staff number not padded to the code's form is named", "owhs:pseudo:4512", True)):
        got = [x for x in tool_problems(std, padded) if "padded staff number" in x]
        ok = bool(got) == expect_problem
        failures += not ok
        print(("ok  " if ok else "FAIL"), label, "" if ok else got)
    total = len(cases) + 5
    print(f"{total - failures}/{total} site-example checks passed")
    return 1 if failures else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    found = all_problems()
    if found:
        print("PROBLEM " + "\nPROBLEM ".join(found))
        return 1
    figures, _ = facts()
    print(f"ok: the {CHANGES} changes on site/standard.html give the validator's own verdicts and lines (the record and the hidden "
          f"name accepted), and every count on it and on site/how-it-works.html matches the repository ("
          + ", ".join(f"{k} {v}" for k, v in figures.items()) + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
