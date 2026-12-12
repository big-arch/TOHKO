(function (win) {
  'use strict';
  const choices = {
    cut: {mini:'Мини', midi:'Миди', shorts:'Шорты'},
    shoe: {pumps:'Лодочки', boots:'Сапоги', loafers:'Лоферы'},
    tone: {black:'Чёрный', coffee:'Кофе', wine:'Бордо', cherry:'Вишня', blue:'Синий', ivory:'Слоновая кость'},
    print: {plain:'Гладкие', dot:'Горошек', net:'Сетка', star:'Звёзды', argyle:'Ромбы'},
    den: {10:'10',20:'20',40:'40',80:'80'}
  };
  const legends = {cut:'Одежда',shoe:'Обувь',tone:'Цвет',print:'Рисунок',den:'Плотность, DEN'};
  const colors = {black:'#17151d', coffee:'#63372a', wine:'#711732', cherry:'#bb1830', blue:'#243c7b', ivory:'#fff6e3'};
  const opacity = {10:.27,20:.48,40:.72,80:.94};
  const models = [
    {cut:'mini', shoe:'pumps', tone:'black', print:'dot', den:'20'},
    {cut:'mini', shoe:'boots', tone:'wine', print:'plain', den:'40'},
    {cut:'shorts', shoe:'loafers', tone:'blue', print:'argyle', den:'40'},
    {cut:'midi', shoe:'pumps', tone:'cherry', print:'plain', den:'80'},
    {cut:'mini', shoe:'boots', tone:'black', print:'plain', den:'40'}
  ];
  const names = ['Горошек и мини','Винный акцент','Городские шорты','Вишня и миди','Чёрная классика'];
  const keys = Object.keys(choices);
  const base = 'tonko-look.v1.';
  const params = look => new URLSearchParams(keys.map(k => [k,look[k]])).toString();
  const describe = look => keys.map(k => choices[k][look[k]] + (k === 'den' ? ' DEN' : '')).join(' · ');
  function fromQuery(query) {
    const input = new URLSearchParams(query);
    return Object.fromEntries(keys.map(k => [k, Object.hasOwn(choices[k],input.get(k)) ? input.get(k) : models[0][k]]));
  }
  function compare(look) {
    return [look, {...look, print:'plain', den: Number(look.den) >= 40 ? '10' : '80'},
      {...look, print:look.print === 'dot' ? 'net' : 'dot', den:'20'}];
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = {choices, fromQuery, params, compare, describe};
  if (!win) return;

  const $ = id => document.getElementById(id);
  const button = label => {
    const item = document.createElement('button');
    item.type = 'button';
    item.textContent = label;
    return item;
  };
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const home = $('fit-crop');
  if (home) {
    const zoom = document.querySelector('.fit-crops');
    const link = $('fit-start');
    const original = home.querySelector('img');
    const points = {all:'50% 50%', dot:'13% 0%', net:'59% 0%', star:'96% 0%'};
    zoom.hidden = false;
    zoom.addEventListener('click', event => {
      const key = event.target.dataset.crop;
      if (!Object.hasOwn(points, key)) return;
      for (const item of zoom.children) item.setAttribute('aria-pressed', String(item.dataset.crop === key));
      original.style.transformOrigin = points[key];
      home.classList.toggle('is-detail', key !== 'all');
      original.sizes = key === 'all' ? '(max-width: 540px) 100vw, 50vw' : '1200px';
      link.href = 'fitting.html' + (key === 'all' ? '' : '?print=' + key);
      link.textContent = key === 'all' ? 'Открыть примерочную →' : 'Примерить ' + ({dot:'горошек',net:'сетку',star:'звёзды'})[key] + ' →';
    });
    return;
  }
  const shelf = $('saved-looks');
  const current = $('fit-preview');
  if (!shelf && !current) return;

  function refreshShelf() {
    const entries = [];
    const status = $('looks-status');
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (!key?.startsWith(base)) continue;
        const look = fromQuery(key.slice(base.length));
        if (base + params(look) === key) entries.push({look,key,time:Number(localStorage.getItem(key))});
      }
    } catch { status.textContent = 'Браузер ограничил доступ к сохранённым образам.'; return; }
    shelf.replaceChildren();
    $('looks-empty').hidden = entries.length > 0;
    for (const {look,key} of entries.sort((a,b) => b.time-a.time)) {
      const entry = document.createElement('article');
      entry.className = 'pair-entry';
      const swatch = document.createElement('a');
      swatch.className = 'look-preview';
      swatch.href = 'fitting.html?' + params(look);
      swatch.setAttribute('aria-label', 'Примерить. ' + describe(look));
      illustration(swatch, look);
      const info = document.createElement('div');
      const title = document.createElement('h3');
      title.textContent = choices.cut[look.cut] + ' и ' + choices.shoe[look.shoe].toLowerCase();
      const label = document.createElement('p');
      label.textContent = [choices.tone[look.tone],choices.print[look.print],look.den + ' DEN'].join(' · ');
      const actions = document.createElement('div');
      actions.className = 'pair-links';
      const open = document.createElement('a');
      open.href = swatch.href;
      open.textContent = 'Примерить →';
      const drop = button('Удалить');
      drop.onclick = () => {
        try { localStorage.removeItem(key); }
        catch { status.textContent = 'Не удалось удалить образ.'; return; }
        refreshShelf();
        status.textContent = 'Образ удалён.';
        ($('saved-looks').querySelector('a') || document.querySelector('#looks a')).focus({preventScroll:true});
      };
      actions.append(open, drop);
      info.append(title, label, actions);
      entry.append(swatch, info);
      shelf.append(entry);
    }
  }
  if (shelf) {
    refreshShelf();
    addEventListener('pageshow',refreshShelf);
    addEventListener('storage', e => { if (!e.key || e.key.startsWith(base)) refreshShelf(); });
    return;
  }

  let look = fromQuery(location.search);
  let preset = Math.max(0,models.findIndex(m => params(m) === params(look)));
  const status = $('fit-status');
  const save = $('fit-save');
  const dialog = $('fit-dialog');
  const advice = {
    mini:'С коротким подолом хорошо виден рисунок на бедре. Посмотрите, как меняется его масштаб вблизи.',
    midi:'В разрезе миди заметнее всего цвет. Попробуйте оттенок в тон обуви, а затем контрастный.',
    shorts:'Широкий край шорт оставляет много места для геометрии. Сравните сетку с мелким горошком.'
  };
  function illustration(host, state) {
    const figure = host.querySelector('.fit-figure') || host.appendChild($('fit-figure').content.firstElementChild.cloneNode(true));
    figure.style.setProperty('--tint', colors[state.tone]);
    figure.style.setProperty('--density', opacity[state.den]);
    const pattern = figure.querySelector('.fit-print');
    const fill = state.print === 'plain' ? 'none' : 'url(#' + state.print + ')';
    if (pattern.getAttribute('fill') !== fill) {
      pattern.setAttribute('fill', fill);
      if (fill !== 'none' && !reduced.matches && host === current) pattern.animate?.([{opacity:0},{opacity:1}],{duration:240});
    }
    for (const piece of figure.querySelectorAll('[data-piece]')) {
      const key = piece.dataset.piece;
      if (piece.getAttribute('href') === '#' + state[key]) continue;
      piece.setAttribute('href', '#' + state[key]);
      if (!reduced.matches && host === current) {
        piece.getAnimations?.().forEach(a => a.cancel());
        piece.animate?.([{opacity:.32, transform:key === 'cut' ? 'translateY(-13px)' : 'translateX(13px)'},{opacity:1,transform:'none'}],{duration:260,easing:'ease-out'});
      }
    }
  }
  function showSaved() {
    let saved = false;
    try { saved = Boolean(localStorage.getItem(base+params(look))); } catch { /* Saving reports the error. */ }
    save.setAttribute('aria-pressed', String(saved));
    save.textContent = saved ? '✓ В гардеробе' : 'Сохранить образ';
    save.title = saved ? 'Убрать образ из гардероба' : 'Сохранить образ';
  }
  const controls = $('fit-options');
  function render() {
    illustration(current, look);
    current.setAttribute('aria-label', 'Эскиз. ' + describe(look));
    for (const input of controls.querySelectorAll('input')) input.checked = look[input.name] === input.value;
    $('fit-tone').textContent = choices.tone[look.tone];
    $('fit-catalog').textContent = 'Колготки ' + look.den + ' DEN →';
    $('fit-catalog').href = 'catalog.html?' + new URLSearchParams({kind:'колготки',den:look.den}) + '#catalog-collection';
    $('fit-preset').textContent = params(models[preset]) === params(look) ? names[preset] : 'Мой вариант';
    $('fit-advice').textContent = look.cut === 'midi' && look.shoe === 'boots' ?
      'Сапоги закрывают почти всю пару. Смените их на лодочки, чтобы увидеть рисунок от подола до щиколотки.' :
      look.print !== 'plain' && look.den === '80' ? 'На плотном тёмном фоне рисунок выглядит сдержаннее. Выберите 20 DEN, чтобы усилить контраст.' :
      look.print === 'plain' && look.cut === 'mini' ? 'Сравните гладкие колготки в тон обуви с цветными. Посмотрите, куда прежде всего падает взгляд.' : advice[look.cut];
    status.textContent = '';
    showSaved();
  }
  function choose(next) {
    look = {...next};
    const matching = models.findIndex(m => params(m) === params(look));
    if (matching >= 0) preset = matching;
    history.replaceState(null, '', location.pathname + '?' + params(look));
    render();
  }
  for (const key of keys) {
    const fieldset = document.createElement('fieldset');
    const legend = document.createElement('legend');
    legend.textContent = legends[key];
    const options = document.createElement('div');
    options.className = 'fit-choices fit-' + key;
    if (key === 'tone') {
      const tone = document.createElement('span');
      tone.id = 'fit-tone';
      legend.append(tone);
    }
    for (const [value,text] of Object.entries(choices[key])) {
      const label = document.createElement('label');
      const input = document.createElement('input');
      input.type = 'radio'; input.name = key; input.value = value;
      input.setAttribute('aria-label', key === 'den' ? text + ' DEN' : text);
      const name = document.createElement('span');
      name.textContent = text;
      if (key === 'tone') {
        label.style.setProperty('--chip',colors[value]);
        label.title = text;
      }
      input.addEventListener('change', () => { if (input.checked) choose({...look, [key]:value}); });
      label.append(input,name);
      options.append(label);
    }
    fieldset.append(legend, options);
    controls.append(fieldset);
  }
  function changePreset(i) {
    preset = (i + models.length) % models.length;
    choose(models[preset]);
  }
  $('fit-back').onclick = () => changePreset(preset-1);
  $('fit-forward').onclick = () => changePreset(preset+1);
  document.querySelectorAll('[data-fit-preset]').forEach(a => a.addEventListener('click', e => {
    e.preventDefault();
    changePreset(Number(a.dataset.fitPreset));
    $('fit-title').tabIndex = -1;
    $('fit-title').focus({preventScroll:true});
    document.querySelector('.fit-room').scrollIntoView({block:'start', behavior:reduced.matches?'instant':'smooth'});
  }));
  $('fit-zoom').onclick = e => {
    const zoom = current.classList.toggle('fit-closeup');
    e.currentTarget.setAttribute('aria-pressed',String(zoom));
    e.currentTarget.title = zoom ? 'Весь образ' : 'Увеличить эскиз';
    e.currentTarget.setAttribute('aria-label', e.currentTarget.title);
  };
  $('fit-compare').onclick = () => {
    const row = $('fit-three');
    row.replaceChildren();
    for (const [index,variant] of compare(look).entries()) {
      const action = button('');
      illustration(action,variant);
      const desc = document.createElement('span');
      desc.textContent = choices.print[variant.print] + ' · ' + variant.den + ' DEN';
      const hint = document.createElement('small');
      hint.textContent = index ? 'Примерить' : 'Ваш выбор';
      action.append(desc,hint);
      action.onclick = () => { choose(variant); dialog.close(); };
      row.append(action);
    }
    dialog.showModal();
  };
  $('fit-close').onclick = () => dialog.close();
  save.onclick = () => {
    const key = base + params(look);
    try {
      if (localStorage.getItem(key)) {
        localStorage.removeItem(key);
        status.textContent = 'Образ убран из гардероба.';
      } else {
        localStorage.setItem(key, String(Date.now()));
        status.textContent = 'Сохранено в «Моих образах» в этом браузере.';
      }
      showSaved();
    } catch { status.textContent = 'Браузер не разрешил сохранение. Скопируйте ссылку на образ.'; }
  };
  $('fit-share').onclick = async () => {
    const url = new URL('fitting.html?' + params(look),location.href);
    try {
      await navigator.clipboard.writeText(url.href);
      status.textContent = 'Ссылка на этот образ скопирована.';
    } catch {
      const input = document.createElement('input');
      input.readOnly = true; input.value = url.href;
      input.setAttribute('aria-label','Ссылка на образ для копирования');
      status.replaceChildren('Скопируйте ссылку вручную.', input);
      input.focus(); input.select();
    }
  };
  addEventListener('storage', e => { if (!e.key || e.key.startsWith(base)) showSaved(); });
  addEventListener('pageshow',showSaved);
  $('fit-controls').hidden = false;
  render();
})(typeof window === 'undefined' ? null : window);
