#!/usr/bin/env python3
"""The figures and names on the plain-words pages are the ones the data gives.

Usage:
  python tools/check_plain_pages.py             check site/methods.html, site/question-bank/index.html and the group pages
  python tools/check_plain_pages.py --self-test the check refuses a wrong count, a missing marker, a zero, a renamed topic, a data change
                                                and a completed search the watermark file does not record

1. Counts. Every element carrying data-count on How we grade (site/methods.html) and on the question bank's front page shows the
   figure the repository gives now: questionnaires (top-level records in the current registry dataset), being-checked (those whose
   licence answer is held, tools/site_data.py), org-absent and org-low (records whose organisational criterion validity is Absent,
   or Low or Very low), survey-questions and shown-wording (the question bank's items, and those whose wording it shows), and for
   each topic topic-questions:<id> and topic-wording:<id>. Each page must carry the counts its copy uses, so removing a marker fails
   too. A topic with no wording shown carries no wording count at all: the card never says zero.
2. Topic names. The question bank's topics keep their ids and order from site/question-bank/question-bank.json, but the pages use
   plainer names, held here in TOPICS (the dataset keeps its own). Every topic in the data has one card on the front page, linking to
   its group page, under the name held here, and each group page's h1 is that name.
   Each group page's title tag starts with the same name. Each group page's callout states the topic's number of questions and,
   when any is shown, the number with wording; a topic with no wording shown says so without a zero count.
3. The question bank's title and description state the number of questions, which must be the number in the data.
4. Completed searches. A statement that a month's evidence search was completed is marked data-claim="cycle-complete:YYYY-MM"
   (How we grade, and the maintenance page site/automation.html, where a data-date="YYYY-MM-DD" gives the day it was
   completed). Each needs a record of that cycle (and that day as advanced_on) in evidence/watermarks.json, or in PAST_CYCLES
   below: the watermark file keeps only the latest cycle of each query, so a cycle a page still names is copied to PAST_CYCLES
   from the committed watermark file before a later one replaces it. Where the file has the cycle, the file decides.
   Both pages must carry the marker.
"""
import json
import pathlib
import re
import sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
sys.path.insert(0, str(ROOT / "tools"))
sys.dont_write_bytecode = True

METHODS = "methods.html"
BANK = "question-bank/index.html"
AUTOMATION = "automation.html"
WATERMARKS = ROOT / "evidence" / "watermarks.json"
# cycle_id: advanced_on, as evidence/watermarks.json recorded it (2026-11: run d57a49bf280e777a, GitHub run 44581601008)
PAST_CYCLES = {"2026-11": "2026-11-19"}
TOPICS = {"outcomes": "Wellbeing and satisfaction", "health": "Health", "behaviours": "Health habits", "demands": "Workload and pace",
          "control": "Control and skills", "support": "Support", "fairness": "Fair treatment", "role": "Role and purpose",
          "change": "Change and job security", "time": "Working time", "environment": "Tools and surroundings", "financial": "Money",
          "culture": "Health culture"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Reader(HTMLParser):
    """Every data-count element with its text, and the topic cards (href, name) in the order they appear."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.open, self.counts, self.cards, self.card = 0, [], [], [], None

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        self.depth += 1
        a = dict(attrs)
        if "data-count" in a:
            self.open.append(["count:" + a["data-count"], self.depth, []])
        if tag == "a" and (a.get("href") or "").startswith("group-"):
            self.card = {"href": a["href"], "name": None}
            self.cards.append(self.card)
        if self.card is not None and "dn" in (a.get("class") or "").split():
            self.open.append(["name", self.depth, []])

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        for entry in [e for e in self.open if e[1] == self.depth]:
            kind, _, buf = entry
            text = " ".join("".join(buf).split())
            if kind == "name":
                self.card["name"] = text
            else:
                self.counts.append((kind[6:], text))
            self.open.remove(entry)
        if tag == "a":
            self.card = None
        self.depth -= 1

    def handle_data(self, data):
        for _, _, buf in self.open:
            buf.append(data)


def read(text):
    r = Reader()
    r.feed(text)
    r.close()
    return r


def facts():
    import site_data as sd
    top = [r for r in sd.load_dataset()["records"] if not r.get("parent_id")]
    bank = json.loads((SITE / "question-bank" / "question-bank.json").read_text(encoding="utf-8"))
    org = [(r.get("criterion_validity_organisational") or {}).get("grade") for r in top]
    f = {"questionnaires": len(top), "being-checked": sum(1 for r in top if sd.on_hold(r)),
         "org-absent": org.count("Absent"), "org-low": org.count("Low") + org.count("Very low"),
         "survey-questions": len(bank["items"]), "shown-wording": sum(1 for i in bank["items"] if i.get("render"))}
    for g in bank["groups"]:
        f["topic-questions:" + g["id"]] = sum(1 for i in bank["items"] if i["group"] == g["id"])
        f["topic-wording:" + g["id"]] = sum(1 for i in bank["items"] if i["group"] == g["id"] and i.get("render"))
    return f, [g["id"] for g in bank["groups"]]


def needs(figures, groups):
    bank = {"survey-questions", "shown-wording"} | {"topic-questions:" + g for g in groups}
    bank |= {"topic-wording:" + g for g in groups if figures["topic-wording:" + g]}
    return {METHODS: {"questionnaires", "being-checked", "org-absent", "org-low"}, BANK: bank}


def group_parts(text):
    """The h1, the title tag and the callout's sentence of a group page."""
    h1 = re.search(r"<h1>(.*?)</h1>", text, re.S)
    title = re.search(r"<title>(.*?)</title>", text, re.S)
    call = re.search(r'<div class="callout">(.*?)</div>', text, re.S)
    return {"h1": h1.group(1).strip() if h1 else None, "title": title.group(1).strip() if title else None,
            "callout": " ".join(call.group(1).split()) if call else None}


def claim_problems(pages, cycles):
    """pages: {rel: text}; cycles: {cycle_id: advanced_on} from watermark_cycles()."""
    found = []
    for rel, text in pages.items():
        marks = re.findall(r'<[^>]*data-claim="cycle-complete:(\d{4}-\d{2})"[^>]*>', text)
        if not marks:
            found.append(f"{rel}: no element carries data-claim=\"cycle-complete:...\"; the completed search it states is unchecked")
        for tag in re.findall(r'<[^>]*data-claim="cycle-complete:[^"]*"[^>]*>', text):
            cyc = re.search(r'cycle-complete:(\d{4}-\d{2})"', tag)
            day = re.search(r'data-date="([^"]*)"', tag)
            if not cyc or cyc.group(1) not in cycles:
                found.append(f"{rel}: says the {cyc.group(1) if cyc else '?'} search was completed, but neither evidence/watermarks.json nor PAST_CYCLES records that cycle")
            elif day and day.group(1) != cycles[cyc.group(1)]:
                found.append(f"{rel}: gives {day.group(1)} as the day the {cyc.group(1)} search was completed; the record gives {cycles[cyc.group(1)]}")
    return found


def problems(pages, figures, groups, group_pages, cycles=None):
    """pages: {rel: text}; group_pages: {group id: text of its page}; cycles: {cycle_id: advanced_on}."""
    found = []
    for rel, text in pages.items():
        seen = set()
        for key, shown in read(text).counts:
            seen.add(key)
            if key not in figures:
                found.append(f"{rel}: data-count {key!r} is not a count this check knows")
            elif not shown.isdigit() or int(shown) != figures[key]:
                found.append(f"{rel}: shows {shown!r} for {key}, but the repository gives {figures[key]}")
            elif key.startswith("topic-wording:") and figures[key] == 0:
                found.append(f"{rel}: the card for {key[14:]} says it shows no wording; it should say nothing about wording")
        for key in sorted(needs(figures, groups).get(rel, set()) - seen):
            found.append(f"{rel}: no element carries data-count {key!r}, which the page's copy uses")
    bank = pages[BANK]
    cards = read(bank).cards
    want = [(f"group-{g}.html", TOPICS.get(g)) for g in groups]
    got = [(c["href"], c["name"]) for c in cards]
    if got != want:
        found.append(f"{BANK}: the topic cards are {got}, but the data and the plain names give {want}")
    for g in groups:
        if g not in TOPICS:
            found.append(f"the question bank has a topic {g!r} with no plain name in tools/check_plain_pages.py")
        else:
            parts = group_parts(group_pages.get(g, ""))
            rel = f"question-bank/group-{g}.html"
            if parts["h1"] != TOPICS[g]:
                found.append(f"{rel}: the h1 is {parts['h1']!r}, not the topic's name {TOPICS[g]!r}")
            if not (parts["title"] or "").startswith(TOPICS[g] + ":"):
                found.append(f"{rel}: the title is {parts['title']!r}; it should start with the topic's name {TOPICS[g]!r}")
            n, w = figures["topic-questions:" + g], figures["topic-wording:" + g]
            call = parts["callout"] or ""
            m = re.match(r"(\d+) items? catalogued in this domain(?:; (\d+) verified and rendered with wording\.)?", call)
            if not m:
                found.append(f"{rel}: the callout {call[:60]!r} does not state the topic's number of questions")
            else:
                if int(m.group(1)) != n:
                    found.append(f"{rel}: the callout says {m.group(1)} items; the question bank holds {n}")
                if m.group(2) is None and w:
                    found.append(f"{rel}: the callout leaves out the {w} items with wording")
                elif m.group(2) is not None and (int(m.group(2)) != w or w == 0):
                    found.append(f"{rel}: the callout says {m.group(2)} with wording; " + ("a zero is never stated" if w == 0 else f"the question bank shows {w}"))
    for g in sorted(set(TOPICS) - set(groups)):
        found.append(f"tools/check_plain_pages.py names a topic {g!r} that the question bank does not have")
    n = str(figures["survey-questions"])
    title = re.search(r"<title>(.*?)</title>", bank, re.S)
    desc = re.search(r'<meta name="description" content="([^"]*)"', bank)
    for label, m in (("title", title), ("description", desc)):
        nums = re.findall(r"\d+", m.group(1)) if m else []
        if nums != [n]:
            found.append(f"{BANK}: the {label} gives {nums}, but the question bank holds {n} questions")
    if cycles is not None:
        found += claim_problems({rel: pages[rel] for rel in (METHODS, AUTOMATION) if rel in pages}, cycles)
    return found


def watermark_cycles(text=None):
    data = json.loads(text if text is not None else WATERMARKS.read_text(encoding="utf-8"))
    recorded = {e.get("cycle_id"): e.get("advanced_on") for e in data.get("entries", {}).values() if e.get("cycle_id")}
    return {**PAST_CYCLES, **recorded}


def load():
    pages = {rel: (SITE / rel).read_text(encoding="utf-8") for rel in (METHODS, BANK, AUTOMATION)}
    groups = {p.stem[6:]: p.read_text(encoding="utf-8") for p in sorted((SITE / "question-bank").glob("group-*.html"))}
    return pages, groups


def self_test():
    pages, gp = load()
    figures, groups = facts()
    cycles = watermark_cycles()
    m, b, a = pages[METHODS], pages[BANK], pages[AUTOMATION]
    beh = gp["behaviours"]
    more = dict(figures, **{"topic-questions:health": figures["topic-questions:health"] + 1})
    cases = [
        ("the committed pages pass", {}, False),
        ("a changed count on How we grade is refused", {"m": m.replace('data-count="org-absent">15<', 'data-count="org-absent">16<', 1)}, True),
        ("a removed count marker is refused", {"m": m.replace('data-count="org-low"', 'data-was="org-low"', 1)}, True),
        ("a changed topic count is refused", {"b": re.sub(r'(data-count="topic-questions:role">)\d+<', r"\g<1>99<", b, count=1)}, True),
        ("a topic card that says no wording is shown is refused",
         {"b": b.replace('questions</span></a>', 'questions, <span data-count="topic-wording:behaviours">0</span> with wording</span></a>', 1)}, True),
        ("a card under the dataset's old name is refused", {"b": b.replace('<span class="dn">Health habits</span>', '<span class="dn">Health behaviours</span>', 1)}, True),
        ("a missing card is refused", {"b": re.sub(r'<a href="group-money[^>]*>.*?</a>|<a href="group-financial\.html">.*?</a>', "", b, count=1, flags=re.S)}, True),
        ("a group page whose h1 keeps the old name is refused", {"gp": dict(gp, demands=gp["demands"].replace("<h1>Workload and pace</h1>", "<h1>Job demands and intensity</h1>", 1))}, True),
        ("a group page whose title keeps the old name is refused", {"gp": dict(gp, behaviours=re.sub(r"<title>[^:<]*:", "<title>Health behaviours:", beh, count=1))}, True),
        ("a group callout that states a zero is refused", {"gp": dict(gp, behaviours=beh.replace("in this domain, all listed", "in this domain; 0 verified and rendered with wording.\nThe rest are listed", 1))}, True),
        ("a group callout with the wrong number of questions is refused", {"gp": dict(gp, time=re.sub(r'(<div class="callout">)\d+', r"\g<1>70", gp["time"], count=1))}, True),
        ("a completed search with no record is refused", {"cycles": {}}, True),
        ("a past search still passes once a later one replaces it in the watermark file",
         {"cycles": watermark_cycles('{"entries": {"q": {"cycle_id": "2026-12", "advanced_on": "2026-12-20"}}}')}, False),
        ("a watermark file that gives the past search another day is refused",
         {"cycles": watermark_cycles('{"entries": {"q": {"cycle_id": "2026-11", "advanced_on": "2026-11-20"}}}')}, True),
        ("a completion day that differs from the watermark file is refused", {"a": a.replace('data-date="2026-11-19"', 'data-date="2026-11-18"', 1)}, True),
        ("a removed completed-search marker is refused", {"m": m.replace('data-claim="cycle-complete:2026-11"', 'data-was="x"', 1)}, True),
        ("a title that states another number of questions is refused", {"b": b.replace("<title>Question bank: 85", "<title>Question bank: 86", 1)}, True),
        ("one more question in a topic than the page says is refused", {"figures": more}, True),
    ]
    failures = 0
    for label, change, expect in cases:
        got = problems({METHODS: change.get("m", m), BANK: change.get("b", b), AUTOMATION: change.get("a", a)}, change.get("figures", figures), groups,
                       change.get("gp", gp), change.get("cycles", cycles))
        ok = bool(got) == expect
        failures += not ok
        print(("ok  " if ok else "FAIL"), label, "" if ok else got)
    print(f"{len(cases) - failures}/{len(cases)} plain-page checks passed")
    return 1 if failures else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    pages, gp = load()
    figures, groups = facts()
    found = problems(pages, figures, groups, gp, watermark_cycles())
    if found:
        print("PROBLEM " + "\nPROBLEM ".join(found))
        return 1
    print("ok: every count on site/methods.html and site/question-bank/index.html matches the repository ("
          + ", ".join(f"{k} {v}" for k, v in figures.items() if ":" not in k)
          + f"), as do the {len(groups)} topic cards, their names, the group pages' headings, titles and callouts,"
          + " and the completed search the pages state is on record")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
