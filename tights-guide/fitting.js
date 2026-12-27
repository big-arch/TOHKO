(function (win) {
  'use strict';
  const choices = {
    cut: {mini:'Мини', midi:'Миди', shorts:'Шорты', pencil:'Юбка-карандаш', plaid:'Юбка в клетку', denim:'Шорты из денима'},
    shoe: {pumps:'Лодочки', boots:'Сапоги', loafers:'Лоферы', trainers:'Кеды'},
    tone: {black:'Чёрный', graphite:'Графит', mist:'Серый', coffee:'Кофе', bronze:'Бронза', sand:'Бежевый', ivory:'Слоновая кость',
      wine:'Бордо', cherry:'Вишня', berry:'Фуксия', plum:'Слива', blue:'Синий', sky:'Лазурный', forest:'Хвоя'},
    print: {plain:'Гладкие', dot:'Горошек', net:'Сетка', fine:'Мелкая сетка', star:'Звёзды', argyle:'Ромбы', rib:'Рубчик',
      lace:'Кружево', heart:'Сердца', flower:'Цветы', pin:'Полоска', check:'Клетка', bow:'Банты', stocking:'Имитация чулок'},
    den: {8:'8',10:'10',15:'15',20:'20',30:'30',40:'40',60:'60',80:'80',100:'100',150:'150'}
  };
  const menswear = {
    ...choices,
    cut: {short:'Короткие',regular:'Средние',bermuda:'Бермуды',jeans:'Джинсовые',sport:'Спортивные',cargo:'Карго'},
    shoe: {loafers:'Лоферы',sneakers:'Кеды',chelsea:'Челси',laced:'Ботинки'}
  };
  const tops = {
    woman: {blouse:'Блуза', scarf:'Блуза с бантом', roll:'Водолазка', mariner:'Тельняшка', gilet:'Жилет', jacket:'Жакет'},
    man: {polo:'Поло', tee:'Футболка', roll:'Водолазка', rugby:'Регби', vest:'Жилет', zip:'Олимпийка'}
  };
  const surface = {matte:'Матовая', satin:'С блеском', glitter:'С люрексом'};
  const shades = {auto:'Авторский цвет', milk:'Молочный', camel:'Карамель', garnet:'Гранат', pine:'Хвоя', ocean:'Синий', coal:'Антрацит'};
  const dyes = {milk:'#eee4ce',camel:'#b6805b',garnet:'#983047',pine:'#285349',ocean:'#354467',coal:'#272732'};
  const signature = {blouse:'milk',polo:'ocean',scarf:'garnet',roll:'garnet',mariner:'ocean',gilet:'camel',jacket:'coal',
    tee:'milk',rugby:'pine',vest:'camel',zip:'coal'};
  const forModel = model => model === 'man' ? menswear : choices;
  const legends = {cut:'Низ',shoe:'Обувь',tone:'Цвет',print:'Рисунок',den:'Плотность, DEN',
    top:'Верх',cloth:'Цвет верха',hem:'Цвет низа',finish:'Поверхность'};
  const colors = {black:'#13121b', graphite:'#35333d', mist:'#807e89', coffee:'#593326', bronze:'#a06239', sand:'#deab7b', ivory:'#fff6e3',
    wine:'#731b38', cherry:'#c91a33', berry:'#cf2370', plum:'#5e285b', blue:'#2c427a', sky:'#25869c', forest:'#195146'};
  const opacity = {8:.20,10:.27,15:.36,20:.46,30:.60,40:.71,60:.82,80:.90,100:.95,150:.99};
  const womensLooks = [
    {cut:'mini', shoe:'pumps', tone:'black', print:'dot', den:'20'},
    {top:'roll',cut:'mini', shoe:'boots', tone:'wine', print:'plain', den:'40'},
    {top:'gilet',cut:'shorts', shoe:'loafers', tone:'blue', print:'argyle', den:'40'},
    {top:'jacket',cut:'midi', shoe:'pumps', tone:'cherry', print:'plain', den:'80'},
    {cut:'mini', shoe:'boots', tone:'black', print:'plain', den:'40'},
    {top:'mariner',cut:'denim',shoe:'trainers',tone:'graphite',print:'fine',den:'15'},
    {top:'scarf',hem:'garnet',cut:'pencil',shoe:'pumps',tone:'coffee',print:'pin',den:'20',finish:'satin'},
    {top:'jacket',cloth:'garnet',cut:'mini',shoe:'pumps',tone:'ivory',print:'flower',den:'60'},
    {top:'roll',cloth:'milk',cut:'plaid',shoe:'loafers',tone:'wine',print:'rib',den:'100'},
    {top:'gilet',cloth:'coal',cut:'shorts',shoe:'pumps',tone:'black',print:'star',den:'30',finish:'glitter'}
  ];
  const mensLooks = [
    {model:'man', cut:'regular', shoe:'loafers', tone:'black', print:'dot', den:'20'},
    {model:'man', top:'tee',cut:'short', shoe:'sneakers', tone:'black', print:'plain', den:'20'},
    {model:'man', cut:'bermuda', shoe:'loafers', tone:'blue', print:'argyle', den:'40'},
    {model:'man', top:'vest', cut:'regular', shoe:'chelsea', tone:'coffee', print:'plain', den:'40'},
    {model:'man', top:'roll',cut:'short', shoe:'loafers', tone:'wine', print:'plain', den:'80'},
    {model:'man', top:'zip',cut:'sport',shoe:'sneakers',tone:'graphite',print:'rib',den:'100'},
    {model:'man', top:'rugby',cut:'jeans',shoe:'sneakers',tone:'mist',print:'plain',den:'60'},
    {model:'man', top:'tee',cloth:'pine',cut:'cargo',shoe:'laced',tone:'forest',print:'rib',den:'150'},
    {model:'man', top:'vest',cloth:'ocean',hem:'coal',cut:'regular',shoe:'loafers',tone:'blue',print:'pin',den:'15',finish:'satin'},
    {model:'man', top:'roll',cloth:'coal',cut:'jeans',shoe:'laced',tone:'black',print:'check',den:'30'}
  ];
  const galleries = {
    woman: {looks:womensLooks, names:['Горошек и мини','Винный акцент','Городские шорты','Вишня и миди','Чёрная классика',
      'Мелкая сетка и деним','Шёлк и тонкая полоска','Цветочный мотив','Клетка и рубчик','Вечерние звёзды']},
    man: {looks:mensLooks, names:['Горошек и лоферы','Шорты и белые кеды','Бермуды и ромбы','Челси и кофе','Винный акцент',
      'Спортивная форма','Полоска и деним','Хвойная гамма','Линии на синем','Клетка и ботинки']}
  };
  const gender = look => look.model === 'man' ? 'man' : 'woman';
  const keys = Object.keys(choices);
  const additions = state => ({top:tops[gender(state)], cloth:shades, hem:{...shades,auto:'Исходный цвет'}, finish:surface});
  const valueOf = (state,key) => state[key] || Object.keys(additions(state)[key])[0];
  const base = 'tonko-look.v1.';
  // Default optional layers never change the canonical key of an older saved outfit.
  const params = look => {
    const query = new URLSearchParams(keys.map(k => [k,look[k]]));
    if (look.model === 'man') query.set('model','man');
    for (const [key, options] of Object.entries(additions(look))) {
      if (Object.hasOwn(options, look[key]) && look[key] !== Object.keys(options)[0]) query.set(key, look[key]);
    }
    return query.toString();
  };
  const describe = look => {
    const options = forModel(look.model);
    const top = valueOf(look,'top');
    return [look.model === 'man' ? 'Парень' : 'Девушка',tops[gender(look)][top],shades[look.cloth||signature[top]],
      options.cut[look.cut],look.hem && shades[look.hem], options.shoe[look.shoe], 'Колготки', choices.tone[look.tone],
      choices.print[look.print],look.den + ' DEN', surface[valueOf(look,'finish')]].filter(Boolean).join(' · ');
  };
  function fromQuery(query) {
    const input = new URLSearchParams(query);
    const male = input.get('model') === 'man';
    const clean = {...(male ? mensLooks[0] : womensLooks[0])};
    const available = {...forModel(clean.model), ...additions(clean)};
    for (const [key, options] of Object.entries(available)) {
      const value = input.get(key);
      if (Object.hasOwn(options,value) && (keys.includes(key) || value !== Object.keys(options)[0])) clean[key] = value;
    }
    return clean;
  }
  function compare(look) {
    return [look, {...look, den: Number(look.den) >= 40 ? '15' : '80'},
      {...look, print:look.print === 'plain' ? 'dot' : 'plain'}];
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = {
    choices, forModel, fromQuery, params, compare, describe, additions, galleries, valueOf, colors, opacity
  };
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
      original.sizes = key === 'all' ? '(max-width: 760px) 100vw, 58vw' : '1200px';
      link.href = 'fitting.html' + (key === 'all' ? '' : '?print=' + key);
      link.textContent = key === 'all' ? 'Открыть примерочную' : 'Примерить ' + ({dot:'горошек',net:'сетку',star:'звёзды'})[key];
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
      const options = forModel(look.model);
      const top = valueOf(look,'top');
      const bottom = look.model === 'man' && !['bermuda','cargo'].includes(look.cut) ?
        options.cut[look.cut] + ' шорты' : options.cut[look.cut];
      title.textContent = [tops[gender(look)][top], bottom, options.shoe[look.shoe]].join(' · ');
      const label = document.createElement('p');
      label.textContent = 'Верх — ' + shades[look.cloth || signature[top]].toLowerCase() + (look.hem ? ', низ — ' + shades[look.hem].toLowerCase() : '') + '. Колготки — ' +
        [choices.tone[look.tone].toLowerCase(),choices.print[look.print].toLowerCase(),look.den + ' DEN',({matte:'матовые', satin:'с блеском', glitter:'с люрексом'})[valueOf(look,'finish')]].join(' · ');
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
  const lastClothes = {woman:womensLooks[0], man:mensLooks[0]};
  const presetFor = state => galleries[gender(state)].looks.findIndex(item => params(item) === params(state));
  let preset = Math.max(0,presetFor(look));
  const status = $('fit-status');
  const save = $('fit-save');
  const dialog = $('fit-dialog');
  const advice = {
    short:'Короткие шорты открывают бедро. Сравните мелкий рисунок с гладкой парой и посмотрите, как меняется силуэт.',
    regular:'Шорты до середины бедра оставляют место для рисунка. Попробуйте белые кеды для контраста или лоферы в тон.',
    bermuda:'Бермуды доходят до колена. Лоферы оставляют открытой щиколотку, а челси продолжают линию тёмных колготок.',
    mini:'С коротким подолом хорошо виден рисунок на бедре. Посмотрите, как меняется его масштаб вблизи.',
    midi:'В разрезе миди заметнее всего цвет. Попробуйте оттенок в тон обуви, а затем контрастный.',
    plaid:'Клетка уже задаёт ритм. Однотонные колготки оставят акцент на юбке, а мелкий рубчик повторит вертикали складок.',
    pencil:'Прямая юбка закрывает часть рисунка. Примерьте мелкую полоску с лодочками и посмотрите на линию от колена к мыску.',
    denim:'У синего денима заметный край. Сравните его с серой полупрозрачной парой и плотной цветной.',
    sport:'Светлый кант шорт перекликается с кедами. На этом фоне хорошо видна разница между графитом и чёрным.',
    cargo:'Объёмные карманы утяжеляют верхнюю часть силуэта. Гладкая пара и ботинки в тон помогут собрать образ.',
    jeans:'Подвёрнутый деним хорошо обрамляет мелкий рисунок. Сравните рубчик и тонкую сетку в увеличении.',
    shorts:'Широкий край шорт оставляет много места для геометрии. Сравните сетку с мелким горошком.'
  };
  function svgNode(tag,attrs) {
    const el = document.createElementNS('http://www.w3.org/2000/svg',tag);
    for (const [key,val] of Object.entries(attrs)) el.setAttribute(key, val);
    return el;
  }
  // Map the light silk and dark polo to one palette while keeping the folds
  // and highlights of the original illustration. Share filters across looks.
  function fabric(model, shade) {
    const id = 'fit-dye-' + model + '-' + shade;
    if (!$(id)) {
      const filter = svgNode('filter',{id, 'color-interpolation-filters':'sRGB'});
      const male = model === 'man';
      const gain = {man:3.4, woman:1, skirt:2.86, wool:1.72, cotton:1.46}[model];
      const row = [.2126,.7152,.0722].map(c => (c*gain).toFixed(4)).join(' ') + ' 0 0 ';
      filter.append(svgNode('feColorMatrix',{type:'matrix',values:row.repeat(3) + '0 0 0 1 0'}));
      const transfer = svgNode('feComponentTransfer',{});
      const ramp = male ? [.07,.27,.54,.79,1,1.14,1.26,1.41,1.53] :
        model === 'woman' ? [.04,.09,.18,.26,.38,.55,.8,1.02,1.27] :
        [.03,.17,.36,.6,.85,1.02,1.24,1.45,1.63];
      [...'RGB'].forEach((channel,i) => {
        const color = parseInt(dyes[shade].slice(i*2+1,i*2+3),16) / 255;
        const tableValues = ramp.map(k => Math.min(1,color*k + Math.max(0,k-1)*.34).toFixed(3)).join(' ');
        transfer.append(svgNode('feFunc' + channel,{type:'table',tableValues}));
      });
      filter.append(transfer);
      document.querySelector('.fit-defs defs').append(filter);
    }
    return 'url(#' + id + ')';
  }
  function dress(figure,state,animate) {
    const model = gender(state);
    const top = valueOf(state,'top');
    const shade = state.cloth || signature[top];
    const upper = figure.querySelector('.fit-upper');
    const textile = upper.querySelector('[data-layer="surface"]');
    const original = ['blouse','polo'].includes(top);
    const baseColor = top === 'vest' ? 'milk' : shade;
    const dyed = !['gilet','scarf'].includes(top) && (!original || state.cloth);
    const garment = original ? 'shirt' : top === 'roll' ? model + '-roll' : top;
    upper.style.color = dyes[shade];
    textile.setAttribute('visibility',dyed ? 'visible' : 'hidden');
    textile.setAttribute('filter',dyed ? fabric(model,baseColor) : 'none');
    const name = garment + '-' + shade;
    if (animate && upper.dataset.garment && upper.dataset.garment !== name) {
      upper.animate?.([{opacity:.5},{opacity:1}], {duration:180, easing:'ease-out'});
    }
    upper.dataset.garment = name;
    return 'outfit-' + garment;
  }
  function illustration(host, state) {
    const figure = host.querySelector('.fit-figure') || host.appendChild($('fit-figure').content.firstElementChild.cloneNode(true));
    const animate = !reduced.matches && host === current;
    figure.style.setProperty('--tint', colors[state.tone]);
    figure.style.setProperty('--density', opacity[state.den]);
    const pattern = figure.querySelector('.fit-print');
    const fill = state.print === 'plain' ? 'none' : 'url(#' + state.print + ')';
    if (pattern.getAttribute('fill') !== fill) {
      pattern.setAttribute('fill', fill);
      if (fill !== 'none' && animate) pattern.animate?.([{opacity:0},{opacity:1}],{duration:190});
    }
    const dark = ['black','graphite','coffee','forest','wine','blue','plum'].includes(state.tone);
    const contrast = dark && Number(state.den) >= 60 && !['plain','rib','stocking'].includes(state.print);
    pattern.style.filter = contrast ? 'invert(.53)' : '';
    const finish = valueOf(state,'finish');
    figure.querySelector('.fit-finish').setAttribute('fill',finish === 'matte' ? 'none' : 'url(#fit-' + finish + ')');
    const male = state.model === 'man';
    const model = gender(state);
    const original = male ? state.shoe === 'loafers' : state.shoe === 'pumps';
    const cropped = ['short','sport'].includes(state.cut);
    const plate = cropped ? 'man-cropped' : ['bermuda','cargo'].includes(state.cut) ? 'man-long' :
      ['shorts','midi','pencil','denim'].includes(state.cut) ? 'woman-tailored' : model;
    const lower = figure.querySelector('.fit-lower');
    const clothType = ['mini','plaid','shorts','midi','sport'].includes(state.cut) ? 'skirt' :
      ['pencil','cargo','denim'].includes(state.cut) ? 'cotton' : 'wool';
    lower.setAttribute('filter',state.hem ? fabric(clothType,state.hem) : 'none');
    const foundation = male ? (['regular','jeans'].includes(state.cut) ? 'fit-base-regular' : 'fit-base-waist') : 'fit-base-mini';
    const layers = {
      hands:male || state.cut === 'mini' && !state.hem ? 'fit-no-layer' : 'fit-free-hands',
      base:state.hem && (male || state.cut === 'mini') ? foundation : 'fit-no-layer',
      plate:'fit-' + plate,
      surface:'surface-' + model,
      top:dress(figure,state,animate),
      cut:'fit-' + state.cut,
      legs:cropped ? 'fit-short-tights' : 'fit-' + model + '-legs',
      shoe:original ? 'fit-original-shoes' : state.shoe,
      sock:'fit-' + model + '-sock',
      feet:'fit-' + model + (original ? '-feet' : '-sock')
    };
    figure.setAttribute('viewBox', male ? '380 -46 786 1640' : '-122 -46 786 1640');
    figure.querySelector('[data-layer="body"]').setAttribute('clip-path',original ? 'none' : 'url(#fit-at-ankle)');
    figure.querySelector('[data-layer="sock"]').setAttribute('visibility',original ? 'hidden' : 'visible');
    figure.querySelector('[data-layer="shadow"]').setAttribute('cx',male ? 772 : 317);
    for (const piece of figure.querySelectorAll('use[data-layer]')) {
      const href = '#' + layers[piece.dataset.layer];
      if (piece.getAttribute('href') !== href) piece.setAttribute('href',href);
    }
    if (animate && figure.dataset.model && figure.dataset.model !== model) {
      figure.animate?.([{opacity:.35},{opacity:1}],{duration:210,easing:'ease-out'});
    }
    figure.dataset.model = model;
  }
  function showSaved() {
    let saved = false;
    try { saved = Boolean(localStorage.getItem(base+params(look))); } catch { /* Saving reports the error. */ }
    save.setAttribute('aria-pressed', String(saved));
    save.textContent = saved ? '✓ В гардеробе' : 'Сохранить образ';
    save.title = saved ? 'Убрать образ из гардероба' : 'Сохранить образ';
  }
  const controls = $('fit-options');
  const tabs = document.createElement('div');
  tabs.className = 'fit-tabs';
  tabs.setAttribute('role','tablist');
  tabs.setAttribute('aria-label','Настройки образа');
  const panels = {};
  function selectPanel(key) {
    // Switching from the bottom of a long list must expose the first new choice.
    const stage = current.closest('.fit-stage');
    const pinned = getComputedStyle(tabs).position === 'sticky' &&
      tabs.getBoundingClientRect().top <= stage.getBoundingClientRect().bottom + 5;
    for (const [name,panel] of Object.entries(panels)) {
      const selected = name === key;
      const tab = $('fit-tab-' + name);
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      panel.hidden = !selected;
    }
    if (pinned) {
      const top = panels[key].getBoundingClientRect().top - stage.getBoundingClientRect().bottom - tabs.offsetHeight - 10;
      win.scrollBy({top,behavior:'instant'});
    }
  }
  tabs.onkeydown = e => {
    const names = Object.keys(panels);
    const i = names.indexOf(e.target.dataset.panel);
    if (i < 0) return;
    const next = {ArrowRight:(i+1)%names.length,ArrowLeft:(i+names.length-1)%names.length,Home:0,End:names.length-1}[e.key];
    if (next === undefined) return;
    e.preventDefault();
    selectPanel(names[next]);
    tabs.children[next].focus();
  };
  function render() {
    illustration(current, look);
    current.setAttribute('aria-label', 'Эскиз. ' + describe(look));
    if (controls.dataset.model !== gender(look)) buildOptions();
    for (const input of controls.querySelectorAll('input')) {
      input.checked = (input.name === 'model' ? gender(look) : valueOf(look,input.name)) === input.value;
    }
    const selected = presetFor(look);
    for (const item of panels.ideas.children) item.setAttribute('aria-pressed',String(Number(item.dataset.idea) === selected));
    $('fit-tone').textContent = choices.tone[look.tone];
    $('fit-design').textContent = choices.print[look.print];
    $('fit-shade').textContent = look.cloth ? shades[look.cloth] : 'Авто · ' + shades[signature[valueOf(look,'top')]].toLowerCase();
    $('fit-trim').textContent = look.hem ? shades[look.hem] : 'Исходный';
    $('fit-catalog').textContent = 'Колготки ' + look.den + ' DEN →';
    $('fit-catalog').href = 'catalog.html?' + new URLSearchParams({kind:'колготки',den:look.den}) + '#catalog-collection';
    $('fit-preset').textContent = galleries[gender(look)].names[selected] || 'Мой вариант';
    $('fit-advice').textContent = look.cut === 'midi' && look.shoe === 'boots' ?
      'Сапоги закрывают почти всю пару. Смените их на лодочки, чтобы увидеть рисунок от подола до щиколотки.' :
      look.print === 'stocking' && ['bermuda','pencil','midi','cargo'].includes(look.cut) ?
      'Длинный край может закрыть полосы на бедре. Посмотрите, как рисунок выглядит с коротким низом.' :
      look.print !== 'plain' && Number(look.den) >= 80 ? 'Сравните плотную пару с полупрозрачной. Обратите внимание на контраст узора на колене и у щиколотки.' :
      look.print === 'plain' && look.cut === 'mini' ? 'Сравните гладкие колготки в тон обуви с цветными. Посмотрите, куда прежде всего падает взгляд.' : advice[look.cut];
    status.textContent = '';
    showSaved();
  }
  const undo = [];
  $('fit-undo').onclick = () => {
    if (!undo.length) return;
    choose(undo.pop(), false);
    if (!undo.length) $('fit-back').focus({preventScroll:true});
    status.textContent = 'Последнее изменение отменено.';
  };
  function choose(next, remember=true) {
    if (remember && params(next) !== params(look)) {
      undo.push(look);
      if (undo.length > 32) undo.shift();
    }
    $('fit-undo').hidden = !undo.length;
    // Normalize default values so changing back also restores the original bookmark.
    look = fromQuery(params(next));
    const matching = presetFor(look);
    if (matching >= 0) preset = matching;
    history.replaceState(null, '', location.pathname + '?' + params(look));
    render();
  }
  function printSample(value) {
    const y = value === 'stocking' ? 832 : 0;
    const side = y ? 113 : ['fine','rib'].includes(value) ? 45 : 74;
    const sample = svgNode('svg',{viewBox:[0,y,side,side].join(' '),'aria-hidden':'true',focusable:'false'});
    sample.append(svgNode('rect',{width:side,height:side,y,fill:value === 'plain' ? 'none' : 'url(#' + value + ')'}));
    return sample;
  }
  function addOptions(key, title, values, host) {
    const fieldset = document.createElement('fieldset');
    const legend = document.createElement('legend');
    legend.textContent = title;
    const options = document.createElement('div');
    options.className = 'fit-choices fit-' + key;
    const captions = {tone:'fit-tone',print:'fit-design',cloth:'fit-shade',hem:'fit-trim'};
    if (captions[key]) {
      const active = document.createElement('span');
      active.id = captions[key];
      legend.append(active);
    }
    for (const [value,text] of Object.entries(values)) {
      const label = document.createElement('label');
      const input = document.createElement('input');
      input.type = 'radio'; input.name = key; input.value = value;
      input.setAttribute('aria-label', key === 'den' ? text + ' DEN' : text);
      const name = document.createElement('span');
      if (key === 'tone' || key === 'cloth' || key === 'hem') {
        label.style.setProperty('--chip',key === 'tone' ? colors[value] : dyes[value] || '#fcf9f6');
        label.title = text;
        if (value === 'auto') name.textContent = key === 'cloth' ? 'А' : '↺';
      } else if (key === 'print') {
        label.title = text;
        name.append(printSample(value));
      } else name.textContent = text;
      input.addEventListener('change', () => {
        if (!input.checked) return;
        if (key === 'model') {
          lastClothes[gender(look)] = look;
          const {tone, print, den, finish} = look;
          preset = 0;
          choose({...lastClothes[value], tone, print, den, finish});
        } else choose({...look, [key]:value});
      });
      label.append(input,name);
      options.append(label);
    }
    fieldset.append(legend, options);
    host.append(fieldset);
  }
  addOptions('model','Модель',{woman:'Девушка',man:'Парень'},controls);
  controls.append(tabs);
  for (const [key,title] of Object.entries({clothes:'Одежда',tights:'Колготки',ideas:'Идеи'})) {
    const tab = button(title);
    const panel = document.createElement('div');
    tab.id = 'fit-tab-' + key;
    tab.dataset.panel = key;
    tab.setAttribute('role','tab');
    panel.id = 'fit-panel-' + key;
    panel.setAttribute('role','tabpanel');
    panel.setAttribute('aria-labelledby',tab.id);
    tab.setAttribute('aria-controls',panel.id);
    tab.onclick = () => selectPanel(key);
    tabs.append(tab);
    controls.append(panel);
    panels[key] = panel;
  }
  for (const key of ['tone','print','den','finish']) addOptions(key, legends[key],choices[key] || surface,panels.tights);
  selectPanel(!look.top && !look.cloth && !look.hem && /[?&](tone|print|den|finish)=/.test(location.search) ? 'tights' : 'clothes');
  function buildOptions() {
    const model = gender(look);
    const options = {...forModel(look.model), ...additions(look)};
    panels.clothes.replaceChildren();
    for (const key of ['top','cloth','cut','hem','shoe']) {
      addOptions(key, key === 'cut' && model === 'man' ? 'Шорты' : legends[key],options[key],panels.clothes);
    }
    panels.ideas.replaceChildren();
    galleries[model].looks.forEach((state,i) => {
      const item = button('');
      const title = document.createElement('strong');
      title.textContent = galleries[model].names[i];
      const detail = document.createElement('small');
      detail.textContent = choices.print[state.print] + ' · ' + state.den + ' DEN';
      const palette = document.createElement('i');
      palette.style.setProperty('--above',dyes[state.cloth || signature[valueOf(state,'top')]]);
      palette.style.setProperty('--below',colors[state.tone]);
      item.dataset.idea = i;
      item.append(palette,title,detail);
      item.setAttribute('aria-label',title.textContent + '. ' + describe(state));
      item.onclick = () => changePreset(i);
      panels.ideas.append(item);
    });
    controls.dataset.model = model;
  }
  function changePreset(i, model = gender(look)) {
    const models = galleries[model].looks;
    preset = (i + models.length) % models.length;
    choose(models[preset]);
  }
  $('fit-back').onclick = () => changePreset(preset-1);
  $('fit-forward').onclick = () => changePreset(preset+1);
  document.querySelectorAll('[data-fit-preset]').forEach(a => a.addEventListener('click', e => {
    e.preventDefault();
    changePreset(Number(a.dataset.fitPreset),a.dataset.model || 'woman');
    $('fit-title').tabIndex = -1;
    $('fit-title').focus({preventScroll:true});
    document.querySelector('.fit-room').scrollIntoView({block:'start', behavior:reduced.matches?'instant':'smooth'});
  }));
  const views = document.querySelectorAll('.fit-views [data-view]');
  for (const view of views) view.onclick = () => {
    const mode = view.getAttribute('aria-pressed') === 'true' ? 'all' : view.dataset.view;
    current.classList.toggle('fit-closeup', mode === 'legs');
    current.classList.toggle('fit-portrait', mode === 'top');
    for (const option of views) option.setAttribute('aria-pressed', String(option.dataset.view === mode));
  };
  const compareView = $('fit-compare-view');
  function compareFrame(close) {
    compareView.setAttribute('aria-pressed',String(close));
    for (const figure of $('fit-three').querySelectorAll('.fit-figure')) {
      const x = gender(look) === 'man' ? 777 : 299;
      const width = gender(look) === 'man' ? 496 : 531;
      figure.setAttribute('viewBox',close ? [x - width/2,700,width,865].join(' ') :
        (gender(look) === 'man' ? '380 -46 786 1640' : '-122 -46 786 1640'));
    }
  }
  compareView.onclick = () => compareFrame(compareView.getAttribute('aria-pressed') !== 'true');
  $('fit-compare').onclick = () => {
    const row = $('fit-three');
    row.replaceChildren();
    for (const [index,variant] of compare(look).entries()) {
      const action = button('');
      illustration(action,variant);
      const desc = document.createElement('span');
      desc.textContent = choices.print[variant.print] + ' · ' + variant.den + ' DEN';
      const hint = document.createElement('small');
      hint.textContent = ['Ваш выбор','Другая плотность','Другой рисунок'][index];
      action.append(desc,hint);
      action.onclick = () => { choose(variant); dialog.close(); };
      row.append(action);
    }
    compareFrame(true);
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
