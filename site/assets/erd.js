/* The entity map on /erd.html.

   Everything is read from the record list in the page (written by tools/build_erd.py from its one data table and spec/erd.mmd):
   each record's name, technical name, sentence, its joins with their plain verbs, and its "See the fields" link. This file holds only
   the layout of the drawing (POS and ROUTES, positions and routes, never words), and build_erd.py --check fails if a join on the page
   has no route here, or a route here has no join. With scripts off the list and the story are the page. */
(function () {
  'use strict';
  var list = document.getElementById('records');
  var slot = document.getElementById('map-slot');
  if (!list || !slot || !document.createElementNS) return;
  document.documentElement.classList.add('erd-js');
  var SVGNS = 'http://www.w3.org/2000/svg';
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  var wide = window.matchMedia('(min-width: 1024px)');
  var sideBy = window.matchMedia('(min-width: 1400px)');

  /* 1. Read the one data list */
  var R = {}, order = [], edges = [];
  list.querySelectorAll('.rec').forEach(function (li) {
    var id = li.getAttribute('data-id');
    var fl = li.querySelector('.fields a');
    R[id] = {
      id: id, group: li.closest('.group').getAttribute('data-group'), li: li,
      name: li.querySelector('h4').textContent.trim(),
      tag: li.querySelector('.tag').textContent.trim(),
      desc: li.querySelector('.desc').textContent.trim(),
      fields: fl ? { href: fl.getAttribute('href'), text: fl.textContent.trim() } : null,
      out: [], inn: []
    };
    order.push(id);
  });
  order.forEach(function (id) {
    /* each join is read once, from the record it starts at; the "Joined from" lists repeat them the other way round */
    R[id].li.querySelectorAll('.joins:not(.joins-in) a').forEach(function (a) {
      var e = { from: id, to: a.getAttribute('data-to'), verb: a.getAttribute('data-verb') };
      e.key = e.from + '>' + e.to;
      e.hid = e.verb === 'is about';            /* drawn only when one of its ends is picked */
      edges.push(e); R[id].out.push(e); R[e.to].inn.push(e);
    });
  });
  /* Records with no joins at all go in the strip under the map, worked out from the data */
  var loose = order.filter(function (id) { return !R[id].out.length && !R[id].inn.length; });
  var drawn = order.filter(function (id) { return loose.indexOf(id) < 0; });

  /* 2. Layout of the drawing (positions and routes only; no words) */
  var W = 214, H = 84, X = [0, 262, 540, 830];
  var Y = [52, 252, 382, 508, 634];
  /* The comparison set sits under the group report it is compared with, so the survey and the single question move down a row */
  var POS = {
    Organisation: [0, 0], OrgUnit: [1, 0], BenefitUtilisation: [2, 0], BenefitEntitlement: [3, 0],
    DisabilityParticipation: [0, 1], WorkerPseudonym: [1, 1], AggregateReport: [2, 1], MeasurementContext: [3, 1],
    OHEpisode: [0, 2], AbsenceEpisode: [1, 2], BenchmarkRelease: [2, 2], ConstructDomain: [3, 2],
    ReasonableAdjustment: [0, 3], ReturnToWorkOutcome: [1, 3], InstrumentAdministration: [2, 3], Crosswalk: [3, 3],
    WellbeingObservation: [2, 4]
  };
  loose.forEach(function (id, i) { POS[id] = [i, 5]; });     /* the strip, for arrow keys */
  function bx(id) { return X[POS[id][0]]; }
  function by(id) { return Y[POS[id][1]]; }
  var b0 = Y[0] + H, b1 = Y[1] + H, b2 = Y[2] + H, b3 = Y[3] + H, b4 = Y[4] + H;
  var rA = X[0] + W, rB = X[1] + W, rC = X[2] + W, rD = X[3] + W;
  var mid = 107;
  /* lanes in the gutters; "covers" and the two "is about" lines into the person keep separate lanes so they never read as one */
  var xg = 230, xi = 249, xw = rB + 18, xa = rB + 44, xm = rC + 38, xr = rD + 14;
  var ROUTES = {
    'Organisation>OrgUnit': [[rA, Y[0] + 38], [X[1], Y[0] + 38]],
    'Organisation>WorkerPseudonym': [[rA, Y[0] + 62], [xg, Y[0] + 62], [xg, Y[1] + 26], [X[1], Y[1] + 26]],
    'Organisation>DisabilityParticipation': [[60, b0], [60, Y[1]]],
    'Organisation>BenefitEntitlement': [[170, Y[0]], [170, 20], [X[3] + 60, 20], [X[3] + 60, Y[0]]],
    'OrgUnit>WorkerPseudonym': [[X[1] + 150, b0], [X[1] + 150, Y[1]]],
    'BenefitEntitlement>BenefitUtilisation': [[X[3], Y[0] + 20], [rC, Y[0] + 20]],
    'BenefitEntitlement>ConstructDomain': [[rD, Y[0] + 42], [xr, Y[0] + 42], [xr, Y[2] + 42], [rD, Y[2] + 42]],
    'BenefitUtilisation>AggregateReport': [[X[2] + 196, b0], [X[2] + 196, Y[1]]],
    'AggregateReport>OrgUnit': [[X[2] + 160, Y[1]], [X[2] + 160, b0 + 28], [X[1] + 190, b0 + 28], [X[1] + 190, b0]],
    'AggregateReport>MeasurementContext': [[rC, Y[1] + 28], [X[3], Y[1] + 28]],
    'AbsenceEpisode>ReturnToWorkOutcome': [[X[1] + mid, b2], [X[1] + mid, Y[3]]],
    'OHEpisode>ReasonableAdjustment': [[mid, b2], [mid, Y[3]]],
    'AggregateReport>BenchmarkRelease': [[X[2] + 60, b1], [X[2] + 60, Y[2]]],
    'AbsenceEpisode>AggregateReport': [[rB, Y[2] + 30], [xa, Y[2] + 30], [xa, Y[1] + 56], [X[2], Y[1] + 56]],
    'ReturnToWorkOutcome>AggregateReport': [[rB, Y[3] + 30], [xa, Y[3] + 30], [xa, Y[1] + 56], [X[2], Y[1] + 56]],
    'WellbeingObservation>AggregateReport': [[X[2], Y[4] + 16], [xa, Y[4] + 16], [xa, Y[1] + 56], [X[2], Y[1] + 56]],
    'InstrumentAdministration>MeasurementContext': [[rC, Y[3] + 30], [xm, Y[3] + 30], [xm, Y[1] + 70], [X[3], Y[1] + 70]],
    'WellbeingObservation>MeasurementContext': [[rC, Y[4] + 30], [xm, Y[4] + 30], [xm, Y[1] + 70], [X[3], Y[1] + 70]],
    'InstrumentAdministration>ConstructDomain': [[rC, Y[3] + 30], [xm, Y[3] + 30], [xm, Y[2] + 56], [X[3], Y[2] + 56]],
    'WellbeingObservation>ConstructDomain': [[rC, Y[4] + 30], [xm, Y[4] + 30], [xm, Y[2] + 56], [X[3], Y[2] + 56]],
    'Crosswalk>ConstructDomain': [[X[3] + 107, Y[3]], [X[3] + 107, b2]],
    /* "is about": hidden at rest */
    'AbsenceEpisode>WorkerPseudonym': [[X[1] + mid, Y[2]], [X[1] + mid, b1]],
    'OHEpisode>WorkerPseudonym': [[rA, Y[2] + 24], [xi, Y[2] + 24], [xi, Y[1] + 58], [X[1], Y[1] + 58]],
    'ReasonableAdjustment>WorkerPseudonym': [[rA, Y[3] + 42], [xi, Y[3] + 42], [xi, Y[1] + 58], [X[1], Y[1] + 58]],
    'InstrumentAdministration>WorkerPseudonym': [[X[2], Y[3] + 64], [xw, Y[3] + 64], [xw, Y[1] + 60], [rB, Y[1] + 60]],
    'WellbeingObservation>WorkerPseudonym': [[X[2], Y[4] + 62], [xw, Y[4] + 62], [xw, Y[1] + 60], [rB, Y[1] + 60]]
  };
  /* Verb labels: which lines they belong to, and where they sit */
  var LABELS = [
    { e: ['Organisation>OrgUnit'], x: (rA + X[1]) / 2, y: Y[0] + 30, a: 'middle' },
    { e: ['Organisation>BenefitEntitlement'], x: (170 + X[3] + 60) / 2, y: 14, a: 'middle' },
    { e: ['BenefitEntitlement>BenefitUtilisation'], x: (rC + X[3]) / 2, y: Y[0] - 8, a: 'middle' },
    { e: ['Organisation>DisabilityParticipation'], x: 68, y: b0 + 40, a: 'start' },
    { e: ['Organisation>WorkerPseudonym'], x: xg - 8, y: b0 + 66, a: 'end' },
    { e: ['OrgUnit>WorkerPseudonym'], x: X[1] + 142, y: b0 + 40, a: 'end' },
    { e: ['AggregateReport>OrgUnit'], x: (X[1] + 190 + X[2] + 160) / 2, y: b0 + 20, a: 'middle' },
    { e: ['BenefitUtilisation>AggregateReport'], x: X[2] + 204, y: b0 + 46, a: 'start' },
    { e: ['BenefitEntitlement>ConstructDomain'], x: xr - 8, y: b1 + 30, a: 'end' },
    { e: ['AggregateReport>MeasurementContext'], x: (rC + X[3]) / 2, y: Y[1] + 20, a: 'middle' },
    { e: ['AggregateReport>BenchmarkRelease'], x: X[2] + 68, y: b1 + 28, a: 'start' },
    { e: ['InstrumentAdministration>MeasurementContext', 'WellbeingObservation>MeasurementContext'], x: xm + 8, y: b1 + 30, a: 'start' },
    { e: ['InstrumentAdministration>ConstructDomain', 'WellbeingObservation>ConstructDomain'], x: xm + 8, y: b2 + 28, a: 'start' },
    { e: ['Crosswalk>ConstructDomain'], x: X[3] + 115, y: b2 + 28, a: 'start' },
    { e: ['AbsenceEpisode>AggregateReport', 'ReturnToWorkOutcome>AggregateReport', 'WellbeingObservation>AggregateReport'], x: xa + 8, y: b2 + 28, a: 'start' },
    { e: ['OHEpisode>ReasonableAdjustment'], x: mid + 8, y: b2 + 28, a: 'start' },
    { e: ['AbsenceEpisode>ReturnToWorkOutcome'], x: X[1] + mid + 8, y: b2 + 28, a: 'start' },
    { e: ['AbsenceEpisode>WorkerPseudonym'], x: X[1] + mid + 8, y: b1 + 30, a: 'start' },
    { e: ['OHEpisode>WorkerPseudonym', 'ReasonableAdjustment>WorkerPseudonym'], x: xi - 8, y: b1 + 30, a: 'end' },
    { e: ['InstrumentAdministration>WorkerPseudonym', 'WellbeingObservation>WorkerPseudonym'], x: xw - 8, y: b3 + 28, a: 'end' }
  ];
  /* Each group's name sits at the top left of its first box; long names take two lines */
  var GROUPS = [
    { g: 'employer', first: 'Organisation', lines: 1, band: [X[0] - 12, rD + 12] },
    { g: 'person', first: 'WorkerPseudonym', lines: 2 },
    { g: 'out', first: 'AggregateReport', lines: 1 },
    { g: 'shared', first: 'MeasurementContext', lines: 1 }
  ];
  var PAD = 12, VBX = -14, VBW = xr + 8 - VBX, VBH = b4 + 14;

  /* 3. Build the figure */
  var fig = document.createElement('div');
  fig.className = 'mapfig';
  var card = document.createElement('figure');
  card.className = 'map-card';
  fig.appendChild(card);
  slot.appendChild(fig);
  var svg = document.createElementNS(SVGNS, 'svg');
  svg.setAttribute('viewBox', VBX + ' 0 ' + VBW + ' ' + VBH);
  svg.setAttribute('role', 'group');
  svg.setAttribute('aria-labelledby', 'page-title');
  card.appendChild(svg);
  function el(name, attrs, parent) {
    var n = document.createElementNS(SVGNS, name);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }

  /* Regions: one wash per group, so each group reads as one shape */
  var regs = el('g', { 'aria-hidden': 'true' }, svg);
  var labelsG = el('g', { 'aria-hidden': 'true' }, svg);
  GROUPS.forEach(function (G) {
    var ids = drawn.filter(function (id) { return R[id].group === G.g; });
    if (!ids.length || !R[G.first]) return;
    var rects = [];
    var at = {};
    ids.forEach(function (id) { at[POS[id][0] + ',' + POS[id][1]] = true; rects.push([bx(id) - PAD, by(id) - PAD, W + 2 * PAD, H + 2 * PAD, 14]); });
    ids.forEach(function (id) {
      var c = POS[id][0], r = POS[id][1];
      var right = at[(c + 1) + ',' + r], down = at[c + ',' + (r + 1)];
      if (right) rects.push([X[c] + W, Y[r] - PAD, X[c + 1] - X[c] - W, H + 2 * PAD]);
      if (down) rects.push([X[c] - PAD, Y[r] + H, W + 2 * PAD, Y[r + 1] - Y[r] - H]);
      if (right && down && at[(c + 1) + ',' + (r + 1)]) rects.push([X[c] + W, Y[r] + H, X[c + 1] - X[c] - W, Y[r + 1] - Y[r] - H]);
    });
    /* the name band above the first box */
    var fx = bx(G.first), fy = by(G.first);
    var bandH = G.lines * 21 + 20;
    var band = G.band || [fx - PAD, fx + W + PAD];
    rects.push([band[0], fy - PAD - bandH, band[1] - band[0], bandH + PAD + 14, 14]);
    var name = list.querySelector('[data-group="' + G.g + '"] > h3').textContent.trim();
    var t = el('text', { x: fx - 2, y: fy - PAD - bandH + 24, class: 'glabel' }, labelsG);
    if (G.lines === 2) {
      var cut = name.indexOf(', ') + 1;
      [name.slice(0, cut), name.slice(cut + 1)].forEach(function (part, i) {
        var s = el('tspan', { x: fx - 2, dy: i ? 21 : 0 }, t); s.textContent = part;
      });
    } else { t.textContent = name; }
    /* cells and name bands have round corners; the bridges between them are square so the joins stay smooth */
    rects.forEach(function (r) { el('rect', { x: r[0], y: r[1], width: r[2], height: r[3], rx: r[4] || 0, class: 'reg' }, regs); });
  });

  /* Lines with rounded corners and arrowheads */
  var lines = el('g', { 'aria-hidden': 'true' }, svg);
  function roundPath(p, rad) {
    var d = 'M' + p[0][0] + ' ' + p[0][1];
    for (var i = 1; i < p.length - 1; i++) {
      var a = p[i - 1], b = p[i], c = p[i + 1];
      var l1 = Math.hypot(b[0] - a[0], b[1] - a[1]), l2 = Math.hypot(c[0] - b[0], c[1] - b[1]);
      var r = Math.min(rad, l1 / 2, l2 / 2);
      var s = [b[0] - (b[0] - a[0]) / l1 * r, b[1] - (b[1] - a[1]) / l1 * r];
      var t = [b[0] + (c[0] - b[0]) / l2 * r, b[1] + (c[1] - b[1]) / l2 * r];
      d += ' L' + s[0] + ' ' + s[1] + ' Q' + b[0] + ' ' + b[1] + ' ' + t[0] + ' ' + t[1];
    }
    var e = p[p.length - 1], f = p[p.length - 2];
    var L = Math.hypot(e[0] - f[0], e[1] - f[1]);
    d += ' L' + (e[0] - (e[0] - f[0]) / L * 9) + ' ' + (e[1] - (e[1] - f[1]) / L * 9);
    return d;
  }
  function head(p) {
    var e = p[p.length - 1], f = p[p.length - 2];
    var L = Math.hypot(e[0] - f[0], e[1] - f[1]), ux = (e[0] - f[0]) / L, uy = (e[1] - f[1]) / L;
    var bx0 = e[0] - ux * 11, by0 = e[1] - uy * 11;
    return 'M' + e[0] + ' ' + e[1] + ' L' + (bx0 - uy * 6) + ' ' + (by0 + ux * 6) + ' L' + (bx0 + uy * 6) + ' ' + (by0 - ux * 6) + 'Z';
  }
  edges.forEach(function (e) {
    var p = ROUTES[e.key];
    if (!p) return;                               /* build_erd.py --check makes sure every join has a route */
    var g = el('g', { class: 'edge' + (e.hid ? ' hid' : ''), 'data-key': e.key }, lines);
    el('path', { d: roundPath(p, 10), class: 'ln' }, g);
    el('path', { d: head(p), class: 'hd' }, g);
    e.g = g;
  });
  var labs = el('g', { 'aria-hidden': 'true' }, svg);
  LABELS.forEach(function (L) {
    var e0 = edges.filter(function (e) { return e.key === L.e[0]; })[0];
    if (!e0) return;
    var t = el('text', { x: L.x, y: L.y, 'text-anchor': L.a, class: 'elabel', 'data-keys': L.e.join(' ') }, labs);
    t.textContent = e0.verb;
    L.node = t;
  });
  LABELS = LABELS.filter(function (L) { return L.node; });

  /* Boxes as buttons; the foreignObject is 7px larger all round so the focus ring shows whole */
  var boxes = el('g', {}, svg);
  function makeBox(id) {
    var r = R[id];
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'box g-' + r.group;
    b.id = 'box-' + id;
    b.setAttribute('aria-pressed', 'false');
    b.setAttribute('data-id', id);
    var nm = document.createElement('span'); nm.className = 'nm'; nm.textContent = r.name;
    var tg = document.createElement('span'); tg.className = 'tg'; tg.textContent = r.tag;
    b.appendChild(nm); b.appendChild(tg);
    r.box = b;
    return b;
  }
  drawn.forEach(function (id) {
    var fo = el('foreignObject', { x: bx(id) - 7, y: by(id) - 7, width: W + 14, height: H + 14 }, boxes);
    fo.appendChild(makeBox(id));
  });

  /* Hint under the map, shown when any line is hidden at rest */
  if (edges.some(function (e) { return e.hid; })) {
    var hint = document.createElement('p');
    hint.className = 'map-hint';
    hint.textContent = 'Pick a record to see everything it joins to.';
    card.appendChild(hint);
  }

  /* The strip: records with no joins yet. They stay selectable. */
  if (loose.length) {
    var strip = document.createElement('div');
    strip.className = 'strip';
    strip.setAttribute('role', 'group');
    strip.setAttribute('aria-labelledby', 'strip-head');
    var sh = document.createElement('p'); sh.className = 'strip-head'; sh.id = 'strip-head'; sh.textContent = 'Names held for later';
    var ul = document.createElement('ul'); ul.className = 'strip-boxes';
    ul.style.gridTemplateColumns = 'repeat(' + loose.length + ', minmax(0, 1fr))';
    strip.appendChild(sh); strip.appendChild(ul);
    loose.forEach(function (id) { var li = document.createElement('li'); li.appendChild(makeBox(id)); ul.appendChild(li); });
    card.appendChild(strip);
  }

  /* 4. Panel beside or under the map */
  var panel = document.createElement('div');
  panel.className = 'panel';
  panel.id = 'panel';
  panel.setAttribute('aria-live', 'polite');
  fig.appendChild(panel);

  /* The story stays in its own band under the map */
  var storySec = document.getElementById('story-sec');
  var story = document.getElementById('story');
  var storyHead = storySec.querySelector('.sec-head');
  var stepper = document.createElement('div');
  stepper.className = 'stepper';
  stepper.setAttribute('role', 'group');
  stepper.setAttribute('aria-labelledby', 'story-title');
  var storyMain = document.createElement('div');
  storySec.querySelector('.wrap').appendChild(stepper);
  stepper.appendChild(storyHead);
  stepper.appendChild(storyMain);
  storyMain.appendChild(story);

  /* 5. Cards (below 1024px): the list items gain a select button and chips */
  order.forEach(function (id) {
    var r = R[id];
    var h4 = r.li.querySelector('h4');
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'card-sel'; b.setAttribute('aria-pressed', 'false'); b.setAttribute('data-id', id);
    b.textContent = r.name;
    h4.textContent = ''; h4.appendChild(b);
    r.cardBtn = b;
    r.li.querySelectorAll('.joins a').forEach(function (a) {
      a.setAttribute('role', 'button');
      a.setAttribute('href', '#' + a.getAttribute('data-to'));
    });
  });
  list.querySelectorAll('.group').forEach(function (g) {
    var s = document.createElement('span');
    s.className = 'gshape g-' + g.getAttribute('data-group');
    s.setAttribute('aria-hidden', 'true');
    g.querySelector('h3').prepend(s);
  });

  /* The full list: folded away from 1024px, open on phones and for print */
  var listWrap = document.querySelector('#list-sec .wrap');
  var listHead = listWrap.querySelector('.sec-head');
  var det = document.createElement('details');
  det.className = 'list-details';
  var sum = document.createElement('summary');
  var chev = document.createElement('span');
  chev.className = 'chev';
  chev.setAttribute('aria-hidden', 'true');
  var cs = el('svg', { width: 18, height: 12, viewBox: '0 0 18 12' }, chev);
  el('path', { d: 'M2 2l7 7 7-7', fill: 'none', stroke: '#3b1a4a', 'stroke-width': 2.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, cs);
  function placeList() {
    if (wide.matches) {
      if (!det.parentNode) {
        sum.appendChild(listHead); sum.appendChild(chev);
        det.appendChild(sum); det.appendChild(list);
        listWrap.appendChild(det);
        det.open = false;
      }
    } else if (det.parentNode) {
      listWrap.appendChild(listHead); listWrap.appendChild(list);
      det.remove();
    }
  }
  var openBeforePrint = null;
  window.addEventListener('beforeprint', function () { if (det.parentNode) { openBeforePrint = det.open; det.open = true; } });
  window.addEventListener('afterprint', function () { if (openBeforePrint !== null) { det.open = openBeforePrint; openBeforePrint = null; } });

  /* 6. State */
  var sel = null, step = 0, stepOn = false;
  function chip(e, dir) {
    var li = document.createElement('li');
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'chip';
    var other = dir === 'to' ? e.to : e.from;
    b.setAttribute('data-go', other);
    b.textContent = dir === 'to' ? e.verb + ' → ' + R[other].name : e.verb + ' ← ' + R[other].name;
    li.appendChild(b);
    return li;
  }
  function renderPanel() {
    panel.textContent = '';
    panel.classList.remove('no-from');
    if (!sel) {
      var p = document.createElement('p'); p.className = 'p-hint';
      var st = document.createElement('strong'); st.textContent = 'Pick a record.';
      p.appendChild(st); p.appendChild(document.createTextNode(' Pick any box to see what it is and what it joins to.'));
      panel.appendChild(p);
      return;
    }
    var r = R[sel];
    panel.classList.toggle('no-from', !r.inn.length);   /* in a phone card the panel holds only the joins in, so with none it is not shown */
    var cols = document.createElement('div'); cols.className = 'p-cols';
    var main = document.createElement('div'); main.className = 'p-main';
    var h = document.createElement('h3'); h.className = 'dup'; h.textContent = r.name; main.appendChild(h);
    var t = document.createElement('span'); t.className = 'tag dup'; t.textContent = r.tag; main.appendChild(t);
    var d = document.createElement('p'); d.className = 'p-desc dup'; d.textContent = r.desc; main.appendChild(d);
    if (r.fields) {
      var a = document.createElement('a'); a.className = 'go dup'; a.href = r.fields.href; a.textContent = r.fields.text;
      main.appendChild(a);
    }
    cols.appendChild(main);
    var joins = document.createElement('div'); joins.className = 'p-joins';
    [['to', r.out, 'Joins to:'], ['from', r.inn, 'Joined from:']].forEach(function (k) {
      if (!k[1].length) return;
      var box = document.createElement('div'); box.className = 'p-' + k[0] + (k[0] === 'to' ? ' dup' : '');
      var hh = document.createElement('h4'); hh.textContent = k[2]; box.appendChild(hh);
      var ul = document.createElement('ul'); ul.className = 'chips';
      k[1].forEach(function (e) { ul.appendChild(chip(e, k[0])); });
      box.appendChild(ul);
      joins.appendChild(box);
    });
    if (joins.firstChild) cols.appendChild(joins);
    panel.appendChild(cols);
  }
  /* Light a set of records. With a record picked, its own lines; in the story, the lines between the named records. */
  function lightUp(ids) {
    var on = {};
    ids.forEach(function (i) { on[i] = true; });
    var onEdges = {};
    if (sel) {
      R[sel].out.concat(R[sel].inn).forEach(function (e) { onEdges[e.key] = true; on[e.from] = on[e.to] = true; });
    } else {
      edges.forEach(function (e) { if (on[e.from] && on[e.to]) onEdges[e.key] = true; });
    }
    var any = ids.length > 0;
    card.classList.toggle('has-sel', any);
    order.forEach(function (id) {
      R[id].box.classList.toggle('on', any && !!on[id]);
      R[id].box.setAttribute('aria-pressed', sel === id ? 'true' : 'false');
      R[id].cardBtn.setAttribute('aria-pressed', sel === id ? 'true' : 'false');
      R[id].li.classList.toggle('is-sel', sel === id);
    });
    setEdges(onEdges, 'on');
    preview(null);
  }
  function setEdges(keys, cls) {
    edges.forEach(function (e) {
      if (!e.g) return;
      var o = !!keys[e.key];
      e.g.classList.toggle(cls, o);
      if (o) lines.appendChild(e.g);
    });
    LABELS.forEach(function (L) {
      L.node.classList.toggle(cls, L.e.some(function (k) { return keys[k]; }));
    });
  }
  /* Focus on a box, with nothing picked, brings its own lines and verbs forward */
  function preview(id) {
    var keys = {};
    if (id && !sel && !stepOn) R[id].out.concat(R[id].inn).forEach(function (e) { keys[e.key] = true; });
    setEdges(keys, 'pv');
  }
  /* Under the map (1024 to 1399px) the panel keeps the height of its tallest record, so nothing below it moves */
  function sizePanel() {
    panel.style.minHeight = '';
    if (!wide.matches || sideBy.matches) return;
    var keep = sel, max = 0;
    order.forEach(function (id) { sel = id; renderPanel(); max = Math.max(max, panel.offsetHeight); });
    sel = keep; renderPanel();
    panel.style.minHeight = max + 'px';
  }
  var sizeT = null;
  window.addEventListener('resize', function () { clearTimeout(sizeT); sizeT = setTimeout(sizePanel, 150); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(sizePanel);
  function placePanel() {
    if (wide.matches || !sel) fig.appendChild(panel);
    else R[sel].li.querySelector('.rec-name').parentNode.appendChild(panel);
  }
  function setHash(id) {
    var url = location.pathname + location.search + (id ? '#' + id : '');
    history.replaceState(null, '', url);
  }
  function select(id, opts) {
    opts = opts || {};
    if (id && !R[id]) id = null;
    sel = id;
    stepOn = false;
    renderPanel();
    placePanel();
    lightUp(id ? [id] : []);
    renderStep();
    if (!opts.noHash) setHash(id);
  }
  function behaviour() { return reduced.matches ? 'auto' : 'smooth'; }
  function flashCard(id) {
    var li = R[id].li;
    li.scrollIntoView({ behavior: behaviour(), block: 'start' });
    li.classList.remove('flash'); void li.offsetWidth; li.classList.add('flash');
    setTimeout(function () { li.classList.remove('flash'); }, 1700);
  }
  function go(id) {
    select(id);
    if (wide.matches) {
      R[id].box.focus({ preventScroll: true });
    } else {
      flashCard(id);
      R[id].cardBtn.focus({ preventScroll: true });
    }
  }

  /* 7. Stepper */
  var steps = Array.prototype.slice.call(story.children);
  var ctl = document.createElement('div'); ctl.className = 'step-ctl';
  [['-1', 'Back'], ['1', 'Next']].forEach(function (k) {
    var b = document.createElement('button'); b.type = 'button'; b.className = 'step-btn'; b.setAttribute('data-step', k[0]); b.textContent = k[1];
    ctl.appendChild(b);
  });
  var count = document.createElement('span'); count.className = 'step-count'; count.setAttribute('aria-live', 'polite');
  ctl.appendChild(count);
  storyMain.appendChild(ctl);
  steps.forEach(function (li, i) {
    li.value = i + 1;      /* only one step shows at a time, so keep its own number */
    var ul = document.createElement('ul'); ul.className = 'step-chips';
    li.getAttribute('data-ids').split(' ').forEach(function (id) {
      if (!R[id]) return;
      var c = document.createElement('li');
      var b = document.createElement('button'); b.type = 'button'; b.className = 'chip'; b.setAttribute('data-go', id); b.textContent = R[id].name;
      c.appendChild(b); ul.appendChild(c);
    });
    li.appendChild(ul);
  });
  function renderStep() {
    steps.forEach(function (li, i) { li.classList.toggle('cur', i === step); });
    /* the count shows only while the map is showing a step, so the page never says "Step 1 of 7" with nothing lit */
    count.textContent = stepOn ? 'Step ' + (step + 1) + ' of ' + steps.length : '';
    ctl.querySelector('[data-step="-1"]').disabled = step === 0;
    ctl.querySelector('[data-step="1"]').disabled = step === steps.length - 1;
  }
  ctl.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-step]');
    if (!b || b.disabled) return;
    var d = parseInt(b.getAttribute('data-step'), 10);
    if (!stepOn && step === 0) d = 0;            /* the first Next lights step 1 rather than skipping past it */
    step = Math.max(0, Math.min(steps.length - 1, step + d));
    sel = null; setHash(null); renderPanel(); placePanel();
    stepOn = true;
    renderStep();
    lightUp(steps[step].getAttribute('data-ids').split(' ').filter(function (id) { return R[id]; }));
    if (b.disabled) ctl.querySelector('.step-btn:not([disabled])').focus();
  });

  /* 8. Events */
  card.addEventListener('click', function (ev) {
    var b = ev.target.closest('.box');
    if (!b) return;
    var id = b.getAttribute('data-id');
    select(sel === id ? null : id);
  });
  card.addEventListener('focusin', function (ev) {
    var b = ev.target.closest('.box');
    preview(b ? b.getAttribute('data-id') : null);
  });
  card.addEventListener('focusout', function () { preview(null); });
  document.addEventListener('click', function (ev) {
    var c = ev.target.closest('[data-go]');
    if (c) { ev.preventDefault(); go(c.getAttribute('data-go')); return; }
    var a = ev.target.closest('#records .joins a');
    if (a) { ev.preventDefault(); go(a.getAttribute('data-to')); return; }
    var cb = ev.target.closest('.card-sel');
    if (cb) { var id = cb.getAttribute('data-id'); select(sel === id ? null : id); cb.focus(); }
  });
  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape' && (sel || stepOn)) {
      var had = sel;
      select(null);
      if (had && wide.matches) R[had].box.focus({ preventScroll: true });
      else if (had) R[had].cardBtn.focus({ preventScroll: true });
      return;
    }
    var b = ev.target.closest && ev.target.closest('.box');
    if (!b) return;
    var dir = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1] }[ev.key];
    if (!dir) return;
    ev.preventDefault();
    var me = POS[b.getAttribute('data-id')], best = null, bestS = 1e9;
    order.forEach(function (id) {
      var p = POS[id];
      if (!p) return;
      var dx = p[0] - me[0], dy = p[1] - me[1];
      var along = dx * dir[0] + dy * dir[1];
      if (along <= 0) return;
      var across = Math.abs(dx * dir[1]) + Math.abs(dy * dir[0]);
      var s = along + across * 2.5;
      if (s < bestS) { bestS = s; best = id; }
    });
    if (best) R[best].box.focus();
  });
  /* The address names the picked record: #AbsenceEpisode, or the list's own #rec-AbsenceEpisode */
  function fromHash() {
    var id = decodeURIComponent(location.hash.slice(1)).replace(/^rec-/, '');
    if (R[id]) {
      select(id, { noHash: true });
      if (!wide.matches) R[id].li.scrollIntoView({ block: 'start' });
    } else if (sel) {
      select(null, { noHash: true });
    }
  }
  window.addEventListener('hashchange', fromHash);
  wide.addEventListener('change', function () { placePanel(); placeList(); sizePanel(); });
  sideBy.addEventListener('change', sizePanel);

  placeList();
  renderPanel();
  renderStep();
  fromHash();
  sizePanel();
})();
