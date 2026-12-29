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

test('Each option is distinct and the black skirt has a different swatch from midnight blue',()=>{
  for(const name of Object.keys(fields)){
    const values=options(name).map(([key])=>String(key));
    assert.equal(new Set(values).size,values.length,name);
  }
  const wool=Object.fromEntries(options('wool'));
  assert.equal(wool[base.wool],'Чёрный');
  assert.equal(wool['#262536'],'Ночной синий');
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
  for(const [cut,shoe,length,folds,heel=10,stance='straight'] of [
    ['skirt','loafer',32,32],['shorts','bare',50,24],['skirt','flat',42,12],
    ['skirt','pump',32,20],['shorts','pump',50,24,7,'step'],
    ['slit','pump',32,20],['slit','pump',50,20,7,'wide']
  ]){
    const look={...s,cut,shoe,length,folds,heel,stance};
    body.cut(look);
    assert.equal(body.panels.filter(p=>p.kind==='skirt').length,cut==='shorts'?0:1);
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
  // Aim at the same anatomical points as the heel raises the whole figure.
  for(const [shoe,heel] of [['loafer',10],['flat',10],['bare',10],['pump',7],['pump',10]]){
    const look={...s,shoe,heel};
    body.cut(look);
    const rise=model.soleHeight(shoe,heel);
    const at=y=>model.hitTest(body.panels,camera,-7/65,(y+rise-55)/65,look)?.panel.kind;
    assert.equal(at(83),'skirt');
    assert.equal(at(63),'skin');
    assert.equal(at(53),'nylon');
  }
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

test('Black pumps open by default. A second height and custom colour travel in a shared link',()=>{
  assert.equal(base.shoe,'pump');
  assert.equal(base.heel,10);
  assert.equal(base.patent,'#100e17');
  assert.deepEqual(options('shoe').map(([value])=>value),['pump','loafer','flat','bare']);
  const look={...base,patent:'#683442',heel:7,view:'foot',yaw:27,den:30};
  assert.deepEqual(decode(new URL(encode(look,href)).search),look);
  assert.deepEqual(decode('?sim=heel~0_patent~11223344_shoe~missing'),base);
});

test('Each pump rests on the forefoot and heel tip. The foot and stocking clear the underside of the arch',async()=>{
  const {model,body,s}=await fixture({});
  for(const [stance] of options('stance'))for(const [heel] of options('heel')){
    body.cut({...s,heel,stance});
    for(const side of [-1,1]){
      const [x,z,a]=model.footprint(side,s.shoe,stance);
      function points(kind){
        const p=body.panels.find(p=>p.kind===kind&&p.side===side);
        const pos=p.geo.attributes.position;
        const local=i=>[(pos.getX(i)-x)*Math.sin(a)+(pos.getZ(i)-z)*Math.cos(a),pos.getY(i)];
        return {p,pos,local};
      }
      const {p,local}=points('sole');
      const sole=Array.from({length:p.ny+1},(_,i)=>local(i*(p.nx+1)));
      const tip=points('heel').pos;
      assert.ok(Math.min(...Array.from({length:tip.count},(_,i)=>tip.getY(i)))<.01);
      assert.ok(sole.some(([z,y])=>z>=12&&y<.01));
      assert.ok(sole.filter(([z])=>z>2&&z<7).every(([,y])=>y>1.8));
      assert.ok(Math.abs(sole.find(([z])=>z>=-1.5)[1]-heel)<.12);
      for(const kind of ['skin','nylon']){
        const foot=points(kind);
        let clearance=Infinity;
        for(let i=0;i<foot.pos.count;i++){
          const [at,y]=foot.local(i);
          if(y>18)continue;
          const j=sole.findIndex(([z])=>z>=at);
          assert.ok(j>0,'foot fits within pump length');
          const [z1,y1]=sole[j-1], [z2,y2]=sole[j];
          const bottom=y1+(y2-y1)*(at-z1)/(z2-z1);
          clearance=Math.min(clearance,y-bottom);
        }
        assert.ok(Number.isFinite(clearance)&&clearance>.55,kind+' above outsole, '+clearance);
      }
    }
  }
  body.clear();
});

test('The longer shorts cover the forward thigh at both heel heights',async()=>{
  const {body,model,s,camera}=await fixture({cut:'shorts',length:50,stance:'step'});
  for(const [heel] of options('heel')){
    const look={...s,heel};
    body.cut(look);
    const rise=model.soleHeight(look.shoe,heel);
    for(const x of [-10,-7,-4]){
      for(const y of [60,64,68]){
        const hit=model.hitTest(body.panels,camera,x/65,(y+rise-55)/65,look);
        assert.equal(hit?.panel.kind,'shorts');
      }
    }
  }
  body.clear();
});

test('At normal zoom the entire pump stays in frame for a full turn, also at the highest camera tilt',async()=>{
  const {body,model,s}=await fixture({});
  const {framing}=await import('../tights-guide/guide-renderer.mjs');
  for(const [stance] of options('stance'))for(const [heel] of options('heel')){
    body.cut({...s,heel,stance});
    for(const view of ['all','foot']){
      const [x,y,z,field,minWidth]=framing({...s,heel,stance,view},model);
      for(const piece of body.panels.filter(p=>['heel','sole','leather','welt'].includes(p.kind))){
        const pos=piece.geo.attributes.position;
        for(let i=0;i<pos.count;i++){
          // The swept radius bounds the projection onto either horizontal axis.
          const radius=Math.hypot(pos.getX(i)-x,pos.getZ(i)-z);
          assert.ok(radius<minWidth/2,view+' horizontal field');
          const vertical=Math.abs(pos.getY(i)-y);
          const pitch=Math.min(Math.atan2(radius,vertical),Math.PI*24/180);
          assert.ok(vertical*Math.cos(pitch)+radius*Math.sin(pitch)<field/2,view+' vertical field');
        }
      }
    }
  }
  body.clear();
});

test('The default is front-on. The three stances keep both knees and calves separated in projection',async()=>{
  const {model,body,s}=await fixture({});
  assert.equal(s.stance,'straight');
  assert.equal(s.yaw,0);
  assert.deepEqual(options('stance').map(([id])=>id),['straight','step','wide']);
  const gaps={};
  for(const [stance] of options('stance')){
    for(const [shoe] of options('shoe')){
      body.cut({...s,stance,shoe});
      const feet=[-1,1].map(side=>model.footprint(side,shoe,stance));
      const clearances=[];
      for(const side of [-1,1]){
        const panel=body.panels.find(p=>p.kind==='nylon'&&p.side===side);
        const pos=panel.geo.attributes.rest;
        let knee=Infinity,calf=Infinity,thigh=Infinity;
        for(let i=0;i<pos.count;i++){
          const y=pos.getY(i)-model.soleHeight(shoe,s.heel);
          const x=pos.getX(i)*side;
          if(y>=45&&y<=54)knee=Math.min(knee,x);
          if(y>=26&&y<=41)calf=Math.min(calf,x);
          if(y>=55&&y<=70)thigh=Math.min(thigh,x);
        }
        assert.ok(thigh>1.3&&knee>3.1&&calf>3.1,stance+' '+shoe+' '+side);
        clearances.push(knee);
      }
      const [left,right]=clearances;
      assert.ok(Number.isFinite(left+right));
      if(stance==='straight')assert.ok(Math.abs(left-right)<.01);
      if(stance==='step')assert.ok(feet[0][1]-feet[1][1]>10);
      gaps[stance]=left+right;
    }
  }
  assert.ok(gaps.wide>gaps.straight+3.5);
  body.clear();
});

test('The slit is open geometry. The pointer reaches fabric in the opening and skirt on either side',async()=>{
  const {body,s,camera,model}=await fixture({});
  assert.equal(s.cut,'slit');
  for(const [stance] of options('stance')){
    const look={...s,stance};
    body.cut(look);
    const y=72+model.soleHeight(s.shoe,s.heel);
    const at=x=>model.hitTest(body.panels,camera,x/65,(y-55)/65,look)?.panel.kind;
    assert.equal(at(-9),'nylon');
    assert.equal(at(-13),'skirt');
    assert.equal(at(-5),'skirt');
    body.cut({...look,cut:'skirt'});
    assert.equal(at(-9),'skirt');
  }
  body.clear();
});
