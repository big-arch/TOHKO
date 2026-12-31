// All product facts, images and credits have a static representation. No network API is needed here.
(() => {
  'use strict';

  const split = words => words.split(' ');
  const norm = s => s.toLocaleLowerCase('ru').replaceAll('ё', 'е').trim().replace(/\s+/g, ' ');
  const sizeMatch = (text, rows) => {
    const raw = text.trim().replace(',', '.');
    if (!raw) return null;
    if (!/^\d{1,3}(?:\.\d{1,2})?$/.test(raw) || +raw <= 0) return false;
    return rows.filter(([, lo, hi]) => +raw >= lo && +raw <= hi).map(([size]) => size);
  };
  const sharedViews = (a, b) => {
    const standard = ['Спереди', 'Сзади'];
    const choices = [['front', a[0] === b[0] ? a[0] : 'Общий вид', 0, 0]];
    for (const v of a.slice(1)) {
      const j = b.indexOf(v);
      if (j > 0) choices.push([v === 'Сзади' ? 'back' : 'view' + a.indexOf(v), v, a.indexOf(v), j]);
    }
    // If only one garment has a rear shot, never describe its partner as another rear view.
    const other = views => views.findIndex((v, i) => i > 0 && !standard.includes(v));
    const i = other(a), j = other(b);
    if (i > 0 && j > 0 && a[i] !== b[j]) choices.push(['notes', 'Детали', i, j]);
    return choices;
  };
  const layerGuide = typeof document === 'undefined' ? require('./first-layer.js') : window.TonkoLayer;
  const {permitted:permits, label:kindLabels} = layerGuide;
  const dailyIndex = (time, count) => Math.floor((time + 3 * 3600000) / 86400000) % count;
  const cleanSaved = (data, products, legs) => {
    const valid = (key, test) => Array.from(new Set(Array.isArray(data?.[key]) ?
      data[key].filter(x => typeof x === 'string' && test(x)) : []));
    const models = valid('models', x => products.has(x));
    const looks = valid('looks', x => {
      const [code, leg, extra] = x.split('|');
      return extra === undefined && products.has(code) && legs.has(leg) &&
        permits(products.get(code).dataset.cut, legs.get(leg).kind);
    });
    return {models, looks};
  };

  if (typeof document === 'undefined') {
    if (typeof module !== 'undefined') module.exports = {sizeMatch, sharedViews, permits, dailyIndex, cleanSaved};
    return;
  }
  const root = document.querySelector('[data-reader="underwear"] .uw');
  if (!root) return;
  const one = (selector, node = root) => node.querySelector(selector);
  const all = (selector, node = root) => [...node.querySelectorAll(selector)];
  const {charts, looks, legs, groups, covers} = JSON.parse(one('#uw-guide').textContent);
  const hosiery = new Map(Object.entries(legs));
  const cards = all('.uw-card');
  const products = new Map(cards.map(card => [card.id, card]));
  const order = {men: 'Мужские', women: 'Женские', unisex: 'Унисекс'};
  const editorialLegs = [...hosiery.values()];
  const field = (code, cls) => one(cls, products.get(code)).textContent;
  const title = code => field(code, 'h3');
  const pictures = new Map(cards.map(card => [card.id, all('.uw-angles a', card).map(a => ({
    src: a.getAttribute('href'), thumb: a.dataset.thumb, alt: card.id + ' · ' + a.dataset.alt,
    view: a.textContent, source: a.dataset.source,
  }))]));
  const legURL = id => 'passport.html?id=' + encodeURIComponent(id);
  const legTitle = r => {
    if (!r.den || /\d\s*(?:den|d\b)/i.test(r.title)) return r.title;
    return r.title + (r.title.endsWith(' ' + r.den) ? ' DEN' : ' · ' + r.den + ' DEN');
  };
  const dressKey = (code, leg) => code + '|' + leg;
  const description = code => title(code) + ' · ' + code;
  const byCode = (code, className = '') => make('a', description(code), {href:'#' + code, class:className});
  const modelText = code => code + ' · ' + title(code) + ' · ' + products.get(code).dataset.brand;
  const reveal = selector => all(selector).forEach(node => {node.hidden = false;});
  const onClick = (selector, fn) => one(selector).addEventListener('click', fn);
  const setPressed = (button, pressed) => button.setAttribute('aria-pressed', String(pressed));
  function press(group, value) {
    all('button', group).forEach(b => setPressed(b, b.value === value));
  }
  function make(tag, text, attrs = {}) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    return el;
  }
  function groupSelect(select, groups, values, label) {
    const fragment = document.createDocumentFragment();
    for (const [key, name] of Object.entries(groups)) {
      const set = values(key);
      if (!set.length) continue;
      const group = make('optgroup', '', {label: name});
      set.forEach(id => group.append(new Option(label(id), id)));
      fragment.append(group);
    }
    select.replaceChildren(fragment);
  }
  function selectModel(select, sized = false) {
    groupSelect(select, order, line => cards.filter(c => c.dataset.line === line && (!sized || charts[c.id]))
      .map(c => c.id), modelText);
  }
  const params = () => new URL(location.href).searchParams;
  function route(changes, hash = null, push = false) {
    const url = new URL(location.href);
    for (const [k, value] of Object.entries(changes)) {
      if (value) url.searchParams.set(k, value);
      else url.searchParams.delete(k);
    }
    if (hash !== null) url.hash = hash;
    if (url.href !== location.href) history[push ? 'pushState' : 'replaceState'](history.state, '', url);
  }
  function localURL(hash, selection) {
    const url = new URL('underwear.html', location.href);
    for (const [k, value] of Object.entries(selection)) if (value) url.searchParams.set(k, value);
    url.hash = hash;
    return url.href;
  }
  function jump(id, focus = true) {
    const target = document.getElementById(id);
    if (!target || target.hidden) return;
    if (focus) target.focus({preventScroll: true});
    target.scrollIntoView({block:'start', behavior:'instant'});
  }
  function announce(message) {
    if (window.TK?.report) window.TK.report(message);
    else one('#uw-alert').textContent = message;
  }

  // The same reader supports every product photo, including the two panels in a comparison.
  function frame(anchor, shot, code, index = 0) {
    anchor.href = shot.src;
    anchor.dataset.index = String(index);
    if (code) anchor.dataset.garment = code;
    anchor.setAttribute('aria-label', 'Увеличить фото. ' + shot.alt);
    const img = one('img', anchor);
    img.alt = shot.alt;
    if (img.getAttribute('src') !== shot.thumb) img.src = shot.thumb;
  }
  function secondLayer(anchor, leg) {
    anchor.dataset.leg = leg.id;
    frame(anchor, {src:leg.image, thumb:leg.thumbnail, alt:legTitle(leg)});
  }
  function switchPhoto(card, i) {
    frame(one('.uw-photo', card), pictures.get(card.id)[i], card.id, i);
    all('.uw-angles a', card).forEach((a, n) => {
      if (n === i) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
  }
  root.addEventListener('click', event => {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('a');
    if (!link) return;
    const card = link.closest('.uw-card');
    if (link.matches('.uw-angles a') && card) {
      event.preventDefault();
      switchPhoto(card, all('.uw-angles a', card).indexOf(link));
      return;
    }
    if (link.matches('.uw-photo:not([data-open-photo])') && window.TK?.open) {
      const code = link.dataset.garment || card?.id || link.closest('[data-model]')?.dataset.model;
      const leg = hosiery.get(link.dataset.leg);
      const items = leg ? [{src:leg.image, alt:legTitle(leg), href:legURL(leg.id)}] : pictures.get(code);
      if (items) {
        event.preventDefault();
        window.TK.open(items, Number(link.dataset.index || 0), link);
      }
    }
  });
  let currentCover = 0;
  function showCover(index) {
    currentCover = (index + covers.length) % covers.length;
    const item = covers[currentCover];
    const [left, right] = all('.uw-cover-images a');
    frame(left, {src:item.file, thumb:item.file, alt:item.alt});
    right.dataset.leg = item.leg;
    const leg = legs[item.leg];
    frame(right, {src:leg.image, thumb:leg.image, alt:legTitle(leg)});
    one('#uw-cover-link').href = localURL('looks', {set:item.id});
    one('#uw-cover-link').textContent = item.credit + ' + ' + item.right + ' →';
    one('#uw-position').textContent = (currentCover + 1) + ' / ' + covers.length;
  }
  all('[data-slide]').forEach(b => b.addEventListener('click', () => showCover(currentCover + Number(b.dataset.slide))));
  showCover(0);
  if (covers.length > 1) reveal('.uw-arrows');

  // Reader selections contain public model references only. Measurements and search text stay in the form.
  const STORE = 'tonko.underwear.v1';
  function readSaved() {
    try {return cleanSaved(JSON.parse(localStorage.getItem(STORE)), products, hosiery);}
    catch {return {models:[], looks:[]};}
  }
  let saved = readSaved();
  let savedOnly = false;
  let wearing, selectedLook;
  const garment = one('#uw-garment');
  const layer = one('#uw-hosiery');
  const recipe = one('#uw-recipe');
  const chooser = one('#uw-lines');
  selectModel(garment);
  const lineOf = code => products.get(code).dataset.line;
  function styling(code, leg) {
    return looks.find(s => s.code === code && s.leg === leg);
  }
  function lookParams(code, leg) {
    const found = styling(code, leg);
    return found ? {set:found.id, garment:null, leg:null} : {set:null, garment:code, leg};
  }
  function keepLookButton() {
    const yes = saved.looks.includes(wearing);
    setPressed(one('#uw-keep-look'), yes);
    one('#uw-keep-look').textContent = yes ? 'Убрать комплект' : 'Сохранить комплект';
  }
  // Each density is a distinct photographed product. Switching pairs keeps the first layer in place.
  const quick = one('#uw-quick-den');
  const denPairs = new Map();
  for (const item of editorialLegs) {
    if (item.kind === 'колготки' && item.den && !denPairs.has(item.den)) denPairs.set(item.den, item);
  }
  for (const d of [...denPairs.keys()].sort((a,b) => a - b)) {
    const button = make('button', d, {type:'button', value:d});
    button.addEventListener('click', () => showLook(garment.value, denPairs.get(d).id, true));
    one('.uw-switch', quick).append(button);
  }
  function updateQuickPairs(cut, leg) {
    quick.hidden = denPairs.size < 2 || !permits(cut, 'колготки');
    if (leg.kind === 'колготки' && denPairs.has(leg.den)) denPairs.set(leg.den, leg);
    for (const b of all('button', quick)) {
      const row = denPairs.get(+b.value);
      b.title = legTitle(row);
      b.setAttribute('aria-label', b.value + ' DEN · ' + b.title);
      setPressed(b, row.id === leg.id);
    }
    one('#uw-stock-open').textContent = cut === 'belt' ? 'Другие чулки под пояс →' : 'Выбрать вторую вещь из каталога →';
  }
  function laceAndTights(leg) {
    if (!leg.den) return 'Посмотрите против света, в каком месте у колготок начинается уплотнённый верх. Совместите его с краем кружева и оцените контур под одеждой.';
    if (leg.den <= 15) return 'У тонкой пары проверьте, не зацепится ли нить за вышивку. Опустите ладонь между слоями и приподнимите полотно над рельефом.';
    if (leg.den <= 25) return 'Посмотрите на цвет кружева при дневном свете. Если рисунок проступает через колготки, примерьте близкий к ним оттенок или смените пару на модель с плотным верхом.';
    if (leg.den <= 40) return 'Повернитесь боком к свету и посмотрите, где заканчивается кружево. Блик на гладких колготках может подчеркнуть даже тонкий шов.';
    if (leg.den <= 70) return 'Проверьте, как пояс колготок ложится на резинку белья. Сядьте и разведите два края по высоте, если они собираются в одну полоску.';
    if (leg.den <= 100) return 'Посмотрите на себя в движении. Даже если цвет белья скрыт, рельеф кружева и широкая резинка могут выделяться, когда ткань натягивается.';
    return 'Проведите ладонью по бедру после нескольких шагов. Под плотным трикотажем иногда трудно заметить, что кромка кружева подвернулась.';
  }
  function pairTip(code, leg) {
    const model = products.get(code).dataset;
    const intro = leg.den ? 'Для пары ' + leg.den + ' DEN ' : 'Для этой пары ';
    if (model.cut === 'belt') return 'Для зажимов выбраны чулки под пояс. Проверьте плотный борт и натяжение задних лент в положении сидя.';
    if (model.cut === 'garter') return 'Подвязка служит украшением. Для чулок под пояс дополнительно нужны ленты с зажимами.';
    if (['top','bra'].includes(model.cut)) return 'Сравните оттенки у окна. Подберите ещё и низ с плоской кромкой, чтобы проверить весь комплект в движении.';
    if (leg.kind === 'чулки') return 'У этой модели чулок предусмотрено крепление к поясу. Проверьте, как проходят ленты поверх боковых швов белья.';
    if (['легинсы','велосипедки'].includes(leg.kind)) return 'Проверьте посадку при выпаде. Если под тканью появляется поперечная линия, попробуйте другой вырез или более плоский край.';
    if (model.cut === 'trunks') return 'У свободных трусов больше ткани на бедре. Под колготками она может собраться в складки. Сравните с прилегающими боксерами.';
    if (model.cut === 'shape') return 'Сначала примерьте корректирующий слой отдельно. С колготками проверьте давление двух поясов, особенно в положении сидя.';
    if (model.cut === 'slip') return 'Пройдитесь и сядьте. Убедитесь, что подол свободно скользит по колготкам и не собирается на бёдрах.';
    if (model.cut === 'body') return 'Определите, какая последовательность слоёв удобна для застёжки боди. Перед примеркой проверьте край кнопок.';
    if (model.fabric === 'lace') return laceAndTights(leg);
    return intro + 'проверьте расстояние между поясами. После нескольких шагов посмотрите, не смещается ли линия выреза.';
  }
  function showLook(code, id, saveRoute = false) {
    const model = products.get(code);
    const line = lineOf(code);
    const cut = model.dataset.cut;
    const available = editorialLegs.filter(l => permits(cut, l.kind));
    const custom = hosiery.get(id);
    if (custom && !Object.hasOwn(legs, id) && permits(cut, custom.kind)) available.push(custom);
    const group = looks.filter(o => lineOf(o.code) === line);
    const leg = available.find(l => l.id === id) || available[0];
    if (!leg) {
      announce('У этой модели пока нет подходящей пары в подборке.');
      return;
    }
    selectedLook = styling(code, leg.id);
    wearing = dressKey(code, leg.id);
    garment.value = code;
    groupSelect(layer, kindLabels, kind => available.filter(l => l.kind === kind).map(l => l.id),
      key => legTitle(hosiery.get(key)));
    layer.value = leg.id;
    updateQuickPairs(cut, leg);
    press(chooser, line);
    recipe.replaceChildren(...group.map((item, i) => new Option((i + 1) + ' / ' + group.length + ' · ' + item.title, item.id)));
    if (!selectedLook) {
      const manual = new Option('Свой комплект', '');
      manual.disabled = true;
      recipe.prepend(manual);
    }
    recipe.value = selectedLook?.id || '';
    const [left, right] = all('.uw-together figure');
    left.dataset.model = code;
    frame(one('.uw-photo', left), pictures.get(code)[0], code);
    one('figcaption', left).replaceChildren(byCode(code));
    secondLayer(one('.uw-photo', right), leg);
    one('figcaption', right).replaceChildren(make('a', legTitle(leg) + ' →', {href:legURL(leg.id)}));
    one('#uw-mix-type').textContent = (selectedLook ? 'Идея редакции' : 'Ваш комплект') + ' · ' +
      kindLabels[leg.kind] + (leg.den ? ' · ' + leg.den + ' DEN' : '');
    one('#uw-idea h3').textContent = selectedLook?.title || title(code);
    one('.uw-styling').textContent = selectedLook?.text || field(code, '.uw-note');
    const sizeLink = one('#uw-fit-link');
    sizeLink.hidden = !Object.hasOwn(charts, code);
    sizeLink.textContent = 'Размер ' + code + ' ↓';
    sizeLink.href = localURL('size', {...lookParams(code,leg.id), size:code});
    one('#uw-back-fit').hidden = sizeLink.hidden;
    one('.uw-check').textContent = selectedLook?.tip || pairTip(code, leg);
    const extras = one('#uw-extras');
    extras.hidden = !selectedLook?.extras?.length;
    extras.replaceChildren();
    if (!extras.hidden) {
      extras.append(make('span','Дополнить комплект'));
      for (const other of selectedLook.extras) extras.append(byCode(other, 'tk-line'));
    }
    one('.uw-direction .uw-feedback').replaceChildren();
    keepLookButton();
    if (saveRoute) route(lookParams(code, leg.id), 'looks');
  }
  onClick('#uw-fit-link', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    route({size:garment.value, ...lookParams(garment.value,layer.value)}, 'size', true);
    showChart(garment.value);
    jump('size');
  });
  function preset(item) {
    if (item) showLook(item.code, item.leg, true);
  }
  function followLook() {
    const p = params(), id = p.get('leg'), code = p.get('garment');
    const preset = looks.find(item => item.id === p.get('set'));
    const leg = hosiery.get(id);
    const cut = products.get(code)?.dataset.cut;
    if (preset) return showLook(preset.code, preset.leg);
    if (leg && (!cut || permits(cut, leg.kind))) {
      const suggested = looks.find(item => item.leg === id)?.code ||
        (leg.kind === 'чулки' ? 'RGC97P' : leg.gender === 'men' ?
          (leg.kind === 'колготки' ? 'WT3828' : 'WT3438') : leg.kind === 'колготки' ? 'WF1827' : 'PGG251');
      showLook(cut ? code : suggested, id);
      return;
    }
    if (cut) showLook(code, looks.find(o => o.code === code)?.leg);
    else showLook(looks[0].code, looks[0].leg);
    if (id || p.has('set') || (code && !cut)) {
      one('.uw-direction .uw-feedback').textContent = leg ?
        'Эти вещи не сочетаются по типу крепления. Показан подходящий вариант.' :
        'Выбранная пара недоступна. Показан другой вариант из подборки.';
    }
  }
  function wear(code) {
    const choice = looks.find(x => x.code === code);
    const leg = choice?.leg || layer.value;
    route(lookParams(code, leg), 'looks', true);
    showLook(code, leg, true);
    jump('looks');
  }
  garment.addEventListener('change', () => showLook(garment.value, layer.value, true));
  layer.addEventListener('change', () => showLook(garment.value, layer.value, true));
  recipe.addEventListener('change', () => preset(looks.find(item => item.id === recipe.value)));
  all('button', chooser).forEach(btn => {
    const group = looks.filter(o => lineOf(o.code) === btn.value);
    btn.disabled = !group.length;
    btn.addEventListener('click', () => preset(group[0]));
  });
  all('[data-step]').forEach(b => b.addEventListener('click', () => {
    const group = looks.filter(o => lineOf(o.code) === lineOf(garment.value));
    const step = Number(b.dataset.step);
    const current = selectedLook ? group.indexOf(selectedLook) : (step < 0 ? 0 : -1);
    preset(group[(current + step + group.length) % group.length]);
  }));
  onClick('#uw-daily', () => {
    const today = looks[dailyIndex(Date.now(), looks.length)];
    preset(today);
    one('.uw-direction .uw-feedback').textContent = 'Комплект дня · ' + today.title + '. Новый выбор завтра по Москве.';
  });
  reveal('#uw-lines, #uw-outfit-select, .uw-direction .uw-actions, .uw-step, #uw-daily');

  // Fetch the existing site catalogue only for the expanded picker, a direct link or a saved custom pair.
  const stock = one('#uw-stock'), list = one('#uw-stock-list');
  const find = one('#uw-stock-search'), kind = one('#uw-stock-kind'), density = one('#uw-stock-den');
  const gender = one('#uw-stock-line'), stockStatus = one('#uw-stock-count');
  const more = one('#uw-stock-next'), reset = one('#uw-stock-reset');
  let loading, inventory, matches, painted;
  function loadStock() {
    if (inventory) return Promise.resolve();
    if (loading) return loading;
    loading = new Promise((resolve, reject) => {
      if (window.TONKO_CATALOG?.items) return resolve();
      const script = document.createElement('script');
      script.src = 'data/catalog.js?v=' + encodeURIComponent(one('#uw-guide').dataset.catalogVersion);
      script.onload = resolve;
      script.onerror = () => {script.remove(); reject(new Error('catalog'));};
      document.head.append(script);
    }).then(() => {
      const rows = window.TONKO_CATALOG.items.map(r => layerGuide.normalize(r, window.TK.src)).filter(Boolean);
      if (!rows.length) throw new Error('empty catalog');
      const brands = new Map();
      for (const row of rows) {
        row.query = norm([row.brand, row.title, row.den, row.kind].join(' '));
        row.rank = brands.get(row.brand) || 0;
        brands.set(row.brand, row.rank + 1);
        if (!hosiery.has(row.id)) hosiery.set(row.id, row);
      }
      // Show different labels on the first screen, retaining catalogue order within each label.
      inventory = rows.sort((a, b) => a.rank - b.rank);
    }).finally(() => {loading = null;});
    return loading;
  }
  function paintNext() {
    const first = painted;
    const end = Math.min(first + 12, matches.length);
    for (; painted < end; painted++) {
      const row = matches[painted];
      const btn = make('button', '', {type:'button', 'data-pair':row.id});
      const current = layer.value === row.id;
      setPressed(btn, current);
      btn.append(make('img','',{src:row.thumbnail, loading:'lazy', alt:''}),
        make('span', legTitle(row)), make('small', current ? 'В комплекте ✓' : 'Выбрать →'));
      list.append(btn);
    }
    more.hidden = painted >= matches.length;
    stockStatus.textContent = matches.length ? 'Показано ' + painted + ' из ' + matches.length :
      'Нет совпадений. Измените параметры или очистите поиск.';
    if (first && list.children[first]) list.children[first].focus({preventScroll:true});
  }
  function filterStock() {
    const cut = products.get(garment.value).dataset.cut;
    const words = split(norm(find.value));
    const candidates = inventory.filter(r => permits(cut, r.kind) && (!kind.value || r.kind === kind.value) &&
      (!gender.value || r.gender === gender.value || r.gender === 'unisex'));
    const den = density.value;
    const available = [...new Set(candidates.map(r => r.den).filter(Boolean))].sort((a,b) => a - b);
    density.replaceChildren(new Option('Любая', ''), ...available.map(d => new Option(d + ' DEN', d)));
    density.disabled = !available.length;
    if (available.includes(+den)) density.value = den;
    matches = candidates.filter(r => (!density.value || r.den === +density.value) && words.every(w => r.query.includes(w)));
    const pos = matches.findIndex(r => r.id === layer.value);
    if (pos > 0) matches.unshift(...matches.splice(pos,1));
    reset.hidden = !find.value && !gender.value && !density.value && (!kind.value || kind.disabled);
    painted = 0;
    list.replaceChildren();
    paintNext();
  }
  function resetStock() {
    density.value = gender.value = find.value = '';
    const cut = products.get(garment.value).dataset.cut;
    const types = Object.keys(kindLabels).filter(k => permits(cut,k));
    kind.disabled = types.length === 1;
    kind.replaceChildren(...(kind.disabled ? [] : [new Option('Все виды','')]),
      ...types.map(k => new Option(kindLabels[k], k)));
    filterStock();
  }
  async function openStock() {
    if (!stock.open) stock.showModal();
    const cut = products.get(garment.value).dataset.cut;
    one('#uw-stock-note').textContent = cut === 'belt' ?
      'Для пояса подойдут чулки с бортом под зажимы.' :
      'Нажмите на фото, чтобы добавить пару к выбранному белью. Линейка указана только там, где её уточнил источник.';
    const tools = one('.uw-stock-tools'), retry = one('#uw-stock-retry');
    tools.hidden = more.hidden = retry.hidden = reset.hidden = true;
    list.replaceChildren();
    stockStatus.textContent = 'Загружаем каталог…';
    try {await loadStock();}
    catch {
      stockStatus.textContent = 'Не удалось открыть каталог. Готовые комплекты по-прежнему доступны.';
      retry.hidden = false;
      return;
    }
    if (!stock.open) return;
    syncSaved();
    tools.hidden = false;
    resetStock();
    one('.uw-stock-body').scrollTop = 0;
    if (window.matchMedia('(pointer:fine)').matches) find.focus({preventScroll:true});
  }
  if (typeof stock.showModal === 'function') reveal('#uw-stock-open');
  onClick('#uw-stock-open', openStock);
  onClick('#uw-stock-retry', openStock);
  onClick('#uw-stock-close', () => stock.close());
  onClick('#uw-stock-reset', () => {resetStock(); find.focus();});
  onClick('#uw-stock-next', paintNext);
  find.addEventListener('input', filterStock);
  for (const el of [kind, density, gender]) el.addEventListener('change', filterStock);
  list.addEventListener('click', e => {
    const btn = e.target.closest('[data-pair]');
    if (!btn) return;
    stock.close();
    showLook(garment.value, btn.dataset.pair, true);
    jump('looks');
  });
  stock.addEventListener('close', () => list.replaceChildren());

  function refreshSaved() {
    const n = saved.models.length + saved.looks.length;
    one('#uw-saved-link span').textContent = n;
    one('#uw-favorites span').textContent = saved.models.length;
    for (const card of cards) {
      const star = one('[data-star]', card);
      const yes = saved.models.includes(card.id);
      setPressed(star, yes);
      star.setAttribute('aria-label', (yes ? 'Убрать из подборки' : 'В подборку') + ' · ' + card.id);
    }
    keepLookButton();
    const shelf = one('#uw-kept');
    one('#saved').hidden = !n && location.hash !== '#saved';
    one('#uw-download').hidden = one('#uw-delete').hidden = !n;
    one('.uw-erase').hidden = true;
    shelf.replaceChildren();
    if (!n) shelf.append(make('p', 'Нажмите на сердце у модели или сохраните готовый комплект. Выбор останется только в этом браузере.'));
    for (const key of ['looks', 'models']) {
      for (const ref of saved[key]) {
        const [code, leg] = ref.split('|');
        const name = leg ? (styling(code, leg)?.title || description(code)) + ' + ' + legTitle(hosiery.get(leg)) : description(code);
        const entry = make('div');
        const link = make('a','',{href:leg ? localURL('looks', lookParams(code, leg)) : '#' + code});
        link.append(make('img','',{src:pictures.get(code)[0].thumb,alt:'',loading:'lazy'}));
        if (leg) link.append(make('img','',{src:hosiery.get(leg).thumbnail,alt:'',loading:'lazy'}));
        link.append(make('span',name));
        const remove = make('button','×',{type:'button','aria-label':'Убрать из подборки · ' + name});
        remove.addEventListener('click', () => {
          const i = all('button', shelf).indexOf(remove);
          if (save(key, ref)) {
            const buttons = all('button', shelf);
            if (buttons.length) buttons[Math.min(i, buttons.length - 1)].focus();
            else if (one('#saved').hidden) jump('models');
            else one('#saved').focus();
          }
        });
        entry.append(link, remove);
        shelf.append(entry);
      }
    }
  }
  function save(key, ref) {
    if (key && needsSavedStock()) {
      announce('Откройте каталог, чтобы загрузить предыдущую подборку перед изменением.');
      return false;
    }
    const next = key ? readSaved() : {models:[], looks:[]};
    if (key) {
      const list = next[key];
      if (list.includes(ref)) list.splice(list.indexOf(ref), 1);
      else list.push(ref);
    }
    try {
      if (next.models.length || next.looks.length) localStorage.setItem(STORE, JSON.stringify(next));
      else localStorage.removeItem(STORE);
    } catch {
      announce('Не удалось изменить подборку. Проверьте, разрешено ли браузеру сохранять данные.');
      return false;
    }
    saved = next;
    refreshSaved();
    if (savedOnly) filterCards();
    announce(!key ? 'Подборка белья очищена' : saved[key].includes(ref) ? 'Добавлено в «Мою подборку»' : 'Убрано из подборки');
    return true;
  }
  onClick('#uw-keep-look', () => save('looks', wearing));
  onClick('#uw-delete', () => {one('.uw-erase').hidden = false; one('#uw-cancel').focus();});
  onClick('#uw-cancel', () => {one('.uw-erase').hidden = true; one('#uw-delete').focus();});
  onClick('#uw-confirm', () => {if (save()) jump(one('#saved').hidden ? 'models' : 'saved');});
  onClick('#uw-download', () => {
    const list = ['ТОНКО · Моя подборка белья'];
    for (const ref of [...saved.looks, ...saved.models]) {
      const [code, leg] = ref.split('|');
      list.push('', modelText(code));
      if (leg) list.push(' + ' + legTitle(hosiery.get(leg)), localURL('looks', lookParams(code, leg)));
      else list.push(localURL(code, {}));
    }
    const url = URL.createObjectURL(new Blob(['\uFEFF' + list.join('\r\n')], {type:'text/plain;charset=utf-8'}));
    const link = make('a','',{href:url,download:'tonko-belyo.txt'});
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  });
  function needsSavedStock() {
    if (inventory) return false;
    try {
      const refs = JSON.parse(localStorage.getItem(STORE))?.looks;
      return Array.isArray(refs) && refs.some(v => {
        if (typeof v !== 'string') return false;
        const [code, leg] = v.split('|');
        return products.has(code) && leg && !hosiery.has(leg);
      });
    } catch {return false;}
  }
  function syncSaved() {
    saved = readSaved();
    refreshSaved();
    if (savedOnly) filterCards();
  }
  async function restoreSaved() {
    if (needsSavedStock()) {
      try {await loadStock();}
      catch {announce('Для части сохранённых комплектов нужен каталог. Откройте его, когда появится связь.');}
    }
    syncSaved();
  }
  window.addEventListener('storage', event => {
    if (!event.key || event.key === STORE) restoreSaved();
  });
  reveal('#uw-saved-link, .uw-heart');

  // The filter bar and model permalink use the same state so a link works from any filtered list.
  const filters = all('[data-filter]');
  const query = one('#uw-query');
  const narrow = window.matchMedia('(max-width:700px)');
  const options = one('#uw-options'), tools = one('#uw-tools');
  function toggleTools(open) {
    options.hidden = !narrow.matches;
    tools.hidden = narrow.matches && !open;
    options.setAttribute('aria-expanded', String(!tools.hidden));
  }
  toggleTools(false);
  options.addEventListener('click', () => toggleTools(tools.hidden));
  narrow.addEventListener('change', () => toggleTools(tools.contains(document.activeElement)));
  const smallScreen = window.matchMedia('(max-width:600px)');
  let step = smallScreen.matches ? 6 : 12;
  const shortlist = {
    thin: split('WT3828 WF1822 402886 WT3438 WF1827 WT8822 PGG251 SI70V2 SBD49V SCD49V PXB112 SID91V'),
    sport: split('WT3438 GF2300 GT3370 WT3440 WT3439 GT3111 SCD49V SBD49V SID11A SBD11A SCD65B PGG251'),
    belt: split('RGC1294 RGC97P RGC2627 GID97P SI1294P SBD1294 SID91V SI70V2 PTK444'),
    series: split('SBD1294 SC1294B SI1294P SI1294V SPD1294 RGC1294 BO1294B LBD1294 LCD1294 RB1294D RI1294R RB1294F RPS1294'),
  };
  const hints = {
    thin:'Под тонкие колготки · Плоские срезы и мягкое кружево. Перед примеркой проверьте изнанку подушечкой пальца.',
    sport:'Под легинсы · Выберите разную длину и высоту боковой части. Сравните при движении.',
    belt:'К чулкам · Пояса с зажимами, бельё и декоративная подвязка. В комплектах к поясам подобраны чулки под пояс.',
    series:'Одна серия · Цветочный мотив Pretty Flowers в разных фасонах, от пояса до боди.',
  };
  const filterHint = one('#uw-filter-hint').textContent;
  const searchable = new Map(cards.map(card => [card.id, norm([card.id, order[card.dataset.line],
    card.dataset.terms, card.dataset.brand, title(card.id), field(card.id, '.uw-note'),
    field(card.id, '.uw-fit'), field(card.id, '.uw-material'), one('img', card).alt].join(' '))]));
  const filterKeys = filters.map(el => el.dataset.filter);
  const blankFilters = Object.fromEntries([...filterKeys, 'pick'].map(k => [k, null]));
  let count = step;
  let activeFilters = {};
  let filtered = [];
  const basket = [];
  smallScreen.addEventListener('change', () => {
    const atStart = count === step;
    step = smallScreen.matches ? 6 : 12;
    if (atStart) count = step;
    else count = Math.max(count, step);
    filterCards(products.get(location.hash.slice(1)));
  });
  function filterCards(target) {
    const p = params();
    activeFilters = {};
    for (const el of filters) {
      const key = el.dataset.filter, value = p.get(key);
      activeFilters[key] = all('button,option', el).some(o => o.value === value) ? value : '';
    }
    const pick = Object.hasOwn(shortlist, p.get('pick')) ? p.get('pick') : '';
    const {line, cut, brand, fabric} = activeFilters;
    const words = norm(query.value).split(' ').filter(Boolean);
    const selected = card => (!line || card.dataset.line === line || card.dataset.line === 'unisex') &&
      (!cut || card.dataset.cut === cut) && (!brand || card.dataset.brand === brand) &&
      (!fabric || card.dataset.fabric === fabric) && (!pick || shortlist[pick].includes(card.id)) &&
      (!savedOnly || saved.models.includes(card.id)) && words.every(w => searchable.get(card.id).includes(w));
    if (target && !selected(target)) {
      clearFilters();
      return filterCards(target);
    }
    for (const el of filters) {
      const v = activeFilters[el.dataset.filter];
      if (el.tagName === 'SELECT') el.value = v;
      else press(el, v);
    }
    all('[data-recommend]').forEach(b => setPressed(b, b.dataset.recommend === 'men' ?
      line === 'men' && fabric === 'lace' && !pick && !cut && !brand : b.dataset.recommend === pick));
    setPressed(one('#uw-favorites'), savedOnly);
    filtered = cards.filter(selected);
    const n = filtered.length;
    if (target) count = Math.max(count, (1 + Math.floor(filtered.indexOf(target) / step)) * step);
    const visible = new Set(filtered.slice(0, count));
    cards.forEach(c => {c.hidden = !visible.has(c);});
    one('#uw-count').textContent = n > count ? 'Показано ' + count + ' из ' + n : 'Найдено · ' + n;
    one('#uw-filter-hint').textContent = hints[pick] || (savedOnly ? 'Сохранённые модели в этом браузере. Готовые комплекты — в «Моей подборке».' : filterHint);
    const isActive = !!(line || cut || brand || fabric || pick || savedOnly || words.length);
    one('#uw-reset').disabled = !isActive;
    const extra = [cut, brand, words.length, pick, savedOnly].filter(Boolean).length;
    options.textContent = 'Поиск и фильтры' + (extra ? ' · ' + extra : '');
    one('#uw-next').hidden = count >= n;
    one('#uw-next').textContent = 'Показать ещё · ' + Math.min(step, Math.max(0, n - count));
    one('#uw-collapse').hidden = count <= step || n <= step;
    one('.uw-more').hidden = n <= step;
    one('#uw-empty').hidden = !!n;
    if (!n) one('#uw-empty p').textContent = savedOnly && !saved.models.length ?
      'Сохранённых моделей пока нет. Нажмите на сердце у фотографии.' : 'Нет моделей с такими условиями. Попробуйте убрать один фильтр.';
  }
  function clearFilters(hash = null) {
    count = step;
    query.value = '';
    savedOnly = false;
    route(blankFilters, hash);
  }
  function changeFilter(key, value) {
    count = step;
    route({[key]:value}, 'models');
    filterCards();
  }
  for (const el of filters) {
    if (el.tagName === 'SELECT') el.addEventListener('change', () => changeFilter(el.dataset.filter, el.value));
    else all('button', el).forEach(b => b.addEventListener('click', () => changeFilter(el.dataset.filter, b.value)));
  }
  all('[data-recommend]').forEach(b => b.addEventListener('click', () => {
    const current = b.getAttribute('aria-pressed') === 'true';
    clearFilters('models');
    if (!current) route(b.dataset.recommend === 'men' ? {line:'men',fabric:'lace'} : {pick:b.dataset.recommend});
    filterCards();
  }));
  query.addEventListener('input', () => {
    count = step;
    if (products.has(location.hash.slice(1))) route({}, 'models');
    filterCards();
  });
  onClick('#uw-favorites', () => {
    const next = !savedOnly;
    clearFilters('models');
    savedOnly = next;
    filterCards();
  });
  for (const id of ['#uw-reset','#uw-empty button','#uw-collapse']) onClick(id, () => {
    if (id === '#uw-collapse') {count = step; route({}, 'models');}
    else clearFilters('models');
    filterCards();
    jump('models');
  });
  onClick('#uw-next', () => {
    const first = filtered[count];
    count += step;
    filterCards();
    if (first) jump(first.id);
  });
  function paintBasket() {
    one('#uw-basket').hidden = !basket.length;
    one('#uw-picked').textContent = basket.map(description).join(' + ') + (basket.length === 1 ? ' · Выберите ещё одну модель' : '');
    one('#uw-ready').hidden = basket.length !== 2;
    if (basket.length === 2) one('#uw-ready').href = localURL('compare', {a:basket[0], b:basket[1]});
    for (const card of cards) {
      const button = one('[data-pick]', card);
      const yes = basket.includes(card.id);
      setPressed(button, yes);
      button.textContent = yes ? 'Выбрано ✓' : 'Сравнить';
      button.setAttribute('aria-label', (yes ? 'Снять выбор' : 'Сравнить') + ' · ' + card.id);
    }
  }
  function pick(code) {
    const i = basket.indexOf(code);
    if (i >= 0) basket.splice(i, 1);
    else {
      if (basket.length === 2) basket.shift();
      basket.push(code);
    }
    paintBasket();
    if (basket.length === 2) compareChosen();
  }
  function compareChosen() {
    const [a,b] = basket;
    route({a,b,duo:null,view:null}, 'compare', true);
    showComparison(a, b);
    jump('compare');
  }
  onClick('#uw-ready', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    compareChosen();
  });
  onClick('#uw-unpick', () => {basket.length = 0; paintBasket(); jump('models');});
  onClick('.uw-cards', event => {
    const button = event.target.closest('button'), card = button?.closest('.uw-card');
    if (!card) return;
    if (button.hasAttribute('data-pick')) pick(card.id);
    if (button.hasAttribute('data-wear')) wear(card.id);
    if (button.hasAttribute('data-star')) {
      const index = filtered.indexOf(card);
      if (save('models',card.id) && card.hidden) {
        const next = filtered[Math.min(index, filtered.length - 1)];
        if (next) one('[data-star]',next).focus();
        else one('#uw-favorites').focus();
      }
    }
  });
  reveal('.uw-filters, #uw-reset, .uw-card-actions');

  // Front, back, or explicitly labelled details. Missing views are never guessed.
  const sides = one('#uw-side');
  const selectA = one('#uw-a'), selectB = one('#uw-b');
  selectModel(selectA);
  selectModel(selectB);
  const comparison = one('.uw-two');
  const two = all('.uw-duo:first-child figure').map(figure => figure.cloneNode(true));
  comparison.replaceChildren(...two);
  let angle = 'front';
  function compareParams() {
    return {a:selectA.value, b:selectB.value, view:angle === 'front' ? null : angle, duo:null};
  }
  function showComparison(a, b, view = 'front', sync = false) {
    const preset = groups.find(g => g.codes.includes(a) && g.codes.includes(b));
    selectA.value = a;
    selectB.value = b;
    for (const select of [selectA, selectB]) {
      const other = select === selectA ? b : a;
      for (const o of select.options) o.disabled = o.value === other;
    }
    press(one('#uw-topics'), preset?.id);
    const views = sharedViews(...[a,b].map(code => pictures.get(code).map(p => p.view)));
    const choice = views.find(([key]) => key === view) || views[0];
    angle = choice[0];
    const hadFocus = sides.contains(document.activeElement);
    sides.replaceChildren(...views.map(([key, label]) => make('button', label, {
      type:'button', value:key, 'aria-pressed':String(key === angle),
    })));
    if (hadFocus) one('[aria-pressed="true"]',sides).focus({preventScroll:true});
    for (const [i, code] of [a,b].entries()) {
      const el = two[i];
      const shot = pictures.get(code)[choice[2+i]];
      el.dataset.model = code;
      frame(one('.uw-photo', el), shot, code, choice[2+i]);
      const caption = one('figcaption',el);
      caption.replaceChildren(make('span', products.get(code).dataset.brand + ' · ' + shot.view), byCode(code));
    }
    const details = one('#uw-difference');
    const sideBySide = make('dl');
    for (const [name, cls] of [['Посадка','.uw-fit'],['Полотно','.uw-fabric'],['Состав','.uw-material'],['На примерке','.uw-tip']]) {
      const row = make('div');
      const fields = [field(a,cls), field(b,cls)];
      row.append(make('dt',name), ...fields.map((s,i) => {
        const dd = make('dd');
        dd.append(make('span',[a,b][i] + '. ',{class:'uw-sr'}), document.createTextNode(s));
        return dd;
      }));
      sideBySide.append(row);
    }
    details.replaceChildren();
    if (preset) details.append(make('h3',preset.title),make('p',preset.text));
    if (!views.some(v => v[0] === 'back')) {
      details.append(make('p','Вида сзади для обеих моделей нет. Остальные фотографии можно посмотреть по отдельности в карточках.',{class:'uw-footnote'}));
    }
    details.append(sideBySide);
    if (sync) route(compareParams(), 'compare');
  }
  function followComparison() {
    const p = params();
    const preset = groups.find(g => g.id === p.get('duo')) || groups[0];
    const a = p.get('a'), b = p.get('b');
    const codes = a !== b && products.has(a) && products.has(b) ? [a, b] : preset.codes;
    const view = p.get('view');
    showComparison(...codes, view === '1' ? 'back' : view);
  }
  all('#uw-topics button').forEach(b => b.addEventListener('click', () => {
    const preset = groups.find(g => g.id === b.value);
    showComparison(...preset.codes, angle);
    route({duo:preset.id,a:null,b:null,view:angle === 'front' ? null : angle},'compare');
  }));
  for (const select of [selectA, selectB]) select.addEventListener('change', () => {
    showComparison(selectA.value, selectB.value, angle, true);
  });
  onClick('#uw-side', event => {
    const b = event.target.closest('button');
    if (b) showComparison(selectA.value, selectB.value, b.value, true);
  });
  one('#uw-comparisons').hidden = true;
  reveal('.uw-toolbar, #uw-pair');

  // No field for a body measurement is ever used by route(), localURL() or save().
  const measure = one('#uw-hips'), sized = one('#uw-size-code');
  const dimensions = {hips:'Бёдра', waist:'Талия'};
  const labels = {hips:'Обхват бёдер', waist:'Обхват талии'};
  let dimension, sizeCode;
  selectModel(sized, true);
  function lookup() {
    const sizes = sizeMatch(measure.value, charts[sizeCode][dimension]);
    const output = one('#uw-result');
    measure.setAttribute('aria-invalid', String(sizes === false));
    for (const row of all('.uw-chart tbody tr')) {
      row.classList.toggle('is-fit', !!sizes && sizes.includes(one('th',row).textContent));
    }
    if (sizes === null) output.textContent = '';
    else if (sizes === false) output.textContent = 'Введите обхват в сантиметрах, например 94 или 94,5.';
    else if (!sizes.length) output.textContent = 'Эта мерка не входит в указанные интервалы для ' + sizeCode + '. Сверьтесь с таблицей марки.';
    else output.textContent = 'По таблице ' + sizeCode + ' — ' + sizes.join(' и ') +
      (sizes.length > 1 ? '. Мерка попадает в оба диапазона.' : '.');
  }
  function showChart(code, part) {
    const chart = charts[code];
    const key = Array.isArray(chart[part]) ? part : chart.hips ? 'hips' : 'waist';
    if (dimension !== key || sizeCode !== code) measure.value = '';
    dimension = key;
    sizeCode = code;
    sized.value = code;
    const choices = Object.keys(dimensions).filter(k => chart[k]);
    const buttons = one('#uw-dimension');
    const hadFocus = buttons.contains(document.activeElement);
    buttons.hidden = choices.length < 2;
    buttons.replaceChildren(...choices.map(k => make('button', dimensions[k], {type:'button',value:k,
      'aria-pressed':String(key === k)})));
    if (hadFocus) one('[aria-pressed="true"]',buttons).focus({preventScroll:true});
    one('#uw-tape').textContent = key === 'hips' ?
      'Измерьте бёдра по самой широкой части. Держите ленту горизонтально, не затягивая её.' :
      'Измерьте талию в самом узком месте. Дышите свободно и держите ленту параллельно полу.';
    measure.placeholder = key === 'hips' ? '94' : '82';
    one('label[for="uw-hips"]').textContent = labels[key] + ', см';
    one('#uw-qualifier').textContent = chart.note;
    one('#uw-qualifier').hidden = !chart.note;
    one('#uw-back-fit').hidden = code !== garment.value;
    one('#uw-size-go').href = '#' + code;
    one('#uw-size-go').textContent = 'К модели ' + code + ' ↑';
    one('#uw-chart-go').href = chart.link;
    one('.uw-chart caption').textContent = chart.label + ' · ' + code;
    one('.uw-chart thead th:last-child').textContent = labels[key];
    one('.uw-chart tbody').replaceChildren(...chart[key].map(([name,lo,hi]) => {
      const row = make('tr');
      row.append(make('th', name, {scope:'row'}), make('td', lo + '–' + hi + ' см'));
      return row;
    }));
    lookup();
  }
  onClick('#uw-dimension', event => {
    const b = event.target.closest('button');
    if (b) showChart(sized.value,b.value);
  });
  sized.addEventListener('change', () => {
    showChart(sized.value);
    route({size:sized.value}, 'size');
  });
  measure.addEventListener('input', lookup);
  onClick('#uw-clear', () => {measure.value = ''; lookup(); measure.focus();});
  reveal('.uw-measure, .uw-size-select');

  for (const link of all('[data-copy]')) link.addEventListener('click', async () => {
    const isLook = link.dataset.copy === 'look';
    const result = one(isLook ? '.uw-direction .uw-feedback' : '#compare .uw-feedback');
    const url = isLook ? localURL('looks', lookParams(garment.value,layer.value)) : localURL('compare',compareParams());
    try {
      await navigator.clipboard.writeText(url);
      result.textContent = isLook ? 'Ссылка на комплект скопирована.' : 'Ссылка на сравнение скопирована.';
    } catch {
      const copy = make('input','',{type:'text',readonly:'','aria-label':'Ссылка для копирования',value:url});
      result.replaceChildren('Скопируйте ссылку вручную.', copy);
      copy.select();
    }
  });

  let navigation = 0;
  async function follow() {
    const sequence = ++navigation;
    const leg = params().get('leg');
    if ((!inventory && leg && !hosiery.has(leg)) || needsSavedStock()) {
      const feedback = one('.uw-direction .uw-feedback');
      feedback.textContent = 'Загружаем каталог…';
      try {await loadStock();}
      catch {announce('Каталог недоступен. Готовые комплекты можно смотреть без него.');}
      if (sequence !== navigation) return;
      saved = readSaved();
    }
    const id = location.hash.slice(1);
    const card = products.get(id);
    const code = params().get('size');
    filterCards(card);
    followLook();
    followComparison();
    showChart(Object.hasOwn(charts,code) ? code : 'WF1827', code === sizeCode ? dimension : undefined);
    refreshSaved();
    if (id && document.getElementById(id) && root.contains(document.getElementById(id))) {
      requestAnimationFrame(() => jump(id, false));
    }
  }
  // A hash can refer to an item currently hidden by a filter. Reveal it before the browser scrolls.
  window.addEventListener('hashchange', follow);
  window.addEventListener('popstate', follow);
  window.addEventListener('pageshow', event => {
    if (event.persisted) restoreSaved();
  });
  window.addEventListener('pagehide', () => {measure.value = ''; lookup();});
  follow();
})();
