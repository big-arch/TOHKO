const test = require('node:test');
const assert = require('node:assert/strict');
const {options, recommend} = require('../tights-guide/guide-studio.js');
const {readState, selectItems} = require('../tights-guide/catalog.js');
const {fromQuery} = require('../tights-guide/fitting.js');
const {items} = require('../tights-guide/data/catalog.json');
const seed = require('node:fs').readFileSync(require.resolve('../tights-guide/guide.html'), 'utf8');
const {photos} = JSON.parse(seed.match(/id="guide-studio-data">([^<]+)<\/script>/)[1]);

test('Каждое из 108 сочетаний даёт полный ответ, фото и подходящий следующий шаг', () => {
  const unique = new Set();
  const paths = new Set();
  let sports = 0;
  for (const occasion of options.occasion) for (const look of options.look)
    for (const weather of options.weather) for (const priority of options.priority) {
      const r = recommend({occasion, look, weather, priority});
      assert.ok(r.title && r.intro && r.link && photos[r.photo].srcset && r.tips.length && r.tips.every(Boolean));
      unique.add(JSON.stringify(r));
      if (occasion === 'sport') {
        sports++;
        assert.equal(r.url, 'leggings.html');
        assert.ok(!r.fit && !r.den);
        continue;
      }
      const url = new URL(r.url, 'https://example.org/');
      assert.equal(url.pathname, '/catalog.html');
      assert.equal(url.hash, '#catalog-collection');
      const criteria = readState(url.search, items);
      assert.equal(criteria.kind, 'колготки');
      assert.equal(criteria.den, String(r.den));
      assert.equal(criteria.q, look === 'pattern' ? 'фантазия' : '');
      if (!paths.has(r.url)) {
        assert.ok(selectItems(items, criteria).length, r.url);
        paths.add(r.url);
      }
      const target = new URL(r.fit, url);
      assert.equal(target.pathname, '/fitting.html');
      const outfit = fromQuery(target.search);
      assert.equal(outfit.den, criteria.den);
      assert.equal(outfit.print !== 'plain', look === 'pattern');
    }
  assert.equal(sports, 27);
  assert.equal(unique.size, 108);
});

test('Разделы доступны по старым ссылкам, шкала и демонстрация видны без раскрытия', () => {
  const main = seed.split('<main')[1].split('</main>')[0];
  for (const id of ['picker','photo-lab','den-lab','motion-room','anatomy','care','quiz']) {
    assert.ok(main.includes('href="#' + id + '"'), id);
    assert.equal(main.split('id="' + id + '"').length, 2);
  }
  assert.ok(main.indexOf('id="stretch-demo"') > main.indexOf('id="den-lab"'));
  assert.ok(main.indexOf('id="stretch-demo"') < main.indexOf('id="motion-room"'));
  const preceding = main.split('id="den-lab"')[0];
  assert.equal((preceding.match(/<details\b/g) || []).length, (preceding.match(/<\/details>/g) || []).length);
  assert.equal((main.match(/data-part=/g) || []).length, 5);
  assert.equal((main.match(/data-motif=/g) || []).length, 3);
  assert.ok(main.includes('id="tonko-help-slot"'));
});

test('Образцы ткани используют локальный Three.js и сохраняют схему без WebGL', async () => {
  const fs = require('node:fs');
  const crypto = require('node:crypto');
  const {REVISION} = await import('../tights-guide/vendor/three-r187.mjs');
  const {makeFabric} = await import('../tights-guide/guide-fabric.mjs');
  assert.equal(REVISION, '187');
  assert.equal(typeof makeFabric, 'function');
  const hash = file => crypto.createHash('sha256').update(fs.readFileSync(require.resolve('../tights-guide/'+file))).digest('hex').slice(0, 12);
  const config = JSON.parse(seed.match(/id="guide-studio-data">([^<]+)<\/script>/)[1]);
  assert.equal(config.fabricVersion, hash('guide-fabric.mjs'));
  assert.ok(seed.includes('guide-depth.js?v=' + hash('guide-depth.js')));
  assert.ok(!seed.includes('src="vendor/three-'));
  assert.ok(seed.includes('id="fabric-scene" hidden'));
  assert.ok(seed.includes('class="fabric-swatch reference"'));
  assert.ok(seed.includes('class="fabric-swatch variable"'));
  for (const id of ['fabric-depth','fabric-flat','fabric-zero','fabric-angle','fabric-status']) {
    assert.equal(seed.split('id="' + id + '"').length, 2);
  }
  assert.equal(seed.split('data-knit=').length,4);
  assert.equal(seed.split('data-light=').length,3);
});

test('Погода, случай и фактура меняют образ, приоритет меняет деталь примерки', () => {
  const sample = {occasion:'daily', look:'sheer', weather:'inside', priority:'waist'};
  for (const occasion of options.occasion) for (const look of options.look) {
    const picks = options.weather.map(weather => recommend({...sample, occasion, look, weather}));
    assert.equal(new Set(picks.map(r => r.tips[0])).size, 3);
    if (occasion !== 'sport') assert.equal(new Set(picks.map(r => r.photo)).size, 3);
    for (const weather of options.weather) {
      const results = options.priority.map(priority => recommend({occasion, look, weather, priority}));
      assert.ok(results.every(r => r.detail && photos[r.detailPhoto]?.srcset));
      assert.equal(new Set(results.map(r => r.detail)).size, 3);
      assert.equal(new Set(results.map(r => r.tips[1])).size, 3);
      if (occasion === 'sport') continue;
      assert.equal(new Set(results.map(r => r.detailPhoto)).size, 3);
      const variants = options.look.map(effect => recommend({...sample, occasion, weather, look:effect}));
      assert.equal(new Set(variants.map(r => r.photo)).size, 3);
    }
  }
});
