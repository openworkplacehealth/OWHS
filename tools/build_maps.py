#!/usr/bin/env python3
"""Build the maps in site/maps/ from their sources in tools/maps/.

Each map has four source files: <name>.json (the words, findings, papers and links it shows), <name>.html (the page body, with {{DATA}} where the
JSON goes), <name>.css and <name>.js. The page carries the data inline; the script is written to site/assets/map-<name>.js.

The maps show links between topics or citations between papers. They carry no grades and change none: grades live in the evidence library.

    python tools/build_maps.py              write site/maps/*.html and site/assets/map-*.js (then run tools/stamp_canonical.py)
    python tools/build_maps.py --check      fail if the committed pages do not match a fresh build
    python tools/build_maps.py --self-test
"""
import json, re, sys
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
                     "A map of studies of the Work Ability Index and the Work Ability Score, from their roots in Finland to 2025."),
}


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
        out += [f"link {a} to {b} names a paper that is not on the map" for a, b in data["links"] if a not in ids or b not in ids]
    return out


def page(name):
    _, title, desc = PAGES[name]
    data = json.loads((SRC / f"{name}.json").read_text(encoding="utf-8"))
    bad = problems(name, data)
    if bad:
        sys.exit(f"tools/maps/{name}.json:\n  " + "\n  ".join(bad))
    body = (SRC / f"{name}.html").read_text(encoding="utf-8").strip()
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


def check():
    sp.check_built(Path(__file__).resolve(), [r for rel, _, _ in PAGES.values() for r in (rel,)] + [f"assets/map-{n}.js" for n in PAGES], "the maps")


def self_test():
    fails = []
    t = lambda name, ok: None if ok else fails.append(name)
    for name in PAGES:
        p = page(name)
        t(f"{name}: one main landmark, one h1", p.count("<main") == 1 and p.count("<h1") == 1)
        t(f"{name}: nothing left unfilled", "{{" not in p)
        t(f"{name}: says no person has checked it", "no person has checked" in p)
        try:
            same = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', p, re.S)[1]) == json.loads((SRC / f"{name}.json").read_text(encoding="utf-8"))
        except (TypeError, ValueError):
            same = False
        t(f"{name}: the page's data reads back as the source", same)
    good = json.loads((SRC / "outcomes.json").read_text(encoding="utf-8"))
    t("the committed outcomes data passes", not problems("outcomes", good))
    good["before"][0]["it"] = "nothing"
    t("a link to something that is not on the map is refused", bool(problems("outcomes", good)))
    if fails:
        print("self-test FAILED:\n  " + "\n  ".join(fails)); sys.exit(1)
    print("self-test ok: both maps have one main landmark and heading, filled data and the not-yet-checked notice, and a link to nothing is refused")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    elif "--check" in sys.argv:
        check()
    else:
        write()
