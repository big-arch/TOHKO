(() => {
  'use strict';

  function initArchive() {
    const frame = document.querySelector('.archive-frame');
    if (!frame) return;
    const choices = document.querySelector('.archive-choices');
    const caption = document.getElementById('archive-caption');
    const image = frame.querySelector('img');
    const fullFrameSize = image.sizes;
    const buttons = choices.querySelectorAll('button');
    choices.hidden = false;
    buttons.forEach(button => button.addEventListener('click', () => {
      const view = button.dataset.archiveView;
      frame.dataset.view = view;
      image.sizes = view === 'whole' ? fullFrameSize : Math.ceil(frame.clientWidth * 2.8) + 'px';
      caption.textContent = button.dataset.caption;
      buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    }));
  }

  function initBatch() {
    const form = document.getElementById('batch-form');
    if (!form) return;
    const result = document.getElementById('batch-result');
    const numbers = new Intl.NumberFormat('ru-RU');
    const plurals = new Intl.PluralRules('ru-RU');
    const pairs = {one: 'пара', few: 'пары', many: 'пар', other: 'пары'};
    const variants = {one: 'вариант', few: 'варианта', many: 'вариантов', other: 'варианта'};
    const amount = (value, names) => numbers.format(value) + ' ' + names[plurals.select(value)];
    function calculate() {
      if (!form.checkValidity()) {
        result.textContent = 'Введите целые числа в каждом поле. Размеров — от 1 до 30, цветов — от 1 до 100, пар — от 1 до 10 000.';
        return;
      }
      const {sizes, colours, depth} = form.elements;
      const variantsCount = sizes.valueAsNumber * colours.valueAsNumber;
      const perColour = sizes.valueAsNumber * depth.valueAsNumber;
      const headline = document.createElement('strong');
      headline.textContent = amount(variantsCount * depth.valueAsNumber, pairs);
      const summary = document.createElement('p');
      summary.append('Объём партии — ', headline, '. Всего ' + amount(variantsCount, variants) + ' по размеру и цвету.');
      const extra = document.createElement('p');
      extra.textContent = 'Запас на каждый дополнительный цвет — ' + amount(perColour, pairs) + '.';
      result.replaceChildren(summary, extra);
    }
    form.hidden = false;
    form.addEventListener('submit', event => event.preventDefault());
    form.addEventListener('input', calculate);
    calculate();
  }

  const photoKeys = ['before', 'after'];
  const photoLabels = {before: 'До первой носки', after: 'После пятой носки'};
  const validPhoto = value => typeof value === 'string' && value.startsWith('data:image/jpeg;base64,');

  async function readPhoto(file) {
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) throw Error('Выберите фотографию в формате JPEG, PNG или WebP.');
    const objectURL = URL.createObjectURL(file);
    try {
      const image = new Image();
      image.src = objectURL;
      try { await image.decode(); } catch { throw Error('Не удалось прочитать фотографию. Выберите другой файл.'); }
      const ratio = Math.min(1, 1100 / Math.max(image.naturalWidth, image.naturalHeight));
      const canvas = document.createElement('canvas');
      canvas.width = Math.max(1, Math.round(image.naturalWidth * ratio));
      canvas.height = Math.max(1, Math.round(image.naturalHeight * ratio));
      const context = canvas.getContext('2d');
      context.fillStyle = '#fff';
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      const data = canvas.toDataURL('image/jpeg', .8);
      if (!validPhoto(data)) throw Error('Не удалось подготовить фотографию. Попробуйте другой файл.');
      return data;
    } finally {
      URL.revokeObjectURL(objectURL);
    }
  }

  function exportDiary(form, photos, pairedTitle) {
    const doc = document.implementation.createHTMLDocument('ТОНКО · После пяти носок');
    doc.documentElement.lang = 'ru';
    const charset = doc.createElement('meta');
    charset.setAttribute('charset', 'utf-8');
    doc.head.prepend(charset);
    const style = doc.createElement('style');
    style.textContent = 'body{font:17px/1.6 system-ui;margin:2rem auto;padding:0 1rem;max-width:46rem}h2{margin-top:2rem}img{max-width:100%;height:auto}p{white-space:pre-wrap}figure{margin:1rem 0}';
    doc.head.append(style);
    function line(tag, content) {
      const element = doc.createElement(tag);
      element.textContent = content;
      doc.body.append(element);
    }
    const value = key => form.elements.namedItem(key).value.trim();
    line('h1', 'После пяти носок');
    if (pairedTitle || value('pair')) line('p', pairedTitle || value('pair'));
    for (let day = 1; day <= 5; day++) {
      line('h2', 'Носка ' + day);
      for (const [key, label] of [['date','Дата'], ['shoes','Обувь'], ['wash','Стирка'], ['note','Наблюдение']]) {
        const answer = value(key + '-' + day);
        if (answer) line('p', label + ' — ' + answer);
      }
    }
    if (value('verdict')) line('p', 'Мой вывод — ' + value('verdict'));
    for (const key of photoKeys) {
      if (!validPhoto(photos[key])) continue;
      const figure = doc.createElement('figure');
      const photo = doc.createElement('img');
      photo.src = photos[key];
      photo.alt = photoLabels[key];
      const caption = doc.createElement('figcaption');
      caption.textContent = photoLabels[key];
      figure.append(photo, caption);
      doc.body.append(figure);
    }
    const url = URL.createObjectURL(new Blob(['<!doctype html>\n', doc.documentElement.outerHTML], {type: 'text/html;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'tonko-five-wears.html';
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 10000);
  }

  function initDiary() {
    const form = document.getElementById('wear-form');
    if (!form) return;
    const id = new URLSearchParams(location.search).get('pair');
    const storagePrefix = window.TonkoPairs.prefix(id);
    const context = document.getElementById('pair-context');
    const title = form.elements.namedItem('pair');
    let pairedTitle = '';
    function loadPair() {
      if (id === null) return true;
      let pair;
      try { pair = window.TonkoPairs.get(localStorage, id); } catch { /* Keep inaccessible records untouched. */ }
      if (!pair) {
        context.textContent = 'Пара недоступна. Откройте её в том браузере, где она сохранена, или выберите другую в гардеробе.';
        return false;
      }
      pairedTitle = [pair.title, window.TonkoPairs.details(pair)].filter(Boolean).join(' · ');
      title.readOnly = true;
      title.value = pair.title;
      context.textContent = pairedTitle + '. Запишите дату и наблюдение для каждой носки. Дневник и фотографии сохраняются в этом браузере.';
      return true;
    }
    if (!loadPair()) return;
    const fields = Array.from(form.querySelectorAll('[name]')).filter(field => !field.readOnly);
    const status = document.getElementById('wear-status');
    const photos = {};
    const revisions = {before: 0, after: 0};
    const unsaved = new Set();
    const pendingPhotos = new Set();
    const exportButton = document.getElementById('wear-export');
    const progress = document.getElementById('wear-progress');
    const counter = document.getElementById('wear-count');
    let unavailable = false;

    function write(key, value) {
      try {
        if (id !== null && !window.TonkoPairs.get(localStorage, id)) { unsaved.add(key); return; }
        if (value) localStorage.setItem(storagePrefix + key, value);
        else localStorage.removeItem(storagePrefix + key);
        unsaved.delete(key);
        unavailable = false;
      } catch {
        unsaved.add(key);
      }
    }
    function read(key) {
      try { return localStorage.getItem(storagePrefix + key) || ''; }
      catch { unavailable = true; return ''; }
    }
    function report(message) {
      if (unavailable || unsaved.size) message = 'Браузеру не удалось сохранить все изменения. Скачайте дневник, пока страница открыта.';
      if (status.textContent !== message) status.textContent = message;
    }
    function updateProgress() {
      let complete = 0;
      for (let day = 1; day <= 5; day++) {
        const entry = key => form.elements.namedItem(key + '-' + day).value.trim();
        const full = Boolean(entry('date') && entry('note'));
        const partial = ['date', 'shoes', 'wash', 'note'].some(key => entry(key));
        const state = document.getElementById('day-state-' + day);
        state.closest('details').dataset.progress = full ? 'complete' : partial ? 'draft' : 'empty';
        state.textContent = full ? 'Заполнено' : partial ? 'Черновик' : 'Без записи';
        if (full) complete++;
      }
      progress.value = complete;
      counter.textContent = 'Заполнено ' + complete + ' из 5';
    }
    function showPhoto(key, value) {
      photos[key] = validPhoto(value) ? value : '';
      const preview = form.querySelector('[data-preview="' + key + '"]');
      preview.hidden = !photos[key];
      if (photos[key]) preview.src = photos[key];
      else preview.removeAttribute('src');
      form.querySelector('[data-remove-photo="' + key + '"]').hidden = !photos[key];
    }
    function finishPhoto(key) {
      pendingPhotos.delete(key);
      exportButton.disabled = pendingPhotos.size > 0;
    }
    function restore() {
      fields.forEach(field => { field.value = read(field.name); });
      photoKeys.forEach(key => showPhoto(key, read(key)));
      updateProgress();
    }
    restore();
    if (id !== null) {
      const days = [...form.querySelectorAll('.diary-day')];
      const resume = days.find(day => day.dataset.progress === 'draft')
        || days.find(day => day.dataset.progress === 'empty')
        || days.at(-1);
      days.forEach(day => { day.open = day === resume; });
    }
    form.hidden = false;
    report('Записи сохраняются автоматически.');
    form.addEventListener('submit', event => event.preventDefault());
    form.addEventListener('input', event => {
      const field = event.target;
      if (!field.name) return;
      write(field.name, field.value);
      updateProgress();
      report('Записи сохранены в этом браузере.');
    });
    for (const key of photoKeys) {
      const input = form.querySelector('[data-wear-photo="' + key + '"]');
      input.addEventListener('change', async () => {
        const file = input.files[0];
        if (!file) return;
        const revision = ++revisions[key];
        pendingPhotos.add(key);
        exportButton.disabled = true;
        try {
          const data = await readPhoto(file);
          if (revision !== revisions[key]) return;
          showPhoto(key, data);
          write(key, data);
          report('Фотография добавлена в дневник.');
        } catch (error) {
          if (revision === revisions[key]) report(error.message);
        } finally {
          if (revision === revisions[key]) { input.value = ''; finishPhoto(key); }
        }
      });
      form.querySelector('[data-remove-photo="' + key + '"]').addEventListener('click', () => {
        revisions[key]++;
        finishPhoto(key);
        input.value = '';
        showPhoto(key, '');
        write(key, '');
        report('Фотография убрана.');
        input.focus();
      });
    }
    exportButton.addEventListener('click', () => exportDiary(form, photos, pairedTitle));
    document.getElementById('wear-clear').addEventListener('click', () => {
      const labKeys = Array.from({length: 5}, (_, i) =>
        ['defect','belt','stretch','shade'].map(field => field + '-' + (i + 1))).flat();
      const populated = fields.some(field => field.value) || photoKeys.some(key => photos[key]) || pendingPhotos.size || labKeys.some(key => read(key));
      if (populated && !window.confirm('Удалить записи 1–5, их отметки в лаборатории и фотографии? Записи 6–10 сохранятся. Перед удалением можно скачать дневник.')) return;
      labKeys.forEach(key => write(key, ''));
      fields.forEach(field => { field.value = ''; write(field.name, ''); });
      photoKeys.forEach(key => { revisions[key]++; finishPhoto(key); showPhoto(key, ''); write(key, ''); });
      form.reset();
      loadPair();
      form.querySelectorAll('.diary-day').forEach((item, index) => { item.open = index === 0; });
      updateProgress();
      report('Записи 1–5 и фотографии очищены.');
      form.elements.namedItem('pair').focus();
    });
    window.addEventListener('pageshow', event => {
      if (!event.persisted || pendingPhotos.size || unsaved.size) return;
      if (loadPair()) restore();
      else form.hidden = true;
    });
    window.addEventListener('storage', event => {
      if (id !== null && (event.key === null || event.key === 'tonko-pair.v1.' + id)) {
        if (!loadPair()) { form.hidden = true; return; }
      }
      if (event.key === null) { restore(); return; }
      if (!event.key.startsWith(storagePrefix)) return;
      const key = event.key.slice(storagePrefix.length);
      const value = read(key);
      if (photoKeys.includes(key)) {
        revisions[key]++;
        finishPhoto(key);
        showPhoto(key, value);
      } else {
        const field = fields.find(item => item.name === key);
        if (!field) return;
        field.value = value;
        updateProgress();
      }
      unsaved.delete(key);
      report('Дневник обновлён в другой вкладке.');
    });
  }

  function initInspiration() {
    const cover = document.querySelector('.inspire-cover');
    if (!cover) return;
    const picker = cover.querySelector('.inspire-pick');
    const buttons = Array.from(picker.querySelectorAll('button'));
    const panels = buttons.map(b => document.getElementById(b.getAttribute('aria-controls')));
    const select = (index) => {
      buttons.forEach((b, i) => {
        b.setAttribute('aria-pressed', String(index === i));
        panels[i].hidden = index !== i;
      });
    };
    buttons.forEach((button, i) => {
      button.addEventListener('click', () => {
        select(i);
        history.replaceState(history.state, '', '#' + panels[i].id);
      });
      button.addEventListener('keydown', event => {
        if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
        event.preventDefault();
        const next = buttons[(i + (event.key === 'ArrowRight' ? 1 : -1) + buttons.length) % buttons.length];
        next.focus();
        next.click();
      });
    });
    const sync = () => {
      const index = panels.findIndex(p => location.hash === '#' + p.id);
      if (index >= 0) select(index);
    };
    picker.hidden = false;
    sync();
    window.addEventListener('hashchange', sync);
  }

  function initMuseum() {
    const section = document.getElementById('museum');
    if (!section) return;
    const records = Array.from(section.querySelectorAll('.met-record'));
    const panel = section.querySelector('.met-controls');
    const option = panel.querySelector('select');
    const modal = section.querySelector('dialog');
    const view = modal.querySelector('.met-viewport');
    const more = modal.querySelector('[data-met-more]');
    let index = 0;
    const change = (i, commit) => {
      index = (i + records.length) % records.length;
      records.forEach((el, n) => { el.hidden = n !== index; });
      option.selectedIndex = index;
      if (commit) {
        const url = new URL(location.href);
        url.hash = records[index].id;
        history.replaceState(history.state, '', url);
      }
    };
    const direct = () => {
      const selected = records.findIndex(el => '#' + el.id === location.hash);
      if (selected >= 0) {
        change(selected, false);
        section.scrollIntoView({behavior:'instant', block:'start'});
      }
    };
    // A direct link to a plate must work on initial load and after Back/Forward.
    change(Math.max(0, records.findIndex(el => '#' + el.id === location.hash)), false);
    panel.hidden = records.length < 2;
    option.addEventListener('change', () => change(option.selectedIndex, true));
    for (const button of panel.querySelectorAll('button')) {
      button.addEventListener('click', () => change(index + Number(button.dataset.metStep), true));
    }
    window.addEventListener('hashchange', direct);
    if (records.some(el => '#' + el.id === location.hash)) {
      if (document.readyState === 'complete') direct();
      else window.addEventListener('load', direct, {once:true});
    }
    if (!modal.showModal) return;
    function magnify(zoom, x = .5, y = .5) {
      view.classList.toggle('inspect', zoom);
      more.setAttribute('aria-pressed', String(zoom));
      more.textContent = zoom ? 'Весь снимок −' : 'Крупнее ＋';
      view.scrollLeft = x * view.scrollWidth - view.clientWidth / 2;
      view.scrollTop = y * view.scrollHeight - view.clientHeight / 2;
    }
    more.addEventListener('click', () => magnify(!view.classList.contains('inspect')));
    modal.querySelector('[data-met-close]').addEventListener('click', () => modal.close());
    modal.addEventListener('close', () => view.replaceChildren());
    view.addEventListener('click', event => {
      const img = view.querySelector('img');
      if (!img) return;
      const rect = img.getBoundingClientRect();
      magnify(!view.classList.contains('inspect'), (event.clientX - rect.x) / rect.width, (event.clientY - rect.y) / rect.height);
    });
    for (const photo of section.querySelectorAll('[data-met-zoom]')) {
      photo.addEventListener('click', event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const big = new Image();
        const preview = photo.querySelector('img');
        big.alt = preview.alt;
        big.addEventListener('error', () => { big.src = preview.src; }, {once:true});
        big.src = photo.href;
        view.replaceChildren(big);
        modal.showModal();
        magnify(false);
      });
    }
  }

  function initMarketReport() {
    const payload = document.getElementById('market-days');
    if (!payload) return;
    const days = JSON.parse(payload.textContent);
    const today = days[days.length - 1], panel = document.getElementById('prices');
    const since = panel.querySelector('select');
    const cards = panel.querySelectorAll('[data-mark]');
    const reading = panel.querySelector('#market-reading');
    const link = panel.querySelector('#market-link');
    const number = new Intl.NumberFormat('ru-RU', {maximumFractionDigits:2});
    const format = n => number.format(n);
    const sign = n => n > 0 ? '+' + format(n) : format(n).replace('-', '−');
    const date = iso => iso.split('-').reverse().join('.');
    const line = (text, cls) => {
      const p = document.createElement('p');
      p.textContent = text;
      if (cls) p.className = cls;
      return p;
    };
    let key = 'all';
    function render() {
      const group = today.groups[key];
      const previous = days.find(day => day.date === since?.value);
      const before = previous?.groups[key];
      const params = new URLSearchParams({kind:'колготки', stock:'yes'});
      cards.forEach(card => card.setAttribute('aria-pressed', String(card.dataset.mark === key)));
      if (key !== 'all') params.set('den', key);
      link.href = 'catalog.html?' + params + '#catalog-collection';
      panel.querySelector('#market-group').textContent = key === 'all' ? 'Все плотности' : key + ' DEN';
      const text = [line(format(group.median) + ' ₽', 'market-number'),
        line('Медианная цена на ' + date(today.date), 'market-kicker'),
        line('Моделей в наличии — ' + format(group.count) + '. Брендов — ' + format(group.brands) +
             '. Цены от ' + format(group.min) + ' до ' + format(group.max) + ' ₽.')];
      if (before) {
        const price = Math.round((group.median - before.median) * 100) / 100;
        const count = group.count - before.count;
        text.push(line('На ' + date(previous.date) + ' медиана составляла ' + format(before.median) +
          ' ₽. ' + (price ? 'Разница ' + sign(price) + ' ₽.' : 'Медиана не изменилась.') +
          (count ? ' Число моделей изменилось с ' + format(before.count) + ' до ' + format(group.count) +
            ' (' + sign(count) + ').' : ' Число моделей осталось прежним.')));
        const pair = before.matched;
        if (pair) {
          const same = pair.up + pair.down + pair.stable;
          const result = pair.up || pair.down ?
            'Дороже — ' + format(pair.up) + ', дешевле — ' + format(pair.down) + ', по той же цене — ' + format(pair.stable) + '.' :
            'Цены всех этих моделей совпадают в обе даты.' + (price ? ' Медиана сдвинулась из-за состава выборки.' : '');
          text.push(line('Общих артикулов в двух выборках — ' + format(same) + '. ' + result, 'market-matched'));
        } else if (pair === null) {
          text.push(line('В эти две даты в подборках нет общих артикулов.', 'market-matched'));
        }
      } else if (previous) text.push(line('На выбранную дату нет цен для этой плотности.'));
      reading.replaceChildren(...text);
    }
    for (const card of cards) card.addEventListener('click', () => { key = card.dataset.mark; render(); });
    since?.addEventListener('change', render);
    render();
  }

  initMuseum();
  initMarketReport();
  initInspiration();
  initArchive();
  initBatch();
  initDiary();
})();
