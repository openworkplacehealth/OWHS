#!/usr/bin/env python3
"""Build the maps in site/maps/ from their sources in tools/maps/.

Each map has four source files: <name>.json (the words, findings, papers and links it shows), <name>.html (the page body, with {{DATA}} where the
JSON goes), <name>.css and <name>.js. The page carries the data inline; the script is written to site/assets/map-<name>.js.
The work ability map also has a list view ({{LIST}}) built from the same data, and two CSV downloads in site/maps/: the works on the map, and the
works considered and left out (from tools/maps/work-ability-left-out.json).

The maps show links between topics or citations between papers. They carry no grades and change none: grades live in the evidence library.

    python tools/build_maps.py              write site/maps/*.html and site/assets/map-*.js (then run tools/stamp_canonical.py)
    python tools/build_maps.py --check      fail if the committed pages do not match a fresh build
    python tools/build_maps.py --self-test
"""
import csv, html, io, json, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import site_pages as sp

SRC = ROOT / "tools" / "maps"
PAGES = {
    "outcomes": ("maps/index.html", "What comes before the things that matter",
                 "Start with an outcome, such as sickness absence or people leaving, and see what studies found came before it and what has been tried."),
    "work-ability": ("maps/work-ability.html", "How research on work ability grew",
                     "A map of studies of the Work Ability Index and the Work Ability Score, from their roots in Finland to 2026."),
}
CSVS = ("maps/work-ability-works.csv", "maps/work-ability-left-out.csv")
# taken off the work ability map in December 2026 after a second check; each is in the left-out list with its reason
REMOVED = {"10.1186/s12889-020-08843-x", "10.1093/joccuh/uiaf051", "https://openalex.org/W2471913145", "https://openalex.org/W1899188292",
           "https://openalex.org/W2185035581", "https://openalex.org/W2396722144",
           "https://openalex.org/W2117268873"}


def csv_text(header, rows):
    """CSV with a byte order mark, so that spreadsheet programs read the accented letters correctly."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return "\ufeff" + out.getvalue()


def csv_files(data, left):
    lanes = dict(data["lanes"])
    order = [i for i, _ in data["lanes"]]
    works = []
    for n in sorted(data["nodes"], key=lambda n: (order.index(n["lane"]), n["y"])):
        how = "In our library" if n["lib"] else "Wider search, December 2026" if n.get("src") == "search" else "Cited by library studies"
        works.append([n["id"], n["y"], n["au"], n["title"], n["url"] or "", lanes[n["lane"]], "yes" if n["lib"] else "no", how,
                      "; ".join(data["reasons"][c] for c in n.get("why", [])), n.get("note", ""), "corrected" if n.get("corrected") else ""])
    return {
        CSVS[0]: csv_text(["id", "year", "first author", "title", "link", "lane", "in our library", "how it got on the map", "reasons", "note", "status"], works),
        CSVS[1]: csv_text(["year", "authors", "title", "journal", "DOI or identifier", "reason", "checked"],
                          [[r[k] or "" for k in ("y", "authors", "title", "journal", "doi", "reason", "checked")] for r in left]),
    }


def list_view(data):
    """The list view: the same works as the map, lane by lane, oldest first."""
    out = ""
    for lane, label in data["lanes"]:
        items = ""
        for n in sorted([n for n in data["nodes"] if n["lane"] == lane], key=lambda n: n["y"]):
            words = n["f"] if n["lib"] else "Not in our library. Found by the wider search." if n.get("src") == "search" else "Not in our library yet."
            items += (f'<li><b>{n["y"]}</b> <button type="button" class="lk" data-id="{html.escape(n["id"])}">{html.escape(n["t"])}</button>'
                      f'<span>{html.escape(words)}</span></li>')
        out += f'<h3>{html.escape(label)}</h3><ul class="ml">{items}</ul>'
    return out


def plain_view(data):
    """Shown when the script is off, blocked or fails: every outcome with what comes before it and what has been tried, in the map's own words."""
    e = html.escape
    out = '<div class="plainlist" id="plainlist"><p><a href="/maps/work-ability.html">See how research on work ability grew</a></p>'
    for o in data["out"]:
        out += f'<h2>{e(o["name"])}</h2><p>{e(o["text"])}</p>'
        for rows, items, marks, label in (("before", "signs", "marks", "What comes before"), ("tests", "tried", "results", "What\'s been tried")):
            names = {i["id"]: i["name"] for i in data[items]}
            out += f'<h3>{e(label)}</h3><ul>'
            for r in (r for r in data[rows] if r["o"] == o["id"]):
                papers = "".join(f'<li><a href="https://doi.org/{e(p["doi"])}">{e(p["l"])}</a>. {e(p["w"])}. '
                                 f'{"We read the full paper" if p["r"] == "full" else "We read the summary only"}.</li>' for p in (data["P"][k] for k in r["p"]))
                when = f', {e(r["t"])}' if r.get("t") else ""
                out += f'<li><strong>{e(names[r["it"]])}</strong> ({e(data[marks][r["m"]][0])}{when}). {e(r["f"])}<ul>{papers}</ul></li>'
            out += "</ul>"
    return out + "</div>"


def problems(name, data):
    """Every link must join two things that exist, and every paper an outcome link names must be listed with a DOI."""
    out = []
    if name == "outcomes":
        outs, papers = {o["id"] for o in data["out"]}, data["P"]
        for rows, items in (("before", "signs"), ("tests", "tried")):
            ids = {i["id"] for i in data[items]}
            for r in data[rows]:
                if r["it"] not in ids or r["o"] not in outs:
                    out.append(f"{rows}: {r['it']} to {r['o']} names something that is not on the map")
                out += [f"{rows}: paper {p} has no DOI" for p in r["p"] if not papers.get(p, {}).get("doi", "").startswith("10.")]
                if not r["p"]:
                    out.append(f"{rows}: {r['it']} to {r['o']} names no paper")
    else:
        ids = {n["id"] for n in data["nodes"]}
        seen = set()
        for n in data["nodes"]:
            if n["id"] in seen:
                out.append(f"two works share the id {n['id']}")
            seen.add(n["id"])
            if not n["lib"] and not (n.get("why") and all(c in data["reasons"] for c in n["why"])):
                out.append(f"{n['id']} is not in the library and needs at least one reason, each from the list of reasons")
            if n["lane"] not in dict(data["lanes"]):
                out.append(f"{n['id']} is in a lane that is not on the map")
        out += [f"link {a} to {b} names a paper that is not on the map" for a, b in data["links"] if a not in ids or b not in ids]
    return out


def page(name):
    _, title, desc = PAGES[name]
    data = json.loads((SRC / f"{name}.json").read_text(encoding="utf-8"))
    bad = problems(name, data)
    if bad:
        sys.exit(f"tools/maps/{name}.json:\n  " + "\n  ".join(bad))
    body = (SRC / f"{name}.html").read_text(encoding="utf-8").strip()
    if "{{LIST}}" in body:
        body = body.replace("{{LIST}}", list_view(data))
    if "{{PLAIN}}" in body:
        body = body.replace("{{PLAIN}}", plain_view(data))
    body = body.replace("{{DATA}}", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    css = (SRC / f"{name}.css").read_text(encoding="utf-8").strip()
    text = sp.plain_shell(f"{title} | OWHS", desc, "{{BODY}}", "\n" + css, f'<script src="/assets/map-{name}.js"></script>\n')
    text = text.replace('<main id="main" class="plain"><div class="wrap">\n{{BODY}}\n</div></main>', '<main id="main">\n{{BODY}}\n</main>')
    return text.replace("{{BODY}}", body)


def write():
    for name, (rel, _, _) in PAGES.items():
        out = sp.SITE_ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(name), encoding="utf-8", newline="\n")
        (sp.SITE_ROOT / "assets" / f"map-{name}.js").write_text((SRC / f"{name}.js").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        print("wrote", rel)
    data = json.loads((SRC / "work-ability.json").read_text(encoding="utf-8"))
    left = json.loads((SRC / "work-ability-left-out.json").read_text(encoding="utf-8"))
    for rel, text in csv_files(data, left).items():
        (sp.SITE_ROOT / rel).write_text(text, encoding="utf-8", newline="\n")
        print("wrote", rel)


def check():
    sp.check_built(Path(__file__).resolve(), [r for rel, _, _ in PAGES.values() for r in (rel,)] + [f"assets/map-{n}.js" for n in PAGES] + list(CSVS), "the maps")


def self_test():
    fails = []
    t = lambda name, ok: None if ok else fails.append(name)
    for name in PAGES:
        p = page(name)
        t(f"{name}: one main landmark, one h1", p.count("<main") == 1 and p.count("<h1") == 1)
        t(f"{name}: nothing left unfilled", "{{" not in p)
        try:
            same = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', p, re.S)[1]) == json.loads((SRC / f"{name}.json").read_text(encoding="utf-8"))
        except (TypeError, ValueError):
            same = False
        t(f"{name}: the page's data reads back as the source", same)
    good = json.loads((SRC / "outcomes.json").read_text(encoding="utf-8"))
    t("the committed outcomes data passes", not problems("outcomes", good))
    good["before"][0]["it"] = "nothing"
    t("a link to something that is not on the map is refused", bool(problems("outcomes", good)))
    def work():
        return json.loads((SRC / "work-ability.json").read_text(encoding="utf-8"))
    t("the committed work ability data passes", not problems("work-ability", work()))
    for what, change in (("no reason", []), ("a reason that is not on the list", ["Z"])):
        d = work()
        next(n for n in d["nodes"] if n.get("src") == "search")["why"] = change
        t(f"a work found by the wider search with {what} is refused", bool(problems("work-ability", d)))
        d = work()
        next(n for n in d["nodes"] if not n["lib"] and n.get("src") != "search")["why"] = change
        t(f"a work cited by library studies with {what} is refused", bool(problems("work-ability", d)))
    t("the works taken off the work ability map stay off", not REMOVED & {n["id"] for n in work()["nodes"]})
    t("the reasons are A to G and M", set(work()["reasons"]) == set("ABCDEFGM"))
    t("the work ability map has its eight rows", [i for i, _ in work()["lanes"]] == ["root", "idea", "rival", "predict", "one", "fit", "steady", "change"])
    d = work()
    d["nodes"].append(dict(d["nodes"][0]))
    t("two works with the same id are refused", bool(problems("work-ability", d)))
    if fails:
        print("self-test FAILED:\n  " + "\n  ".join(fails)); sys.exit(1)
    print("self-test ok: both maps have one main landmark and heading, filled data, and a link to nothing, a repeated work and a work outside the library without a reason are refused; the removed works stay off and the eight rows are in place")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    elif "--check" in sys.argv:
        check()
    else:
        write()
