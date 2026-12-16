/* "Try to break it" on /standard.html.

   Everything is read from the page: the record (#brk-rec) and the list of seven changes (#brk-list), each with its result and the
   reference validator's own line for it. tools/check_site_examples.py runs every change through the real validator and fails if a
   result on the page differs. Nothing is checked here and nothing is sent anywhere: this file only shows the record with the chosen
   change and the result the page already holds.

   With scripts off, or printed, the page shows the record and then all seven changes with their results as a list. With scripts on
   this file adds the class brk-js to <html>, builds one set of real radio buttons from the list, and shows one result at a time in a
   polite live region. Every changed record is also laid, hidden, in the same grid cell as the one on show, and so is every result,
   so each box is as tall as its tallest state. break.css uses that to keep things still: on a computer nothing moves when the
   choice changes; on a phone the record comes first and keeps its height, so the choices below it never move, and the result
   under them is only as tall as its own words. Each result also repeats the line of the record that was changed, under the words
   "You changed", so on a phone it can be read without scrolling back up. Nothing here scrolls the page. The "Check a file" line
   moves in beside the choices. */
(function () {
  'use strict';
  var list = document.getElementById('brk-list');
  var rec = document.getElementById('brk-rec');
  var slot = document.getElementById('brk-slot');
  var q = document.getElementById('brk-q');
  if (!list || !rec || !slot || !q || !document.querySelector || !window.JSON) return;

  /* The words for a changed line in the record */
  var MARK = { add: 'added', set: 'changed', remove: 'removed' };

  /* 1. Read the seven changes */
  var items = [];
  var ok = true;
  list.querySelectorAll(':scope > li').forEach(function (li) {
    var res = li.querySelector('.brk-res');
    var label = li.querySelector('.brk-change');
    var it = { op: li.getAttribute('data-op'), field: li.getAttribute('data-field'), res: res, label: label ? label.textContent.trim() : '' };
    if (li.hasAttribute('data-value')) {
      try { it.value = JSON.parse(li.getAttribute('data-value')); } catch (e) { ok = false; }
    }
    if (!res || !it.label || (it.op !== 'none' && !MARK.hasOwnProperty(it.op))) ok = false;
    items.push(it);
  });
  if (!ok || !items.length) return;

  /* 2. Show a change in a copy of the record, and the changed line again in the result */
  function tag(word) {
    var s = document.createElement('span');
    s.className = 'brk-tag';
    s.textContent = word;
    return s;
  }
  function apply(pre, it) {
    if (it.op === 'none') return;
    var line;
    if (it.op === 'add') {
      line = document.createElement('span');
      line.className = 'ln is-added';
      var k = document.createElement('span');
      k.className = 'k';
      k.textContent = JSON.stringify(it.field);
      line.appendChild(document.createTextNode('  '));
      line.appendChild(k);
      line.appendChild(document.createTextNode(': ' + JSON.stringify(it.value) + ','));
      line.appendChild(tag(MARK.add));
      var first = pre.querySelector('.ln');
      pre.insertBefore(line, first ? first.nextSibling : null);
      return;
    }
    line = pre.querySelector('.ln[data-key="' + it.field + '"]');
    if (!line) return;
    var c = line.querySelector(':scope > .c');
    if (c) c.classList.add('is-gone');
    if (it.op === 'set') {
      var v = line.querySelector(':scope > .v');
      if (v) v.textContent = JSON.stringify(it.value);
      line.classList.add('is-changed');
    } else {
      line.classList.add('is-removed');
    }
    line.insertBefore(tag(MARK[it.op]), c);
  }

  /* The result for one change: the page's own result, with the changed line of the record under "You changed" */
  function result(it, changedRec) {
    var r = it.res.cloneNode(true);
    var line = changedRec.querySelector('.ln.is-added, .ln.is-changed, .ln.is-removed');
    var says = r.querySelector('.brk-says-h');
    if (line && says) {
      var you = document.createElement('div');
      you.className = 'brk-you';
      var h = document.createElement('p');
      h.className = 'brk-says-h';
      h.textContent = 'You changed';
      var pre = document.createElement('pre');
      pre.className = 'brk-rec brk-line';
      pre.appendChild(line.cloneNode(true));
      you.appendChild(h);
      you.appendChild(pre);
      r.insertBefore(you, says);
    }
    return r;
  }

  document.documentElement.classList.add('brk-js');
  var pristine = rec.cloneNode(true);
  pristine.removeAttribute('id');

  /* 3. The record: the one on show, with every state laid hidden in the same cell */
  var recWrap = document.createElement('div');
  recWrap.className = 'brk-recwrap';
  rec.parentNode.insertBefore(recWrap, rec);
  recWrap.appendChild(rec);
  items.forEach(function (it, i) {
    var p = pristine.cloneNode(true);
    p.classList.add('brk-sizer');
    if (i === 0) p.classList.add('brk-base');     /* the record as written; printing shows this one */
    p.setAttribute('aria-hidden', 'true');
    apply(p, it);
    recWrap.appendChild(p);
    it.shown = result(it, p);
  });

  /* 4. The choices: real radio buttons in a fieldset */
  var fs = document.createElement('fieldset');
  fs.className = 'brk-choose';
  var lg = document.createElement('legend');
  lg.textContent = q.textContent.trim();
  fs.appendChild(lg);
  var opts = document.createElement('div');
  opts.className = 'brk-opts';
  fs.appendChild(opts);
  items.forEach(function (it, i) {
    var lab = document.createElement('label');
    lab.className = 'brk-opt';
    var inp = document.createElement('input');
    inp.type = 'radio';
    inp.name = 'brk-change';
    inp.value = String(i + 1);
    if (i === 0) inp.checked = true;
    var sp = document.createElement('span');
    sp.textContent = it.label;
    lab.appendChild(inp);
    lab.appendChild(sp);
    opts.appendChild(lab);
    inp.addEventListener('change', function () { if (inp.checked) pick(i); });
  });

  /* 5. The result: a polite live region, with every result laid hidden in the same cell */
  var outWrap = document.createElement('div');
  outWrap.className = 'brk-outwrap';
  var out = document.createElement('div');
  out.className = 'brk-result';
  out.setAttribute('aria-live', 'polite');
  out.setAttribute('aria-atomic', 'true');
  outWrap.appendChild(out);
  items.forEach(function (it) {
    var s = document.createElement('div');
    s.className = 'brk-result brk-sizer';
    s.setAttribute('aria-hidden', 'true');
    s.setAttribute('data-verdict', it.res.getAttribute('data-verdict') || '');
    s.appendChild(it.shown.cloneNode(true));
    outWrap.appendChild(s);
  });

  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function pick(i) {
    var it = items[i];
    clear(rec);
    Array.prototype.forEach.call(pristine.childNodes, function (n) { rec.appendChild(n.cloneNode(true)); });
    apply(rec, it);
    out.setAttribute('data-verdict', it.res.getAttribute('data-verdict') || '');
    clear(out);
    out.appendChild(it.shown.cloneNode(true));
  }

  pick(0);                 /* filled before it is in the page, so nothing is announced on load */
  slot.appendChild(fs);
  var more = document.getElementById('brk-more');
  if (more) slot.appendChild(more);
  slot.parentNode.insertBefore(outWrap, slot.nextSibling);
})();
