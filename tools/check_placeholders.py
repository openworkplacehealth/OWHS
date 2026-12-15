#!/usr/bin/env python3
"""No unfilled placeholder reaches a reader: refuse ISSUE_NUMBER or _TBC anywhere under site/, docs/ or rfcs/.

Usage:
  python tools/check_placeholders.py              scan site/, docs/ and rfcs/; exit 1 naming every file and line that carries one
  python tools/check_placeholders.py --self-test  the rule on temporary trees

A placeholder such as #ISSUE_NUMBER_TBC was once published as a live link on the open review page and in the RFC index,
pointing at an issue that did not exist. Every file is read as bytes, so a generated page, a markdown source and a data
file are all covered; a match is reported with its path and line number. Nothing is written.
"""
import pathlib
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parents[1]
SCANNED = ("site", "docs", "rfcs")
MARKERS = (b"ISSUE_NUMBER", b"_TBC")


def scan(root):
    """(relative path, line number, marker) for every placeholder found under the scanned directories of root."""
    root = pathlib.Path(root)
    found = []
    for top in SCANNED:
        base = root / top
        if not base.is_dir():
            continue
        for path in sorted(p for p in base.rglob("*") if p.is_file()):
            data = path.read_bytes()
            if not any(m in data for m in MARKERS):
                continue
            for n, line in enumerate(data.splitlines(), 1):
                for m in MARKERS:
                    if m in line:
                        found.append((path.relative_to(root).as_posix(), n, m.decode()))
    return found


def self_test():
    failures = 0
    total = 0

    def case(label, files, want):
        nonlocal failures, total
        total += 1
        with tempfile.TemporaryDirectory() as tmp:
            for rel, content in files.items():
                target = pathlib.Path(tmp) / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            got = scan(tmp)
        ok = got == want
        failures += not ok
        print(("ok  " if ok else "FAIL"), label, "" if ok else f"got {got}, want {want}")

    case("a clean tree passes", {"site/index.html": b"<p>Comment by email.</p>\n", "docs/a.md": b"text\n", "rfcs/README.md": b"| 0003 | open |\n"}, [])
    case("an issue placeholder in a page is refused with its line", {"site/review.html": b"<p>one</p>\n<a href=\"issues/ISSUE_NUMBER_TBC\">x</a>\n"},
         [("site/review.html", 2, "ISSUE_NUMBER"), ("site/review.html", 2, "_TBC")])
    case("a placeholder in a doc source is refused", {"docs/open-review.md": b"[Join, #ISSUE_NUMBER](x)\n"}, [("docs/open-review.md", 1, "ISSUE_NUMBER")])
    case("a bare _TBC in an RFC is refused", {"rfcs/0009-x.md": b"| Comment thread | DATE_TBC |\n"}, [("rfcs/0009-x.md", 1, "_TBC")])
    case("a nested file is scanned", {"site/sub/dir/page.html": b"ISSUE_NUMBER\n"}, [("site/sub/dir/page.html", 1, "ISSUE_NUMBER")])
    case("files outside the scanned directories are not this check's business", {"tools/x.py": b"ISSUE_NUMBER_TBC\n", "README.md": b"_TBC\n"}, [])
    case("ordinary words are not placeholders", {"site/a.html": b"<p>TBC means to be confirmed; issue number 24.</p>\n"}, [])
    print(f"{total - failures}/{total} placeholder checks passed")
    return 1 if failures else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    found = scan(ROOT)
    if found:
        print("PROBLEM unfilled placeholders under " + ", ".join(d + "/" for d in SCANNED) + ":")
        for rel, n, m in found:
            print(f"  {rel}:{n}: {m}")
        return 1
    print("ok: no ISSUE_NUMBER or _TBC placeholder under " + ", ".join(d + "/" for d in SCANNED))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
