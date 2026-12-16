#!/usr/bin/env python3
"""Draw the entity map, and write the entity map page, from the one set of tables in this file and the joins in spec/erd.mmd.

1. The static drawing: one hand-laid SVG in two versions.
     site/owhs-erd-v0.1.svg       the archived v0.1 drawing, in the old house colours; it never changes
     site/owhs-erd-current.svg    the current drawing (the v0.2 specification page and the bundle), in the site's colours
   The current drawing is also spliced between <!-- erd --> ... <!-- /erd --> on site/standard.html, inside a link to the map page.
   The record table on site/standard.html ("What it records") is spliced between <!-- erd-records --> ... <!-- /erd-records -->
   from the same RECORDS and GROUPS (each record's technical name, the map's plain name under it, its field link where the map
   gives one) and the page's own sentence per record in STANDARD_ROWS; --check fails if a record type has no row or two rows.
   Both versions keep the technical names and the same relationships on the same grid. The current one has wider boxes, because
   it also loads as a plain <img>, where the site's fonts are not available and the fallback faces are wider.

2. The entity map page: site/erd.html between its <!-- erd --> ... <!-- /erd --> markers. The record types are written as a plain
   list in five groups, each record with its plain name, technical name, one or two sentences, what it joins to in plain verbs, and
   a link to its field table on the current specification page where that page has one. Then the "Follow one absence through"
   story as a numbered list. That list is the page's real content: /assets/erd.js reads it and draws the interactive map, the
   panel and the stepper from it; with scripts off the list and the story are what shows.

The joins come from spec/erd.mmd, plus a short table of joins read from a schema field (SCHEMA_JOINS). Each relationship in
erd.mmd is either on the map, with a plain verb from VERBS, or named in LEFT_OUT with the reason it is left out. Every line after
erDiagram that is not blank or a %% comment must read as a relationship, or the build fails and names the line. --check fails on a
relationship that is neither placed nor left out (so a new line in erd.mmd fails until it is placed or left out by name), on a
schema join whose field is no longer in schemas/v0.2/, on a join that has no route in /assets/erd.js, on a route or position there
for a join or record that does not exist, on a record with no field heading on the specification page unless NO_FIELDS names it,
and on the static drawing: every line drawn in layout() must stand for relationships in erd.mmd, and every relationship in erd.mmd
must be drawn or named in NOT_DRAWN with the reason.

  python tools/build_erd.py              write every output (a second run makes no change)
  python tools/build_erd.py --check      regenerate in memory and fail on any difference, on a missing or duplicated marker pair,
                                         or on any of the join problems above
  python tools/build_erd.py --self-test  the marker contract and the join checks against temporary copies
Run from anywhere; paths are relative to the repository root.
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("OWHS_SITE_DIR", os.path.join(ROOT, "site"))    # overridable so the self-test can run against temporary copies
MMD = os.environ.get("OWHS_ERD_MMD", os.path.join(ROOT, "spec", "erd.mmd"))
SPEC_PAGE = "spec/index.html"        # the current specification page, under SITE; the field links point into it
SCRIPT = "assets/erd.js"             # the interactive map, under SITE; it holds the layout (positions and routes), never words
SCHEMAS = os.environ.get("OWHS_SCHEMA_DIR", os.path.join(ROOT, "schemas", "v0.2"))   # the record schemas the schema joins are read from

# ---------------------------------------------------------------------------------------------------------------------------
# The record types, the plain verbs and the story: the one data table for the map page (words from the approved copy)
# ---------------------------------------------------------------------------------------------------------------------------

GROUPS = [
    ("employer", "The employer"),
    ("person", "One person, without a name"),
    ("out", "What comes out"),
    ("shared", "Shared lists"),
    ("reserved", "Names held for later"),
]

# technical name, group, plain name, one or two sentences
RECORDS = [
    ("Organisation", "employer", "The employer", "The organisation the records belong to. Everything else sits inside it."),
    ("OrgUnit", "employer", "A team", "A team or department. It is the smallest group a report can describe."),
    ("BenefitEntitlement", "employer", "Support on offer", "The health and wellbeing support the workforce has."),
    ("BenefitUtilisation", "employer", "Support used", "How many times each service was used in a period. Counts only, never names."),
    ("DisabilityParticipation", "employer", "Disability figures", "Figures for the whole organisation, in bands, shown only for groups of ten or more."),
    ("WorkerPseudonym", "person", "A person, without a name", "A code that stands in for one worker. No name and no staff number. Details such as age are kept as bands."),
    ("AbsenceEpisode", "person", "A sickness absence", "One spell off sick: when it began, how long it lasted, and the reason from a standard list."),
    ("ReturnToWorkOutcome", "person", "The return to work", "What happened next: back in full, a phased return, or not yet back."),
    ("OHEpisode", "person", "An occupational health case", "From the referral through to the fitness-for-work opinion."),
    ("ReasonableAdjustment", "person", "An adjustment", "A change made so someone can do their job, under the Equality Act."),
    ("InstrumentAdministration", "person", "A survey taken", "One person completing one questionnaire. The score and its band are kept. The individual answers are not."),
    ("WellbeingObservation", "person", "A single question answered", "One wellbeing question, answered on one occasion."),
    ("AggregateReport", "out", "A group report", "Results for a group of people. Small groups are withheld."),
    ("BenchmarkRelease", "out", "A comparison set", "Figures from many employers to compare against, with what went into them shown."),
    ("ConstructDomain", "shared", "Health topics", "One shared list of health topics, so everyone uses the same words."),
    ("MeasurementContext", "shared", "How it was measured", "The details that make two scores comparable."),
    ("Crosswalk", "shared", "Links to other frameworks", "How OWHS terms line up with the HSE Management Standards and ISO 45003."),
    ("WorkplaceIncident", "reserved", "A workplace incident", "The name is held for a later version. It has no fields yet."),
    ("RiskAssessment", "reserved", "A risk assessment", "The name is held for a later version. It has no fields yet."),
]

# The plain verb for each relationship label in spec/erd.mmd. A new label has no verb here, so --check names it.
VERBS = {
    "has": "has", "scopes": "covers", "groups": "groups", "reports": "reports", "provides": "offers", "used_via": "used through",
    "subject_of": "is about", "resolved_by": "ends with", "recommends": "recommends",
    "measures": "covers topic", "scores": "covers topic", "tagged_with": "covers topic",
    "maps": "covers topic",          # Crosswalk.constructCode names a health topic, as WellbeingObservation.constructCode does
    "produced_under": "measured under", "aggregated_into": "added up into", "scoped_to": "describes", "references": "refers to",
}
# erd.mmd writes subject_of from the person to the record about them; the map turns it round, so it reads "is about" from the
# record to the person. Every other join keeps the direction erd.mmd gives it.
FLIP = {"subject_of"}

# Joins that erd.mmd does not draw but a schema field records: (record, field path in its schema, the record it names, plain verb).
# --check fails if the field is no longer in schemas/v0.2/. erd.mmd itself is not changed here.
SCHEMA_JOINS = [
    ("AggregateReport", "benchmarkRef.benchmarkId", "BenchmarkRelease", "compared with"),   # checker rule G07 resolves it
]

# Relationships in spec/erd.mmd that the map leaves out, each with the reason. Keyed as erd.mmd writes them.
LEFT_OUT = {
    ("OHEpisode", "informs", "ReturnToWorkOutcome"): "no field in either schema refers to the other",
    ("ReasonableAdjustment", "enacted_in", "ReturnToWorkOutcome"): "no field in either schema refers to the other",
    ("BenchmarkRelease", "composed_from", "AggregateReport"): ("the release does not list the reports it was made from; the map "
                                                              "draws the report's own reference to the release instead"),
    ("RiskAssessment", "reserved", "ConstructDomain"): "a reserved name with no fields yet",
    ("WorkplaceIncident", "reserved", "WorkerPseudonym"): "a reserved name with no fields yet",
}
# The left-out links the page names in words under the map (PAGE["left_out"]); each must still be in LEFT_OUT.
NAMED_UNDER_MAP = [("OHEpisode", "informs", "ReturnToWorkOutcome"), ("ReasonableAdjustment", "enacted_in", "ReturnToWorkOutcome")]

# Relationships in spec/erd.mmd that the static drawing does not draw, each with the reason. It draws them all today.
NOT_DRAWN = {}

# Records with no field table on the specification page, and why; any other record without one fails --check by name.
NO_FIELDS = {
    "ConstructDomain": "a shared code list, given in the code lists section, not a record with a field table",
    "WorkplaceIncident": "a reserved name with no fields yet",
    "RiskAssessment": "a reserved name with no fields yet",
}
# The shared code lists among the records; the title line counts them apart from the records.
CODE_LISTS = {"ConstructDomain"}

# Follow one absence through: the records each step lights, the step's first sentence, and the rest.
STORY = [
    ("Organisation OrgUnit", "The employer and Sam's team are already on record.", ""),
    ("WorkerPseudonym AbsenceEpisode", "Sam goes off sick with a bad back.",
     "A sickness absence is recorded against a code that stands in for Sam. Sam's name is not in it."),
    ("WorkerPseudonym OHEpisode", "Sam is referred to occupational health.", "The case is recorded, and it ends with a fitness-for-work opinion."),
    ("OHEpisode ReasonableAdjustment", "Occupational health recommends a later start time.", "An adjustment is recorded."),
    ("AbsenceEpisode ReturnToWorkOutcome", "Sam comes back on a phased return.", "The return to work is recorded."),
    ("AggregateReport OrgUnit", "At the end of the quarter the team's absences are added up.",
     "That makes a group report. If fewer than five people are in the group, the figure is withheld."),
    ("AggregateReport BenchmarkRelease", "The report can be set beside figures from other employers.", ""),
]

# The record table on Inside the standard: one row per record type (the two reserved names share one), shown in the map's groups and
# order with the map's plain name under the technical name. The sentences are that page's approved copy, checked against
# schemas/v0.2/ (ReasonableAdjustment: adjustmentCategory, status, startDate and endDate; InstrumentAdministration: completionStatus;
# AbsenceEpisode: clinicalCauseCode, optional and individual-never; ReturnToWorkOutcome: outcomeType adjusted; Crosswalk: whiuCode;
# DisabilityParticipation: its schema does not authorise employer or benchmark release).
STANDARD_HEAD = ("Record", "What it holds")
STANDARD_ROWS = [
    (("Organisation",), "The employer, with its Companies House number, industry code and size band."),
    (("OrgUnit",), "A team or department. It is the smallest unit a group report can describe."),
    (("BenefitEntitlement",), "The support on offer, both what the law requires and what the employer buys, and how people get to it."),
    (("BenefitUtilisation",), "How many times a service was used in a period. Counts only, never who used it."),
    (("DisabilityParticipation",), "A few counts for the whole employer, kept small until there is a national definition. They can't be published as a comparison yet."),
    (("WorkerPseudonym",), "A code that stands in for a person, with broad bands such as age group. There is no field for a name, an email address or a date of birth."),
    (("AbsenceEpisode",), "One sickness absence: the dates, the reason from the Office for National Statistics' list, the working days lost and whether there was a fit note. A medical code can be added by those licensed to use one. The employer never sees one person's."),
    (("ReturnToWorkOutcome",), "What happened next: whether the person came back in full, on a phased return, with changes to the job or not at all, and whether the return lasted."),
    (("OHEpisode",), "A referral to occupational health and the opinion given to the manager. There is no field for a diagnosis or clinical notes."),
    (("ReasonableAdjustment",), "A change made so that someone can do their job, such as those the Equality Act asks for: what kind, where it has got to and the dates it runs."),
    (("InstrumentAdministration",), "A questionnaire someone was given: which one, which version, whether they finished it and the score. The questions themselves are not copied in."),
    (("WellbeingObservation",), "The answer to a single wellbeing question, and how the question was asked."),
    (("AggregateReport",), "A figure for a group: how many people it covers, how many took part and what was held back."),
    (("BenchmarkRelease",), "A set of figures to compare against, showing which kinds of employer went into it and how many."),
    (("ConstructDomain",), "The shared list of health topics that surveys, questions and benefits all point to."),
    (("MeasurementContext",), "What you need to know before comparing two scores: which system, how it was scored, over what period."),
    (("Crosswalk",), "How OWHS terms line up with the HSE Management Standards and ISO 45003. It also keeps a place for definitions from the government's Workplace Health Intelligence Unit."),
    (("RiskAssessment", "WorkplaceIncident"), "Names held for a later version. They have no fields yet."),
]

PAGE = {
    "crumb": "The entity map",       # the page's name in its <title> and its structured-data breadcrumb
    "title": "What OWHS records, and how it joins up",
    # {n} is counted from RECORDS: everything but the shared code lists and the reserved names; the rest of the words are checked
    # against the data too (one code list, two reserved names), so they stay true
    "line": "{n} kinds of record, a shared list of health topics and two names held for later. Pick one to see what it is and what it connects to.",
    "left_out": ("The specification also says that an occupational health case informs the return to work, and that an adjustment is "
                 "put into practice through it. No field records either link yet, so the map does not draw them."),
    "joined_from": "Joined from:",
    "story_title": "Follow one absence through",
    "story_line": "Sam is made up. The steps are what the standard records.",
    "list_title": "Every record type, as a list",
    "joins": "Joins to:",
    "fields": "See the fields for {name}",
    # which fields an employer may see (the wording corrected in pull request 79), kept under the map
    "visibility": ("Individual instrument results are never employer-visible. Only the expressly classified individual-employer fields "
                   "may be disclosed at individual grain under the specification's independent-legal-basis condition. The diagram does "
                   "not grant permission to disclose a record."),
}

# ---------------------------------------------------------------------------------------------------------------------------
# The static drawing
# ---------------------------------------------------------------------------------------------------------------------------

# The colours are written out because the SVG also renders as a plain <img>, where CSS variables do not reach.
OLD = dict(INK="#101418", BODY="#33393f", MUTED="#5c646c", ACCENT="#0b6e5f", ACCENT_MID="#6fb0a4", ACCENT_SOFT="#e6f2f0",
           WASH="#f6f7f8", PAPER="#ffffff", RESERVED="#9aa3ab")
BRAND = dict(INK="#3b1a4a", MUTED="#5c4568", GROUND="#f6f2fb", WASH="#e9dff4", PAPER="#ffffff")

LOOKS = {
    # the archived v0.1 drawing, exactly as published
    "v0.1": dict(
        W=170, rx=6,
        mono="'IBM Plex Mono', ui-monospace, Menlo, monospace", sans="Inter, system-ui, -apple-system, sans-serif",
        name_weight="500", name_size="10.5",
        ref=f'stroke="{OLD["ACCENT_MID"]}" stroke-width="1.3"', agg=f'stroke="{OLD["ACCENT"]}" stroke-width="1.3" stroke-dasharray="2 4" stroke-linecap="round"',
        res=f'stroke="{OLD["RESERVED"]}" stroke-width="1.2" stroke-dasharray="5 4"',
        arrow_ref=OLD["ACCENT_MID"], arrow_agg=OLD["ACCENT"],
        word_ref=OLD["MUTED"], word_agg=OLD["ACCENT"], word_res=OLD["RESERVED"], paper=OLD["PAPER"],
        box={
            "org":      dict(fill=OLD["PAPER"],       stroke=OLD["BODY"],       dash="",    name=OLD["INK"],   sub=OLD["MUTED"], sw=1.4),
            "person":   dict(fill=OLD["ACCENT_SOFT"], stroke=OLD["ACCENT_MID"], dash="",    name=OLD["INK"],   sub=OLD["MUTED"], sw=1.2),
            "output":   dict(fill=OLD["ACCENT"],      stroke=OLD["ACCENT"],     dash="",    name=OLD["PAPER"], sub="#cfe5e0",    sw=1.2),
            "shared":   dict(fill=OLD["WASH"],        stroke="#b9c0c6",         dash="",    name=OLD["INK"],   sub=OLD["MUTED"], sw=1.2),
            "reserved": dict(fill="none",             stroke=OLD["RESERVED"],   dash="5 4", name=OLD["MUTED"], sub=OLD["MUTED"], sw=1.2),
        }),
    # the current drawing: aubergine lines and words; the box kinds told apart by shape and edge as well as fill, as on the map
    # page (square-cornered organisation boxes, round-ended lavender person boxes, filled outputs, shared lists with a thick left
    # edge, dashed reserved names). No subtitles: the names alone, large enough to read at the size the standard page shows them;
    # the map page carries the detail. The site's faces first, then faces every system has, so a plain <img> still reads.
    "current": dict(
        W=184, GAP=76, rx=10, subtitles=False, name_dy=27, label_size="10.5", junctions=True,
        mono="ui-monospace, 'Cascadia Mono', 'Segoe UI Mono', Consolas, 'Liberation Mono', Menlo, monospace",
        sans="'Atkinson Hyperlegible Next', 'Atkinson Hyperlegible', Verdana, 'Segoe UI', system-ui, sans-serif",
        name_weight="700", name_size="11.5",
        ref=f'stroke="{BRAND["INK"]}" stroke-width="1.4"', agg=f'stroke="{BRAND["INK"]}" stroke-width="1.6" stroke-dasharray="1 4" stroke-linecap="round"',
        res=f'stroke="{BRAND["MUTED"]}" stroke-width="1.3" stroke-dasharray="5 4"',
        arrow_ref=BRAND["INK"], arrow_agg=BRAND["INK"],
        word_ref=BRAND["MUTED"], word_agg=BRAND["INK"], word_res=BRAND["MUTED"], paper=BRAND["PAPER"],
        box={
            "org":      dict(fill=BRAND["PAPER"], stroke=BRAND["INK"],   dash="",    name=BRAND["INK"],   sub=BRAND["MUTED"], sw=1.5, rx=3),
            "person":   dict(fill=BRAND["WASH"],  stroke=BRAND["INK"],   dash="",    name=BRAND["INK"],   sub=BRAND["MUTED"], sw=2.5, rx=23),
            "output":   dict(fill=BRAND["INK"],   stroke=BRAND["INK"],   dash="",    name=BRAND["PAPER"], sub=BRAND["WASH"],  sw=1.5, rx=3),
            "shared":   dict(fill=BRAND["PAPER"], stroke=BRAND["INK"],   dash="",    name=BRAND["INK"],   sub=BRAND["MUTED"], sw=1.5, rx=8, bar=9),
            "reserved": dict(fill="none",         stroke=BRAND["MUTED"], dash="5 4", name=BRAND["MUTED"], sub=BRAND["MUTED"], sw=1.3),
        }),
}

H = 46                               # box height
GAP = 68                             # column gap of the v0.1 drawing, wide enough for a short verb on the line
ROWS = [40, 140, 240, 340, 440]      # top edges
VIEW_H = 540
RING_L = 8                           # the left margin line (Organisation reports DisabilityParticipation)

# name, column, row, class, one-line purpose (from the entity catalogue)
BOXES = [
    ("Organisation",             0, 0, "org",    "the employer, outer boundary"),
    ("OrgUnit",                  1, 0, "org",    "team; smallest unit reported"),
    ("BenefitEntitlement",       2, 0, "org",    "what support the workforce has"),
    ("BenefitUtilisation",       3, 0, "org",    "counts per service per period"),
    ("WorkerPseudonym",          0, 1, "person", "opaque, per employer, banded"),
    ("AbsenceEpisode",           1, 1, "person", "one sickness absence"),
    ("ReturnToWorkOutcome",      2, 1, "person", "what happened after"),
    ("WorkplaceIncident",        0, 2, "reserved", "reserved, no fields in v0.1"),   # subtitle is relabelled per version, see LABELS
    ("OHEpisode",                1, 2, "person", "referral to fitness opinion"),
    ("ReasonableAdjustment",     2, 2, "person", "Equality Act s.20 adjustment"),
    ("AggregateReport",          3, 2, "output", "the only way results leave"),
    ("DisabilityParticipation",  0, 3, "org",    "org level, banded, n at least 10"),
    ("InstrumentAdministration", 1, 3, "person", "scores and band, never items"),
    ("WellbeingObservation",     2, 3, "person", "one item, one occasion"),
    ("BenchmarkRelease",         3, 3, "output", "comparison set, composition shown"),
    ("RiskAssessment",           0, 4, "reserved", "reserved, no fields in v0.1"),
    ("Crosswalk",                1, 4, "shared", "to HSE MS, ISO 45003, whiu:"),
    ("ConstructDomain",          2, 4, "shared", "one health-domain vocabulary"),
    ("MeasurementContext",       3, 4, "shared", "what makes scores comparable"),
]

# The two labellings. The archived drawing is the v0.1 release figure and never changes; the current drawing carries the
# neutral labels the current pages use.
LABELS = {
    "v0.1": {"title": "OWHS v0.1 entity map", "reserved": "reserved, no fields in v0.1", "AggregateReport": "the only way results leave"},
    "current": {"title": "OWHS entity map, the same entities in v0.1 and v0.2", "reserved": "reserved, no fields yet", "AggregateReport": "aggregate results for release"},
}
OUTPUTS = {"v0.1": "owhs-erd-v0.1.svg", "current": "owhs-erd-current.svg"}
MAP_PAGE, FIGURE_PAGE = "erd.html", "standard.html"
PAGES = (MAP_PAGE, FIGURE_PAGE)


def pts(*p):
    return "M " + " L ".join(f"{x} {y}" for x, y in p)


def curve(p0, p1):
    (x0, y0), (x1, y1) = p0, p1
    return f"M {x0} {y0} C {x0} {(y0 + y1) / 2:.0f} {x1} {(y0 + y1) / 2:.0f} {x1} {y1}"


def layout(W, GAP=GAP):
    """The grid for a box width W and column gap GAP: box geometry, every edge (path, kind, arrow, label, label anchor, text-anchor,
    rotated, the erd.mmd relationships the line stands for), the junctions where crossing lines join, and the view width.
    A line that is part of a bus stands for every relationship that travels along it."""
    COLS = [20 + i * (W + GAP) for i in range(4)]      # left edges
    RING_R1 = COLS[3] + W + 16                         # inner right margin line (AggregateReport references MeasurementContext)
    RING_R2 = COLS[3] + W + 32                         # outer right margin line (BenefitEntitlement tagged with ConstructDomain)

    def box_geom(col, row):
        x, y = COLS[col], ROWS[row]
        return dict(x=x, y=y, l=x, r=x + W, t=y, b=y + H, cx=x + W // 2, cy=y + H // 2)

    R = {name: box_geom(c, r) for name, c, r, *_ in BOXES}
    C = {n: R[n]["cx"] for n in R}
    GX = [COLS[i] + W + GAP // 2 for i in range(3)]     # gap centres between columns
    BUS1 = COLS[0] + W + 22                              # the subject-of bus, right of the pseudonym
    BUS2 = COLS[2] + W + GAP // 2                        # the aggregation bus, left of the report
    LANE_TOP, LANE_PROV, LANE_SCOPE, LANE_AGG = 8, 20, 100, 126
    LANE_SUBJ, LANE_MEAS, LANE_RES, LANE_TAG = 313, 412, 508, 522
    E, J = [], []

    def edge(path, kind="ref", arrow=True, label=None, at=None, anchor="middle", rotate=False, rel=()):
        E.append((path, kind, arrow, label, at, anchor, rotate, tuple(rel)))

    def word(label, at, anchor="middle", kind="ref"):
        E.append((None, kind, False, label, at, anchor, False, ()))

    WP, SUBJ = "WorkerPseudonym", "subject_of"
    # Identity
    edge(pts((R["Organisation"]["r"], 63), (R["OrgUnit"]["l"], 63)), label="has", at=(GX[0], 57),
         rel=[("Organisation", "has", "OrgUnit")])
    edge(pts((C["Organisation"], R["Organisation"]["b"]), (C["Organisation"], R["WorkerPseudonym"]["t"])),
         label="scopes", at=(C["Organisation"] + 7, 118), anchor="start", rel=[("Organisation", "scopes", WP)])
    edge(curve((R["OrgUnit"]["l"] + 22, R["OrgUnit"]["b"]), (R["WorkerPseudonym"]["r"] - 14, R["WorkerPseudonym"]["t"])),
         label="groups", at=(R["OrgUnit"]["l"] + 6, 118), anchor="start", rel=[("OrgUnit", "groups", WP)])
    edge(pts((R["Organisation"]["l"], 63), (RING_L, 63), (RING_L, 363), (R["DisabilityParticipation"]["l"], 363)),
         label="reports", at=(RING_L + 6, 226), anchor="start", rel=[("Organisation", "reports", "DisabilityParticipation")])
    edge(pts((C["Organisation"], R["Organisation"]["t"]), (C["Organisation"], LANE_PROV), (C["BenefitEntitlement"], LANE_PROV),
             (C["BenefitEntitlement"], R["BenefitEntitlement"]["t"])), label="provides", at=(C["OrgUnit"], LANE_PROV - 5),
         rel=[("Organisation", "provides", "BenefitEntitlement")])
    edge(pts((R["BenefitEntitlement"]["r"], 63), (R["BenefitUtilisation"]["l"], 63)), label="used via", at=(GX[2], 57),
         rel=[("BenefitEntitlement", "used_via", "BenefitUtilisation")])

    # The subject-of bus: one line from the pseudonym, five records hang off it
    edge(pts((R["WorkerPseudonym"]["r"], 163), (BUS1, 163), (BUS1, 363), (R["InstrumentAdministration"]["l"], 363)),
         rel=[(WP, SUBJ, n) for n in ("AbsenceEpisode", "OHEpisode", "ReasonableAdjustment", "WellbeingObservation", "InstrumentAdministration")])
    edge(pts((BUS1, 163), (R["AbsenceEpisode"]["l"], 163)), rel=[(WP, SUBJ, "AbsenceEpisode")])
    edge(pts((BUS1, 263), (R["OHEpisode"]["l"], 263)), rel=[(WP, SUBJ, "OHEpisode")])
    edge(pts((BUS1, LANE_SUBJ), (C["ReasonableAdjustment"], LANE_SUBJ), (C["ReasonableAdjustment"], R["ReasonableAdjustment"]["b"])),
         rel=[(WP, SUBJ, "ReasonableAdjustment"), (WP, SUBJ, "WellbeingObservation")])
    edge(pts((C["ReasonableAdjustment"], LANE_SUBJ), (C["ReasonableAdjustment"], R["WellbeingObservation"]["t"])),
         rel=[(WP, SUBJ, "WellbeingObservation")])
    word("subject of", (BUS1 + 6, 236), "start")

    # Absence, adjustment, OH
    edge(pts((R["AbsenceEpisode"]["r"], 163), (R["ReturnToWorkOutcome"]["l"], 163)), label="resolved by", at=(GX[1], 157),
         rel=[("AbsenceEpisode", "resolved_by", "ReturnToWorkOutcome")])
    edge(pts((R["OHEpisode"]["r"], 263), (R["ReasonableAdjustment"]["l"], 263)), label="recommends", at=(GX[1], 257),
         rel=[("OHEpisode", "recommends", "ReasonableAdjustment")])
    edge(curve((R["OHEpisode"]["r"] - 18, R["OHEpisode"]["t"]), (R["ReturnToWorkOutcome"]["l"] + 20, R["ReturnToWorkOutcome"]["b"])),
         label="informs", at=(R["OHEpisode"]["r"] - 10, 216), anchor="start", rel=[("OHEpisode", "informs", "ReturnToWorkOutcome")])
    edge(pts((R["ReasonableAdjustment"]["r"] - 35, R["ReasonableAdjustment"]["t"]), (R["ReasonableAdjustment"]["r"] - 35, R["ReturnToWorkOutcome"]["b"])),
         label="enacted in", at=(R["ReasonableAdjustment"]["r"] - 29, 216), anchor="start",
         rel=[("ReasonableAdjustment", "enacted_in", "ReturnToWorkOutcome")])

    # Measurement: both records measure the shared domain and sit under a context. The two lines cross and join (a dot marks the
    # junction in the current drawing), so each stands for all four relationships.
    MEAS = [("WellbeingObservation", "measures", "ConstructDomain"), ("InstrumentAdministration", "scores", "ConstructDomain"),
            ("InstrumentAdministration", "produced_under", "MeasurementContext"), ("WellbeingObservation", "produced_under", "MeasurementContext")]
    edge(pts((C["InstrumentAdministration"], R["InstrumentAdministration"]["b"]), (C["InstrumentAdministration"], LANE_MEAS),
             (C["MeasurementContext"], LANE_MEAS), (C["MeasurementContext"], R["MeasurementContext"]["t"])), rel=MEAS)
    edge(pts((C["WellbeingObservation"], R["WellbeingObservation"]["b"]), (C["WellbeingObservation"], R["ConstructDomain"]["t"])), rel=MEAS)
    J.append((C["WellbeingObservation"], LANE_MEAS))
    word("measures, scores", (C["WellbeingObservation"] + 6, LANE_MEAS + 16), "start")
    word("produced under", (C["MeasurementContext"] - 6, LANE_MEAS + 16), "end")

    # Benefits tag the same domain vocabulary (the outer ring)
    edge(pts((C["BenefitEntitlement"] + 60, R["BenefitEntitlement"]["t"]), (C["BenefitEntitlement"] + 60, LANE_TOP), (RING_R2, LANE_TOP),
             (RING_R2, LANE_TAG), (C["ConstructDomain"] + 35, LANE_TAG), (C["ConstructDomain"] + 35, R["ConstructDomain"]["b"])),
         label="tagged with", at=(RING_R2 + 10, 300), rotate=True, rel=[("BenefitEntitlement", "tagged_with", "ConstructDomain")])

    # Aggregation flow into the report (dotted), then the benchmark
    AGG = "aggregated_into"
    edge(pts((C["AbsenceEpisode"], R["AbsenceEpisode"]["t"]), (C["AbsenceEpisode"], LANE_AGG), (BUS2, LANE_AGG), (BUS2, 263),
             (R["AggregateReport"]["l"], 263)), kind="agg",
         rel=[(n, AGG, "AggregateReport") for n in ("AbsenceEpisode", "ReturnToWorkOutcome", "WellbeingObservation")])
    edge(pts((R["ReturnToWorkOutcome"]["r"], 163), (BUS2, 163)), kind="agg", arrow=False, rel=[("ReturnToWorkOutcome", AGG, "AggregateReport")])
    edge(pts((R["WellbeingObservation"]["r"], 363), (BUS2, 363), (BUS2, 263)), kind="agg", arrow=False,
         rel=[("WellbeingObservation", AGG, "AggregateReport")])
    edge(pts((C["BenefitUtilisation"], R["BenefitUtilisation"]["b"]), (C["BenefitUtilisation"], R["AggregateReport"]["t"])),
         kind="agg", label="aggregated into", at=(C["BenefitUtilisation"] + 6, 166), anchor="start",
         rel=[("BenefitUtilisation", AGG, "AggregateReport")])
    word("aggregated into", (BUS2 - 6, 236), "end", kind="agg")
    edge(pts((C["BenchmarkRelease"], R["BenchmarkRelease"]["t"]), (C["BenchmarkRelease"], R["AggregateReport"]["b"])),
         label="composed from", at=(C["BenchmarkRelease"] + 6, 318), anchor="start",
         rel=[("BenchmarkRelease", "composed_from", "AggregateReport")])
    edge(pts((R["AggregateReport"]["l"] + 24, R["AggregateReport"]["t"]), (R["AggregateReport"]["l"] + 24, LANE_SCOPE),
             (C["OrgUnit"] + 35, LANE_SCOPE), (C["OrgUnit"] + 35, R["OrgUnit"]["b"])), label="scoped to", at=(GX[1] + 30, LANE_SCOPE - 5),
         rel=[("AggregateReport", "scoped_to", "OrgUnit")])
    edge(pts((R["AggregateReport"]["r"], 275), (RING_R1, 275), (RING_R1, 463), (R["MeasurementContext"]["r"], 463)),
         label="references", at=(RING_R1 + 9, 380), rotate=True, rel=[("AggregateReport", "references", "MeasurementContext")])

    # Shared definitions
    edge(pts((R["Crosswalk"]["r"], 463), (R["ConstructDomain"]["l"], 463)), label="maps", at=(GX[1], 457),
         rel=[("Crosswalk", "maps", "ConstructDomain")])

    # Reserved names, dashed and unarrowed
    edge(pts((C["WorkplaceIncident"], R["WorkplaceIncident"]["t"]), (C["WorkplaceIncident"], R["WorkerPseudonym"]["b"])), kind="reserved",
         arrow=False, label="reserved", at=(C["WorkplaceIncident"] + 7, 216), anchor="start",
         rel=[("WorkplaceIncident", "reserved", WP)])
    edge(pts((C["RiskAssessment"], R["RiskAssessment"]["b"]), (C["RiskAssessment"], LANE_RES), (C["ConstructDomain"], LANE_RES),
             (C["ConstructDomain"], R["ConstructDomain"]["b"])), kind="reserved", arrow=False,
         label="reserved", at=(C["Crosswalk"], LANE_RES - 5), rel=[("RiskAssessment", "reserved", "ConstructDomain")])
    return R, E, J, RING_R2 + 24


def svg(version="current"):
    labels, look = LABELS[version], LOOKS[version]
    W = look["W"]
    G, EDGES, JUNCTIONS, VIEW_W = layout(W, look.get("GAP", GAP))
    label_size = look.get("label_size", "9.5")
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEW_W} {VIEW_H}" role="img" '
             f'aria-labelledby="erd-title erd-desc" font-family="{look["sans"]}">')
    o.append(f'<title id="erd-title">{labels["title"]}</title>')
    o.append('<desc id="erd-desc">Nineteen boxes on a grid: organisation-level entities across the top, '
             'the worker pseudonym and its individual-level records in the middle, the shared definitions along '
             'the bottom, the aggregate report and benchmark release on the right, and two reserved names. '
             'Solid lines are structural references, dotted lines are the aggregation flow into the report, '
             'dashed lines mark reserved names.</desc>')
    o.append('<defs>'
             f'<marker id="erd-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{look["arrow_ref"]}"/></marker>'
             f'<marker id="erd-ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{look["arrow_agg"]}"/></marker>'
             '</defs>')
    o.append(f'<rect x="0" y="0" width="{VIEW_W}" height="{VIEW_H}" fill="{look["paper"]}"/>')
    # paths first, then every label, then the boxes, so nothing is drawn over a word
    for path, kind, arrow, label, at, anchor, rotate, _ in EDGES:
        if not path:
            continue
        if kind == "agg":
            attrs = look["agg"]
            mk = ' marker-end="url(#erd-ag)"' if arrow else ""
        elif kind == "reserved":
            attrs = look["res"]
            mk = ""
        else:
            attrs = look["ref"]
            mk = ' marker-end="url(#erd-ar)"' if arrow else ""
        o.append(f'<path d="{path}" fill="none" {attrs} stroke-linejoin="round"{mk}/>')
    if look.get("junctions"):
        for x, y in JUNCTIONS:
            o.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="{look["arrow_ref"]}"/>')
    for path, kind, arrow, label, at, anchor, rotate, _ in EDGES:
        if not label:
            continue
        x, y = at
        colour = look["word_res"] if kind == "reserved" else (look["word_agg"] if kind == "agg" else look["word_ref"])
        tr = f' transform="rotate(-90 {x} {y})"' if rotate else ""
        o.append(f'<text x="{x}" y="{y}"{tr} font-family="{look["mono"]}" font-size="{label_size}" fill="{colour}" text-anchor="{anchor}" '
                 f'paint-order="stroke" stroke="{look["paper"]}" stroke-width="4" stroke-linejoin="round">{label}</text>')
    with_sub = look.get("subtitles", True)
    for name, c, r, cls, sub in BOXES:
        if cls == "reserved":
            sub = labels["reserved"]
        elif name in labels:
            sub = labels[name]
        s = look["box"][cls]
        b = G[name]
        dash = f' stroke-dasharray="{s["dash"]}"' if s["dash"] else ""
        rx = s.get("rx", look["rx"])
        o.append(f'<g><rect x="{b["x"]}" y="{b["y"]}" width="{W}" height="{H}" rx="{rx}" fill="{s["fill"]}" '
                 f'stroke="{s["stroke"]}" stroke-width="{s["sw"]}"{dash}/>')
        cx = b["cx"]
        if s.get("bar"):
            # a shared list: a thick left edge, as on the map page, so it is told apart by shape and not by colour alone
            x0, y0, bw = b["x"], b["y"], s["bar"]
            o.append(f'<path d="M {x0 + bw} {y0} H {x0 + rx} A {rx} {rx} 0 0 0 {x0} {y0 + rx} V {y0 + H - rx} '
                     f'A {rx} {rx} 0 0 0 {x0 + rx} {y0 + H} H {x0 + bw} Z" fill="{s["stroke"]}"/>')
            cx += bw // 2
        o.append(f'<text x="{cx}" y="{b["y"] + look.get("name_dy", 20)}" text-anchor="middle" font-family="{look["mono"]}" font-size="{look["name_size"]}" '
                 f'font-weight="{look["name_weight"]}" fill="{s["name"]}">{name}</text>' + ("" if with_sub else "</g>"))
        if with_sub:
            o.append(f'<text x="{b["cx"]}" y="{b["y"] + 35}" text-anchor="middle" font-size="9.5" fill="{s["sub"]}">{sub}</text></g>')
    o.append("</svg>")
    return "\n".join(o)


# ---------------------------------------------------------------------------------------------------------------------------
# The joins, checked against spec/erd.mmd, the field links and the map script
# ---------------------------------------------------------------------------------------------------------------------------

# One relationship line: two names, a cardinality (with or without spaces round it) and a label, quoted or not.
# Cardinalities: left end |o || }o }| , then -- or .. , then right end o| || o{ |{ ; or the arrow ..> this file uses for flows.
REL_LINE = re.compile(r'^\s*(\w+)\s*((?:[|}][|o](?:--|\.\.)[|o][|{])|\.\.>|-->)\s*(\w+)\s*:\s*(?:"([^"]+)"|(\w+))\s*$')


def mmd_relations(path=None):
    """(from, label, to) for every relationship in erd.mmd, in file order, and a problem for every line after erDiagram that is
    not blank, not a %% comment and does not read as a relationship (so no line is ever skipped silently)."""
    rels, problems, started = [], [], False
    for i, line in enumerate(open(path or MMD, encoding="utf-8"), 1):
        s = line.strip()
        if not s or s.startswith("%%"):
            continue
        if not started:
            if s == "erDiagram":
                started = True
            else:
                problems.append(f"erd.mmd line {i} comes before erDiagram: {s!r}")
            continue
        m = REL_LINE.match(line)
        if not m:
            problems.append(f"erd.mmd line {i} is not a relationship the map can read: {s!r}")
            continue
        rels.append((m.group(1), m.group(4) or m.group(5), m.group(3)))
    if not started:
        problems.append("erd.mmd has no erDiagram line")
    return rels, problems


def schema_field(record, path):
    """True if the field path (dotted, through object properties) is in the record's schema in schemas/v0.2/."""
    import json
    f = os.path.join(SCHEMAS, record + ".json")
    if not os.path.exists(f):
        return False
    node = json.load(open(f, encoding="utf-8"))
    for part in path.split("."):
        node = (node.get("properties") or {}).get(part)
        if not isinstance(node, dict):
            return False
    return True


def joins():
    """(from, verb, to) for every join on the map, in erd.mmd order then the schema joins, and the problems found matching
    erd.mmd and the schemas to this file."""
    names = {r[0] for r in RECORDS}
    rels, problems = mmd_relations()
    out = []
    for a, label, b in rels:
        for n in (a, b):
            if n not in names:
                problems.append(f"erd.mmd names {n}, which is not a record type in RECORDS")
        if (a, label, b) in LEFT_OUT:
            continue
        if label not in VERBS:
            problems.append(f'erd.mmd relationship "{a} {label} {b}" is neither on the map nor left out: give "{label}" a plain verb in VERBS, '
                            f"or name it in LEFT_OUT with the reason")
            continue
        src, dst = (b, a) if label in FLIP else (a, b)
        if any(j[0] == src and j[2] == dst for j in out):
            problems.append(f"erd.mmd joins {src} to {dst} twice; the map draws one line per pair")
            continue
        out.append((src, VERBS[label], dst))
    for src, field, dst, verb in SCHEMA_JOINS:
        if not schema_field(src, field):
            problems.append(f"SCHEMA_JOINS joins {src} to {dst} through {src}.{field}, which is no longer in {os.path.relpath(SCHEMAS, ROOT)}/{src}.json")
            continue
        if any(j[0] == src and j[2] == dst for j in out):
            problems.append(f"SCHEMA_JOINS joins {src} to {dst}, which erd.mmd already joins; the map draws one line per pair")
            continue
        out.append((src, verb, dst))
    for key in LEFT_OUT:
        if key not in rels:
            problems.append(f"LEFT_OUT names \"{' '.join(key)}\", which erd.mmd does not have")
    for key in NAMED_UNDER_MAP:
        if key not in LEFT_OUT:
            problems.append(f"the words under the map name \"{' '.join(key)}\" as not drawn, but it is not in LEFT_OUT")
    return out, problems


def drawing_problems():
    """Every line in the static drawing stands for relationships erd.mmd has, and every relationship in erd.mmd is drawn or in NOT_DRAWN."""
    rels, _ = mmd_relations()
    look = LOOKS["current"]
    _, E, _, _ = layout(look["W"], look["GAP"])
    problems, drawn = [], set()
    for path, kind, arrow, label, at, anchor, rotate, rel in E:
        if not path:
            continue
        if not rel:
            problems.append(f"a line in the static drawing ({label or 'unlabelled'}, from {path.split(' L ')[0]}) stands for no relationship")
        for r in rel:
            drawn.add(r)
            if r not in rels:
                problems.append(f"the static drawing draws \"{' '.join(r)}\", which erd.mmd does not have")
    for r in rels:
        if r not in drawn and r not in NOT_DRAWN:
            problems.append(f"erd.mmd relationship \"{' '.join(r)}\" is not drawn in the static drawing: draw it in layout(), or name it in NOT_DRAWN with the reason")
    for r in NOT_DRAWN:
        if r not in rels:
            problems.append(f"NOT_DRAWN names \"{' '.join(r)}\", which erd.mmd does not have")
        elif r in drawn:
            problems.append(f"NOT_DRAWN names \"{' '.join(r)}\", which the static drawing does draw")
    return problems


def title_counts():
    """The number of record types for the title line, and a problem if the line's other words no longer match the data."""
    n = sum(1 for r in RECORDS if r[1] != "reserved" and r[0] not in CODE_LISTS)
    problems = []
    if len(CODE_LISTS) != 1 or [r[0] for r in RECORDS if r[0] in CODE_LISTS] != ["ConstructDomain"]:
        problems.append("the title line says there is one shared list of health topics; CODE_LISTS or RECORDS no longer say so")
    if sum(1 for r in RECORDS if r[1] == "reserved") != 2:
        problems.append("the title line says there are two names held for later; RECORDS no longer has two reserved names")
    schemas = len([f for f in os.listdir(SCHEMAS) if f.endswith(".json")]) if os.path.isdir(SCHEMAS) else -1
    if schemas != n:
        problems.append(f"the title line counts {n} kinds of record, but {os.path.relpath(SCHEMAS, ROOT)} has {schemas} record schemas")
    return n, problems


def field_ids():
    """Technical name -> heading id of its field table on the current specification page (section 4), for every record that has one."""
    path = os.path.join(SITE, SPEC_PAGE)
    text = open(path, encoding="utf-8").read()
    start = text.find('id="field-tables-entity-by-entity"')
    if start < 0:
        raise SystemExit(f"PROBLEM {SPEC_PAGE}: no field-tables section (id field-tables-entity-by-entity); the field links cannot be placed")
    end = text.find("<h2", start)
    section = text[start:end if end > 0 else len(text)]
    found = {}
    for hid, inner in re.findall(r'<h3 id="([^"]+)">(.*?)</h3>', section, re.S):
        name = re.sub(r"<[^>]+>", "", inner).strip()
        tech = name.split(" (")[0].strip()
        found[tech] = hid
    missing = [r[0] for r in RECORDS if r[0] not in found and r[0] not in NO_FIELDS]
    if missing:
        raise SystemExit(f"PROBLEM {SPEC_PAGE}: no field table heading for {', '.join(missing)} in section 4; the \"See the fields\" "
                         f"link would have nowhere to go (name the record in NO_FIELDS with the reason if it has no field table)")
    stale = [n for n in NO_FIELDS if n in found]
    if stale:
        raise SystemExit(f"PROBLEM {SPEC_PAGE}: NO_FIELDS names {', '.join(stale)}, which now has a field table heading; give it its link")
    return {r[0]: found[r[0]] for r in RECORDS if r[0] in found}


def script_layout():
    """The join keys of ROUTES and the record names of POS in the map script, and the problems found reading them."""
    path = os.path.join(SITE, SCRIPT)
    if not os.path.exists(path):
        return set(), set(), [f"{SCRIPT} is missing"]
    text = open(path, encoding="utf-8").read()
    problems = []

    def block(name):
        m = re.search(r"var " + name + r" = \{(.*?)\n  \};", text, re.S)
        if not m:
            problems.append(f"{SCRIPT}: no {name} table found")
            return ""
        return m.group(1)
    routes = set(re.findall(r"'(\w+>\w+)'\s*:", block("ROUTES")))
    pos = set(re.findall(r"(\w+)\s*:\s*\[\d+,\s*\d+\]", block("POS")))
    return routes, pos, problems


def standard_row_problems(rows=None):
    """Every record type has exactly one row in the table on Inside the standard, and a shared row holds records of one group."""
    rows = STANDARD_ROWS if rows is None else rows
    group = {r[0]: r[1] for r in RECORDS}
    seen = [n for techs, _ in rows for n in techs]
    problems = []
    for n in group:
        if seen.count(n) != 1:
            problems.append(f"the record table on {FIGURE_PAGE} has {seen.count(n)} rows for {n}; give it exactly one in STANDARD_ROWS")
    for n in seen:
        if n not in group:
            problems.append(f"STANDARD_ROWS names {n}, which is not a record type in RECORDS")
    for techs, _ in rows:
        if len({group.get(n) for n in techs}) != 1:
            problems.append(f"STANDARD_ROWS puts {', '.join(techs)} in one row, but they are in different groups on the map")
    return problems


def join_problems(js=None, fields=None):
    J, problems = joins()
    routes, pos, p2 = script_layout()
    problems += p2
    keys = {f"{a}>{b}" for a, _, b in J}
    for k in sorted(keys - routes):
        problems.append(f"the join {k.replace('>', ' to ')} has no route in {SCRIPT}: add one to ROUTES, or name the relationship in LEFT_OUT")
    for k in sorted(routes - keys):
        problems.append(f"{SCRIPT} has a route for {k.replace('>', ' to ')}, which is not a join on the map")
    joined = {a for a, _, b in J} | {b for a, _, b in J}
    for n in sorted(joined - pos):
        problems.append(f"{n} is joined to something but has no position in POS in {SCRIPT}")
    for n in sorted(pos - joined):
        problems.append(f"{SCRIPT} places {n} in POS, but it has no joins; records with none sit in the strip under the map")
    problems += drawing_problems()
    problems += title_counts()[1]
    problems += standard_row_problems()
    for ids, *_ in STORY:
        for n in ids.split():
            if n not in {r[0] for r in RECORDS}:
                problems.append(f"the story names {n}, which is not a record type")
    return J, problems


# ---------------------------------------------------------------------------------------------------------------------------
# The map page content
# ---------------------------------------------------------------------------------------------------------------------------

def t(s):
    return html.escape(s, quote=False)


def a(s):
    return html.escape(s, quote=True)


def lc(s):
    return s[:1].lower() + s[1:]


def page_content():
    J, problems = join_problems()
    if problems:
        raise SystemExit("PROBLEM " + "; ".join(problems))
    fields = field_ids()
    plain = {r[0]: r[2] for r in RECORDS}
    o = []
    o.append('<section class="title-block" aria-labelledby="page-title"><div class="wrap">')
    o.append(f'<nav aria-label="Breadcrumb"><ol class="crumbs"><li><a href="index.html">Home</a></li>'
             f'<li><span aria-current="page">{t(PAGE["crumb"])}</span></li></ol></nav>')
    o.append(f'<h1 id="page-title">{t(PAGE["title"])}</h1>')
    o.append(f'<p class="title-line">{t(PAGE["line"].format(n=title_counts()[0]))}</p>')
    o.append('</div></section>')
    o.append('<!-- The map, the panel and the phone view are drawn here by /assets/erd.js from the list below. -->')
    o.append('<div class="wrap" id="map-slot"></div>')
    o.append(f'<div class="wrap"><p class="erd-left-out">{t(PAGE["left_out"])}</p>')
    o.append(f'<p class="erd-visibility">{t(PAGE["visibility"])}</p></div>')
    o.append('<section class="sec" id="story-sec" aria-labelledby="story-title"><div class="wrap">')
    o.append(f'<div class="sec-head"><h2 id="story-title">{t(PAGE["story_title"])}</h2><p>{t(PAGE["story_line"])}</p></div>')
    o.append('<ol class="story" id="story">')
    for ids, first, rest in STORY:
        o.append(f'<li data-ids="{a(ids)}"><strong>{t(first)}</strong>' + (f" {t(rest)}" if rest else "") + "</li>")
    o.append('</ol>')
    o.append('</div></section>')
    o.append('<section class="sec" id="list-sec" aria-labelledby="list-title"><div class="wrap">')
    o.append(f'<div class="sec-head"><h2 id="list-title">{t(PAGE["list_title"])}</h2></div>')
    o.append('<div class="groups" id="records">')
    for key, gname in GROUPS:
        o.append(f'<section class="group" data-group="{key}" aria-labelledby="g-{key}">')
        o.append(f'<h3 id="g-{key}">{t(gname)}</h3>')
        o.append('<ul class="recs">')
        for tech, group, name, desc in RECORDS:
            if group != key:
                continue
            o.append(f'<li class="rec" id="rec-{tech}" data-id="{tech}">')
            o.append(f'<div class="rec-name"><h4>{t(name)}</h4> <span class="tag">{tech}</span></div>')
            body = [f'<div><p class="desc">{t(desc)}</p>']
            out = [(v, b) for x, v, b in J if x == tech]
            if out:
                body.append(f'<p class="joins-label">{t(PAGE["joins"])}</p>')
                body.append('<ul class="joins">')
                for verb, b in out:
                    body.append(f'<li><a href="#rec-{b}" data-to="{b}" data-verb="{a(verb)}">{t(verb)} → {t(plain[b])}</a></li>')
                body.append('</ul>')
            inn = [(v, x) for x, v, b in J if b == tech]
            if inn:
                # the joins that end here, so the list reads both ways without the script (on a phone the panel shows them)
                body.append(f'<div class="in-joins"><p class="joins-label">{t(PAGE["joined_from"])}</p>')
                body.append('<ul class="joins joins-in">')
                for verb, x in inn:
                    body.append(f'<li><a href="#rec-{x}" data-to="{x}">{t(verb)} ← {t(plain[x])}</a></li>')
                body.append('</ul></div>')
            if tech in fields:
                body.append(f'<p class="fields"><a class="go" href="{SPEC_PAGE}#{a(fields[tech])}">{t(PAGE["fields"].format(name=lc(name)))}</a></p>')
            o.append("\n".join(body) + "</div>")
            o.append('</li>')
        o.append('</ul>')
        o.append('</section>')
    o.append('</div>')
    o.append('</div></section>')
    return "\n".join(o)


def standard_table():
    """The record table on Inside the standard, in the map's groups and order."""
    fields = field_ids()
    plain = {r[0]: r[2] for r in RECORDS}
    group = {r[0]: r[1] for r in RECORDS}
    o = ['<table class="recs-table">',
         f'<thead><tr><th scope="col">{t(STANDARD_HEAD[0])}</th><th scope="col">{t(STANDARD_HEAD[1])}</th></tr></thead>']
    for key, gname in GROUPS:
        rows = [r for r in STANDARD_ROWS if group[r[0][0]] == key]
        if not rows:
            continue
        o.append(f'<tbody data-group="{key}">')
        o.append(f'<tr class="grp"><th scope="rowgroup" colspan="2">{t(gname)}</th></tr>')
        for techs, line in rows:
            cell = []
            for n in techs:
                code = f"<code>{n}</code>"
                if n in fields:
                    code = f'<a href="{SPEC_PAGE}#{a(fields[n])}">{code}</a>'
                cell.append(f'<span class="tech">{code}</span><span class="plain">{t(plain[n])}</span>')
            o.append(f'<tr><th scope="row">{"".join(cell)}</th><td>{t(line)}</td></tr>')
        o.append('</tbody>')
    o.append('</table>')
    return "\n".join(o)


# ---------------------------------------------------------------------------------------------------------------------------
# Writing and checking
# ---------------------------------------------------------------------------------------------------------------------------

MARK_OPEN, MARK_CLOSE = "<!-- erd -->", "<!-- /erd -->"
ROWS_OPEN, ROWS_CLOSE = "<!-- erd-records -->", "<!-- /erd-records -->"     # the record table, on FIGURE_PAGE only


def spliced(text, content, path, mark_open=MARK_OPEN, mark_close=MARK_CLOSE):
    """The page text with the content between its one ordered marker pair; a missing, duplicated or reversed marker is refused, never chosen silently."""
    word = mark_open[5:-4]
    opens, closes = text.count(mark_open), text.count(mark_close)
    if opens != 1 or closes != 1:
        raise SystemExit(f"PROBLEM {path}: expected one {word} marker pair, found {opens} opening and {closes} closing markers")
    if text.index(mark_open) > text.index(mark_close):
        raise SystemExit(f"PROBLEM {path}: the closing {word} marker precedes the opening one; nothing was written")
    new, n = re.subn(re.escape(mark_open) + r".*?" + re.escape(mark_close), lambda m: mark_open + "\n" + content + "\n" + mark_close, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"PROBLEM {path}: the {word} marker pair did not match as one complete span; nothing was written")
    return new


def standalone(version):
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + svg(version) + "\n"


def expected_outputs():
    """Every output as fresh generation would write it: (path, text)."""
    out = [(os.path.join(SITE, name), standalone(version)) for version, name in OUTPUTS.items()]
    for page, content in ((MAP_PAGE, page_content()),
                          (FIGURE_PAGE, '<a class="erd-open" href="erd.html">\n' + svg("current") + "\n</a>")):
        p = os.path.join(SITE, page)
        text = spliced(open(p, encoding="utf-8").read(), content, p)
        if page == FIGURE_PAGE:
            text = spliced(text, standard_table(), p, ROWS_OPEN, ROWS_CLOSE)
        out.append((p, text))
    return out


def check():
    problems = []
    for path, text in expected_outputs():
        rel = os.path.relpath(path, ROOT)
        if not os.path.exists(path):
            problems.append(f"{rel} is missing")
        elif open(path, encoding="utf-8").read() != text:
            problems.append(f"{rel} differs from fresh generation")
    if problems:
        print("PROBLEM " + "; ".join(problems) + "; run python tools/build_erd.py")
        return 1
    J, _ = joins()
    rels, _ = mmd_relations()
    print(f"up to date: {', '.join(OUTPUTS.values())}, the drawing on {FIGURE_PAGE} and the record list on {MAP_PAGE} match fresh generation; "
          f"{len(RECORDS)} record types, every line of erd.mmd read ({len(rels)} relationships), {len(J)} joins on the map "
          f"({len(SCHEMA_JOINS)} from a schema field, checked in {os.path.relpath(SCHEMAS, ROOT)}), {len(LEFT_OUT)} relationships of erd.mmd "
          f"left out by name, every join routed in {SCRIPT}, every relationship drawn in the static drawing ({len(NOT_DRAWN)} left out by name) "
          f"and every line there in erd.mmd, {len(field_ids())} field links resolved ({len(NO_FIELDS)} records without a field table named), "
          f"one marker pair per page, and one row per record type in the record table on {FIGURE_PAGE}")
    return 0


def self_test():
    """The marker contract, and the join checks, against temporary copies: reversed, missing and duplicated markers are refused with the
    copy unchanged; a good copy regenerates and checks; a new relationship in erd.mmd (quoted, unquoted or with no spaces round its
    cardinality), a line that does not read, a join with no route, a drawing line or relationship that does not match erd.mmd, a schema
    join whose field has gone and a missing field heading each fail --check by name."""
    import hashlib
    import shutil
    import subprocess
    import tempfile
    failures = 0
    me = os.path.abspath(__file__)
    real_site = os.path.join(ROOT, "site")

    def ok_line(ok, label, detail=""):
        nonlocal failures
        failures += not ok
        print(("ok  " if ok else "FAIL"), label, "" if ok else detail[-300:])

    with tempfile.TemporaryDirectory() as tmp:
        site = os.path.join(tmp, "site")
        for name in list(OUTPUTS.values()) + list(PAGES) + [SPEC_PAGE, SCRIPT]:
            os.makedirs(os.path.dirname(os.path.join(site, name)), exist_ok=True)
            shutil.copy(os.path.join(real_site, name), os.path.join(site, name))
        mmd = os.path.join(tmp, "erd.mmd")
        shutil.copy(MMD, mmd)
        schemas = os.path.join(tmp, "schemas")
        shutil.copytree(SCHEMAS, schemas)
        env = dict(os.environ, OWHS_SITE_DIR=site, OWHS_ERD_MMD=mmd, OWHS_SCHEMA_DIR=schemas)
        good = open(os.path.join(site, MAP_PAGE), encoding="utf-8").read()
        variants = {
            "reversed markers": good.replace(MARK_OPEN, "\x00").replace(MARK_CLOSE, MARK_OPEN).replace("\x00", MARK_CLOSE),
            "missing closing marker": good.replace(MARK_CLOSE, "", 1),
            "duplicated opening marker": good.replace(MARK_OPEN, MARK_OPEN + "\n" + MARK_OPEN, 1),
        }
        for label, text in variants.items():
            for mode in ("--check", "write"):
                open(os.path.join(site, MAP_PAGE), "w", encoding="utf-8").write(text)
                before = hashlib.sha256(text.encode("utf-8")).hexdigest()
                args = [sys.executable, "-B", me] + ([mode] if mode == "--check" else [])
                r = subprocess.run(args, capture_output=True, text=True, env=env)
                after = hashlib.sha256(open(os.path.join(site, MAP_PAGE), "rb").read()).hexdigest()
                ok_line(r.returncode != 0 and "PROBLEM" in (r.stdout + r.stderr) and before == after,
                        f"{label}: {mode} refuses by name and leaves the page unchanged", r.stdout + r.stderr)
        open(os.path.join(site, MAP_PAGE), "w", encoding="utf-8").write(good)
        # the record table's own marker pair on the standard page is held to the same contract
        std = os.path.join(site, FIGURE_PAGE)
        std_good = open(std, encoding="utf-8").read()
        for label, text in {"duplicated record-table marker": std_good.replace(ROWS_OPEN, ROWS_OPEN + "\n" + ROWS_OPEN, 1),
                            "missing record-table closing marker": std_good.replace(ROWS_CLOSE, "", 1)}.items():
            open(std, "w", encoding="utf-8").write(text)
            before = hashlib.sha256(text.encode("utf-8")).hexdigest()
            r = subprocess.run([sys.executable, "-B", me], capture_output=True, text=True, env=env)
            after = hashlib.sha256(open(std, "rb").read()).hexdigest()
            ok_line(r.returncode != 0 and "erd-records marker" in (r.stdout + r.stderr) and before == after,
                    f"{label} on {FIGURE_PAGE}: the writer refuses by name and leaves the page unchanged", r.stdout + r.stderr)
        open(std, "w", encoding="utf-8").write(std_good)
        missing = [r for r in STANDARD_ROWS if r[0] != ("ReasonableAdjustment",)]
        ok_line(any("ReasonableAdjustment" in p for p in standard_row_problems(missing)),
                "a record type with no row in the record table on the standard page fails by name")
        ok_line(any("different groups" in p for p in standard_row_problems(STANDARD_ROWS + [(("Organisation", "Crosswalk"), "x")])),
                "a row that joins records from two groups fails by name")
        r = subprocess.run([sys.executable, "-B", me, "--check"], capture_output=True, text=True, env=env)
        ok_line(r.returncode == 0, "an unchanged copy passes --check", r.stdout + r.stderr)
        r = subprocess.run([sys.executable, "-B", me], capture_output=True, text=True, env=env)
        r2 = subprocess.run([sys.executable, "-B", me], capture_output=True, text=True, env=env)
        ok_line(r.returncode == 0 and r2.returncode == 0 and "written" not in r2.stdout, "a second writer run makes no change", r2.stdout + r2.stderr)

        def fails_with(label, needle):
            r = subprocess.run([sys.executable, "-B", me, "--check"], capture_output=True, text=True, env=env)
            ok_line(r.returncode != 0 and needle in (r.stdout + r.stderr), label, r.stdout + r.stderr)

        original = open(mmd, encoding="utf-8").read()
        open(mmd, "w", encoding="utf-8").write(original + '    OHEpisode ||--o| AbsenceEpisode : "linked_to"\n')
        fails_with("a new relationship in erd.mmd with no verb and no reason fails --check by name", 'OHEpisode linked_to AbsenceEpisode')
        open(mmd, "w", encoding="utf-8").write(original + '    OHEpisode ||--o| AbsenceEpisode : "recommends"\n')
        fails_with("a new relationship in erd.mmd with a known verb but no route in the map script fails --check by name",
                   "OHEpisode to AbsenceEpisode has no route")
        open(mmd, "w", encoding="utf-8").write(original.replace('    OHEpisode ||--o| ReturnToWorkOutcome : "informs"\n', ""))
        fails_with("a left-out relationship that erd.mmd no longer has fails --check by name", "LEFT_OUT names")
        # the parser reads every line: an unquoted label and a cardinality with no spaces round it still reach the join check,
        # and a line it cannot read fails by its line number
        open(mmd, "w", encoding="utf-8").write(original + '    OHEpisode ||--o| AbsenceEpisode : linked_to\n')
        fails_with("an unquoted label is read as a relationship and fails the join check by name", 'OHEpisode linked_to AbsenceEpisode')
        open(mmd, "w", encoding="utf-8").write(original + '    OHEpisode||--o|AbsenceEpisode : "linked_to"\n')
        fails_with("a relationship with no spaces round its cardinality is read and fails the join check by name", 'OHEpisode linked_to AbsenceEpisode')
        n_lines = original.count("\n")
        open(mmd, "w", encoding="utf-8").write(original + '    OHEpisode -- AbsenceEpisode\n')
        fails_with("a line that does not read as a relationship fails --check, naming the line", f"erd.mmd line {n_lines + 1} is not a relationship")
        # the static drawing is held to erd.mmd both ways
        open(mmd, "w", encoding="utf-8").write(original.replace('    Crosswalk }o--|| ConstructDomain : "maps"\n', ""))
        fails_with("a line in the static drawing for a relationship erd.mmd no longer has fails --check by name",
                   'the static drawing draws "Crosswalk maps ConstructDomain"')
        open(mmd, "w", encoding="utf-8").write(original + '    OHEpisode ||--o| AbsenceEpisode : "recommends"\n')
        fails_with("a relationship in erd.mmd that the static drawing does not draw fails --check by name",
                   '"OHEpisode recommends AbsenceEpisode" is not drawn in the static drawing')
        open(mmd, "w", encoding="utf-8").write(original)
        # a join taken from a schema field fails when the field goes
        ar = os.path.join(schemas, "AggregateReport.json")
        ar_text = open(ar, encoding="utf-8").read()
        open(ar, "w", encoding="utf-8").write(ar_text.replace('"benchmarkId"', '"benchmarkIdentifier"'))
        fails_with("a schema join whose field is no longer in the schema fails --check by name", "AggregateReport.benchmarkRef.benchmarkId")
        open(ar, "w", encoding="utf-8").write(ar_text)
        spec = os.path.join(site, SPEC_PAGE)
        spec_text = open(spec, encoding="utf-8").read()
        open(spec, "w", encoding="utf-8").write(spec_text.replace('<h3 id="ohepisode">OHEpisode</h3>', '<h3 id="oh-episode">OHEpisode</h3>'))
        fails_with("a field heading whose id moves on the specification page fails --check (the page differs)", "erd.html differs")
        open(spec, "w", encoding="utf-8").write(spec_text.replace('<h3 id="ohepisode">OHEpisode</h3>', '<p>OHEpisode</p>'))
        fails_with("a record whose field heading is missing fails --check by name", "no field table heading for OHEpisode")
        open(spec, "w", encoding="utf-8").write(spec_text)
        r = subprocess.run([sys.executable, "-B", me, "--check"], capture_output=True, text=True, env=env)
        ok_line(r.returncode == 0, "restoring the sources passes --check again", r.stdout + r.stderr)
    print(f"self-test: {'all' if not failures else failures} {'checks passed' if not failures else 'checks FAILED'}")
    return 1 if failures else 0


if __name__ == "__main__":
    if "--self-test" in sys.argv[1:]:
        sys.exit(self_test())
    if "--check" in sys.argv[1:]:
        sys.exit(check())
    for path, text in expected_outputs():
        rel = os.path.relpath(path, ROOT)
        changed = open(path, encoding="utf-8").read() != text if os.path.exists(path) else True
        if changed:
            open(path, "w", encoding="utf-8").write(text)
        print(f"{rel}: {'written' if changed else 'unchanged'}")
    J, _ = joins()
    print(f"{len(BOXES)} boxes in the drawing; {len(RECORDS)} record types and {len(J)} joins on the map page")
