/* =========================================================
   Ready2Glow – WhatsApp booking system (vanilla JS)
   The service catalogue is read from the HTML cards
   (data-id / data-name / data-price / data-duration), so
   the HTML stays the single source of truth for prices.
   ========================================================= */
(function () {
  'use strict';

  var WHATSAPP_NUMBER = '918820369048';
  var STORAGE_KEY = 'r2g-selected-v2';

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  /* ---------- Analytics (Google Tag Manager) ----------
     Never pass the customer's name or address here. */
  function track(event, data) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(Object.assign({ event: event, page_path: location.pathname }, data || {}));
  }

  /* ---------- Catalogue from DOM ---------- */
  var catalog = {};
  $$('.svc[data-id]').forEach(function (el) {
    var id = el.dataset.id;
    if (catalog[id]) return;
    catalog[id] = {
      id: id,
      name: el.dataset.name,
      price: parseInt(el.dataset.price, 10) || 0,
      duration: el.dataset.duration || ''
    };
  });
  // Every type of a service (e.g. Full Legs Waxing – Honey / Rica / Chocolate) is bookable
  $$('.svc .js-variant option').forEach(function (opt) {
    if (catalog[opt.value]) return;
    var card = opt.closest('.svc');
    catalog[opt.value] = {
      id: opt.value,
      name: opt.dataset.name,
      price: parseInt(opt.dataset.price, 10) || 0,
      duration: (card && card.dataset.duration) || ''
    };
  });

  /* ---------- State ---------- */
  var selected = loadSelection();

  // Selections are stored with their name and price so they survive moving
  // between pages that list different services. Cards on the current page
  // take precedence, so updated prices are picked up automatically.
  function loadSelection() {
    try {
      var raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      if (!Array.isArray(raw)) return [];
      var ids = [];
      raw.forEach(function (item) {
        var id = typeof item === 'string' ? item : item && item.id;
        if (!id || ids.indexOf(id) !== -1) return;
        if (!catalog[id] && item && typeof item === 'object' && item.name) {
          catalog[id] = { id: id, name: String(item.name), price: parseInt(item.price, 10) || 0, duration: item.duration || '' };
        }
        if (catalog[id]) ids.push(id);
      });
      return ids;
    } catch (e) { return []; }
  }
  function saveSelection() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(selectedItems())); } catch (e) { /* storage unavailable */ }
  }
  function isSelected(id) { return selected.indexOf(id) !== -1; }
  function addService(id) {
    if (!catalog[id] || isSelected(id)) return;
    selected.push(id); commit();
  }
  function removeService(id) {
    var i = selected.indexOf(id);
    if (i === -1) return;
    selected.splice(i, 1); commit();
  }
  function toggleService(id) {
    if (isSelected(id)) { removeService(id); toast(catalog[id].name + ' removed'); }
    else { addService(id); toast(catalog[id].name + ' added to your booking'); }
  }
  function clearServices() { selected = []; commit(); }
  function selectedItems() { return selected.map(function (id) { return catalog[id]; }); }
  function total() { return selectedItems().reduce(function (sum, s) { return sum + s.price; }, 0); }
  function commit() { saveSelection(); render(); }

  /* ---------- Formatting ---------- */
  function rupee(n) { return '₹' + Number(n).toLocaleString('en-IN'); }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  /* ---------- Rendering ---------- */
  function render() {
    var items = selectedItems();
    var count = items.length;

    // Card states (a service can appear in several sections)
    $$('[data-id]').forEach(function (el) {
      var on = isSelected(el.dataset.id);
      el.classList.toggle('is-selected', on);
      var btn = $('.js-toggle', el);
      if (btn) {
        btn.textContent = on ? '✓ Added' : 'Add';
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
        btn.setAttribute('aria-label', (on ? 'Remove ' : 'Add ') + el.dataset.name + (on ? ' from booking' : ' to booking'));
      }
    });

    // Counts and totals
    $$('.js-count').forEach(function (el) {
      el.textContent = count;
      if (el.closest('.header-count, .wa-fab-count') || el.classList.contains('header-count') || el.classList.contains('wa-fab-count')) {
        el.hidden = count === 0;
      }
    });
    $$('.js-count-label').forEach(function (el) { el.textContent = count === 1 ? 'service' : 'services'; });
    $$('.js-total').forEach(function (el) { el.textContent = rupee(total()); });

    // Summary lists
    var listHtml = count
      ? '<ol class="summary-list">' + items.map(function (s) {
          return '<li class="summary-item">' +
            '<span class="summary-name">' + escapeHtml(s.name) + '</span>' +
            '<span class="summary-price">' + rupee(s.price) + '</span>' +
            '<button type="button" class="summary-remove js-summary-remove" data-remove-id="' + escapeHtml(s.id) +
            '" aria-label="Remove ' + escapeHtml(s.name) + '">×</button></li>';
        }).join('') + '</ol>'
      : '<p class="summary-empty">No services selected yet. <a href="#services" class="js-add-more">Browse services</a> and tap <strong>Add</strong>.</p>';
    $$('.js-summary-list').forEach(function (el) { el.innerHTML = listHtml; });

    // Floating summary visibility
    var fs = $('#floating-summary');
    fs.hidden = count === 0;
    document.body.classList.toggle('has-selection', count > 0);
    if (count === 0) setFloatingOpen(false);
  }

  /* ---------- Floating summary (mobile expand) ---------- */
  function setFloatingOpen(open) {
    var fs = $('#floating-summary');
    fs.classList.toggle('is-open', open);
    $('.js-fs-toggle').setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.classList.toggle('fs-expanded', open);
  }

  /* ---------- Toast ---------- */
  var toastTimer;
  function toast(msg) {
    var t = $('#toast');
    t.textContent = msg;
    t.classList.add('is-visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove('is-visible'); }, 2600);
  }

  /* ---------- Modal ---------- */
  var modal = $('#booking-modal');
  var form = $('#booking-form');

  function openBooking(preselectId) {
    if (preselectId) addService(preselectId);
    if (!selected.length) {
      toast('Please select at least one service to book.');
      var target = $('#services');
      if (target) target.scrollIntoView({ behavior: 'smooth' });
      return;
    }
    showView('form');
    setFloatingOpen(false);
    if (typeof modal.showModal === 'function') { if (!modal.open) modal.showModal(); }
    else modal.setAttribute('open', '');
    document.body.classList.add('modal-open');
    setTimeout(function () {
      var first = $('#bf-name');
      if (first && !first.value) first.focus();
    }, 50);
  }
  function closeBooking() {
    if (modal.open) { if (typeof modal.close === 'function') modal.close(); else modal.removeAttribute('open'); }
    document.body.classList.remove('modal-open');
  }
  function showView(which) {
    $('.js-view-form', modal).hidden = which !== 'form';
    $('.js-view-done', modal).hidden = which !== 'done';
    $('#modal-title').textContent = which === 'done' ? 'Booking Request Ready' : 'Booking Details';
  }
  modal.addEventListener('close', function () { document.body.classList.remove('modal-open'); });
  modal.addEventListener('click', function (e) { if (e.target === modal) closeBooking(); }); // backdrop click

  /* ---------- Form setup ---------- */
  // Clear field error on edit
  $$('input', form).forEach(function (el) {
    el.addEventListener('input', function () { setError(el.name, ''); });
  });

  function setError(name, msg) {
    var input = form.elements[name];
    if (!input) return;
    var field = input.closest('.field');
    var err = $('#bf-' + name + '-err');
    if (err) err.textContent = msg;
    if (field) field.classList.toggle('has-error', !!msg);
    input.setAttribute('aria-invalid', msg ? 'true' : 'false');
  }

  // Only the name is required. WhatsApp shows us the customer's number, and the
  // date and time are agreed in the chat.
  function validate() {
    var clean = function (el) { return el.value.trim().replace(/\s+/g, ' '); };
    var data = { name: clean(form.elements.name), address: clean(form.elements.address) };
    var ok = data.name.length >= 2;
    setError('name', ok ? '' : 'Please enter your name.');
    if (!ok) form.elements.name.focus();
    return ok ? data : null;
  }

  /* ---------- WhatsApp message ---------- */
  function buildMessage(d) {
    var items = selectedItems();
    var lines = [
      'Hello Ready2Glow! 💗',
      '',
      'I would like to book a home beauty appointment.',
      '',
      'Name: ' + d.name
    ];
    if (d.address) lines.push('Address: ' + d.address);
    lines.push('', 'Selected Services:');
    items.forEach(function (s, i) { lines.push((i + 1) + '. ' + s.name + ' – ' + rupee(s.price)); });
    lines.push(
      '',
      'Estimated Total: ' + rupee(total()),
      '',
      'Please tell me which date and time are available.',
      '',
      'Thank you!'
    );
    return lines.join('\n');
  }
  function whatsappUrl(message) {
    return 'https://wa.me/' + WHATSAPP_NUMBER + '?text=' + encodeURIComponent(message);
  }

  // The full booking link holds the customer's name and address, so it is kept out of the
  // page's links (analytics records the address of clicked links).
  var lastBookingUrl = '';

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var formError = $('.js-form-error', form);
    formError.textContent = '';
    if (!selected.length) { formError.textContent = 'Please select at least one service before booking.'; return; }
    var data = validate();
    if (!data) return;

    var url = whatsappUrl(buildMessage(data));
    lastBookingUrl = url;
    track('booking_request', {
      currency: 'INR',
      value: total(),
      services_count: selected.length,
      services: selectedItems().map(function (s) { return s.name; }).join(', ')
    });
    var win = window.open(url, '_blank');   // opened synchronously on submit, so not popup-blocked
    if (win) { try { win.opener = null; } catch (err) { /* ignore */ } }
    showView('done');                       // never claims confirmation – the customer still has to press Send
    if (!win) window.location.href = url;   // popup blocked: open WhatsApp in this tab
  });

  /* ---------- Global click handling ---------- */
  document.addEventListener('click', function (e) {
    var t = e.target;
    var card = t.closest('.svc[data-id]');

    if (t.closest('.js-wa-fallback') && lastBookingUrl) {
      e.preventDefault();
      window.open(lastBookingUrl, '_blank', 'noopener');
      return;
    }
    var waLink = t.closest('a[href^="https://wa.me/"]');
    if (waLink) track('whatsapp_click');
    if (t.closest('a[href^="tel:"]')) track('call_click');

    if (t.closest('.js-toggle') && card) { toggleService(card.dataset.id); return; }
    if (t.closest('.js-remove') && card) { removeService(card.dataset.id); toast(catalog[card.dataset.id].name + ' removed'); return; }
    if (t.closest('.js-book') && card) { openBooking(card.dataset.id); return; }

    var bookId = t.closest('.js-book-id');
    if (bookId) { openBooking(bookId.dataset.bookId); return; }

    var rm = t.closest('.js-summary-remove');
    if (rm) { removeService(rm.dataset.removeId); return; }

    if (t.closest('.js-open-booking')) { openBooking(); return; }
    if (t.closest('.js-close-modal')) { closeBooking(); return; }

    if (t.closest('.js-add-more')) {
      if (modal.open) closeBooking();
      return; // default anchor scroll continues
    }
    if (t.closest('.js-edit-booking')) { showView('form'); return; }
    if (t.closest('.js-new-booking')) {
      clearServices(); form.reset(); showView('form'); closeBooking();
      var s = $('#services'); if (s) s.scrollIntoView({ behavior: 'smooth' });
      return;
    }
    if (t.closest('.js-fs-toggle')) {
      if (window.matchMedia('(max-width: 860px)').matches) setFloatingOpen(!$('#floating-summary').classList.contains('is-open'));
      return;
    }

    // Category filter chips / tiles
    var chip = t.closest('[data-filter]');
    if (chip) { applyFilter(chip.dataset.filter); return; }
    var tile = t.closest('[data-filter-link]');
    if (tile) { applyFilter(tile.dataset.filterLink); return; }

    if (t.closest('.js-view-all')) { toggleViewAll(); return; }

    if (t.closest('.js-nav-toggle')) { toggleNav(); return; }

    // Phone menu: "Services" opens/closes its sub-list instead of navigating
    var subToggle = t.closest('.has-sub > a');
    if (subToggle && isPhoneMenu()) {
      e.preventDefault();
      var li = subToggle.parentElement, open = !li.classList.contains('sub-open');
      li.classList.toggle('sub-open', open);
      subToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      return;
    }
    if (t.closest('.main-nav a')) closeMenus();
  });

  /* ---------- Menus close automatically after a choice ---------- */
  function isPhoneMenu() { return window.matchMedia('(max-width: 860px)').matches; }
  function closeMenus() {
    toggleNav(false);
    $$('.has-sub').forEach(function (li) {
      li.classList.remove('sub-open');
      if (li.matches(':hover')) li.classList.add('is-closed');   // hide desktop dropdown while still hovered
      var a = $('a', li); if (a) a.setAttribute('aria-expanded', 'false');
    });
    if (document.activeElement && document.activeElement.closest && document.activeElement.closest('.main-nav')) document.activeElement.blur();
  }
  $$('.has-sub').forEach(function (li) {
    li.addEventListener('mouseleave', function () { li.classList.remove('is-closed'); });
    var a = $('a', li);
    if (a) { a.setAttribute('aria-haspopup', 'true'); a.setAttribute('aria-expanded', 'false'); }
  });
  // A new page can load with the mouse still resting on "Services" (the user just
  // picked an item). Keep the dropdown shut until the mouse moves off the menu.
  $$('.has-sub').forEach(function (li) { li.classList.add('is-closed'); });
  document.addEventListener('mousemove', function (e) {
    if (!e.target.closest('.has-sub')) $$('.has-sub.is-closed').forEach(function (li) { li.classList.remove('is-closed'); });
  }, { passive: true });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeMenus();
    if (e.key === 'Tab') $$('.has-sub.is-closed').forEach(function (li) { li.classList.remove('is-closed'); });
  });
  document.addEventListener('click', function (e) {                // tap outside closes the menu
    if (!e.target.closest('.site-header')) {
      toggleNav(false);
      $$('.has-sub').forEach(function (li) { li.classList.remove('sub-open'); });
    }
  });
  window.addEventListener('pageshow', function (e) {               // back/forward cache restore only
    if (!e.persisted) return;
    toggleNav(false);
    $$('.has-sub').forEach(function (li) { li.classList.remove('sub-open'); li.classList.add('is-closed'); });
  });

  /* ---------- Services: filter + view all ---------- */
  var grid = $('.js-services-grid');
  var viewAllBtn = $('.js-view-all');
  var showingAll = false;

  function applyFilter(cat) {
    if (!grid) return;
    $$('.chip[data-filter]').forEach(function (c) {
      var on = c.dataset.filter === cat;
      c.classList.toggle('is-active', on);
      c.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    $$('.svc', grid).forEach(function (el) {
      el.classList.toggle('is-filtered-out', cat !== 'all' && el.dataset.cat !== cat);
      // a specific category always shows every item in it
      if (cat !== 'all') el.classList.add('is-shown');
      else el.classList.toggle('is-shown', showingAll);
    });
    if (viewAllBtn) viewAllBtn.parentElement.hidden = cat !== 'all' || !$$('.svc.is-extra', grid).length;
  }
  function toggleViewAll() {
    if (!grid || !viewAllBtn) return;
    showingAll = !showingAll;
    $$('.svc.is-extra', grid).forEach(function (el) { el.classList.toggle('is-shown', showingAll); });
    viewAllBtn.textContent = showingAll ? 'Show Less' : 'View All';
    viewAllBtn.setAttribute('aria-expanded', showingAll ? 'true' : 'false');
    if (!showingAll) grid.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  /* ---------- Service types (Honey / Rica / Chocolate …) ---------- */
  function setVariant(card, id) {
    var opt = catalog[id];
    if (!opt) return;
    card.dataset.id = id;
    card.dataset.name = opt.name;
    card.dataset.price = opt.price;
    var sel = $('.js-variant', card);
    if (sel && sel.value !== id) sel.value = id;
    var price = $('.svc-price', card);
    if (price) price.textContent = rupee(opt.price);
  }
  document.addEventListener('change', function (e) {
    var sel = e.target.closest && e.target.closest('.js-variant');
    if (!sel) return;
    var card = sel.closest('.svc');
    if (!card) return;
    var oldId = card.dataset.id, newId = sel.value;
    setVariant(card, newId);
    // Already in the booking? Swap the type instead of keeping the old one
    if (oldId !== newId && isSelected(oldId)) {
      var i = selected.indexOf(oldId);
      if (isSelected(newId)) selected.splice(i, 1); else selected[i] = newId;
      commit();
      toast('Changed to ' + catalog[newId].name);
    } else render();
  });
  // Show the type the customer already picked (e.g. after moving to another page)
  $$('.svc .js-variant').forEach(function (sel) {
    var card = sel.closest('.svc');
    var chosen = $$('option', sel).map(function (o) { return o.value; }).filter(isSelected)[0];
    if (chosen && card) setVariant(card, chosen);
  });

  /* ---------- Service menu: search + category filter ---------- */
  (function initMenus() {
    function norm(s) {
      return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
    }
    var SYN = { mehendi: 'mehndi', mehandi: 'mehndi', menhdi: 'mehndi', heena: 'henna', aibrow: 'eyebrow', eyebrows: 'eyebrow',
      colour: 'colo', color: 'colo', haircut: 'hair cut', brazillian: 'brazilian', choco: 'chocolate', sari: 'saree',
      pedicur: 'pedicure', manicur: 'manicure', facials: 'facial', makup: 'makeup' };
    function tokens(q) {
      return norm(q).split(' ').filter(Boolean).map(function (t) { return SYN[t] || t; });
    }
    $$('.js-menu').forEach(function (menu) {
      var input = $('.js-menu-search', menu);
      var status = $('.js-menu-status', menu);
      var empty = $('.js-menu-empty', menu);
      var items = $$('.menu-item', menu).map(function (el) {
        var h = norm(el.dataset.search || el.dataset.name);
        return { el: el, hay: h, compact: h.replace(/ /g, '') };
      });
      var filter = 'all';

      function matches(it, toks) {
        return toks.every(function (t) {
          var tc = t.replace(/ /g, '');
          if (it.compact.indexOf(tc) !== -1) return true;
          return tc.length > 4 && /s$/.test(tc) && it.compact.indexOf(tc.slice(0, -1)) !== -1;
        });
      }
      function apply() {
        var q = input ? input.value : '';
        var toks = tokens(q);
        var shown = 0;
        items.forEach(function (it) {
          var ok = (filter === 'all' || it.el.dataset.cat === filter) && (!toks.length || matches(it, toks));
          it.el.hidden = !ok;
          if (ok) shown++;
        });
        $$('.menu-group', menu).forEach(function (g) {
          var n = $$('.menu-item', g).filter(function (el) { return !el.hidden; }).length;
          g.hidden = n === 0;
          var c = $('.js-group-count', g); if (c) c.textContent = n;
          if (toks.length && n) g.open = true;
        });
        $$('.menu-cat', menu).forEach(function (c) {
          c.hidden = !$$('.menu-group', c).some(function (g) { return !g.hidden; });
        });
        // Searching for a type (e.g. "chocolate") shows that type on matching rows
        if (toks.length) items.forEach(function (it) {
          var sel = !it.el.hidden && $('.js-variant', it.el);
          if (!sel || isSelected(it.el.dataset.id)) return;
          var hit = $$('option', sel).filter(function (o) {
            var lab = norm(o.textContent.split('·')[0]).replace(/ /g, '');
            return toks.some(function (t) { t = t.replace(/ /g, ''); return t.length > 2 && (lab.indexOf(t) === 0 || t.indexOf(lab) === 0); });
          })[0];
          if (hit && hit.value !== it.el.dataset.id) setVariant(it.el, hit.value);
        });
        if (toks.length) render();
        if (empty) { empty.hidden = shown > 0; var qs = $('.js-menu-q', empty); if (qs) qs.textContent = q.trim(); }
        if (status) status.textContent = toks.length ? shown + (shown === 1 ? ' service' : ' services') + ' found' : '';
      }
      function setFilter(cat) {
        filter = cat;
        $$('[data-menu-filter]', menu).forEach(function (c) {
          var on = c.dataset.menuFilter === cat;
          c.classList.toggle('is-active', on);
          c.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
      }
      menu.addEventListener('click', function (e) {
        var chip = e.target.closest('[data-menu-filter]');
        if (!chip) return;
        setFilter(chip.dataset.menuFilter);
        if (input && input.value) input.value = '';
        apply();
        scrollToMenu(false);
      });
      function scrollToMenu(always) {
        var top = menu.getBoundingClientRect().top + window.pageYOffset - (document.querySelector('.site-header') || { offsetHeight: 0 }).offsetHeight - 8;
        if (always || window.pageYOffset > top) window.scrollTo({ top: top, behavior: always ? 'auto' : 'smooth' });
      }
      if (input) {
        input.addEventListener('input', function () { if (input.value && filter !== 'all') setFilter('all'); apply(); });
        input.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); input.blur(); } });
        var q = new URLSearchParams(window.location.search).get('q');
        if (q) { input.value = q; }
      }
      // A link like services/#cat-waxing opens that category
      var m = /^#cat-([\w-]+)$/.exec(window.location.hash);
      if (m && $('[data-menu-filter="' + m[1] + '"]', menu)) {
        setFilter(m[1]);
        // land at the top of the menu, not under the sticky search bar
        window.addEventListener('load', function () { setTimeout(function () { scrollToMenu(true); }, 0); });
      }
      apply();
    });
  })();

  /* ---------- Mobile nav ---------- */
  function toggleNav(force) {
    var nav = $('#main-nav'), btn = $('.js-nav-toggle');
    var open = typeof force === 'boolean' ? force : !nav.classList.contains('is-open');
    nav.classList.toggle('is-open', open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  /* ---------- Hero slider ---------- */
  (function initHero() {
    var track = $('.js-hero-track');
    if (!track) return;
    var slides = $$('.hero-slide', track);
    var dotsWrap = $('.js-hero-dots');
    var current = 0, timer;
    slides.forEach(function (_, i) {
      var b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('aria-label', 'Go to slide ' + (i + 1));
      b.addEventListener('click', function () { go(i); restart(); });
      dotsWrap.appendChild(b);
    });
    var dots = $$('button', dotsWrap);
    function mark(i) {
      current = i;
      dots.forEach(function (d, j) { d.setAttribute('aria-current', j === i ? 'true' : 'false'); });
    }
    function go(i) {
      i = (i + slides.length) % slides.length;
      track.scrollTo({ left: i * track.clientWidth, behavior: 'smooth' });
      mark(i);
    }
    track.addEventListener('scroll', function () {
      var i = Math.round(track.scrollLeft / track.clientWidth);
      if (i !== current) mark(i);
    }, { passive: true });
    $('.js-hero-prev').addEventListener('click', function () { go(current - 1); restart(); });
    $('.js-hero-next').addEventListener('click', function () { go(current + 1); restart(); });
    var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    function restart() {
      clearInterval(timer);
      if (!reduce) timer = setInterval(function () { go(current + 1); }, 5000);
    }
    var hero = $('.hero');
    hero.addEventListener('mouseenter', function () { clearInterval(timer); });
    hero.addEventListener('mouseleave', restart);
    hero.addEventListener('focusin', function () { clearInterval(timer); });
    mark(0); restart();
  })();

  /* ---------- Category carousel arrows ---------- */
  (function initCats() {
    var track = $('.js-cat-track');
    if (!track) return;
    function step(dir) { track.scrollBy({ left: dir * (track.clientWidth * 0.75), behavior: 'smooth' }); }
    $('.js-cat-prev').addEventListener('click', function () { step(-1); });
    $('.js-cat-next').addEventListener('click', function () { step(1); });
  })();

  /* ---------- Article photos: tap to enlarge ---------- */
  (function initZoom() {
    var box;
    document.addEventListener('click', function (e) {
      var link = e.target.closest && e.target.closest('.js-zoom');
      if (!link || typeof HTMLDialogElement !== 'function') return;   // old browsers just open the photo
      e.preventDefault();
      var img = link.querySelector('img');
      if (!box) {
        box = document.createElement('dialog');
        box.className = 'lightbox';
        box.innerHTML = '<button type="button" aria-label="Close photo">×</button><img alt=""><p></p>';
        box.addEventListener('click', function () { box.close(); });
        document.body.appendChild(box);
      }
      var cap = link.parentNode.querySelector('figcaption');
      box.querySelector('img').src = link.getAttribute('href');
      box.querySelector('img').alt = img ? img.alt : '';
      box.querySelector('p').textContent = cap ? cap.textContent : (img ? img.alt : '');
      box.showModal();
      track('photo_zoom');
    });
  })();

  /* ---------- Init ---------- */
  $$('.js-year').forEach(function (el) { el.textContent = new Date().getFullYear(); });
  render();
  if (grid) applyFilter('all');
})();

/* Offer filter chips on the offers page */
(function () {
  var chips = document.querySelectorAll('[data-offer-filter]');
  if (!chips.length) return;
  Array.prototype.forEach.call(chips, function (chip) {
    chip.addEventListener('click', function () {
      var g = chip.getAttribute('data-offer-filter');
      Array.prototype.forEach.call(chips, function (c) {
        var on = c === chip;
        c.classList.toggle('is-active', on);
        c.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      Array.prototype.forEach.call(document.querySelectorAll('.offer-group'), function (el) {
        el.hidden = g !== 'all' && el.getAttribute('data-group') !== g;
      });
    });
  });
})();

/* Home page combo offers: on phones the cards sit in a swipe row; move it
   to the next card every few seconds. Stops for good once the visitor
   touches or swipes the row, or opens a card, and only runs while the row is on screen. */
(function () {
  var row = document.querySelector('.section-offers .offer-grid');
  if (!row || !('IntersectionObserver' in window)) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var DELAY = 3500, timer = null, visible = false, stopped = false;

  function cards() { return row.querySelectorAll('.offer-card'); }
  function scrollable() { return row.scrollWidth > row.clientWidth + 4; }
  function next() {
    if (stopped || !visible || document.hidden || !scrollable()) return;
    var list = cards(), box = row.getBoundingClientRect(), mid = box.left + box.width / 2, cur = 0, best = Infinity;
    for (var i = 0; i < list.length; i++) {             // the card nearest the middle is the one showing
      var r = list[i].getBoundingClientRect(), d = Math.abs(r.left + r.width / 2 - mid);
      if (d < best) { best = d; cur = i; }
    }
    var nxt = list[(cur + 1) % list.length].getBoundingClientRect();
    var target = cur + 1 >= list.length ? 0 : row.scrollLeft + (nxt.left + nxt.width / 2) - mid;   // centre the next card, or go back to the first
    row.scrollTo({ left: target, behavior: 'smooth' });
  }
  function start() { if (!timer && !stopped) timer = setInterval(next, DELAY); }
  function stop() { stopped = true; clearInterval(timer); timer = null; }

  ['touchstart', 'pointerdown', 'wheel', 'focusin'].forEach(function (ev) {
    row.addEventListener(ev, stop, { passive: true });
  });
  row.addEventListener('toggle', stop, true);   // a "What's included" panel was opened

  new IntersectionObserver(function (entries) {
    visible = entries[0].isIntersecting;
    if (visible) start(); else { clearInterval(timer); timer = null; }
  }, { threshold: 0.5 }).observe(row);
})();
