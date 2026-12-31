// The complete edition is readable without JavaScript. Enhance its existing links and table.
(() => {
  'use strict';
  const root = document.querySelector('[data-reader="underwear"] .uw');
  if (!root) return;
  const one = (selector, node = root) => node.querySelector(selector);
  const all = (selector, node = root) => [...node.querySelectorAll(selector)];
  const cards = all('.uw-card');
  const products = new Map(cards.map(card => [card.id, card]));
  const photos = new Map(cards.map(card => [card.id, all('.uw-angles a', card).map(link => ({
    src: link.getAttribute('href'),
    thumb: link.dataset.thumb,
    alt: card.id + ' · ' + link.dataset.alt,
    source: link.dataset.source,
  }))]));

  function setPhoto(node, code, index) {
    const shot = photos.get(code)[index];
    const link = one('.uw-photo', node);
    const img = one('img', link);
    link.href = shot.src;
    link.dataset.index = index;
    link.setAttribute('aria-label', 'Увеличить фото. ' + shot.alt);
    img.alt = shot.alt;
    if (img.getAttribute('src') !== shot.thumb) img.src = shot.thumb;
  }

  function press(group, value) {
    all('button', group).forEach(b => b.setAttribute('aria-pressed', String(b.value === value)));
  }

  const filters = all('[data-filter]');
  const reset = one('#uw-reset');
  const more = one('.uw-more');
  const toggle = one('button', more);
  const empty = one('#uw-empty');
  const topics = one('#uw-topics');
  const sides = one('#uw-side');
  const duos = all('[data-duo]');
  const firstBatch = 6;
  let expanded = false;
  let view = '0';

  function accepts(card, selection) {
    return Object.entries(selection).every(([key, value]) => !value || card.dataset[key] === value ||
      (key === 'line' && card.dataset.line === 'unisex'));
  }

  function comparison(topic) {
    press(topics, topic);
    press(sides, view);
    for (const item of duos) {
      item.hidden = item.dataset.duo !== topic;
      if (!item.hidden) {
        all('figure', item).forEach(node => setPhoto(node, node.dataset.model, Number(view)));
      }
    }
  }

  function render() {
    const url = new URL(location.href);
    const target = products.get(url.hash.slice(1));
    const selection = {};
    for (const el of filters) {
      const key = el.dataset.filter;
      const value = url.searchParams.get(key);
      selection[key] = all('button,option', el).some(v => v.value === value) ? value : '';
    }
    // A reference in the article or comparison must also work from a filtered result.
    if (target && !accepts(target, selection)) {
      for (const key of Object.keys(selection)) {
        selection[key] = '';
        url.searchParams.delete(key);
      }
      history.replaceState(history.state, '', url);
    }
    for (const el of filters) {
      const value = selection[el.dataset.filter];
      if (el.matches('select')) el.value = value;
      else press(el, value);
    }
    const filtered = Object.values(selection).some(Boolean);
    const matches = cards.filter(card => accepts(card, selection));
    const canFold = !filtered && matches.length > firstBatch;
    if (target && matches.indexOf(target) >= firstBatch) expanded = true;
    const shown = canFold && !expanded ? matches.slice(0, firstBatch) : matches;
    cards.forEach(card => { card.hidden = !shown.includes(card); });
    one('#uw-count').textContent = canFold && !expanded
      ? 'Показано ' + shown.length + ' из ' + matches.length
      : 'Найдено · ' + matches.length;
    more.hidden = !canFold;
    toggle.setAttribute('aria-expanded', String(expanded));
    if (canFold) toggle.textContent = expanded ? 'Свернуть подборку ↑' : 'Показать ещё · ' + (matches.length - firstBatch);
    empty.hidden = matches.length !== 0;
    reset.disabled = !filtered;
    const topic = url.searchParams.get('duo');
    comparison(duos.some(d => d.dataset.duo === topic) ? topic : duos[0].dataset.duo);
    return target;
  }

  function change(key, value) {
    const url = new URL(location.href);
    if (key) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    } else {
      filters.forEach(el => url.searchParams.delete(el.dataset.filter));
    }
    url.hash = key === 'duo' ? 'compare' : 'models';
    if (url.href !== location.href) history.pushState(null, '', url);
    if (key !== 'duo') expanded = false;
    render();
  }

  function follow() {
    const target = render();
    if (target) {
      target.focus({preventScroll: true});
      target.scrollIntoView({block: 'start', behavior: 'instant'});
    }
  }

  root.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const el = event.target.closest('button, a');
    if (!el) return;
    if (el.matches('.uw-angles a')) {
      event.preventDefault();
      const card = el.closest('.uw-card');
      const angles = all('.uw-angles a', card);
      for (const a of angles) a.removeAttribute('aria-current');
      el.setAttribute('aria-current', 'true');
      setPhoto(card, card.id, angles.indexOf(el));
    } else if (el.matches('.uw-card .uw-photo, [data-model] .uw-photo') && window.TK?.open) {
      event.preventDefault();
      const code = el.closest('[data-model]')?.dataset.model || el.closest('.uw-card').id;
      window.TK.open(photos.get(code), Number(el.dataset.index || 0), el);
    } else if (el.matches('[data-filter] button')) {
      change(el.parentElement.dataset.filter, el.value);
    } else if (el === reset || empty.contains(el)) {
      change();
      one('[data-filter] button').focus();
    } else if (el === toggle) {
      expanded = !expanded;
      render();
      const first = expanded ? one('.uw-photo', cards[firstBatch]) : one('[data-filter] button');
      first.focus({preventScroll: true});
      (expanded ? cards[firstBatch] : one('#models')).scrollIntoView({block:'start'});
    } else if (topics.contains(el)) {
      change('duo', el.value);
    } else if (sides.contains(el)) {
      view = el.value;
      comparison(one('[aria-pressed="true"]', topics).value);
    }
  });
  for (const el of all('select[data-filter]')) {
    el.addEventListener('change', () => change(el.dataset.filter, el.value));
  }
  window.addEventListener('popstate', follow);
  window.addEventListener('hashchange', follow);
  window.addEventListener('pageshow', render);
  reset.hidden = false;
  one('.uw-filters').hidden = false;
  one('.uw-toolbar').hidden = false;

  // Look up the exact inclusive intervals in the printed WF1827 table, in memory only.
  const hips = one('#uw-hips');
  const output = one('#uw-result');
  const rows = all('.uw-chart tbody tr');
  function lookup() {
    const raw = hips.value.trim().replace(',', '.');
    const cm = /^\d{1,3}(?:\.\d{1,2})?$/.test(raw) ? Number(raw) : NaN;
    const valid = Number.isFinite(cm) && cm > 0;
    const sizes = [];
    for (const row of rows) {
      const fits = valid && cm >= Number(row.dataset.from) && cm <= Number(row.dataset.to);
      row.classList.toggle('is-fit', fits);
      if (fits) sizes.push(one('th', row).textContent);
    }
    hips.setAttribute('aria-invalid', String(Boolean(raw) && !valid));
    if (!raw) output.textContent = '';
    else if (!valid) output.textContent = 'Введите обхват в сантиметрах, например 94 или 94,5.';
    else if (!sizes.length) output.textContent = 'Для этой мерки у WF1827 нет указанного размера. Сверьтесь с таблицей другого фасона.';
    else output.textContent = 'По таблице WF1827 — ' + sizes.join(' и ') +
      (sizes.length > 1 ? '. Оба размера входят в диапазон. Сверьте талию.' : '. Проверьте также обхват талии.');
  }
  hips.addEventListener('input', lookup);
  one('#uw-clear').addEventListener('click', () => {
    hips.value = '';
    lookup();
    hips.focus();
  });
  one('.uw-measure').hidden = false;
  lookup();
  follow();
})();
