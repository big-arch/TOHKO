/* Pure catalogue logic: no network, DOM, or fabricated production records. */
const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');
const ui = require('../tights-guide/catalog.js');

const NOW = Date.parse('2026-11-17T12:00:00Z');
const RATE = {base: 'USD', quote: 'RUB', rubPerUsd: 82.5143, date: '2026-11-17', checkedAt: '2026-11-17T10:00:00Z', source: 'https://www.cbr.ru/currency_base/daily/', sourceName: 'Банк России'};
const row = (id, brand, priceRub, extra = {}) => ({id, brand, title: brand + ' ' + id, model: id, priceRub, productKind: 'колготки', gender: 'women', categories: [], checkedAt: '2026-11-17T10:00:00Z', source: 'https://example.org/products/' + id, ...extra});
const ROWS = [row('model-10', 'Zulu', 250), row('model-2', 'Alpha', 1250), row('missing-a', 'Alpha', null), row('model-20', 'Beta', 500), row('model-5', 'Alpha', 5000, {gender: 'men', productKind: 'чулки', den: 20}), row('missing-z', 'Zulu', null)];

test('RUB/USD division and two decimal USD values retain the official four-place rate', () => {
  assert.equal(ui.priceText(row('x', 'A', 1000), RATE, NOW).usd, '≈ $12.12');
  assert.equal(ui.priceText(row('x', 'A', 825.143, {priceFrom: true}), RATE, NOW).usd, '≈ от $10.00');
  assert.match(ui.priceText(row('x', 'A', 1000), RATE, NOW).rub, /^1\s000 ₽$/);
  assert.match(ui.rateMarkup(RATE, NOW), /82,5143/);
  assert.equal(ui.priceText(row('x', 'A', null), RATE, NOW).usd, '');
});

test('missing, malformed, non-positive, undated and future rates never manufacture USD', () => {
  for (const rate of [null, {}, {...RATE, rubPerUsd: 0}, {...RATE, rubPerUsd: '80'}, {...RATE, rubPerUsd: NaN}, {...RATE, rubPerUsd: Infinity}, {...RATE, date: ''}, {...RATE, date: '2026-02-30'}, {...RATE, date: '2026-11-18'}, {...RATE, quote: 'EUR'}, {...RATE, checkedAt: 'nonsense'}, {...RATE, checkedAt: '2026-11-18T12:00:00Z'}]) {
    assert.equal(ui.validRate(rate, NOW), null);
    assert.equal(ui.priceText(row('x', 'A', 1000), rate, NOW).usd, '');
  }
  assert.equal(ui.validDay('2024-02-29'), true);
  assert.equal(ui.validDay('2025-02-29'), false);
});

test('48-hour price staleness does not invent a check date', () => {
  assert.equal(ui.freshness('2026-11-15T12:00:00Z', NOW), 'fresh');
  assert.equal(ui.freshness('2026-11-15T11:59:59Z', NOW), 'stale');
  for (const date of [null, '', '2026-11-17', '2026-02-30T10:00:00Z', '2026-11-18T10:00:00Z', '2026-11-16T24:00:00Z', '2026-11-16T12:60:00Z', '2026-11-16T12:00:60Z', '2026-11-16T12:00:00+24:00', '2026-11-16T12:00:00+03:60']) assert.equal(ui.freshness(date, NOW), 'unknown');
});

test('a new effective day begins at Moscow midnight, not UTC midnight', () => {
  const midnight = Date.parse('2026-11-16T21:01:00Z');
  const rate = {...RATE, date: '2026-11-17', checkedAt: '2026-11-16T21:00:00Z'};
  assert.equal(ui.validRate(rate, midnight), rate);
  assert.equal(ui.validRate(rate, midnight - 2 * 60 * 1000), null);
});

test('price sort crosses brand boundaries, while null prices stay last in both directions', () => {
  const selected = sort => ui.selectItems(ROWS, {...ui.DEFAULTS, sort});
  assert.deepEqual(selected('price-asc').map(r => r.priceRub), [250, 500, 1250, 5000, null, null]);
  assert.deepEqual(selected('price-desc').map(r => r.priceRub), [5000, 1250, 500, 250, null, null]);
  assert.equal(selected('price-asc')[0].brand, 'Zulu');
  assert.deepEqual(selected('brand').map(r => r.brand), ['Alpha', 'Alpha', 'Alpha', 'Beta', 'Zulu', 'Zulu']);
  assert.deepEqual([row('20', 'A', 1), row('2', 'A', 1), row('10', 'A', 1)].sort(ui.compareItems).map(r => r.id), ['2', '10', '20']);
});

test('mixed Latin and Cyrillic brands retain the static directory order after hydration', () => {
  const rows = [row('x', 'Хох', 1), row('i', 'Интекс', 1), row('a', 'Adrian', 1)];
  assert.deepEqual(ui.selectItems(rows, ui.DEFAULTS).map(r => r.brand), ['Adrian', 'Интекс', 'Хох']);
});

test('all price band boundaries are disjoint, with unknown separate', () => {
  const cases = [[0, 'unknown'], [null, 'unknown'], [499.99, 'under500'], [500, '500-999'], [999.99, '500-999'], [1000, '1000-1999'], [1999.99, '1000-1999'], [2000, '2000-4999'], [4999.99, '2000-4999'], [5000, '5000plus']];
  for (const [price, expected] of cases) {
    assert.deepEqual([...Object.keys(ui.BANDS), 'unknown'].filter(band => ui.priceBand({priceRub: price}, band)), [expected]);
  }
});

test('brand, type, category, price and multi-word query are combined', () => {
  const state = {...ui.DEFAULTS, brand: 'Alpha', kind: 'чулки', gender: 'men', price: '5000plus', q: 'ALPHA 20 den'};
  assert.deepEqual(ui.selectItems(ROWS, state).map(r => r.id), ['model-5']);
  assert.deepEqual(ui.selectItems(ROWS, {...state, price: 'under500'}), []);
  assert.equal(ui.selectItems([row('ёлочка', 'A', 1)], {...ui.DEFAULTS, q: 'елочка'}).length, 1);
});

test('URL states round-trip Cyrillic and ampersands and reject unknown choices', () => {
  const rows = [...ROWS, row('цвет', 'A & Б', 500)];
  const state = {...ui.DEFAULTS, brand: 'A & Б', q: 'колготки & 20', price: '500-999', sort: 'price-desc'};
  const query = ui.stateQuery(state, 'сложный/id');
  assert.deepEqual(ui.readState(query, rows), state);
  assert.equal(new URLSearchParams(query).get('product'), 'сложный/id');
  assert.equal(ui.stateQuery(ui.DEFAULTS), '');
  assert.deepEqual(ui.readState('?brand=Unknown&kind=no&gender=no&price=no&sort=no', ROWS), ui.DEFAULTS);
});

test('card HTML escapes source text, distinguishes catalogue images and rejects unsafe links', () => {
  const html = ui.cardMarkup(row('x" onclick="bad', '<Alpha>', 1000, {title: '<script>bad</script>', source: 'javascript:alert(1)', image: '../secret', checkedAt: null}), RATE, ui.DEFAULTS, NOW);
  assert.ok(!html.includes('<script>'));
  assert.ok(!html.includes('href="javascript:'));
  assert.ok(!html.includes('src="../'));
  assert.match(html, /&lt;Alpha&gt;/);
  assert.match(html, /Дата проверки не указана/);
});

test('shared price helpers are available on archive pages without catalogue DOM', () => {
  const context = {window: {document: {getElementById: () => null}}};
  vm.runInNewContext(fs.readFileSync(require.resolve('../tights-guide/catalog.js'), 'utf8'), context);
  assert.equal(typeof context.window.TONKO_CATALOG_HELPERS.priceText, 'function');
  assert.equal(context.window.TONKO_CATALOG_HELPERS.priceText({priceRub: 1000}, RATE, NOW).usd, '≈ $12.12');
});

test('the fitting room links to one exact DEN even with several overlapping model names', () => {
  const rows = [20, 120, null, 40].map((den, i) => row('20-' + i, 'Brand', 500, {den}));
  const state = ui.readState('?den=20&kind=колготки',rows);
  assert.equal(state.den,'20');
  assert.deepEqual(ui.selectItems(rows,state).map(r => r.den),[20]);
  assert.deepEqual(ui.readState(ui.stateQuery(state),rows),state);
  assert.equal(ui.readState('?den=21',rows).den,'all');
});

const room = require('../tights-guide/fitting.js');
test('every outfit has three different alternatives with the same clothes, shoes and tone', () => {
  let count = 0;
  const options = Object.entries(room.choices);
  function visit(look, i) {
    if (i < options.length) {
      const [key,values] = options[i];
      for (const value of Object.keys(values)) visit({...look,[key]:value},i+1);
      return;
    }
    const url = room.params(look);
    assert.deepEqual(room.fromQuery(url),look);
    const alternatives = room.compare(look);
    assert.equal(new Set(alternatives.map(room.params)).size,3);
    assert.deepEqual(alternatives[0], look);
    for (const variant of alternatives) for (const key of ['cut','shoe','tone']) assert.equal(variant[key],look[key]);
    count++;
  }
  visit({},0);
  assert.equal(count,6*4*14*14*10);
  const clean = room.fromQuery('?tone=__proto__&cut=constructor&print=<b>&den=0&note=private');
  assert.deepEqual(clean,room.fromQuery(''));
  assert.ok(!room.params(clean).includes('private'));
});

test('saved women’s looks retain their exact key and each model rejects incompatible clothing', () => {
  const legacy = 'cut=midi&shoe=boots&tone=wine&print=star&den=40';
  const woman = {cut:'midi',shoe:'boots',tone:'wine',print:'star',den:'40'};
  assert.deepEqual(room.fromQuery(legacy),woman);
  assert.equal(room.params(woman),legacy);
  const man = {model:'man',cut:'regular',shoe:'loafers',tone:'black',print:'dot',den:'20'};
  assert.deepEqual(room.fromQuery('?model=man'),man);
  assert.deepEqual(room.fromQuery('?model=man&' + legacy),{...man,tone:'wine',print:'star',den:'40'});
  assert.deepEqual(room.fromQuery('?model=man&cut=constructor&shoe=__proto__&tone=bad&print=bad&den=0'),man);
  assert.deepEqual(room.fromQuery('?model=unknown&cut=bermuda&shoe=sneakers'),room.fromQuery(''));
  assert.deepEqual(room.fromQuery('?cut=short&shoe=chelsea'),room.fromQuery(''));
});

test('all male outfits round-trip and keep their model and shorts length in comparisons', () => {
  const choices = room.forModel('man');
  assert.deepEqual(Object.keys(choices.cut).sort(),['bermuda','cargo','jeans','regular','short','sport']);
  assert.deepEqual(Object.keys(choices.shoe).sort(),['chelsea','laced','loafers','sneakers']);
  for (const key of ['tone','print','den']) assert.deepEqual(choices[key],room.choices[key]);
  const urls = new Set();
  function visit(look, keys) {
    if (keys.length) {
      const [key, ...rest] = keys;
      for (const value of Object.keys(choices[key])) visit({...look,[key]:value},rest);
      return;
    }
    const url = room.params(look);
    urls.add(url);
    assert.equal(new URLSearchParams(url).get('model'),'man');
    assert.deepEqual(room.fromQuery(url),look);
    const variants = room.compare(look);
    assert.equal(variants.length,3);
    assert.equal(new Set(variants.map(room.params)).size,3);
    assert.deepEqual(variants[0],look);
    for (const variant of variants) {
      for (const key of ['model','cut','shoe','tone']) assert.equal(variant[key],look[key]);
    }
  }
  visit({model:'man'},Object.keys(choices));
  assert.equal(urls.size,6*4*14*14*10);
});

test('layered clothing has unique links, with old defaults omitted and unchanged when comparing tights', () => {
  for (const [model, collection] of Object.entries(room.galleries)) {
    const state = room.fromQuery('model=' + model);
    const extra = room.additions(state);
    const options = Object.entries(extra);
    const params = room.params(state);
    const defaults = Object.fromEntries(options.map(([k,v]) => [k,Object.keys(v)[0]]));
    assert.equal(room.params({...state,...defaults}),params);
    assert.deepEqual(room.fromQuery(params + '&' + new URLSearchParams(defaults)),state);
    assert.deepEqual(room.fromQuery(params + '&cloth=__proto__&hem=<b>&finish=bad&top=' + (model === 'man' ? 'jacket' : 'tee')),state);
    const ids = new Set();
    for (const top of Object.keys(extra.top)) for (const cloth of Object.keys(extra.cloth))
      for (const hem of Object.keys(extra.hem)) for (const finish of Object.keys(extra.finish)) {
        const url = room.params({...state,top,cloth,hem,finish});
        ids.add(url);
        const parsed = room.fromQuery(url);
        assert.equal(room.params(parsed),url);
        for (const variant of room.compare(parsed)) {
          for (const k of Object.keys(extra)) assert.equal(room.valueOf(variant,k),room.valueOf({...state,top,cloth,hem,finish},k));
          assert.doesNotMatch(room.describe(variant),/undefined|NaN/);
        }
      }
    assert.equal(ids.size,6*7*7*3);
    assert.equal(collection.looks.length,10);
    assert.equal(new Set(collection.looks.map(room.params)).size,collection.names.length);
    for (const outfit of collection.looks) assert.deepEqual(room.fromQuery(room.params(outfit)),outfit);
  }
  assert.deepEqual(Object.keys(room.opacity),Object.keys(room.choices.den));
  assert.deepEqual(Object.keys(room.colors),Object.keys(room.choices.tone));
  for (const den of Object.keys(room.opacity)) {
    const values=room.compare(room.fromQuery('den='+den));
    assert.notEqual(values[0].den, values[1].den);
    assert.equal(values[0].print, values[1].print);
    assert.equal(values[0].den, values[2].den);
    assert.notEqual(values[0].print, values[2].print);
  }
});

const pairs = require('../tights-guide/pairs.js');
test('diaries, photos, unrelated data and the original single-pair diary stay separate', () => {
  const a = 'a'.repeat(32), b = 'b'.repeat(32);
  const data = new Map([
    ['tonko-pair.v1.' + a,JSON.stringify({id:a,title:'First',created:1})],
    ['tonko-pair.v1.' + b,JSON.stringify({id:b,title:'Second',created:2})],
    ['tonko-pair.v1.' + 'd'.repeat(32),'broken json'],
    ['tonko-five-wears.v1.pair','original'],['tonko-five-wears.v1.before','original photo'],
    [pairs.prefix(a)+'date-1','2026-12-12'], [pairs.prefix(a)+'note-1','nice'],
    [pairs.prefix(a)+'date-2','2026-12-12'], [pairs.prefix(a)+'before','photo a'],
    [pairs.prefix(b)+'verdict','Куплю снова'],[pairs.prefix(b)+'after','photo b'],['other','untouched']
  ]);
  const store = {get length(){return data.size;},key(i){return [...data.keys()][i];},getItem(k){return data.get(k) ?? null;},removeItem(k){data.delete(k);}};
  assert.equal(pairs.prefix(null),'tonko-five-wears.v1.');
  assert.equal(pairs.prefix(''),null);
  assert.equal(pairs.get(store,'../'),null);
  assert.deepEqual(pairs.list(store).map(p=>p.id),[b,a]);
  assert.deepEqual(pairs.summary(store,a),{days:1,draft:true,verdict:''});
  assert.deepEqual(pairs.summary(store,b),{days:0,draft:false,verdict:'Куплю снова'});
  pairs.remove(store,null);
  pairs.remove(store,a);
  assert.deepEqual(pairs.list(store).map(p=>p.id),[b]);
  assert.equal(data.has(pairs.prefix(a)+'before'),false);
  assert.equal(data.get(pairs.prefix(b)+'after'),'photo b');
  assert.equal(data.get('tonko-five-wears.v1.pair'),'original');
  assert.equal(data.get('tonko-five-wears.v1.before'),'original photo');
  assert.equal(data.get('other'),'untouched');
});

test('С фото и В наличии независимы, сохраняются в адресе и не скрывают каталог по умолчанию', () => {
  const source = {image:'assets/catalog/pair.webp', den:20, sku:'123456', availability:'in_stock'};
  const items = [row('a','B',290,source), row('b','B',300,{...source,availability:'out_of_stock'}),
    row('c','B',310,{...source,imageNeedsReview:true}), row('d','B',200,{...source,den:120,image:null})];
  const filtered = ui.readState('?photo=yes&stock=yes&den=20', items);
  assert.deepEqual(ui.readState(ui.stateQuery(filtered),items),filtered);
  assert.deepEqual(ui.selectItems(items,filtered).map(i=>i.id),['a']);
  assert.equal(ui.selectItems(items,ui.DEFAULTS).length,4);
  assert.equal(ui.selectItems(items,ui.readState('?stock=yes',items)).length,3);
  assert.equal(ui.selectItems(items,ui.readState('?photo=yes',items)).length,2);
  assert.equal(ui.selectItems(items,{...ui.DEFAULTS,q:'20 ден'}).length,3);
  assert.equal(ui.selectItems(items,{...ui.DEFAULTS,q:'20DEN'}).length,3);
  assert.equal(ui.selectItems(items,{...ui.DEFAULTS,q:'123456'}).length,4);
  assert.deepEqual(ui.readState('?photo=bogus&stock=maybe',items),ui.DEFAULTS);
});
