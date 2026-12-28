const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const crypto = require('node:crypto');
const {base,encode,decode,options,fields,preset,shown} = require('../tights-guide/guide-simulator.js');
const {readState,selectItems} = require('../tights-guide/catalog.js');
const {items} = require('../tights-guide/data/catalog.json');
const read = name => fs.readFileSync(require.resolve('../tights-guide/'+name));
const html = read('guide.html').toString();
const seed = JSON.parse(html.match(/id="guide-studio-data">([^<]+)<\/script>/)[1]);
const hash = name => crypto.createHash('sha256').update(read(name)).digest('hex').slice(0,12);
const href = 'https://big-arch.github.io/TOHKO/guide.html?photos=density&view=second#examples';

test('A single direct entry, locally versioned modules and two views of the same real fallback pair', () => {
  assert.ok(html.includes('href="#simulator"'));
  assert.equal(html.split('id="simulator"').length,2);
  assert.ok(html.indexOf('id="simulator"') < html.indexOf('id="examples"'));
  for(const name of ['guide-simulator.css','guide-simulator.js'])assert.ok(html.includes(name+'?v='+hash(name)));
  for(const name of ['guide-figure.mjs','guide-renderer.mjs'])assert.equal(seed.simulator[name],hash(name));
  assert.ok(!html.includes('src="vendor/three-'));
  const backup=html.split('id="sim-backup"')[1].split('class="sim-layout"')[0];
  const pair=Array.from(backup.matchAll(/data-choice-shot="([^"]+)"/g),x=>seed.photos[x[1]]);
  assert.equal(pair.length,2);
  assert.equal(pair[0].product,pair[1].product);
  assert.notEqual(pair[0].image,pair[1].image);
  assert.ok(pair.every(p=>p.den===20&&p.width>=1200&&p.height>=1440));
  assert.ok(!html.split('id="simulator"')[1].split('id="examples"')[0].includes('data-den='));
});

test('All fields, colours and camera settings round-trip without inheriting other page parameters', () => {
  assert.equal(encode(base,href),href.split('?')[0]+'#simulator');
  for(const key of Object.keys(fields)){
    for(const [v] of options(key)){
      const state={...base,[key]:v};
      if(state.view==='band')state.kind='stockings';
      const url=new URL(encode(state,href));
      assert.deepEqual(decode(url.search),state,key);
      assert.equal(url.hash,'#simulator');
      assert.ok(!url.searchParams.has('photos'));
    }
  }
  const full={...base,kind:'stockings',view:'band',length:32,folds:32,tint:'#1234ff',wool:'#654321',
    skin:'#aa5050',yaw:-140,pitch:24,elastic:88,tension:1,zoom:1.82,wind:1.6,check:3};
  assert.deepEqual(decode(new URL(encode(full,href)).search),full);
  for(let i=0;i<4;i++){
    const s={...base,...preset(i)};
    assert.deepEqual(decode(new URL(encode(s,href)).search),s);
  }
});

test('Unknown choices, prototype keys, out of bounds values and invalid colours are ignored', () => {
  const malicious='?sim=den~1_zoom~99_elastic~NaN_skin~red_foo~1_tint~00ff00xx_kit~test_yaw~-400_constructor~x_view~arbitrary';
  assert.deepEqual(decode(malicious),base);
  assert.deepEqual(decode('?sim=bad_den~60_shoe~boots_pitch~Infinity'),{...base,den:60});
});

test('DEN shortcuts have real matches in the published catalogue', () => {
  for(const [den] of options('den')){
    const offered=items.some(p=>p.productKind==='колготки'&&p.den===den);
    assert.equal(seed.catalogDen.includes(den),offered,'visibility for '+den);
    if(!offered)continue;
    const url=new URL('catalog.html?'+new URLSearchParams({kind:'колготки',den})+'#catalog-collection',href);
    const results=selectItems(items,readState(url.search,items));
    assert.ok(results.length>0,den);
    assert.ok(results.every(item=>item.den===den&&item.productKind==='колготки'),den);
  }
});

async function fixture(settings) {
  const THREE=await import('../tights-guide/vendor/three-r187.mjs');
  const model=await import('../tights-guide/guide-figure.mjs');
  const scene=new THREE.Scene();
  const body=model.figure(scene,()=>({dispose(){}}));
  const s={...base,...settings};
  body.cut(s);
  const camera=new THREE.OrthographicCamera(-65,65,65,-65,1,650);
  camera.position.set(0,55,300);camera.lookAt(0,55,0);camera.updateMatrixWorld();
  return {body,model,THREE,s,camera,scene};
}

test('All angles and cuts are finite, supported and closed along the back seam', async () => {
  const {body,THREE,s,scene,model}=await fixture({});
  const {framing}=await import('../tights-guide/guide-renderer.mjs');
  for(const [cut,shoe,length,folds] of [['skirt','loafer',32,32],['shorts','bare',50,24],['skirt','flat',42,12]]){
    const look={...s,cut,shoe,length,folds};
    body.cut(look);
    assert.equal(body.panels.filter(p=>p.kind==='skirt').length,cut==='skirt'?1:0);
    assert.equal(body.panels.filter(p=>p.kind==='leather').length,shoe==='bare'?0:2);
    let floor=Infinity;
    for(const p of body.panels){
      const positions=p.geo.attributes.position;
      const vec=new THREE.Vector3(), v=new THREE.Vector3();
      for(let i=0;i<positions.count;i++){
        vec.fromBufferAttribute(positions,i);
        floor=Math.min(floor,vec.y);
        if(i%(p.nx+1)===0)assert.ok(vec.distanceTo(v.fromBufferAttribute(positions,i+p.nx))<.001,p.kind);
      }
      assert.ok(p.geo.attributes.normal.array.every(Number.isFinite));
    }
    assert.ok(floor>=-.001&&floor<.1, 'sole meets floor '+floor);
    for(const [view] of options('view')){
      assert.ok(framing({...look,view},model).every(Number.isFinite));
    }
  }
  body.clear();
  assert.equal(scene.children.length,0);
});

test('Grabbing cloth leaves skin and second leg stationary, then returns exactly to rest',async () => {
  const {body,model,THREE,s,camera}=await fixture({});
  const {panels}=body;
  const hit=model.hitTest(panels,camera,-8/65,-20/65,s);
  assert.equal(hit.panel.kind,'nylon');assert.equal(hit.panel.side,-1);
  const drag=new THREE.Vector3(-15,1,0);
  const grip=model.lift(hit,drag,s);
  const tighter=model.lift(hit,drag,{...s,tension:100});
  assert.ok(grip.amount>tighter.amount);
  model.deform(panels,grip,1,0,0);
  const changed=()=>panels.filter(({geo})=>geo.attributes.position.array.some((v,i)=>v!==geo.attributes.rest.array[i]));
  assert.deepEqual(changed().map(p=>[p.kind,p.side]),[['nylon',-1]]);
  assert.ok(hit.panel.geo.attributes.position.array.some((v,i)=>v<hit.panel.geo.attributes.rest.array[i]-5));
  assert.equal(model.recoil(0,s.elastic),1);
  assert.ok(model.recoil(.08,90)<model.recoil(.08,10));
  model.deform(panels,grip,model.recoil(2,s.elastic),0,0);
  assert.equal(changed().length,0);
  model.deform(panels,null,0,3.6,1.2);
  assert.deepEqual(changed().map(p=>p.kind).sort(),['blouse','skirt']);
  model.deform(panels,null,0,0,1.2);
  assert.equal(changed().length,0);
  body.clear();
});

test('The hem blocks hidden hosiery. Skin above an overknee cannot be grabbed as fabric',async () => {
  const {body,model,s,camera}=await fixture({kind:'overknee',cut:'skirt',length:32});
  const at=y=>model.hitTest(body.panels,camera,-7/65,(y-55)/65,s)?.panel.kind;
  assert.equal(at(83),'skirt');
  assert.equal(at(63),'skin');
  assert.equal(at(53),'nylon');
  body.clear();
});

test('The close-up of a concealed band never overwrites the selected outfit',()=>{
  const s={...base,kind:'stockings',cut:'skirt',length:50,view:'band'};
  assert.equal(shown(s).cut,'shorts');
  assert.equal(shown(s).length,32);
  const back=shown({...s,view:'all'});
  assert.equal(back.cut,'skirt');
  assert.equal(back.length,50);
  assert.deepEqual(decode(new URL(encode(s,href)).search),s);
});
