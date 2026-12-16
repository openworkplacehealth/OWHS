#!/usr/bin/env python3
"""The figures and names on the plain-words pages are the ones the data gives.

Usage:
  python tools/check_plain_pages.py             check site/methods.html, site/question-bank/index.html and the group pages
  python tools/check_plain_pages.py --self-test the check refuses a wrong count, a missing marker, a zero, a renamed topic and a data change

1. Counts. Every element carrying data-count on How we grade (site/methods.html) and on the question bank's front page shows the
   figure the repository gives now: questionnaires (top-level records in the current registry dataset), being-checked (those whose
   licence answer is held, tools/site_data.py), org-absent and org-low (records whose organisational criterion validity is Absent,
   or Low or Very low), survey-questions and shown-wording (the question bank's items, and those whose wording it shows), and for
   each topic topic-questions:<id> and topic-wording:<id>. Each page must carry the counts its copy uses, so removing a marker fails
   too. A topic with no wording shown carries no wording count at all: the card never says zero.
2. Topic names. The question bank's topics keep their ids and order from site/question-bank/question-bank.json, but the pages use
   plainer names, held here in TOPICS (the dataset keeps its own). Every topic in the data has one card on the front page, linking to
   its group page, under the name held here, and each group page's h1 is that name.
3. The question bank's title and description state the number of questions, which must be the number in the data.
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


def problems(pages, figures, groups, group_h1):
    """pages: {rel: text}; group_h1: {group id: h1 text of its page}."""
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
        elif group_h1.get(g) != TOPICS[g]:
            found.append(f"question-bank/group-{g}.html: the h1 is {group_h1.get(g)!r}, not the topic's name {TOPICS[g]!r}")
    for g in sorted(set(TOPICS) - set(groups)):
        found.append(f"tools/check_plain_pages.py names a topic {g!r} that the question bank does not have")
    n = str(figures["survey-questions"])
    title = re.search(r"<title>(.*?)</title>", bank, re.S)
    desc = re.search(r'<meta name="description" content="([^"]*)"', bank)
    for label, m in (("title", title), ("description", desc)):
        nums = re.findall(r"\d+", m.group(1)) if m else []
        if nums != [n]:
            found.append(f"{BANK}: the {label} gives {nums}, but the question bank holds {n} questions")
    return found


def load():
    pages = {rel: (SITE / rel).read_text(encoding="utf-8") for rel in (METHODS, BANK)}
    h1 = {}
    for p in sorted((SITE / "question-bank").glob("group-*.html")):
        m = re.search(r"<h1>(.*?)</h1>", p.read_text(encoding="utf-8"), re.S)
        h1[p.stem[6:]] = m.group(1).strip() if m else None
    return pages, h1


def self_test():
    pages, h1 = load()
    figures, groups = facts()
    m, b = pages[METHODS], pages[BANK]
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
        ("a group page whose h1 keeps the old name is refused", {"h1": dict(h1, demands="Job demands and intensity")}, True),
        ("a title that states another number of questions is refused", {"b": b.replace("<title>Question bank: 85", "<title>Question bank: 86", 1)}, True),
        ("one more question in a topic than the page says is refused", {"figures": more}, True),
    ]
    failures = 0
    for label, change, expect in cases:
        got = problems({METHODS: change.get("m", m), BANK: change.get("b", b)}, change.get("figures", figures), groups, change.get("h1", h1))
        ok = bool(got) == expect
        failures += not ok
        print(("ok  " if ok else "FAIL"), label, "" if ok else got)
    print(f"{len(cases) - failures}/{len(cases)} plain-page checks passed")
    return 1 if failures else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    pages, h1 = load()
    figures, groups = facts()
    found = problems(pages, figures, groups, h1)
    if found:
        print("PROBLEM " + "\nPROBLEM ".join(found))
        return 1
    print("ok: every count on site/methods.html and site/question-bank/index.html matches the repository ("
          + ", ".join(f"{k} {v}" for k, v in figures.items() if ":" not in k)
          + f"), as do the {len(groups)} topic cards, their names and the group pages' headings")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
