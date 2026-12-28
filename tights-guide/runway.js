/* Wardrobe filters, photo viewer and references. No remote scripts or session tracking. */
(() => {
  'use strict';
  const wardrobe = document.getElementById('wardrobe');
  const viewer = document.getElementById('rw-viewer');
  if (!wardrobe || !viewer) return;
  const one = (s, root = document) => root.querySelector(s);
  const list = (s, root = document) => [...root.querySelectorAll(s)];
  const pressed = (button, active) => button.setAttribute('aria-pressed', String(active));

  // All panels are readable if JavaScript or dialog support is unavailable.
  for (const group of list('.rw-workshop,.rw-glow,#new-models')) {
    const tools = one('.rw-switch', group);
    const panels = list('[data-sample]', group);
    const flip = next => {
      for (const button of list('[data-light]', group)) pressed(button, button === next);
      for (const panel of panels) panel.hidden = panel.dataset.sample !== next.dataset.light;
    };
    for (const button of list('[data-light]', group)) button.addEventListener('click', () => flip(button));
    tools.hidden = false;
    flip(one('[data-light]', group));
  }
  const cards = list('[data-set]', wardrobe);
  const fields = list('[data-field]', wardrobe);
  const status = one('.rw-total [role=status]', wardrobe);
  const more = one('.rw-more', wardrobe);
  const empty = one('.rw-empty', wardrobe);
  const reset = one('[data-clear]', wardrobe);
  const glow = one('[data-glow]', wardrobe);
  const collection = one('[data-collection]', wardrobe);
  const surprise = one('[data-random]', wardrobe);
  const key = 'tonko-runway-v1';
  function readSaved() {
    try {
      const data = JSON.parse(localStorage.getItem(key) || '[]');
      return new Set(Array.isArray(data) ? data.filter(s => typeof s === 'string' && /^[a-z0-9-]{1,80}$/.test(s)) : []);
    } catch { return new Set(); }
  }
  let saved = readSaved();
  let selected = {}, visible = [], limit = 8;
  let chosen = null, origin, locked, related = [];
  const values = node => list('[data-choice]', node).map(button => button.dataset.choice);
  function readParams() {
    const params = new URLSearchParams(location.search);
    selected = {glow:params.get('glow') === '1', saved:params.get('picks') === '1'};
    for (const group of fields) {
      const name = group.dataset.field;
      const value = params.get(name) || (name === 'for' ? params.get('group') : null);
      selected[name] = values(group).includes(value) ? value : 'all';
    }
    limit = 8;
    return params;
  }
  function updateURL() {
    const url = new URL(location.href);
    for (const name of ['look','group','set','for','scene','piece','picks','glow']) url.searchParams.delete(name);
    for (const {dataset:{field}} of fields) {
      if (selected[field] !== 'all') url.searchParams.set(field,selected[field]);
    }
    if (selected.glow) url.searchParams.set('glow','1');
    if (selected.saved) url.searchParams.set('picks','1');
    url.hash = 'wardrobe';
    history.replaceState(null,'',url);
  }
  function matches(card) {
    if (selected.saved && !saved.has(card.dataset.set)) return false;
    const pieces = card.dataset.piece.split(' ');
    if (selected.glow && !pieces.includes('shine')) return false;
    return fields.every(group => {
      const field = group.dataset.field;
      return selected[field] === 'all' || card.dataset[field].split(' ').includes(selected[field]);
    });
  }
  function render(update = true, focusFirst = -1) {
    visible = cards.filter(matches);
    const shown = visible.slice(0,limit);
    for (const card of cards) card.hidden = !shown.includes(card);
    for (const group of fields) {
      for (const button of list('[data-choice]',group)) pressed(button, selected[group.dataset.field] === button.dataset.choice);
    }
    const savedCount = cards.filter(c => saved.has(c.dataset.set)).length;
    one('span',collection).textContent = savedCount;
    pressed(glow, selected.glow);
    pressed(collection, selected.saved);
    surprise.disabled = !visible.length;
    more.hidden = limit >= visible.length;
    more.textContent = 'Показать ещё · ' + Math.min(8, Math.max(0, visible.length-limit));
    empty.hidden = visible.length !== 0;
    empty.textContent = selected.saved && !savedCount
      ? 'Откройте образ и нажмите «Сохранить образ». Здесь соберутся ваши варианты на этом устройстве.'
      : 'Такого сочетания пока нет. Снимите один фильтр или посмотрите все образы.';
    status.textContent = 'Показано ' + shown.length + ' из ' + visible.length + (selected.saved ? ' · Сохранённые в этом разделе' : '');
    reset.hidden = visible.length === cards.length && !selected.saved && !selected.glow && fields.every(g => selected[g.dataset.field] === 'all');
    if (focusFirst >= 0 && shown[focusFirst]) one('.rw-picture',shown[focusFirst]).focus();
    if (update) updateURL();
  }
  function filter() {
    limit = 8;
    render();
  }
  for (const group of fields) {
    for (const button of list('[data-choice]',group)) button.addEventListener('click', () => {
      const name = group.dataset.field;
      selected[name] = selected[name] === button.dataset.choice ? 'all' : button.dataset.choice;
      filter();
    });
  }
  function clear() {
    for (const group of fields) selected[group.dataset.field]='all';
    selected.saved = false;
    selected.glow = false;
  }
  reset.addEventListener('click', () => { clear(); filter(); one('[data-choice]',wardrobe).focus({preventScroll:true}); });
  collection.addEventListener('click', () => { selected.saved = !selected.saved; filter(); });
  glow.addEventListener('click', () => { selected.glow = !selected.glow; filter(); });
  more.addEventListener('click', event => {
    const old = limit;
    limit += 8;
    render(false, event.detail === 0 ? old : -1);
  });
  for (const item of list('.rw-extra,.rw-total,.rw-filters', wardrobe)) item.hidden = false;
  const canOpen = typeof viewer.showModal === 'function';
  const image = one('.rw-zoom img',viewer);
  const stage = one('.rw-zoom',viewer);
  const caption = one('#rw-caption',viewer);
  const zoom = one('[data-magnify]',viewer);
  const keep = one('[data-keep]',viewer);
  const feedback = one('.rw-action-note',viewer);
  const position = one('.rw-view-arrows span',viewer);
  const arrows = one('.rw-view-arrows',viewer);
  const notes = one('.rw-notes',viewer);
  const copy = one('.rw-view-copy',viewer);
  const scroll = one('.rw-scroll',viewer);
  let zoomed = false;
  function scale(value, event) {
    zoomed = value;
    const r = image.getBoundingClientRect();
    const x = event?.detail ? (event.clientX - r.left) / r.width : .5;
    const y = event?.detail ? (event.clientY - r.top) / r.height : .5;
    stage.classList.toggle('is-large', value);
    pressed(zoom, value);
    zoom.textContent = value ? '−' : '＋';
    zoom.setAttribute('aria-label',value ? 'Уменьшить фотографию' : 'Увеличить фотографию');
    stage.scrollLeft = value ? stage.scrollWidth*x - stage.clientWidth/2 : 0;
    stage.scrollTop = value ? stage.scrollHeight*y - stage.clientHeight/2 : 0;
  }
  function open(source) {
    if (!viewer.open) {
      origin = source;
      locked = document.documentElement.style.overflow;
      document.documentElement.style.overflow = 'hidden';
      viewer.showModal();
    }
    scroll.scrollTop = 0;
    notes.scrollTop = 0;
    feedback.replaceChildren();
    scale(false);
  }
  function mark() {
    const on = chosen && saved.has(chosen.dataset.set);
    pressed(keep, !!on);
    keep.textContent = on ? 'Сохранено ✓' : 'Сохранить образ';
  }
  function renderCard(card, source) {
    chosen = card;
    const picture = one('.rw-picture',card);
    const name = one('h3',card).textContent;
    caption.textContent = name;
    image.alt = one('img',picture).alt;
    image.src = picture.href;
    viewer.classList.remove('rw-single');
    notes.hidden = false;
    arrows.hidden = related.length < 2;
    position.textContent = (related.indexOf(card)+1)+' / '+related.length;
    copy.replaceChildren(one('.rw-detail',card).cloneNode(true));
    const angles = one('.rw-angles',copy);
    if (angles) {
      const main = document.createElement('a');
      main.href = picture.href;
      main.dataset.angle = '';
      main.textContent = 'Ракурс 1';
      main.setAttribute('aria-current','true');
      angles.prepend(main);
      for (const a of list('[data-angle]',angles)) a.addEventListener('click', event => {
        event.preventDefault();
        for (const el of angles.children) el.removeAttribute('aria-current');
        a.setAttribute('aria-current','true');
        image.src = a.href;
        image.alt = name + ', ' + a.textContent;
        scale(false);
        scroll.scrollTop = 0;
      });
    }
    mark();
    open(source);
  }

  function openCard(card, source) {
    related = visible.includes(card) ? visible.slice() : [card];
    renderCard(card, source);
  }
  if (canOpen) {
    for (const card of cards) {
      const details = one('details',card);
      const title = one('h3',card).textContent;
      const action = document.createElement('button');
      action.className = 'rw-text';
      action.type = 'button';
      action.textContent = 'Разобрать образ';
      action.setAttribute('aria-label','Разобрать образ «'+title+'»');
      details.hidden = true;
      card.append(action);
      for (const link of [action,one('.rw-picture',card)]) link.addEventListener('click',event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        openCard(card,link);
      });
    }
    for (const source of list('[data-full-frame]')) source.addEventListener('click',event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      chosen = null;
      related = [];
      viewer.classList.add('rw-single');
      notes.hidden = arrows.hidden = true;
      caption.textContent = image.alt = one('img',source).alt;
      image.src = source.href;
      open(source);
    });
  }
  surprise.hidden = !canOpen;
  collection.hidden = !canOpen;
  surprise.addEventListener('click',() => {
    if (!visible.length) return;
    openCard(visible[Math.floor(Math.random()*visible.length)],surprise);
  });
  stage.addEventListener('click',event => { if (event.target === image) scale(!zoomed,event); });
  zoom.addEventListener('click', () => { scale(!zoomed); if (zoomed) stage.focus({preventScroll:true}); });
  function hop(delta) {
    if (!chosen || related.length < 2) return;
    renderCard(related[(related.indexOf(chosen)+delta+related.length)%related.length]);
  }
  for (const button of list('[data-hop]',viewer)) button.addEventListener('click', () => hop(Number(button.dataset.hop)));
  viewer.addEventListener('keydown', event => {
    if (zoomed || event.altKey || event.ctrlKey || event.metaKey || event.target.matches('input')) return;
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      hop(event.key === 'ArrowLeft' ? -1 : 1);
    }
  });
  one('[data-dismiss]',viewer).addEventListener('click', () => viewer.close());
  viewer.addEventListener('click',event => { if (event.target === viewer) viewer.close(); });
  viewer.addEventListener('close', () => {
    document.documentElement.style.overflow = locked || '';
    const params = new URL(location.href);
    if (params.searchParams.has('set')) {
      params.searchParams.delete('set');
      history.replaceState(null,'',params);
    }
    if (origin?.getClientRects().length) origin.focus({preventScroll:true});
    else if (chosen) one('[data-choice]',wardrobe).focus({preventScroll:true});
    image.removeAttribute('src');
    chosen = null;
  });
  keep.addEventListener('click',() => {
    if (!chosen) return;
    const id = chosen.dataset.set, next = new Set(saved);
    next.has(id) ? next.delete(id) : next.add(id);
    try {
      localStorage.setItem(key,JSON.stringify([...next]));
      saved = next;
      mark();
      feedback.textContent = next.has(id) ? 'В «Моих образах» в этом браузере.' : 'Убрано из моих образов.';
      render(false);
    } catch { feedback.textContent = 'Браузер запретил сохранение. Скопируйте ссылку на образ.'; }
  });
  one('[data-url]',viewer).addEventListener('click', async () => {
    if (!chosen) return;
    const link = new URL(location.pathname, location.href);
    link.searchParams.set('set',chosen.dataset.set);
    link.hash = 'wardrobe';
    try {
      await navigator.clipboard.writeText(link.href);
      feedback.textContent = 'Ссылка скопирована.';
    } catch {
      const input = document.createElement('input');
      input.readOnly = true;
      input.value = link.href;
      input.setAttribute('aria-label','Ссылка на образ');
      feedback.replaceChildren(input);
      input.select();
    }
  });
  function init() {
    const params = readParams();
    const card = cards.find(c => c.dataset.set === params.get('set'));
    if (card && !matches(card)) clear();
    if (card) limit = Math.ceil((cards.filter(matches).indexOf(card)+1)/8)*8;
    render(false);
    if (card && canOpen) openCard(card,one('.rw-picture',card));
    // Preserve deep links from the existing illustrated slideshow and search.
    if (!card && !location.hash && (params.has('look') || params.get('group') === 'duo') && one('.looks-book')) {
      one('.looks-book').scrollIntoView({block:'start',behavior:'instant'});
    }
  }
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) { saved = readSaved(); render(false); mark(); }
  });
  window.addEventListener('popstate', () => { if (viewer.open) viewer.close(); init(); });
  init();
})();
