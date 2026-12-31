// node --test qa/test_underwear.cjs
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync, existsSync} = require('node:fs');
const {join} = require('node:path');
const {cleanSaved, sizeMatch, sharedViews, dailyIndex, permits} = require('../tights-guide/underwear.js');
const {normalize} = require('../tights-guide/first-layer.js');
const site = join(__dirname, '..', 'tights-guide');
const html = readFileSync(join(site, 'underwear.html'), 'utf8');
const guide = JSON.parse(html.match(/id="uw-guide"[^>]*>(.*?)<\/script>/s)[1]);

test('Size ranges overlap, retain decimals, reject partial or missing numbers', () => {
  const hip = guide.charts.WF1827.hips;
  assert.deepEqual(sizeMatch('94', hip), ['S', 'M']);
  assert.deepEqual(sizeMatch(' 93,25 ', hip), sizeMatch('93.25', hip));
  assert.deepEqual(sizeMatch('200', hip), []);
  assert.equal(sizeMatch('  ', hip), null);
  for (const input of ['94,', '0', '0.00', '85 см', '12e1', '94..6', '<b>94', '-85']) {
    assert.equal(sizeMatch(input, hip), false);
  }
  for (const chart of Object.values(guide.charts)) {
    for (const rows of [chart.hips, chart.waist].filter(Boolean)) {
      for (const [name, lo, hi] of rows) {
        assert.ok(sizeMatch(String(lo), rows).includes(name));
        assert.ok(sizeMatch(String(hi), rows).includes(name));
      }
    }
  }
});

test('Compare common views without relabeling an image as a rear view', () => {
  const front = ['Спереди','Кружево','Сзади'];
  assert.deepEqual(sharedViews(front,['Спереди','Сзади'])[1], ['back','Сзади',2,1]);
  assert.equal(sharedViews(front,['Спереди','Край']).some(([v]) => v === 'back'), false);
  assert.deepEqual(sharedViews(['В упаковке'],['Спереди']), [['front','Общий вид',0,0]]);
});

test('Outfit of the day advances at Moscow midnight', () => {
  const t = Date.parse('2026-12-31T21:00:00Z');
  const count = guide.looks.length;
  assert.equal((dailyIndex(t - 1, count) + 1) % count, dailyIndex(t, count));
  assert.equal(dailyIndex(t, count), dailyIndex(t + 86399999, count));
});

test('Only compatible combinations survive reading a local collection', () => {
  const models = new Map([['A',{dataset:{cut:'belt'}}],['B',{dataset:{cut:'shorts'}}]]);
  const pairs = new Map([['t',{kind:'колготки'}],['s',{kind:'чулки'}]]);
  assert.deepEqual(cleanSaved(null, models, pairs), {models:[],looks:[]});
  assert.deepEqual(cleanSaved({models:['A','A','C',42],looks:['A|s','B|t','A|t','B|t','A|s|x','C|s','B|x','x',null]},
    models,pairs), {models:['A'],looks:['A|s','B|t']});
  assert.equal(permits('garter','велосипедки'),false);
  assert.equal(permits('belt','легинсы'),false);
  assert.equal(permits('briefs','велосипедки'),true);
});

const src = path => /^assets\/[\w./%-]+$/.test(path || '') && !path.includes('..') ? path : '';
test('Passport links and the outfit catalogue share eligibility rules', () => {
  const row = {id:'example-01', title:'Sample', productKind:'колготки', image:'assets/demo.webp', den:40};
  assert.equal(normalize(row,src).thumbnail, row.image);
  for (const attr of [{gender:'kids'},{categories:[{name:'Детские колготки'}]}, {origin:'archive'},
    {id:'archive-1'}, {productKind:'чулки',source:'https://example.com/hold-ups/'},
    {imageNeedsReview:true}, {image:'assets/../unknown'}, {productKind:'гольфы'}, {id:'bad|record'}]) {
    assert.equal(normalize({...row,...attr},src),null);
  }
  assert.ok(normalize({...row,productKind:'чулки',source:'https://example.com/chulki-pod-poyas/1'},src));
  assert.equal(normalize(row, () => ''), null);
});

test('The base page loads no full catalogue, and each editorial photo is a real product', () => {
  assert.doesNotMatch(html, /<script[^>]+src="data\/catalog\.js/);
  assert.match(html, /data-catalog-version="[a-f0-9]{12}"/);
  const passport = readFileSync(join(site, 'passport.html'),'utf8');
  for (const [page, entry] of [[html,'underwear.js'],[passport,'passport.js']]) {
    const script = page.indexOf('src="first-layer.js?');
    assert.ok(script > 0 && script < page.indexOf('src="' + entry + '?'));
  }
  const catalog = readFileSync(join(site, 'data/catalog.js'), 'utf8');
  const {items} = JSON.parse(catalog.slice(catalog.indexOf('{'), catalog.lastIndexOf('}')+1));
  const rows = new Map(items.map(r => [r.id, r]));
  const densities = new Set();
  for (const pair of Object.values(guide.legs)) {
    const actual = normalize(rows.get(pair.id),src);
    assert.ok(actual, pair.id);
    assert.equal(actual.kind,pair.kind);
    assert.equal(actual.image,pair.image);
    assert.ok(existsSync(join(site,pair.image)) && existsSync(join(site,pair.thumbnail)));
    if (pair.kind === 'колготки' && pair.den) densities.add(pair.den);
  }
  assert.ok(densities.size >= 6);
});
