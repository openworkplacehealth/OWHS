#!/usr/bin/env python3
"""Stamp a <link rel="canonical"> on every HTML page under site/, keyed to its path, plus the favicon link and
the Open Graph / Twitter card tags (derived from each page's own <title> and description, never new copy), and apply the
robots policy: the one word in ../robots-policy.txt (noindex | index) decides the robots meta on every page.
The generators always emit noindex; this tool is what makes a build match the published posture, so a
rebuild after the lift cannot quietly put noindex back. Also places the one managed footer line (trade mark
and licence, and the no-cookies line) as the last element of every page footer, and the one managed visit-counting
script before </head>, so every generator shares them. Also adds the Atom feed links (tools/build_feeds.py) to every page head, and one line of project links (status, follow, feed, how to cite, who uses OWHS, who maintains this) to the managed footer lines. Also places the one managed structured-data block (schema.org JSON-LD, built
by tools/jsonld.py from repository data only) before the visit-counting script. The pages in NO_COUNTING get no counting script and a
footer line that says so. Also places the shared look: one managed <!-- theme --> block in every head (the two font families and
/assets/owhs.css; on the browser checker the stylesheet alone), one managed <!-- header --> block (a skip link, then the header) in place of each page's <header> (the
wordmark and the five-link menu, with /assets/menu.js for the phone Menu button), and the managed footer as three labelled columns of
links above the trade mark and no-cookies lines, and one main landmark (id main, the skip link's target) on every page. Idempotent. Run before any deploy."""
import os, re, sys, pathlib
BASE = "https://openworkplacehealth.org/"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.dont_write_bytecode = True
import jsonld
SITE = pathlib.Path(os.environ.get("OWHS_SITE_DIR", ROOT / "site"))   # overridable so registry/build_registry_site.py --check can stamp a copy
POLICY = (ROOT / "robots-policy.txt").read_text(encoding="utf-8").strip().lower() if (ROOT / "robots-policy.txt").exists() else "noindex"
if POLICY not in ("noindex", "index"):
    sys.exit(f"robots-policy.txt must say noindex or index, not {POLICY!r}")
ROBOTS = '<meta name="robots" content="noindex, nofollow">' if POLICY == "noindex" else '<meta name="robots" content="index, follow">'
# The managed footer: three labelled columns of links to every section, then the trade mark line and the no-cookies line. Each page's own
# footer text stays above it. Styled by site/assets/owhs.css, so it carries no inline style.
FOOT_COLUMNS = [
    ("standard", "The standard", [("/how-it-works.html", "How it works"), ("/standard.html", "Inside the standard"), ("/schemas/", "Schemas"),
                                  ("/codelists/", "Code lists"), ("/check/", "Check a file")]),
    ("evidence", "The evidence", [("/instrument-registry/", "Evidence library"), ("/maps/", "Outcomes map"), ("/question-bank/", "Question bank"), ("/methods.html", "How we grade"),
                                  ("/science.html", "How to read the evidence")]),
    ("project", "The project", [("/changelog.html", "What's new"), ("/why.html", "The case for a standard"), ("/governance.html", "Governance"), ("/governance.html#maintainers", "Who maintains this"), ("/review.html", "Open review"), ("/status.html", "Is it maintained?"),
                                ("/cite.html", "How to cite"), ("/status.html#follow", "Follow"), ("/feed.xml", "Feed"), ("/legal.html", "Legal"),
                                ("/privacy.html", "Privacy")]),
]
FOOT_NAV = '<div class="site-foot-cols">' + "".join(
    f'<nav class="site-foot-col" aria-labelledby="site-foot-{key}"><p class="site-foot-head" id="site-foot-{key}">{label}</p><ul>'
    + "".join(f'<li><a href="{href}">{text}</a></li>' for href, text in links) + '</ul></nav>'
    for key, label, links in FOOT_COLUMNS) + '</div>'
MARK = ('<!-- mark --><div class="site-foot">' + FOOT_NAV +
        '<p class="tm site-foot-contact">Contact: <a href="mailto:hello@openworkplacehealth.org">hello@openworkplacehealth.org</a></p>'
        '<p class="tm">OWHS\u00ae is a registered trade mark of '
        'All Toogether Ltd (UK00004439888). For licences and third-party wording, see the <a href="/legal.html">legal page</a>.</p>'
        '<p class="tm">No cookies, no advertising, no marketing. '
        'Visits are counted without identifying anyone. <a href="/privacy.html">Privacy</a> · <a href="/legal.html">Legal</a></p></div><!-- /mark -->')
# The browser checker (site/check/) carries no visit counting at all: its Content-Security-Policy lets it fetch only from the
# site itself, so a visitor can confirm that nothing about the file they check, or their visit, goes anywhere else.
NO_COUNTING = {"check/index.html"}
MARK_NO_COUNTING = MARK.replace("Visits are counted without identifying anyone.", "This page counts no visits and sends nothing anywhere.")
# Visit counting: PostHog in cookieless mode (nothing stored on the device, IP discarded at ingest), page views and page leave only.
# person_profiles 'never': no person records are ever created and the SDK sends no $set of initial referrer/campaign properties.
ANALYTICS = ('<!-- analytics --><script>' + '!function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],u.toString=function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e},u.people.toString=function(){return u.toString(1)+".people (stub)"},o="init capture register register_once register_for_session unregister unregister_for_session getFeatureFlag getFeatureFlagPayload isFeatureEnabled reloadFeatureFlags updateEarlyAccessFeatureEnrollment getEarlyAccessFeatures on onFeatureFlags onSessionId getSurveys getActiveMatchingSurveys renderSurvey canRenderSurvey getNextSurveyStep identify setPersonProperties group resetGroups setPersonPropertiesForFlags resetPersonPropertiesForFlags setGroupPropertiesForFlags resetGroupPropertiesForFlags reset get_distinct_id getGroups get_session_id get_session_replay_url alias set_config startSessionRecording stopSessionRecording sessionRecordingStarted captureException loadToolbar get_property getSessionProperty createPersonProfile opt_in_capturing opt_out_capturing has_opted_in_capturing has_opted_out_capturing clear_opt_in_out_capturing debug".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);' +
             "posthog.init('phc_UBxs6DIFwK73c1QzudH8AWR6HHZtNAkqhpbz3lCcPfg',{api_host:'https://eu.i.posthog.com',ui_host:'https://eu.posthog.com',"
             "defaults:'2026-05-30',cookieless_mode:'always',person_profiles:'never',autocapture:false,capture_pageview:true,capture_pageleave:true,"
             "disable_session_recording:true,capture_heatmaps:false,capture_performance:false,capture_dead_clicks:false,rageclick:false,disable_surveys:true});"
             '</script><!-- /analytics -->')

# Small-screen fit shared by every page, because each page carries its own inline stylesheet. At phone width the section links sit close
# together and any table that is wider than the screen scrolls inside itself instead of widening the page, and long unbroken strings (addresses, identifiers, inline code) wrap;
# the registry matrix already has its own scroll container and is left alone. (The main menu is the managed header, styled by /assets/owhs.css.)
MOBILE = ('<!-- mobile --><style>@media (max-width:640px){'
          '.subnav .wrap{column-gap:16px;row-gap:2px}.subnav a{padding:4px 0}'
          'table:not(.matrix){display:block;max-width:100%;overflow-x:auto}'
          'p,li,dd,a,:not(pre)>code{overflow-wrap:anywhere}td p,td li,td a,td code,th a{overflow-wrap:normal}}</style><!-- /mobile -->')

def head_mobile(t):
    t = re.sub(r"<!-- mobile -->.*?<!-- /mobile -->\n?", "", t, count=1, flags=re.S)
    if "<!-- analytics -->" in t:
        return t.replace("<!-- analytics -->", MOBILE + "\n<!-- analytics -->", 1)
    return t.replace("</head>", MOBILE + "\n</head>", 1)

# The one shared look: the two Google font families and the shared stylesheet, placed after each page's own <style> so the stylesheet's
# rules win at equal specificity. The browser checker's Content-Security-Policy allows fonts from its own origin only, so it gets the
# stylesheet link alone and falls back to system fonts.
FONTS = "https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:ital,wght@0,400;0,700;1,400;1,700&family=Bricolage+Grotesque:opsz,wght@12..96,600..800&display=swap"
THEME = ('<!-- theme -->\n<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         f'<link rel="stylesheet" href="{FONTS}">\n<link rel="stylesheet" href="/assets/owhs.css">\n<!-- /theme -->')
THEME_SELF_ONLY = '<!-- theme -->\n<link rel="stylesheet" href="/assets/owhs.css">\n<!-- /theme -->'
FONTS_SELF_ONLY = {"check/index.html"}

def head_theme(t, rel):
    """One managed block of font and stylesheet links, before the phone fit (or the structured data, or the counting script, or </head>)."""
    t = re.sub(r"<!-- theme -->.*?<!-- /theme -->\n?", "", t, count=1, flags=re.S)
    # The generators' own font link (Inter and IBM Plex Mono) and its preconnect go: the theme block loads the only families used, and
    # carries its own preconnect.
    t = re.sub(r'<link\b[^>]*href="https://fonts\.googleapis\.com/css2\?family=Inter[^"]*"[^>]*>\n?', "", t)
    t = re.sub(r'<link rel="preconnect" href="https://fonts\.googleapis\.com"(?: crossorigin)?>\n?', "", t)
    block = THEME_SELF_ONLY if rel in FONTS_SELF_ONLY else THEME
    for anchor in ("<!-- mobile -->", "<!-- jsonld -->", "<!-- analytics -->", "</head>"):
        if anchor in t:
            return t.replace(anchor, block + "\n" + anchor, 1)
    return t

# The one managed header: the wordmark (never an <h1>, which tools/jsonld.py reads) and seven links, the current one marked (a link that
# ends in "/" is a section, current on every page under it). On narrow screens the links fold behind a Menu button that /assets/menu.js
# shows and works; with scripts off the button stays hidden and the links simply show.
NAV = [("/how-it-works.html", "What it is"), ("/standard.html", "The standard"), ("/instrument-registry/", "Evidence library"), ("/maps/", "Maps"),
       ("/question-bank/", "Question bank"), ("/contribute.html", "Take part"), ("/search.html", "Search")]
ACTION = "/contribute.html"

def nav_current(href, here):
    """aria-current for a menu link: "page" on the page itself (a section's index page included), "true" elsewhere in its section."""
    if href == here or (href.endswith("/") and here == href + "index.html"):
        return "page"
    if href.endswith("/") and here.startswith(href):
        return "true"
    return None
LOGO = ('<svg class="site-mark-logo" width="30" height="30" viewBox="0 0 30 30" aria-hidden="true" focusable="false">'
        '<path d="M15 2c7 0 13 5 12.5 12.5S21 28 14.5 28 2 23 2.5 15 8 2 15 2z" fill="none" stroke="currentColor" stroke-width="2.5"/>'
        '<path d="M9 15.5c2 3 4 4.5 6 4.5s4-1.5 6-4.5" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/></svg>')

SKIP = '<a class="skip-link" href="#main">Skip to content</a>'

def header_block(rel):
    here = "/" + rel
    items = []
    for href, label in NAV:
        cls = ' class="site-nav-action"' if href == ACTION else ""
        state = nav_current(href, here)
        cur = f' aria-current="{state}"' if state else ""
        items.append(f'<li><a{cls} href="{href}"{cur}>{label}</a></li>')
    return (f'<!-- header -->{SKIP}<header class="site-head"><div class="site-head-row">'
            f'<a class="site-mark" href="/"><span class="site-mark-word">{LOGO}OWHS</span><span class="site-mark-full">Open Workplace Health Standard</span></a>'
            '<button class="site-menu-btn" type="button" aria-expanded="false" aria-controls="site-nav" hidden>Menu</button>'
            '<nav class="site-nav" id="site-nav" aria-label="Main"><ul>' + "".join(items) + '</ul></nav>'
            '</div></header><script src="/assets/menu.js" defer></script><!-- /header -->')

def body_header(t, rel):
    """Replace the page's one <header> (or the managed block from an earlier run) with the managed header."""
    block = header_block(rel)
    if "<!-- header -->" in t:
        return re.sub(r"<!-- header -->.*?<!-- /header -->", lambda m: block, t, count=1, flags=re.S)
    return re.sub(r"<header\b[^>]*>.*?</header>", lambda m: block, t, count=1, flags=re.S)

MAIN_OPEN, MAIN_CLOSE = '<!-- main --><main id="main">', '</main><!-- /main -->'
MAIN_ID = '<!-- main-id --><main id="main"'   # an existing <main> given the id, marked for the same reason

def body_main(t):
    """Every page has one main landmark with id="main", the skip link's target. A page that already has a <main> keeps it (given the id
    if it has none); on any other page everything between the managed header and the first <footer> is wrapped in a managed <main>
    (marked so that tools/build_sitemap.py does not count the wrapper as a change to the page's words)."""
    if MAIN_OPEN in t:
        return t
    m = re.search(r"<main\b([^>]*)>", t)
    if m:
        if re.search(r'\bid="', m.group(1)):
            return t
        return t[:m.start()] + MAIN_ID + m.group(1) + ">" + t[m.end():]
    start = t.find("<!-- /header -->")
    end = t.find("<footer", start)
    if start < 0 or end < 0:
        return t
    start += len("<!-- /header -->")
    inner = t[start:end]
    lead = inner[:len(inner) - len(inner.lstrip())]
    trail = inner[len(inner.rstrip()):]
    return t[:start] + lead + MAIN_OPEN + inner.strip() + MAIN_CLOSE + trail + t[end:]

def head_jsonld(t, rel):
    """One managed structured-data block before </head> (before the visit-counting script when that is present); rebuilt on every run."""
    graph = jsonld.blocks_for(rel, t, SITE)
    t = re.sub(r"<!-- jsonld -->.*?<!-- /jsonld -->\n?", "", t, count=1, flags=re.S)
    if graph is None:
        return t
    block = jsonld.serialise(graph)
    if "<!-- analytics -->" in t:
        return t.replace("<!-- analytics -->", block + "\n<!-- analytics -->", 1)
    return t.replace("</head>", block + "\n</head>", 1)

def head_analytics(t, counting=True):
    """One managed script block before </head>; rebuilt on every run, added where absent, removed from a page that counts no visits."""
    if not counting:
        return re.sub(r"<!-- analytics -->.*?<!-- /analytics -->\n?", "", t, count=1, flags=re.S)
    if "<!-- analytics -->" in t:
        return re.sub(r"<!-- analytics -->.*?<!-- /analytics -->", lambda m: ANALYTICS, t, count=1, flags=re.S)
    if "</head>" in t:
        return t.replace("</head>", ANALYTICS + "\n</head>", 1)
    return t

def footer_mark(t, counting=True):
    """One managed line at the end of the first footer; rebuilt on every run, added where absent."""
    mark = MARK if counting else MARK_NO_COUNTING
    if "<!-- mark -->" in t:
        return re.sub(r"<!-- mark -->.*?<!-- /mark -->", lambda m: mark, t, count=1, flags=re.S)
    if "</div></footer>" in t:
        return t.replace("</div></footer>", mark + "\n</div></footer>", 1)
    return t

n = 0
for p in sorted(SITE.rglob("*.html")):
    rel = p.relative_to(SITE).as_posix()
    if rel == "404.html":
        orig = p.read_text(encoding="utf-8")   # always noindex, never canonical; shared look, header, footer lines and counting only
        t2 = head_theme(head_analytics(footer_mark(body_main(body_header(orig, rel)))), rel)
        if t2 != orig:
            p.write_text(t2, encoding="utf-8"); n += 1
        continue
    url = BASE + ("" if rel == "index.html" else rel[:-len("index.html")] if rel.endswith("/index.html") else rel)
    tag = f'<link rel="canonical" href="{url}">'
    orig = p.read_text(encoding="utf-8")
    t = re.sub(r'<meta name="robots" content="[^"]*">', ROBOTS, orig, count=1)
    if 'rel="canonical"' in t:
        t2 = re.sub(r'<link rel="canonical" href="[^"]*">', tag, t, count=1)
    elif '<meta name="robots"' in t:
        t2 = re.sub(r'(<meta name="robots"[^>]*>)', r'\1\n' + tag, t, count=1)
    else:
        print("no robots meta, skipped:", rel, file=sys.stderr); continue
    # favicon + social cards: one managed block after the canonical, rebuilt on every run from the page's own title/description
    title = re.search(r"<title>(.*?)</title>", t2, re.S)
    desc = re.search(r'<meta name="description" content="([^"]*)"', t2)
    block = ['<!-- auto -->', '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
             '<link rel="alternate" type="application/atom+xml" title="OWHS changelog: all changes" href="/feed.xml">',
             '<link rel="alternate" type="application/atom+xml" title="OWHS evidence sweep reports" href="/feed-sweeps.xml">',
             '<meta property="og:type" content="website">', '<meta property="og:site_name" content="Open Workplace Health Standard">',
             f'<meta property="og:url" content="{url}">']
    if title: block.append(f'<meta property="og:title" content="{" ".join(title.group(1).split())}">')
    if desc: block.append(f'<meta property="og:description" content="{desc.group(1)}">')
    # One shared social card. Without an og:image a link pasted into LinkedIn renders with no picture,
    # and summary_large_image is what makes the card the wide format rather than a thumbnail.
    block += [f'<meta property="og:image" content="{BASE}owhs-card.png">',
              '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
              '<meta property="og:image:alt" content="One shared way to record workplace health. The Open Workplace Health Standard, openworkplacehealth.org">',
              '<meta name="twitter:card" content="summary_large_image">',
              f'<meta name="twitter:image" content="{BASE}owhs-card.png">', '<!-- /auto -->']
    block = "\n".join(block)
    if "<!-- auto -->" in t2:
        t2 = re.sub(r"<!-- auto -->.*?<!-- /auto -->", lambda m: block, t2, count=1, flags=re.S)
    else:
        t2 = t2.replace(tag, tag + "\n" + block, 1)
    counting = rel not in NO_COUNTING
    t2 = head_theme(head_jsonld(head_mobile(head_analytics(footer_mark(body_main(body_header(t2, rel)), counting), counting)), rel), rel)
    if t2 != orig:
        p.write_text(t2, encoding="utf-8"); n += 1
print(f"canonical stamped or refreshed on {n} pages; robots policy {POLICY} applied")
