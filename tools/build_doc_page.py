#!/usr/bin/env python3
"""Render the document pages listed in docs/MANIFEST.json through tools/doc_template.html, with a check in CI.

    python tools/build_doc_page.py            # render every page in the manifest
    python tools/build_doc_page.py --check    # render into a temporary copy of site/, stamp it, compare; exit 1 on drift, a missing source or a broken local link
    python tools/build_doc_page.py --self-test

The manifest is the expected set: a listed source that is absent fails the check even when its output survives, and a
docs/*.md file that is not listed fails it too. The first heading of the markdown is the page title. A line
`<!-- meta: ... -->` at the top supplies the grey meta line; a line `<!-- description: ... -->` supplies the description
tag. A page with `<!-- layout: plain -->` is laid out as a plain page instead: a main landmark, the `<!-- lede: ... -->` line as
its opening paragraph, and no footer lines of its own; on such a page the h2 sections between `<!-- cards -->` and
`<!-- /cards -->` are shown as a grid of cards. Each marker stands on a line of its own between blank lines; markers out of
order, nested, left open or on a page without the plain layout stop the build. Local links are parsed as URLs: a relative or root-relative href must name a file under site/ (a directory resolves
to its index.html; a query string is not part of the file name), and a fragment on a local link must name an id in
the target page. Links with a scheme are not fetched.
"""
import filecmp, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SITE_ROOT = Path(os.environ.get("OWHS_SITE_DIR", ROOT / "site"))
DOCS = ROOT / "docs"
MANIFEST = DOCS / "MANIFEST.json"
TEMPLATE = ROOT / "tools" / "doc_template.html"


def manifest_pages(root=ROOT):
    """[(source Path, output relative to site/)] from the manifest; problems for an absent source or an unlisted docs file."""
    m = json.loads((root / "docs" / "MANIFEST.json").read_text(encoding="utf-8"))
    pages, problems = [], []
    listed = set()
    for e in m["pages"]:
        src = root / e["source"]; listed.add(src.resolve())
        out = e["output"]
        if not out.startswith("site/"): problems.append(f"{out}: output must be under site/"); continue
        if not src.exists(): problems.append(f"{e['source']}: listed in the manifest but absent; its output {out} has no source"); continue
        pages.append((src, out[len("site/"):]))
    for md in sorted((root / "docs").glob("*.md")):
        if md.resolve() not in listed: problems.append(f"docs/{md.name}: not listed in docs/MANIFEST.json")
    return pages, problems


FOOT = ('  <p>The Open Workplace Health Standard (OWHS) · early open specification · <a href="index.html">openworkplacehealth.org</a></p>\n'
        '  <p>Specification prose is CC BY 4.0. Schemas, code lists, examples and tooling are Apache 2.0. Third-party instrument and '
        'survey-item wording remains with its source. <a href="legal.html">Legal</a></p>\n')


OPEN_MARK, CLOSE_MARK = "<!-- cards -->", "<!-- /cards -->"


def marker_problems(md_text: str, plain: bool) -> list:
    """The cards markers in a markdown source, in the order and form the renderer accepts: each on a line of its own with a
    blank line (or the start or end of the file) on either side, opened before it is closed, never nested, never left open,
    and only on a page with the plain layout."""
    out = []
    lines = md_text.split("\n")
    seq = []
    for i, line in enumerate(lines):
        for mark in (OPEN_MARK, CLOSE_MARK):
            if mark in line:
                if line.strip() != mark:
                    out.append(f"line {i + 1}: {mark} shares its line with other text")
                elif (i > 0 and lines[i - 1].strip()) or (i + 1 < len(lines) and lines[i + 1].strip()):
                    out.append(f"line {i + 1}: {mark} needs a blank line before and after it, or it joins a paragraph")
                seq.append((i + 1, mark))
    depth = 0
    for n, mark in seq:
        if mark == OPEN_MARK:
            if depth: out.append(f"line {n}: a cards region opened inside another")
            depth += 1
        else:
            if not depth: out.append(f"line {n}: {CLOSE_MARK} before any {OPEN_MARK}")
            depth = max(depth - 1, 0)
    if depth: out.append(f"{OPEN_MARK} is never closed")
    if seq and not plain: out.append("cards markers on a page without <!-- layout: plain -->")
    return out


def cards(body: str) -> str:
    """On a plain page, the part between `<!-- cards -->` and `<!-- /cards -->` becomes a grid of cards, one per h2 and
    what follows it (styled by .points and .point in site/assets/owhs.css). A marker without its partner is an error."""
    if body.count("<!-- cards -->") != body.count("<!-- /cards -->"):
        raise ValueError("a <!-- cards --> marker without its <!-- /cards --> partner")

    def wrap(m):
        parts = [p.strip() for p in re.split(r"(?=<h2[ >])", m.group(1)) if p.strip()]
        if not parts or not all(p.startswith("<h2") for p in parts):
            raise ValueError("a cards region must hold only h2 sections")
        return '<div class="points">\n' + "\n".join(f'<div class="card point">\n{p}\n</div>' for p in parts) + "\n</div>"
    return re.sub(r"<!-- cards -->\n?(.*?)<!-- /cards -->", wrap, body, flags=re.S)


def render(md_path: Path) -> str:
    """A page in one of two layouts. The default: an article with a grey meta line and the two footer lines above. With
    `<!-- layout: plain -->`: a main landmark (class plain, styled by site/assets/owhs.css), a lede paragraph from
    `<!-- lede: ... -->` in place of the meta line, and no footer lines of its own (the managed footer and the legal page carry them)."""
    import markdown
    text = md_path.read_text(encoding="utf-8")
    meta = re.search(r"<!-- meta: (.*?) -->", text); desc = re.search(r"<!-- description: (.*?) -->", text)
    lede = re.search(r"<!-- lede: (.*?) -->", text); plain = re.search(r"<!-- layout: plain -->", text)
    text = re.sub(r"<!-- (meta|description|lede): .*? -->\n?|<!-- layout: plain -->\n?", "", text)
    title = re.search(r"^# (.*)$", text, re.M).group(1).strip()
    body_md = re.sub(r"^# .*\n", "", text, count=1)
    bad = marker_problems(body_md, bool(plain))
    if bad: raise ValueError(f"{md_path.name}: " + "; ".join(bad))
    body = markdown.markdown(body_md, extensions=["tables", "sane_lists"], output_format="html5")
    tpl = TEMPLATE.read_text(encoding="utf-8")
    if plain:
        if not lede: raise ValueError(f"{md_path.name}: a plain page needs a <!-- lede: ... --> line")
        body = cards(body)
        parts = {"{{OPEN}}": '<main id="main" class="plain"><div class="wrap">', "{{CLOSE}}": "</div></main>",
                 "{{INTRO}}": f'  <p class="lede">{lede.group(1)}</p>', "{{FOOT}}": ""}
    else:
        parts = {"{{OPEN}}": '<article><div class="wrap">', "{{CLOSE}}": "</div></article>",
                 "{{INTRO}}": f'  <p class="meta">{meta.group(1) if meta else ""}</p>', "{{FOOT}}": FOOT}
    for k, v in parts.items():
        tpl = tpl.replace(k, v)
    page = (tpl.replace("{{TITLE}}", title)
               .replace("{{DESCRIPTION}}", desc.group(1) if desc else title).replace("{{BODY}}", body))
    assert "{{" not in page, "unfilled placeholder"
    return page


def local_link_problems(page: str, site_root: Path, page_rel: str = "") -> list:
    """Every local href (relative or root-relative) must resolve to a file under site/, and a fragment must name an id
    in the target page. Links with a scheme (https, mailto) are left alone."""
    out = []
    page_dir = Path(page_rel).parent if page_rel else Path(".")
    for href in re.findall(r'href="([^"]+)"', page):
        u = urlsplit(href.replace("&amp;", "&"))
        if u.scheme or u.netloc: continue
        if not u.path:
            target = site_root / page_rel if page_rel else None      # same-page fragment
        else:
            rel = Path(u.path.lstrip("/")) if u.path.startswith("/") else (page_dir / u.path)
            target = site_root / rel
            if target.is_dir(): target = target / "index.html"
        if target is None or not target.is_file():
            out.append(f"{href}: no such file under site/"); continue
        if u.fragment and target.suffix == ".html":
            if not re.search(r'\b(?:id|name)="' + re.escape(u.fragment) + '"', target.read_text(encoding="utf-8", errors="replace")):
                out.append(f"{href}: no id {u.fragment!r} in {target.name}")
    return sorted(set(out))


def check(root: Path) -> list:
    """Problems with the committed pages: manifest, drift, links. Renders into a temporary copy; writes nothing under root."""
    pages, problems = manifest_pages(root)
    rendered = {out_rel: render(src) for src, out_rel in pages}
    with tempfile.TemporaryDirectory() as tmp:
        tmp_site = Path(tmp) / "site"; shutil.copytree(root / "site", tmp_site)
        for out_rel, html in rendered.items():
            (tmp_site / out_rel).write_text(html, encoding="utf-8")
        env = dict(os.environ, OWHS_SITE_DIR=str(tmp_site), PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, str(root / "tools" / "stamp_canonical.py")], env=env, capture_output=True, text=True)
        if r.returncode != 0: return problems + ["stamp failed: " + (r.stdout + r.stderr).strip()]
        for out_rel in rendered:
            fresh, committed = tmp_site / out_rel, root / "site" / out_rel
            if not committed.exists(): problems.append(f"site/{out_rel}: missing; run tools/build_doc_page.py then tools/stamp_canonical.py")
            elif not filecmp.cmp(fresh, committed, shallow=False): problems.append(f"site/{out_rel}: differs from a fresh render of its source")
            problems += [f"site/{out_rel}: {h}" for h in local_link_problems(fresh.read_text(encoding="utf-8"), tmp_site, out_rel)]
    return problems


def self_test():
    """Probes on a temporary copy of the repository; the working tree is never written."""
    failures = 0
    def probe(label, mutate, must):
        nonlocal failures
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            # the whole working tree but .git: the stamp's structured data reads the registry, the specification and the citation files
            shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            mutate(root)
            probs = check(root)
            ok = (any(must in x for x in probs) if must else not probs)
            print(("ok  " if ok else "FAIL"), label, "" if ok else probs[:3]); failures += not ok
    probe("committed pages check clean", lambda r: None, "")
    probe("a listed source deleted while its output survives is detected", lambda r: (r / "docs" / "science.md").unlink(), "absent; its output")
    probe("an unlisted docs file is detected", lambda r: (r / "docs" / "stray.md").write_text("# Stray\n\ntext\n"), "not listed in docs/MANIFEST.json")
    def root_rel(r):
        p = r / "docs" / "science.md"; p.write_text(p.read_text() + "\n[gone](/missing-review-target.html)\n")
    probe("a root-relative link to a missing target is detected (source edited, so drift is also reported)", root_rel, "missing-review-target.html: no such file")
    def frag(r):
        p = r / "docs" / "science.md"; p.write_text(p.read_text() + "\n[frag](methods.html#no-such-id)\n")
    probe("a fragment naming no id in the target page is detected", frag, "no id 'no-such-id'")
    def query(r):
        p = r / "docs" / "science.md"; p.write_text(p.read_text() + "\n[q](methods.html?utm=x)\n")
        html = render(p); (r / "site" / "science.html").write_text(html)
        env = dict(os.environ, OWHS_SITE_DIR=str(r / "site"), PYTHONDONTWRITEBYTECODE="1")
        subprocess.run([sys.executable, str(r / "tools" / "stamp_canonical.py")], env=env, capture_output=True)
    probe("a query string is a URL component, not part of the file name", query, "")
    def html_only(r):
        p = r / "site" / "science.html"; p.write_text(p.read_text().replace("</footer>", "<p>x</p></footer>"))
    probe("an edited output with an unchanged source is detected", html_only, "differs from a fresh render")
    def meta_change(r):
        p = r / "docs" / "science.md"; p.write_text(p.read_text().replace("<!-- description: ", "<!-- description: Changed: ", 1))
    probe("a changed description tag in the source is detected as drift", meta_change, "differs from a fresh render")
    def lede_change(r):
        p = r / "docs" / "science.md"; p.write_text(p.read_text().replace("<!-- lede: ", "<!-- lede: Changed: ", 1))
    probe("a changed lede in a plain page's source is detected as drift", lede_change, "differs from a fresh render")
    # the two layouts: science.md is plain (main landmark, lede, no footer lines of its own); the entity-graph guide keeps the article layout
    sci, rev = render(ROOT / "docs" / "science.md"), render(ROOT / "docs" / "entity-graph-validation-v0.2.md")
    def _refuses(fn):
        try: fn()
        except ValueError: return True
        return False
    def md_refused(src, plain=True):
        return bool(marker_problems(src, plain))
    two = "## A\n\ntext\n\n## B\n\ntext\n"
    good = f"{OPEN_MARK}\n\n{two}\n{CLOSE_MARK}\n"
    for label, ok in (("a plain page has a main landmark, a lede and no meta line", '<main id="main" class="plain">' in sci and '<p class="lede">' in sci and 'class="meta"' not in sci),
                      ("a plain page carries no footer lines of its own", "early open specification" not in sci),
                      ("a plain page shows its marked h2 sections as cards", sci.count('<div class="card point">') == 6 and "<!-- cards -->" not in sci),
                      ("a cards marker without its partner is refused", _refuses(lambda: cards("<!-- cards -->\n<h2>x</h2>"))),
                      ("well-formed markers are accepted", not md_refused(good)),
                      ("a closing marker before its opening one is refused", md_refused(f"{CLOSE_MARK}\n\n{two}\n{OPEN_MARK}\n")),
                      ("a cards region inside another is refused", md_refused(f"{OPEN_MARK}\n\n{OPEN_MARK}\n\n{two}\n{CLOSE_MARK}\n\n{CLOSE_MARK}\n")),
                      ("a marker sharing its line with text is refused", md_refused(f"Some words {OPEN_MARK}\n\n{two}\n{CLOSE_MARK}\n")),
                      ("a marker joined to a paragraph is refused", md_refused(f"{OPEN_MARK}\nSome words\n\n{two}\n{CLOSE_MARK}\n")),
                      ("markers on a page without the plain layout are refused", md_refused(good, plain=False)),
                      ("a default page keeps its article, meta line and footer lines", "<article>" in rev and 'class="meta"' in rev and FOOT in rev)):
        print(("ok  " if ok else "FAIL"), label); failures += not ok
    print(f"{'all' if not failures else failures} probes {'as expected' if not failures else 'FAILED'}")
    sys.exit(1 if failures else 0)


def main():
    if "--self-test" in sys.argv: return self_test()
    if "--check" in sys.argv:
        problems = check(ROOT)
        if problems: sys.exit("generated document pages do not match their manifest and sources; run tools/build_doc_page.py then tools/stamp_canonical.py\n" + "".join(f"  {b}\n" for b in problems))
        pages, _ = manifest_pages(ROOT)
        print(f"up to date: {len(pages)} document page(s) match docs/MANIFEST.json and docs/, every local link and fragment resolves")
        return
    pages, problems = manifest_pages(ROOT)
    if problems: sys.exit("manifest problems:\n" + "".join(f"  {b}\n" for b in problems))
    for src, out_rel in pages:
        (SITE_ROOT / out_rel).write_text(render(src), encoding="utf-8"); print(f"rendered site/{out_rel} from docs/{src.name}")


if __name__ == "__main__":
    main()
