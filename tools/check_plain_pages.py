#!/usr/bin/env python3
"""The figures and names on the plain-words pages are the ones the data gives.

Usage:
  python tools/check_plain_pages.py             check site/methods.html, site/automation.html, the question bank's front page, its topics
                                                page and its group pages
  python tools/check_plain_pages.py --self-test the check refuses a wrong count, a missing marker, a zero, a renamed topic, a data change,
                                                a completed search the watermark file does not record and a nobody-read line the reports don't support

1. Counts. Every element carrying data-count on How we grade (site/methods.html) and on the question bank's front page shows the
   figure the repository gives now: questionnaires (top-level records in the current registry dataset), being-checked (those whose
   licence answer is held, tools/site_data.py), org-absent and org-low (records whose organisational criterion validity is Absent,
   or Low or Very low), review-due (graded cells whose review_due flag is set because a study was added after the grade was last
   confirmed, leaving out the two cells How we grade names separately, RECHECK, and the cells that give another review_reason),
   review-full-read (cells whose review_due flag is set with a review_reason, because a cited paper was read in full), survey-questions and shown-wording (the question
   bank's items, and those whose wording it shows), and for each topic topic-questions:<id> and topic-wording:<id>. Each page must
   carry the counts its copy uses, so removing a marker fails too. A topic with no wording shown carries no wording count at all:
   no card says zero. The question bank's topics page (question-bank/domains.html) carries the same topic counts, and its lede the
   number of questions (survey-questions) and of topics (topics, the question bank's groups).
2. Topic names. The question bank's topics keep their ids and order from site/question-bank/question-bank.json, but the pages use
   plainer names and descriptions, held in tools/site_data.py QB_TOPICS (the dataset keeps its own). Every topic in the data has one
   card on the front page and one on the topics page, linking to its group page, under that name (on the topics page with that
   description first), and each group page's h1 is that name and its title tag starts with it. Each group page's callout is the
   sentence CALLOUT builds from the data: the number of questions, then all, some (with the number) or none of them with wording,
   and for the rest the reason, which must be true of every item without wording (none of them verified against the original).
3. The question bank's title and description state the number of questions, which must be the number in the data.
4. Completed searches. A statement that a month's evidence search was completed is marked data-claim="cycle-complete:YYYY-MM"
   (How we grade, and the maintenance page site/automation.html, where a data-date="YYYY-MM-DD" gives the day it was
   completed). Each needs a record of that cycle (and that day as advanced_on) in evidence/watermarks.json, or in PAST_CYCLES
   below: the watermark file keeps only the latest cycle of each query, so a cycle a page still names is copied to PAST_CYCLES
   from the committed watermark file before a later one replaces it. Where the file has the cycle, the file decides.
   Both pages must carry the marker, and the marked words must name the cycle's month ("November's was completed").
5. Reading. On the maintenance page, words saying nobody has read what a month's search listed are marked data-claim="unread:YYYY-MM",
   and words saying we're behind on reading the latest list are marked data-claim="unread-latest:YYYY-MM". Each holds only while that
   month's own sweep report (site/sweeps/YYYY-MM.html, its "Reading done" line, read by tools/build_status.py) says no title, abstract or
   full text was read; "unread-latest" also needs that month to be the latest complete search in evidence/watermarks.json. The page
   must carry both markers, so the words can't go stale unchecked: once reading is recorded, or a later month is, the check fails
   until the words change.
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
DOMAINS = "question-bank/domains.html"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
# the two organisational-validity cells How we grade names as to be looked at again; the review-due count leaves them out
RECHECK = {("was", "criterion_validity_organisational"), ("tis-6", "criterion_validity_organisational")}
WHY_HELD = "we haven't checked it against the original or confirmed we're allowed to reprint it"
WATERMARKS = ROOT / "evidence" / "watermarks.json"
# cycle_id: advanced_on, as evidence/watermarks.json recorded it (2026-11: run d57a49bf280e777a, GitHub run 44581601008)
PAST_CYCLES = {"2026-11": "2026-11-19"}
import site_data as _sd  # noqa: E402
TOPICS = {gid: name for gid, (name, _) in _sd.QB_TOPICS.items()}
TOPIC_DESC = {gid: desc for gid, (_, desc) in _sd.QB_TOPICS.items()}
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
        if self.card is not None and "ds" in (a.get("class") or "").split():
            self.open.append(["desc", self.depth, []])

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        for entry in [e for e in self.open if e[1] == self.depth]:
            kind, _, buf = entry
            text = " ".join("".join(buf).split())
            if kind in ("name", "desc"):
                self.card[kind] = text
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
         "survey-questions": len(bank["items"]), "shown-wording": sum(1 for i in bank["items"] if i.get("render")), "topics": len(bank["groups"]),
         "review-due": sum(1 for r in sd.load_dataset()["records"] for c, o in r.items()
                           if isinstance(o, dict) and o.get("review_due") is True and not o.get("review_reason") and (r["instrument_id"], c) not in RECHECK),
         "review-full-read": sum(1 for r in sd.load_dataset()["records"] for c, o in r.items()
                                 if isinstance(o, dict) and o.get("review_due") is True and o.get("review_reason") and (r["instrument_id"], c) not in RECHECK),
         "recheck-cells": sum(1 for r in sd.load_dataset()["records"] for c in r if (r["instrument_id"], c) in RECHECK)}
    for g in bank["groups"]:
        f["topic-questions:" + g["id"]] = sum(1 for i in bank["items"] if i["group"] == g["id"])
        f["topic-wording:" + g["id"]] = sum(1 for i in bank["items"] if i["group"] == g["id"] and i.get("render"))
        f["held-verified:" + g["id"]] = sum(1 for i in bank["items"] if i["group"] == g["id"] and not i.get("render") and i.get("verification") == "verified")
    return f, [g["id"] for g in bank["groups"]]


def needs(figures, groups):
    bank = {"survey-questions", "shown-wording"} | {"topic-questions:" + g for g in groups}
    bank |= {"topic-wording:" + g for g in groups if figures["topic-wording:" + g]}
    return {METHODS: {"questionnaires", "being-checked", "org-absent", "org-low", "review-due", "review-full-read"}, BANK: bank,
            DOMAINS: (set(bank) - {"shown-wording"}) | {"topics"}}


def CALLOUT(n, w):
    """The group page callout's words for a topic with n questions, w of them with wording shown."""
    q = f"{n} question{'s' if n != 1 else ''}."
    if w == 0:
        return f"{q} We don't show the wording yet, because {WHY_HELD}."
    if w == n:
        return f"{q} The wording is shown for all of them."
    return f"{q} The wording is shown for {w} of them. For the rest, {WHY_HELD}."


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
        for tag, cyc, inner in re.findall(r'<(\w+)[^>]*data-claim="cycle-complete:(\d{4}-\d{2})"[^>]*>(.*?)</\1>', text, re.S):
            month = MONTHS[int(cyc[5:]) - 1]
            words = re.sub(r"<[^>]+>", "", inner)
            if month not in words:
                found.append(f"{rel}: the words marked as the {cyc} search's result ({words!r}) do not name {month}")
    return found


def reading_state():
    """({month: True when its report says nothing was read, False when it says some was, None when it gives no reading line}, the latest
    complete cycle in the watermark file)."""
    import build_status as bs
    return {r["month"]: r["unread"] for r in bs.sweep_reports()}, bs.watermark_cycle()


def unread_problems(rel, text, reading, latest):
    found = []
    marks = re.findall(r'data-claim="(unread|unread-latest):(\d{4}-\d{2})"', text)
    for kind in ("unread", "unread-latest"):
        if kind not in {k for k, _ in marks}:
            found.append(f"{rel}: no element carries data-claim=\"{kind}:...\"; the reading it states is unchecked")
    for kind, cyc in marks:
        if reading.get(cyc) is not True:
            found.append(f"{rel}: says nobody has read what the {cyc} search listed, but site/sweeps/{cyc}.html does not say that nothing was read")
        if kind == "unread-latest" and cyc != latest:
            found.append(f"{rel}: says we're behind on reading the latest list ({cyc}), but the latest complete search on record is {latest}")
    return found


def problems(pages, figures, groups, group_pages, cycles=None, reading=None, latest=None):
    """pages: {rel: text}; group_pages: {group id: text of its page}; cycles: {cycle_id: advanced_on}; reading and latest from reading_state()."""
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
            found.append(f"the question bank has a topic {g!r} with no plain name in tools/site_data.py QB_TOPICS")
        else:
            parts = group_parts(group_pages.get(g, ""))
            rel = f"question-bank/group-{g}.html"
            if parts["h1"] != TOPICS[g]:
                found.append(f"{rel}: the h1 is {parts['h1']!r}, not the topic's name {TOPICS[g]!r}")
            if not (parts["title"] or "").startswith(TOPICS[g] + ":"):
                found.append(f"{rel}: the title is {parts['title']!r}; it should start with the topic's name {TOPICS[g]!r}")
            n, w = figures["topic-questions:" + g], figures["topic-wording:" + g]
            call = re.sub(r"<[^>]+>", "", parts["callout"] or "")
            if call != CALLOUT(n, w):
                found.append(f"{rel}: the callout reads {call!r}; the data gives {CALLOUT(n, w)!r}")
            if w < n and figures.get("held-verified:" + g):
                found.append(f"{rel}: the callout says the questions without wording haven't been checked against the original, "
                             f"but {figures['held-verified:' + g]} of them are marked verified")
    for g in sorted(set(TOPICS) - set(groups)):
        found.append(f"tools/site_data.py QB_TOPICS names a topic {g!r} that the question bank does not have")
    if DOMAINS in pages:
        dcards = read(pages[DOMAINS]).cards
        got = [(c["href"], c["name"]) for c in dcards]
        if got != want:
            found.append(f"{DOMAINS}: the topic cards are {got}, but the data and the plain names give {want}")
        for c in dcards:
            gid = c["href"][6:-5]
            if gid in TOPIC_DESC and not (c.get("desc") or "").startswith(TOPIC_DESC[gid]):
                found.append(f"{DOMAINS}: the card for {gid} is described as {c.get('desc')!r}; it should start {TOPIC_DESC[gid]!r}")
    if figures.get("recheck-cells") != len(RECHECK):
        found.append("How we grade names the Work Ability Score's and TIS-6's organisational grades, but the dataset does not have both cells")
    n = str(figures["survey-questions"])
    title = re.search(r"<title>(.*?)</title>", bank, re.S)
    desc = re.search(r'<meta name="description" content="([^"]*)"', bank)
    for label, m in (("title", title), ("description", desc)):
        nums = re.findall(r"\d+", m.group(1)) if m else []
        if nums != [n]:
            found.append(f"{BANK}: the {label} gives {nums}, but the question bank holds {n} questions")
    if cycles is not None:
        found += claim_problems({rel: pages[rel] for rel in (METHODS, AUTOMATION) if rel in pages}, cycles)
    if reading is not None and AUTOMATION in pages:
        found += unread_problems(AUTOMATION, pages[AUTOMATION], reading, latest)
    return found


def watermark_cycles(text=None):
    data = json.loads(text if text is not None else WATERMARKS.read_text(encoding="utf-8"))
    recorded = {e.get("cycle_id"): e.get("advanced_on") for e in data.get("entries", {}).values() if e.get("cycle_id")}
    return {**PAST_CYCLES, **recorded}


def load():
    pages = {rel: (SITE / rel).read_text(encoding="utf-8") for rel in (METHODS, BANK, AUTOMATION, DOMAINS)}
    groups = {p.stem[6:]: p.read_text(encoding="utf-8") for p in sorted((SITE / "question-bank").glob("group-*.html"))}
    return pages, groups


def self_test():
    pages, gp = load()
    figures, groups = facts()
    cycles = watermark_cycles()
    reading, latest = reading_state()
    m, b, a, d = pages[METHODS], pages[BANK], pages[AUTOMATION], pages[DOMAINS]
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
        ("a group callout that states a zero is refused", {"gp": dict(gp, behaviours=beh.replace("We don't show the wording yet", "The wording is shown for 0 of them", 1))}, True),
        ("a group callout with the wrong number of questions is refused", {"gp": dict(gp, time=re.sub(r'(data-count="topic-questions:time">)\d+', r"\g<1>70", gp["time"], count=1))}, True),
        ("a group callout with the wrong number with wording is refused", {"gp": dict(gp, time=re.sub(r'(data-count="topic-wording:time">)\d+', r"\g<1>3", gp["time"], count=1))}, True),
        ("a callout whose reason is untrue of the data is refused", {"figures": dict(figures, **{"held-verified:time": 1})}, True),
        ("a changed review-due count is refused", {"m": re.sub(r'(data-count="review-due">)\d+', r"\g<1>99", m, count=1)}, True),
        ("a changed read-in-full review count is refused", {"m": re.sub(r'(data-count="review-full-read">)\d+', r"\g<1>99", m, count=1)}, True),
        ("a removed read-in-full review count marker is refused", {"m": m.replace('data-count="review-full-read"', 'data-was="review-full-read"', 1)}, True),
        ("a cell given a review_reason moves from one review count to the other",
         {"figures": dict(figures, **{"review-due": figures["review-due"] - 1, "review-full-read": figures["review-full-read"] + 1})}, True),
        ("the two named cells missing from the dataset is refused", {"figures": dict(figures, **{"recheck-cells": 1})}, True),
        ("a topics-page card under the dataset's old name is refused", {"d": d.replace('<span class="dn">Health habits</span>', '<span class="dn">Health behaviours</span>', 1)}, True),
        ("a topics-page card with the old description is refused", {"d": d.replace('<span class="ds">Exercise and diet', '<span class="ds">Health-related behaviours', 1)}, True),
        ("a changed number of topics on the topics page is refused", {"d": re.sub(r'(data-count="topics">)\d+<', r"\g<1>12<", d, count=1)}, True),
        ("a removed question count on the topics page is refused", {"d": d.replace('data-count="survey-questions"', 'data-was="survey-questions"', 1)}, True),
        ("a topics-page zero count is refused",
         {"d": d.replace('2</span> questions</span></a>', '2</span> questions, <span data-count="topic-wording:behaviours">0</span> with wording</span></a>', 1)}, True),
        ("a changed month in How we grade's completed search is refused", {"m": m.replace("November's was completed", "October's was completed", 1)}, True),
        ("a changed month in the maintenance page's completed search is refused", {"a": a.replace(">The second was completed on 19 November<", ">The second was completed on 19 December<", 1)}, True),
        ("a completed search with no record is refused", {"cycles": {}}, True),
        ("a past search still passes once a later one replaces it in the watermark file",
         {"cycles": watermark_cycles('{"entries": {"q": {"cycle_id": "2026-12", "advanced_on": "2026-12-20"}}}')}, False),
        ("a watermark file that gives the past search another day is refused",
         {"cycles": watermark_cycles('{"entries": {"q": {"cycle_id": "2026-11", "advanced_on": "2026-11-20"}}}')}, True),
        ("a completion day that differs from the watermark file is refused", {"a": a.replace('data-date="2026-11-19"', 'data-date="2026-11-18"', 1)}, True),
        ("a removed completed-search marker is refused", {"m": m.replace('data-claim="cycle-complete:2026-11"', 'data-was="x"', 1)}, True),
        ("a title that states another number of questions is refused", {"b": b.replace("<title>Question bank: 85", "<title>Question bank: 86", 1)}, True),
        ("one more question in a topic than the page says is refused", {"figures": more}, True),
        ("a nobody-read line once the November report records reading is refused", {"reading": dict(reading, **{"2026-11": False})}, True),
        ("a nobody-read line whose report gives no reading line is refused", {"reading": dict(reading, **{"2026-11": None})}, True),
        ("the behind-on-reading line once a later month is the latest is refused", {"latest": "2026-12"}, True),
        ("a removed nobody-read marker is refused", {"a": a.replace('data-claim="unread:2026-11"', 'data-was="x"', 1)}, True),
        ("a removed behind-on-reading marker is refused", {"a": a.replace('data-claim="unread-latest:2026-11"', 'data-was="x"', 1)}, True),
    ]
    failures = 0
    for label, change, expect in cases:
        got = problems({METHODS: change.get("m", m), BANK: change.get("b", b), AUTOMATION: change.get("a", a), DOMAINS: change.get("d", d)},
                       change.get("figures", figures), groups,
                       change.get("gp", gp), change.get("cycles", cycles), change.get("reading", reading), change.get("latest", latest))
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
    reading, latest = reading_state()
    found = problems(pages, figures, groups, gp, watermark_cycles(), reading, latest)
    if found:
        print("PROBLEM " + "\nPROBLEM ".join(found))
        return 1
    print("ok: every count on site/methods.html and the question bank's front and topics pages matches the repository ("
          + ", ".join(f"{k} {v}" for k, v in figures.items() if ":" not in k)
          + f"), as do the {len(groups)} topic cards on both pages, their names and descriptions, the group pages' headings, titles and callouts,"
          + " the completed search the pages state is on record, and the maintenance page's nobody-read words match the reports")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
