/* Progressive enhancements. The page is complete without this file.
   Contract: elements added inside [data-content] carry data-ui, wrappers carry
   data-wrap, original elements only gain classes and ARIA attributes.
   Contents: section list · scroll-spy, progress, rail marker · section links ·
             permalinks (copy link) · run-in labels · question lists ·
             tables (numeric columns, sorting, fit) · plates · chart viewer */
(function () {
  'use strict';

  var doc = document, root = doc.documentElement;
  var content = doc.querySelector('[data-content]');
  if (!content) return;

  function $$(sel, scope) { return Array.prototype.slice.call((scope || doc).querySelectorAll(sel)); }
  function make(tag, cls, attrs) {
    var el = doc.createElement(tag);
    if (cls) el.className = cls;
    for (var k in attrs) el.setAttribute(k, attrs[k]);
    return el;
  }
  // Linkable: a non-empty id that no earlier element carries.
  function linkable(h) { return h.id && doc.getElementById(h.id) === h; }
  function hashTarget() {
    try { return doc.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { return null; }
  }
  function blank(node) { return node.nodeType !== 1 && !(node.nodeType === 3 && node.nodeValue.trim()); }

  // The title: the first h1 among the article's children (a logo or note may come before it).
  // Any other h1 is treated as a section heading.
  var title = content.querySelector(':scope > h1');

  /* ---- Section list: rebuilt from the real headings (the Liquid version is the no-JS fallback) ---- */

  var heads = $$('h1, h2, h3', content).filter(function (h) { return h !== title && linkable(h) && h.textContent.trim(); });
  var parentOf = {};

  $$('[data-toc]').forEach(function (list) {
    var sub = null, lastH2 = null;
    list.textContent = '';
    heads.forEach(function (h) {
      var li = make('li'), a = make('a', '', { href: '#' + h.id });
      a.textContent = h.textContent.trim();
      li.appendChild(a);
      if (h.tagName === 'H3' && lastH2) {
        if (!sub) { sub = make('ol'); list.lastChild.appendChild(sub); }
        sub.appendChild(li);
        parentOf[h.id] = lastH2;
      } else {
        list.appendChild(li);
        sub = null;
        lastH2 = h;
      }
    });
  });

  /* ---- Scroll-spy, reading progress, and the rail's sliding "you are here" bar ---- */

  var tocLinks = $$('[data-toc] a');
  var railList = doc.querySelector('.rail [data-toc]');
  var progress = doc.querySelector('[data-progress]');
  var label = doc.querySelector('[data-toc-current]');
  var labelDefault = label ? label.textContent : '';
  var current, ticking = false;
  // After a jump the target stays current until the reader scrolls by hand: a short final
  // section can never reach the top of the window, and loading charts move the page too.
  var pinned = false, lastInput = -1e9;

  // Move the gold bar to the current entry. Both boxes scroll together inside the rail,
  // so their difference is the entry's position within the list.
  function mark() {
    if (!railList) return;
    var a = railList.querySelector('a[aria-current]');
    var on = !!a && !!a.offsetParent;   // offsetParent is null while the rail is hidden (narrow windows)
    railList.classList.toggle('has-marker', on);
    if (!on) return;
    var box = railList.getBoundingClientRect(), r = a.getBoundingClientRect();
    railList.style.setProperty('--marker-y', (r.top - box.top) + 'px');
    railList.style.setProperty('--marker-h', r.height + 'px');
  }
  function setCurrent(h) {
    if (h === current) return;
    current = h;
    var parent = h && parentOf[h.id];
    tocLinks.forEach(function (a) {
      var id = a.getAttribute('href').slice(1);
      if (h && id === h.id) {
        a.setAttribute('aria-current', 'location');
        // Keep it in view when the rail itself scrolls (short windows). Only the rail moves:
        // scrollIntoView would also scroll the window and cancel a jump that is under way.
        var rail = a.offsetParent && a.closest('.rail');
        if (rail) {
          var rb = rail.getBoundingClientRect(), ab = a.getBoundingClientRect();
          if (ab.top < rb.top) rail.scrollTop += ab.top - rb.top;
          else if (ab.bottom > rb.bottom) rail.scrollTop += ab.bottom - rb.bottom;
        }
      } else a.removeAttribute('aria-current');
      a.classList.toggle('is-open', !!parent && id === parent.id);
    });
    if (label) label.textContent = h ? (parent || h).textContent.trim() : labelDefault;
    mark();
  }
  function meter() {
    if (!progress) return;
    var max = root.scrollHeight - innerHeight;
    progress.style.transform = 'scaleX(' + (max > 0 ? Math.min(1, Math.max(0, scrollY / max)) : 0).toFixed(4) + ')';
  }
  function spy() {
    if (pinned || !heads.length) return;
    var line = Math.max(parseFloat(getComputedStyle(heads[0]).scrollMarginTop) + 8, innerHeight * 0.3);
    var found = null;
    for (var i = 0; i < heads.length && heads[i].getBoundingClientRect().top <= line; i++) found = heads[i];
    if (found && innerHeight + scrollY >= root.scrollHeight - 2) found = heads[heads.length - 1];
    setCurrent(found);
  }
  function frame() { ticking = false; meter(); spy(); }
  function pinTo(target) {
    if (!target || heads.indexOf(target) < 0) return false;
    pinned = true; lastInput = -1e9;
    setCurrent(target);
    return true;
  }

  // The rail starts below the title's cover band: tell the layout how tall the band is.
  var masthead = doc.querySelector('.masthead');
  function band() {
    if (!masthead) return;
    masthead.style.setProperty('--band-h', (title ? Math.round(title.getBoundingClientRect().bottom + scrollY) : 0) + 'px');
  }
  function relayout() { band(); fitTables(); mark(); frame(); }

  ['wheel', 'touchstart', 'touchmove', 'keydown', 'mousedown'].forEach(function (type) {
    addEventListener(type, function () { lastInput = performance.now(); }, { passive: true });
  });
  addEventListener('scroll', function () {
    if (pinned && performance.now() - lastInput < 1200) pinned = false;
    if (!ticking) { ticking = true; requestAnimationFrame(frame); }
  }, { passive: true });
  addEventListener('resize', relayout);
  addEventListener('hashchange', function () { if (!pinTo(hashTarget())) { pinned = false; spy(); } });
  // Charts carry no dimensions, so the page grows while they load: land on the target again.
  addEventListener('load', function () {
    var t = pinned && hashTarget();
    if (t) { try { t.scrollIntoView({ behavior: 'instant' }); } catch (e) { t.scrollIntoView(); } }
    relayout();
    root.classList.add('is-settled');   // CSS turns smooth scrolling on from here
  });
  if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(relayout);
  if (title && window.ResizeObserver) new ResizeObserver(band).observe(title);
  band();
  if (!pinTo(hashTarget())) spy();
  meter();

  /* ---- Section links: pin the choice; the contents bar (a native <details>) closes ---- */

  var bar = doc.querySelector('[data-tocbar]');
  doc.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('[data-toc] a');
    if (!a) return;
    if (bar) bar.open = false;
    pinTo(doc.getElementById(a.getAttribute('href').slice(1)));
  });
  if (bar) bar.addEventListener('focusout', function (e) {   // Tab out: do not leave the sheet covering the focus
    if (bar.open && e.relatedTarget && !bar.contains(e.relatedTarget)) bar.open = false;
  });
  doc.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && bar && bar.open) { bar.open = false; bar.querySelector('summary').focus(); }
  });

  /* ---- Heading permalinks: the link jumps to the section and copies its address ---- */

  $$('h1, h2, h3, h4, h5, h6', content).forEach(function (h) {
    if (h === title || !linkable(h)) return;
    var name = h.textContent.trim();
    // Name the heading explicitly, or screen readers would read the link's label as part of it.
    if (!h.hasAttribute('aria-label') && !h.hasAttribute('aria-labelledby')) h.setAttribute('aria-label', name);
    h.appendChild(make('a', 'anchor', { href: '#' + h.id, 'data-ui': '', 'aria-label': 'Link to “' + name + '”' }));
  });

  var toast = doc.querySelector('[data-toast]'), toastTimer;
  function say(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add('is-on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toast.classList.remove('is-on');
      toastTimer = setTimeout(function () { toast.textContent = ''; }, 400);
    }, 1800);
  }
  content.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.anchor');
    if (!a || !navigator.clipboard || !navigator.clipboard.writeText) return;
    navigator.clipboard.writeText(location.href.split('#')[0] + a.getAttribute('href'))
      .then(function () { say('Link copied'); }, function () {});
  });

  /* ---- Run-in labels ----
     CSS styles a bold first element as a label. Undo that where text precedes it, and mark
     paragraphs that are a label and nothing else so they sit close to their list or table. */

  $$('p > strong:first-child, li > strong:first-child', content).forEach(function (s) {
    var n, alone = true;
    for (n = s.previousSibling; n; n = n.previousSibling) if (!blank(n)) return s.classList.add('mid');
    for (n = s.nextSibling; n; n = n.nextSibling) if (!blank(n)) alone = false;
    if (alone && s.parentNode.tagName === 'P') s.parentNode.classList.add('label-only');
  });

  /* ---- Question lists: a short top-level ordered list made only of questions ---- */

  $$('ol', content).forEach(function (ol) {
    var items = Array.prototype.slice.call(ol.children);
    var all = items.length && items.length <= 4 && items.every(function (li) {
      var t = li.textContent.trim();
      return li.tagName === 'LI' && t.length < 240 && /\?$/.test(t) && !li.querySelector('ul, ol, p');
    });
    if (ol.parentNode === content && all) { ol.classList.add('questions'); ol.setAttribute('role', 'list'); }
  });

  /* ---- Tables ---- */

  // Right-align a column when every filled body cell is a number and the author set no alignment.
  // A column of sentences is marked too: CSS keeps it from collapsing on phones.
  var NUMERIC = /^[−\-+]?[$€£]?\d[\d,]*(\.\d+)?%?$/;
  function cellText(row, c) { return row.cells[c] ? row.cells[c].textContent.trim() : ''; }
  function toNumber(v) { return parseFloat(v.replace(/−/g, '-').replace(/[^\d.\-]/g, '')); }
  // For sorting, read numbers leniently: "<0.001", "0.31*", "$1,182.50", ".05". NaN if not a number.
  var MISSING = /^(n\/?a|[—–\-]|…|\.{3})$/i;
  function sortNumber(v) {
    var m = /^[<>≤≥~≈]?\s*([−\-+]?[$€£]?(?:\d[\d,]*(?:\.\d+)?|\.\d+))\s*%?[*†‡§]*$/.exec(v);
    return m ? toNumber(m[1]) : NaN;
  }
  function sortText(row, c) { var v = cellText(row, c); return MISSING.test(v) ? '' : v; }

  $$('table', content).forEach(function (table) {
    var rows = Array.prototype.slice.call(table.rows);
    var body = rows.filter(function (r) { return r.parentNode.tagName !== 'THEAD'; });
    var width = Math.max.apply(null, rows.map(function (r) { return r.cells.length; }).concat(0));
    for (var c = 0; c < width; c++) {
      var col = rows.map(function (r) { return r.cells[c]; }).filter(Boolean);
      var values = body.map(function (r) { return cellText(r, c); });
      var numeric = values.some(Boolean) && values.every(function (v) { return !v || NUMERIC.test(v); });
      var cls = values.some(function (v) { return v.length > 30; }) ? 'long' : numeric ? 'num' : '';
      if (!cls || (numeric && col.some(function (cell) { return cell.style.textAlign; }))) continue;
      col.forEach(function (cell) { cell.classList.add(cls); });
    }
  });

  // Sorting: a header button cycles its column ascending, descending, then back to the
  // order the authors wrote. Only for simple tables with a header row and three or more rows.
  $$('table', content).forEach(function (table) {
    var head = table.tHead && table.tHead.rows.length === 1 && table.tHead.rows[0];
    var tb = table.tBodies.length === 1 && table.tBodies[0];
    if (!head || !tb || tb.rows.length < 3 || table.querySelector('[colspan], [rowspan]')) return;
    var written = Array.prototype.slice.call(tb.rows), active = null;
    Array.prototype.forEach.call(head.cells, function (th, c) {
      if (!th.textContent.trim()) return;
      var btn = make('button', 'sort-btn', { type: 'button', 'data-wrap': '' });
      while (th.firstChild) btn.appendChild(th.firstChild);
      btn.appendChild(make('span', 'sort-ind', { 'data-ui': '', 'aria-hidden': 'true' }));
      th.appendChild(btn);
      btn.addEventListener('click', function () {
        var dir = active !== th ? 1 : th.getAttribute('aria-sort') === 'ascending' ? -1 : 0;
        if (active) active.removeAttribute('aria-sort');
        active = dir ? th : null;
        var order = written.slice();
        if (dir) {
          th.setAttribute('aria-sort', dir > 0 ? 'ascending' : 'descending');
          order.sort(function (a, b) {
            var x = sortText(a, c), y = sortText(b, c);
            if (!x || !y) return x ? -1 : y ? 1 : 0;              // empty and "n/a" last, either direction
            var nx = sortNumber(x), ny = sortNumber(y);
            if (!isNaN(nx) && !isNaN(ny)) return dir * (nx - ny);
            if (isNaN(nx) !== isNaN(ny)) return isNaN(nx) ? 1 : -1;   // numbers before words
            return dir * x.localeCompare(y, undefined, { numeric: true, sensitivity: 'base' });
          });
        }
        order.forEach(function (r) { tb.appendChild(r); });
      });
    });
  });

  // A table too wide for the text column moves to the wide column; if it still does not fit it
  // scrolls inside its wrapper, which then becomes focusable so the keyboard can scroll it.
  function fitTables() {
    $$('.table-wrap', content).forEach(function (wrap) {
      wrap.classList.remove('is-wide');
      if (wrap.scrollWidth > wrap.clientWidth + 1) wrap.classList.add('is-wide');
      var scrolls = wrap.scrollWidth > wrap.clientWidth + 1;
      wrap.classList.toggle('is-scrolling', scrolls);
      if (scrolls) { wrap.tabIndex = 0; wrap.setAttribute('role', 'region'); wrap.setAttribute('aria-label', 'Scrollable table'); }
      else { wrap.removeAttribute('tabindex'); wrap.removeAttribute('role'); wrap.removeAttribute('aria-label'); }
    });
  }
  fitTables();

  /* ---- Plates: a chart alone in its paragraph opens in the viewer ---- */

  var viewer = doc.querySelector('[data-viewer]');
  var stage = viewer && viewer.querySelector('[data-viewer-stage]');
  var canView = viewer && typeof viewer.showModal === 'function';
  var EXPAND = '<svg class="icon" viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><path d="M9.5 2.5h4v4M13 3L9 7M6.5 13.5h-4v-4M3 13l4-4"/></svg>';

  $$('p > img', content).forEach(function (img) {
    var p = img.parentNode;
    var alone = Array.prototype.every.call(p.childNodes, function (n) { return n === img || blank(n); });
    if (!alone) return p.classList.add('has-text');
    if (!canView) return;
    if (title && (title.compareDocumentPosition(p) & 2)) return;   // before the title: a cover mark, not a chart
    // Once loaded: only an image with more detail than the page shows gets a button.
    function enhance() {
      if (img.parentNode !== p || img.naturalWidth < img.clientWidth * 1.2) return;
      var btn = make('button', 'plate-btn', {
        type: 'button', 'data-wrap': '', 'aria-label': 'Enlarge chart' + (img.alt ? ': ' + img.alt : '')
      });
      var hint = make('span', 'plate-hint', { 'data-ui': '', 'aria-hidden': 'true' });
      hint.innerHTML = 'Enlarge chart' + EXPAND;
      p.insertBefore(btn, img);
      btn.appendChild(img);
      btn.appendChild(hint);
      btn.addEventListener('click', function () { openViewer(img); });
    }
    if (img.complete) enhance(); else img.addEventListener('load', enhance);
  });

  /* ---- Viewer ----
     zoom 1 = the whole chart fits the stage. On a phone that is too small to read, so there the
     chart opens at reading size (2.5x, or the stage height if that is less) and pans sideways.
     Previous / next step through every enlargeable chart on the page, in page order. */

  var shown, natW = 1, natH = 1, fitWidth = 0, zoom = 1, maxZoom = 3, homeZoom = 2.5, drag = null, dragged = false;
  var plates = [], at = -1;
  var prevBtn = viewer && viewer.querySelector('[data-viewer-prev]');
  var nextBtn = viewer && viewer.querySelector('[data-viewer-next]');
  var count = viewer && viewer.querySelector('[data-viewer-count]');

  function setZoom(z, x, y) {
    if (!shown) return;
    var before = shown.getBoundingClientRect(), box = stage.getBoundingClientRect();
    if (x == null) { x = box.left + box.width / 2; y = box.top + box.height / 2; }
    var fx = before.width ? (x - before.left) / before.width : 0;
    var fy = before.height ? (y - before.top) / before.height : 0;
    zoom = Math.min(maxZoom, Math.max(1, z));
    shown.style.width = Math.round(fitWidth * zoom) + 'px';
    var after = shown.getBoundingClientRect();   // keep the point under (x, y) where it was
    stage.scrollLeft += after.left + fx * after.width - x;
    stage.scrollTop += after.top + fy * after.height - y;
    stage.classList.toggle('is-zoomed', zoom > 1.01);
    var outBtn = viewer.querySelector('[data-viewer-out]'), inBtn = viewer.querySelector('[data-viewer-in]');
    var was = doc.activeElement;
    outBtn.disabled = zoom <= 1.01;
    inBtn.disabled = zoom >= maxZoom - 0.01;
    if ((was === outBtn || was === inBtn) && was.disabled) {   // a disabled button cannot keep the focus
      var other = was === outBtn ? inBtn : outBtn;
      (other.disabled ? viewer.querySelector('[data-viewer-close]') : other).focus();
    }
  }
  function measure(reset) {
    if (!shown) return;
    var cs = getComputedStyle(stage);
    var w = stage.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    var h = stage.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    var ratio = natW / natH;
    fitWidth = Math.min(w, h * ratio, natW);
    var fill = (h * ratio) / fitWidth;   // zoom at which the chart is stage-high
    maxZoom = Math.max(1, Math.min(Math.max(3, fill * 1.5), natW / fitWidth));   // never past its real pixels
    var close = w < 600 && fill > 1.3;
    homeZoom = close ? Math.min(fill, 2.5) : 2.5;
    setZoom(reset ? (close ? homeZoom : 1) : zoom);
    if (reset) { stage.scrollLeft = 0; stage.scrollTop = 0; }
  }
  function show(i) {
    plates = $$('.plate-btn > img', content);
    i = Math.max(0, Math.min(plates.length - 1, i));
    if (i === at && shown) return;
    at = i;
    var img = plates[at];
    natW = img.naturalWidth; natH = img.naturalHeight;
    shown = make('img', '', { alt: img.alt, width: natW, height: natH, draggable: 'false' });
    shown.src = img.currentSrc || img.src;
    stage.textContent = '';
    stage.appendChild(shown);
    var many = plates.length > 1;
    var held = doc.activeElement === prevBtn || doc.activeElement === nextBtn;
    [prevBtn, nextBtn, count].forEach(function (el) { if (el) el.hidden = !many; });
    if (many && prevBtn && nextBtn && count) {
      prevBtn.disabled = at === 0;
      nextBtn.disabled = at === plates.length - 1;
      count.textContent = (at + 1) + ' / ' + plates.length;
      count.setAttribute('aria-label', 'Chart ' + (at + 1) + ' of ' + plates.length);
      // a button that has just been disabled cannot keep the focus
      if (held && doc.activeElement.disabled !== false) (at === 0 ? nextBtn : prevBtn).focus();
    }
    measure(true);
  }
  function openViewer(img) {
    if (!img.naturalWidth) return;
    viewer.showModal();
    at = -1;
    show($$('.plate-btn > img', content).indexOf(img));
    viewer.querySelector('[data-viewer-close]').focus();
  }

  if (canView) {
    viewer.querySelector('[data-viewer-in]').addEventListener('click', function () { setZoom(zoom * 1.5); });
    viewer.querySelector('[data-viewer-out]').addEventListener('click', function () { setZoom(zoom / 1.5); });
    viewer.querySelector('[data-viewer-close]').addEventListener('click', function () { viewer.close(); });
    if (prevBtn) prevBtn.addEventListener('click', function () { show(at - 1); });
    if (nextBtn) nextBtn.addEventListener('click', function () { show(at + 1); });
    // Backdrop click closes, but only if the press began there too: releasing a drag-pan
    // outside the viewer also reports a click on the dialog.
    var pressedBackdrop = false;
    viewer.addEventListener('pointerdown', function (e) { pressedBackdrop = e.target === viewer; });
    viewer.addEventListener('click', function (e) { if (e.target === viewer && pressedBackdrop) viewer.close(); });
    viewer.addEventListener('close', function () { stage.textContent = ''; shown = null; at = -1; });
    viewer.addEventListener('keydown', function (e) {
      if (e.metaKey || e.ctrlKey || e.altKey) return;   // leave the browser's own shortcuts alone
      if (e.key === '+' || e.key === '=') setZoom(zoom * 1.5);
      else if (e.key === '-') setZoom(zoom / 1.5);
      else if (e.key === '0') setZoom(1);
      // Arrow keys change chart while the whole chart is in view; zoomed in, they pan as usual.
      else if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && zoom <= 1.01 && plates.length > 1) {
        e.preventDefault();
        show(at + (e.key === 'ArrowRight' ? 1 : -1));
      }
    });
    addEventListener('resize', function () { if (viewer.open) measure(false); });
    // Click toggles between the whole chart and a close view of the clicked spot; drag pans.
    stage.addEventListener('click', function (e) {
      if (e.target !== shown || dragged) return;
      if (zoom > 1.01) setZoom(1); else setZoom(homeZoom, e.clientX, e.clientY);
    });
    stage.addEventListener('pointerdown', function (e) {
      dragged = false;
      if (e.pointerType === 'mouse' && e.button === 0 && e.target === shown) {
        drag = { x: e.clientX, y: e.clientY, left: stage.scrollLeft, top: stage.scrollTop };
      }
    });
    addEventListener('pointermove', function (e) {
      if (!drag) return;
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!dragged && Math.abs(dx) + Math.abs(dy) < 5) return;
      dragged = true;
      stage.classList.add('is-dragging');
      stage.scrollLeft = drag.left - dx;
      stage.scrollTop = drag.top - dy;
    });
    ['pointerup', 'pointercancel'].forEach(function (type) {
      addEventListener(type, function () { drag = null; stage.classList.remove('is-dragging'); });
    });
  }
})();
