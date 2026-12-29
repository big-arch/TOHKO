'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const core = require('../tights-guide/club-core.js');
const pairs = require('../tights-guide/pairs.js');
class Store {
  constructor(){this.s=new Map();}
  get length(){return this.s.size;}
  key(index){return [...this.s.keys()][index];}
  getItem(k){return this.s.get(k)??null;}
  setItem(k,v){this.s.set(k,String(v));}
  removeItem(k){this.s.delete(k);}
}
const item={id:'sample',productKind:'колготки',den:20,brand:'One',gender:'women',finish:'gloss',priceRub:1250,source:'a'};
const row=(id,extra={})=>({...item,id,source:'https://example.org/'+id,availability:'in_stock',priceRub:1030,...extra});

test('Moscow Monday, fixed week boundary, no future or undated entries',()=>{
  const midnight=Date.parse('2026-12-27T21:00Z');
  assert.equal(core.week(midnight-1),'2026-12-21');
  assert.equal(core.week(midnight),'2026-12-28');
  const rows=[{publishedAt:'2026-12-28T00:00:00+03:00'},{publishedAt:null},{publishedAt:'bad'},
    {publishedAt:'2026-12-20T21:00:00Z'},{publishedAt:'2026-12-27T21:00:00.001Z'}];
  assert.deepEqual(core.rolling(rows,midnight),[rows[0]]);
});

test('Private preferences are deduplicated and untrusted values are ignored',()=>{
  const store=new Store();
  core.edit(store,d=>{d.brands=['Wolford','Wolford',null,9];d.album=['p','p'];d.ratings={a:4,b:9,c:2.1};
    d.notes={a:'Запись',b:'',constructor:'omit'};d.votes={'battle:2026-12-28':2,'no-key':3};});
  const saved=core.read(store);
  assert.deepEqual(saved.brands,['Wolford']);
  assert.deepEqual(saved.ratings,{a:4});
  assert.deepEqual(saved.votes,{'battle:2026-12-28':2});
  assert.deepEqual(saved.album,['p']);
  assert.deepEqual(saved.notes,{a:'Запись'});
  assert.throws(()=>core.edit({getItem(){return '{}'},setItem(){throw Error('quota')}},d=>d.brands.push('FALKE')),/quota/);
});
test('Feed matches brand, author or topic. Short brand tokens are not substrings',()=>{
  const p={...core.blank(),brands:['FALKE','SiSi'],topics:['men'],authors:['Канал']};
  assert.equal(core.matches({title:'Falke. Пара недели'},p),true);
  assert.equal(core.matches({title:'Falken и Isisillustrated'},p),false);
  assert.equal(core.matches({topics:['men']},p),true);
  assert.equal(core.matches({author:'Канал'},p),true);
  assert.equal(core.matches({topics:'men'},p),false);
});
test('Exact visible 20 DEN excludes 120 DEN and normalises cyrillic and case',()=>{
  const c=[row('a',{brand:'Été',composition:'Эластан',details:['Ластовица']}),row('b',{den:120})];
  assert.deepEqual(core.search(c,'ete 20ден глянец эластан ластовица'),[c[0]]);
  assert.deepEqual(core.search(c,'120 DEN'),[c[1]]);
  assert.deepEqual(core.search(c,' '),c);
});
test('Cheaper recommendations exclude partial prices, out of stock, unrelated kinds and own URL',()=>{
  const good=row('ok',{brand:'Two'}), other=row('maybe',{brand:'Another',den:25});
  const list=[good,other,item,row('same',{source:item.source}),row('from',{priceFrom:true}),
    row('inactive',{availability:'out_of_stock'}),row('expensive',{priceRub:1350}),
    row('empty',{priceRub:null}),row('bike',{productKind:'велосипедки'}),row('diff',{gender:'men'}),
    row('weak',{den:100,finish:null}),row('twin',{priceRub:1250})];
  assert.deepEqual(core.related(item,list,{sameDen:true,cheaper:true}).map(r=>r.item.id),['ok']);
  assert.deepEqual(core.related(item,list,{cheaper:true}).map(r=>r.item.id),['ok','maybe']);
  assert.deepEqual(core.related({...item,priceFrom:true},list,{cheaper:true}),[]);
  assert.ok(core.related(item,[good])[0].reasons.includes('Глянец'));
});
test('Feed is independent of private diary. Public URL includes only an approved choice',()=>{
  const url=new URL(core.issue('review','label-nylo-123',4));
  assert.equal(url.origin,'https://github.com');
  assert.equal(url.searchParams.get('title'),'[TONKO review] label-nylo-123 4');
  assert.equal(url.searchParams.get('body'),'');
  assert.equal(core.issue('review','a&body=private',4),'');
  assert.equal(core.issue('review','one',6),'');
  assert.equal(core.issue('battle','2026-12-28',3),'');
});
test('Ten wears share previous namespace; removing one pair leaves others and anonymous diary intact',()=>{
  const store=new Store(),id='d'.repeat(32),key=pairs.prefix(id);
  const records=Array.from({length:10},()=>({}));
  for(const i of [1,5,10]){
    store.setItem(key+'date-'+i,'2026-12-23');store.setItem(key+'note-'+i,'Тест');
    records[i-1]={date:'2026-12-23',note:'Тест',washed:true,defect:i===5?'snag':'none'};
  }
  records[1]={date:'2026-12-23',note:' ',defect:'ladder'};
  assert.deepEqual(core.stats(records,729),{days:3,washed:3,first:5,per:243});
  assert.equal(core.stats([],729).per,null);
  assert.equal(pairs.summary(store,id).days,3);
  store.setItem(pairs.prefix(null)+'date-1','A');
  store.setItem(pairs.prefix('a'.repeat(32))+'note-10','B');
  pairs.remove(store,id);assert.equal(store.length,2);
  assert.equal(pairs.prefix('bad'),null);
});
test('Break-even, zero sales, rounding at exact unit costs and 100% commission',()=>{
  const plan={qty:500,one:310,fixed:50000,sell:850,share:75,fee:18};
  assert.deepEqual(core.batch(plan),{count:375,sum:205000,profit:56375,threshold:295});
  assert.equal(core.batch({...plan,share:0}).profit,-205000);
  assert.equal(core.batch({...plan,fee:100}).threshold,null);
  assert.equal(core.batch({...plan,qty:1,share:99}).count,0);
  assert.equal(core.batch({qty:3,one:.1,fixed:0,sell:.1,fee:0,share:100}).threshold,3);
});
test('Packaging matches the correct colour layout with exposure change',()=>{
  const b=Array.from({length:240},(_,i)=>(i*47)%205);
  const sample=core.vector(b);
  assert.equal(core.distance(sample,sample),0);
  assert.ok(core.distance(sample,core.vector(b.map(x=>x+6)))<core.distance(sample,core.vector(b.slice().reverse())));
  assert.equal(core.distance(core.vector(b.map(()=>32)),core.vector(b.map(()=>32))),0);
});

function backup() {
  return {
    edition:1,
    purchases:[{id:'d'.repeat(32),title:'Пример',price:520,rare:true,product:'sample',bought:'2026-12-23',
      records:[{date:'2026-12-25',note:'Запись 1',defect:'hole'},...Array(8).fill({}),{date:'2026-12-26',note:'Запись 10'}],
      summary:{verdict:'Куплю снова'}}],
    diary:[{date:'2026-12-23',note:'Общий дневник'}],verdict:'Попробую другой размер',
    club:{...core.blank(),wishes:['one','one'],brands:['FALKE'],ratings:{sample:4},notes:{sample:'Отлично'}}
  };
}
test('Portable collection previews without writes and preserves conflicting purchases and local notes',()=>{
  const s=new Store(),data=backup(),id=data.purchases[0].id;
  const result=core.transfer(s,data,pairs);
  assert.deepEqual(result,{added:1,kept:0,observations:3,saved:4});
  assert.equal(s.length,0);
  assert.deepEqual(core.transfer(s,data,pairs,true),result);
  assert.equal(pairs.get(s,id).price,520);
  assert.equal(pairs.summary(s,id).days,2);
  assert.equal(s.getItem(pairs.prefix(null)+'note-1'),'Общий дневник');
  assert.equal(s.getItem(pairs.prefix(null)+'verdict'),'Попробую другой размер');
  assert.equal(s.getItem(pairs.prefix(id)+'note-10'),'Запись 10');
  assert.equal(core.read(s).notes.sample,'Отлично');
  core.edit(s,x=>{x.notes.sample='Мои изменения';x.ratings.sample=2});
  data.purchases[0].price=800;
  data.purchases[0].records[0].note='Переписать';
  data.diary[0].note='Новое';data.verdict='Куплю снова';
  assert.deepEqual(core.transfer(s,data,pairs,true),{added:0,kept:1,observations:0,saved:0});
  assert.equal(pairs.get(s,id).price,520);
  assert.equal(s.getItem(pairs.prefix(id)+'note-1'),'Запись 1');
  assert.equal(s.getItem(pairs.prefix(null)+'note-1'),'Общий дневник');
  assert.equal(s.getItem(pairs.prefix(null)+'verdict'),'Попробую другой размер');
  assert.equal(core.read(s).notes.sample,'Мои изменения');
  assert.equal(core.read(s).ratings.sample,2);
});
test('Transfer rejects foreign formats and malformed dates, prevents arbitrary storage keys, paths and photo URLs',()=>{
  const s=new Store(),data=backup(),p=data.purchases[0];
  assert.throws(()=>core.transfer(s,{},pairs,true));
  for(const id of ['tonko.club.v1',null,undefined,'../another','__proto__']){
    assert.throws(()=>core.transfer(s,{...data,purchases:[{...p,id}]},pairs,true));
  }
  p.records[0].date='2026-02-31';
  assert.throws(()=>core.transfer(s,data,pairs,true));
  assert.equal(s.length,0);
  p.records[0].date='2026-02-20';
  p.thumbnail='https://invalid.example/a.png';p.records[0].unknown='test';
  data.club.album=['/bad','assets/angles/x.webp','assets/../x.jpg'];
  core.transfer(s,data,pairs,true);
  assert.deepEqual(core.read(s).album,['assets/angles/x.webp']);
  assert.equal(pairs.get(s,p.id).thumbnail,'');
  assert.equal(s.getItem(pairs.prefix(p.id)+'unknown-1'),null);
});
test('If local quota runs out during transfer all new keys are rolled back',()=>{
  const s=new Store();s.setItem('untouched','ok');
  s.setItem=function(k,v){if(k===core.KEY)throw Error('quota');Store.prototype.setItem.call(this,k,v)};
  assert.throws(()=>core.transfer(s,backup(),pairs,true),/Перенос не завершён/);
  assert.deepEqual([...s.s],[['untouched','ok']]);
});
