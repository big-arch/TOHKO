/* One small record per pair. Photos stay in the diary, never in a shared URL. */
(function (root) {
  'use strict';
  const PAIR = 'tonko-pair.v1.';
  const DIARY = 'tonko-five-wears.v1.';
  const validId = value => typeof value === 'string' && /^[a-f0-9]{32}$/.test(value);
  const prefix = id => id === null ? DIARY : validId(id) ? DIARY + id + '.' : null;
  const number = new Intl.NumberFormat('ru-RU', {maximumFractionDigits: 2});
  const details = pair => [pair.size && 'размер ' + pair.size, pair.color, pair.price && number.format(pair.price) + ' ₽'].filter(Boolean).join(' · ');
  const diaryUrl = id => 'five-wears.html?pair=' + id + '#wear-diary';
  function get(store, id) {
    if (!validId(id)) return null;
    const text = store.getItem(PAIR + id);
    if (!text) return null;
    let pair;
    try { pair = JSON.parse(text); } catch { return null; }
    return pair && pair.id === id && typeof pair.title === 'string' && pair.title.trim() ? pair : null;
  }
  function list(store) {
    const pairs = [];
    for (let i = 0; i < store.length; i++) {
      const key = store.key(i);
      if (!key?.startsWith(PAIR)) continue;
      const pair = get(store, key.slice(PAIR.length));
      if (pair) pairs.push(pair);
    }
    return pairs.sort((a,b) => b.created - a.created);
  }
  function summary(store, id) {
    if (!validId(id)) throw Error('Неверный номер пары');
    const read = key => (store.getItem(prefix(id) + key) || '').trim();
    let days = 0, draft = false;
    for (let i = 1; i <= 10; i++) {
      const date = read('date-' + i), note = read('note-' + i);
      if (date && note) days++;
      else if (date || note || read('wash-' + i) || read('shoes-' + i)) draft = true;
    }
    return {days, draft, verdict: read('verdict')};
  }
  function remove(store, id) {
    if (!validId(id)) return;
    const keys = [];
    for (let i = 0; i < store.length; i++) {
      const key = store.key(i);
      if (key?.startsWith(prefix(id))) keys.push(key);
    }
    keys.forEach(key => store.removeItem(key));
    store.removeItem(PAIR + id);
  }

  const api = {get, list, summary, remove, prefix, details, key:id=>validId(id)?PAIR+id:null};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (!root) return;
  root.TonkoPairs = api;
  const $ = id => document.getElementById(id);
  const shelf = $('pairs-list');
  const errorText = 'Браузер не даёт сохранить пару. Проверьте свободное место и разрешение на хранение данных.';
  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  function link(text, href) {
    const node = el('a', text);
    node.href = href;
    return node;
  }
  function editor(host, current, done) {
    const form = el('form', '', 'pair-form');
    form.autocomplete = 'off';
    form.innerHTML = '<label class="pair-wide">Модель<input name="title" maxlength="140" required placeholder="Марка и название"></label>' +
      '<label>Размер<input name="size" maxlength="24" placeholder="M"></label>' +
      '<label>Цвет<input name="color" maxlength="48" placeholder="Чернильный"></label>' +
      '<label class="pair-wide">За сколько купили, ₽<input name="price" type="number" inputmode="decimal" min="0.01" max="99999999" step="0.01" placeholder="По желанию"></label>' +
      '<label>Дата покупки<input name="bought" type="date"></label><label class="pair-wide"><span><input name="rare" type="checkbox" style="width:auto;min-height:0;display:inline"> Редкий экземпляр в моей коллекции</span></label>' +
      '<button type="submit" class="pair-primary pair-wide">Сохранить пару</button><p class="pair-wide" role="status"></p>';
    const field = name => form.elements.namedItem(name);
    field('bought').max = new Date().toLocaleDateString('sv-SE');
    for (const name of ['title','size','color','price','bought']) field(name).value = current[name] || '';
    field('rare').checked = current.rare === true;
    field('title').readOnly = Boolean(current.product);
    field('title').addEventListener('input', () => field('title').setCustomValidity(''));
    form.addEventListener('submit', event => {
      event.preventDefault();
      const title = field('title').value.trim();
      if (!title) {
        field('title').setCustomValidity('Напишите название модели.');
        form.reportValidity(); return;
      }
      const status = form.querySelector('[role=status]');
      let pair;
      try {
        if (current.id && !get(localStorage, current.id)) {
          status.textContent = 'Эта пара уже удалена в другой вкладке.'; return;
        }
        const id = current.id || Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2,'0')).join('');
        pair = {id, created:current.created || Date.now(), title, size:field('size').value.trim(),
          color:field('color').value.trim(), price:field('price').valueAsNumber || null,
          bought:field('bought').value, rare:field('rare').checked,
          product:current.product, thumbnail:current.thumbnail};
        localStorage.setItem(PAIR + id, JSON.stringify(pair));
      } catch { status.textContent = errorText; return; }
      done(pair);
    });
    host.replaceChildren(form);
    return field('title');
  }
  api.product = (host, item) => {
    host.replaceChildren();
    host.hidden = !['колготки','чулки'].includes(item.productKind);
    if (host.hidden) return;
    const panel = el('details');
    const trigger = el('summary', 'Добавить в «Мои пары»');
    const content = el('div');
    panel.append(trigger, content);
    host.append(panel);
    const current = {title:item.title, product:item.id, thumbnail:item.thumbnail || item.image};
    function start() {
      editor(content, current, pair => {
        const diary = link('Записать первую носку →', diaryUrl(pair.id));
        const actions = el('div', '', 'pair-links');
        const again = el('button', 'Добавить ещё один вариант');
        again.type = 'button';
        again.onclick = () => { start(); content.querySelector('[name=size]').focus(); };
        actions.append(diary,link('Мои пары →','wardrobe.html#pairs'),again);
        content.replaceChildren(el('p', ['Пара сохранена', details(pair)].filter(Boolean).join(' · ')), actions);
        trigger.textContent = 'Пара добавлена';
        diary.focus();
      });
      trigger.textContent = 'Добавить в «Мои пары»';
    }
    start();
    try {
      const previous = list(localStorage).filter(pair => pair.product === item.id);
      if (previous.length) host.append(link('В гардеробе · ' + previous.length + ' →','wardrobe.html#pairs'));
    } catch { /* The form reports a storage error on submit. */ }
  };
  if (!shelf) return;
  const dialog = $('pair-dialog');
  const message = $('pairs-status');
  function openEditor(current = {}) {
    $('pair-editor-title').textContent = current.id ? 'Изменить пару' : 'Новая пара';
    const title = editor($('pair-editor'), current, pair => {
      dialog.close();
      refresh();
      message.textContent = current.id ? 'Изменения сохранены.' : 'Пара добавлена в гардероб.';
      $('pair-' + pair.id)?.focus();
    });
    dialog.showModal();
    if (title.readOnly) dialog.querySelector('[name=size]').focus();
    else title.focus();
  }
  api.fromFavorite = (title) => openEditor({title});
  $('new-pair').onclick = () => openEditor();
  $('pair-close').onclick = () => dialog.close();
  function row(pair) {
    const {days, draft, verdict} = summary(localStorage, pair.id);
    const card = el('article', '', 'pair-entry');
    const portrait = el('div', '', 'pair-picture');
    if (/^assets\/(?:catalog|updates|packaging|packaging18-special|editorial|responsive|angles|choice|package-looks)\/[\w-]+\.(webp|jpg|png)$/.test(pair.thumbnail)) {
      const photo = el('img');
      photo.alt = ''; photo.loading = 'lazy'; photo.src = pair.thumbnail;
      photo.onerror = () => photo.remove();
      portrait.append(photo);
    }
    const info = el('div');
    const head = el('h3', pair.title);
    head.tabIndex = -1; head.id = 'pair-' + pair.id;
    info.append(head);
    if (details(pair)) info.append(el('p', details(pair)));
    const progress = el('div', '', 'pair-track');
    progress.setAttribute('aria-hidden','true');
    for (let i = 0; i < 10; i++) progress.append(el('span', '', i < days ? 'recorded' : ''));
    const cost = pair.price && days ? ' · ' + number.format(pair.price / days) + ' ₽ за носку' : '';
    info.append(progress, el('p', 'Записей ' + days + ' из 10' + cost + (draft ? ' · Есть черновик' : '')));
    if (verdict) info.append(el('strong', verdict));
    const actions = el('div', '', 'pair-links');
    const edit = el('button', 'Изменить');
    const drop = el('button', 'Удалить');
    edit.onclick = () => openEditor(pair);
    drop.onclick = () => {
      if (!confirm('Удалить «' + pair.title + '» вместе с записями и фотографиями? Дневник можно предварительно скачать.')) return;
      try { remove(localStorage, pair.id); }
      catch { message.textContent = 'Удаление не завершилось. Проверьте настройки браузера.'; return; }
      refresh();
      message.textContent = 'Пара удалена.';
      $('new-pair').focus({preventScroll:true});
    };
    actions.append(link(days || draft || verdict ? 'Дневник · первые 5 носок →' : 'Начать дневник →', diaryUrl(pair.id)));
    actions.append(link('Лаборатория · 10 носок', 'lab.html?pair=' + pair.id + '#test'));
    if (pair.product) actions.append(link('Паспорт модели', 'passport.html?id=' + encodeURIComponent(pair.product)));
    actions.append(edit, drop);
    card.append(portrait, info, actions);
    return card;
  }
  function refresh() {
    try {
      const pairs = list(localStorage);
      shelf.replaceChildren(...pairs.map(row));
      $('pairs-empty').hidden = Boolean(pairs.length);
      $('pairs-total').textContent = pairs.length || '';
    } catch { message.textContent = 'Не удалось прочитать гардероб. Проверьте доступ к данным сайта.'; }
  }
  addEventListener('storage', e => {
    if (!e.key || e.key.startsWith(PAIR) || e.key.startsWith(DIARY)) refresh();
  });
  addEventListener('pageshow', refresh);
  refresh();
})(typeof window === 'undefined' ? null : window);
