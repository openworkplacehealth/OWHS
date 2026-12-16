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
   permitted value is the one thing the checker cannot catch.

2. The counts. Every element on either page carrying data-count shows the figure the repository gives now: record-types (the
   record schemas in schemas/v0.2/), code-lists (codelists/_registry.json), questionnaires (top-level records in the current
   registry dataset), being-checked (those whose licence answer is held, tools/site_data.py LICENCE_HOLD, which must also be the
   number of rows the evidence library's own index page marks "Being checked"), survey-questions and shown-wording (the
   question bank's items, and those whose wording it shows). A figure may be written as a word ("Sixteen"). Each page must carry
   the counts its copy uses, so removing a marker fails too.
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
        self.lines, self.items, self.counts = [], [], []
        self.open = []          # [kind, depth, buffer] for every element being captured
        self.rec = self.lst = None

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
        if a.get("id") == "brk-list":
            self.lst = self.depth
        if self.lst and tag == "li" and self.depth == self.lst + 1:
            self.items.append({"attrs": a, "change": "", "word": "", "says": "", "verdict": None})
        if self.lst and self.items:
            for kind in ("brk-change", "brk-word", "brk-says"):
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
        if self.lst == self.depth:
            self.lst = None
        self.depth -= 1

    def handle_data(self, data):
        for _, _, buf in self.open:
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


def tool_problems(page_text):
    page = read(page_text)
    if not page.lines:
        return ["the page has no record to try (#brk-rec with its lines)"]
    try:
        record = json.loads(re.sub(r"//[^\n]*", "", "\n".join(page.lines)))
    except json.JSONDecodeError as e:
        return [f"the record on the page is not JSON: {e}"]
    found = []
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
    """pages: {name: text}. Every data-count element shows its figure, and each page carries the counts its copy uses."""
    found = []
    for name, text in pages.items():
        seen = set()
        for key, shown in read(text).counts:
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
    total = len(cases) + 2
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
