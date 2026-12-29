/* Pure functions shared by the club pages and their regression tests. */
(function (root, factory) {
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.TonkoClub = api;
})(typeof window === 'object' ? window : null, () => {
  'use strict';
  const KEY = 'tonko.club.v1';
  const day = 86400000;
  const finishes = {gloss:'Глянец', satin:'Сатин', sparkle:'Мерцание', matte:'Матовые'};
  const patterns = {fishnet:'Сетка', dots:'Горошек', lace:'Ажур', rib:'Рубчик', stripe:'Полоска', seam:'Шов'};
  const tones = {black:'Чёрный', cocoa:'Шоколадный', skin:'Телесный', red:'Красный', white:'Белый', blue:'Синий', grey:'Серый'};
  const norm = value => String(value || '').normalize('NFKD').toLowerCase().replace(/ё/g,'е')
    .replace(/\p{M}/gu,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
  const dayOf = (time=Date.now()) => new Date(time + 3*3600000).toISOString().slice(0,10);
  function week(time=Date.now()) {
    const now = new Date(dayOf(time)+'T00:00:00Z');
    return new Date(+now - (now.getUTCDay()+6)%7*day).toISOString().slice(0,10);
  }
  function rolling(items, time=Date.now()) {
    return items.filter(row=>{
      const stamp = Date.parse(row.publishedAt);
      return Number.isFinite(stamp) && stamp <= time && stamp > time-7*day;
    });
  }
  const fields = ['wishes','brands','authors','topics'];
  const blank = () => ({wishes:[],brands:[],authors:[],topics:[],votes:{},ratings:{},notes:{},album:[]});
  const idOK = id => typeof id === 'string' && /^[a-z0-9_-]{1,100}$/i.test(id) && !(id in Object.prototype);
  const strings = x => Array.isArray(x) ? Array.from(new Set(x.filter(t=>typeof t==='string' && t.length<=200))) : [];
  function validate(raw) {
    const s = blank();
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return s;
    for (const k of [...fields,'album']) s[k] = strings(raw[k]);
    for (const [k,v] of Object.entries(raw.votes||{})) {
      if (/^(?:question|battle):20\d\d-\d\d-\d\d$/.test(k) && [1,2,3].includes(v)) s.votes[k]=v;
    }
    for (const [k,v] of Object.entries(raw.ratings||{})) {
      if (idOK(k) && Number.isInteger(v) && v>=1 && v<=5) s.ratings[k]=v;
    }
    for (const [k,v] of Object.entries(raw.notes||{})) {
      if (idOK(k) && typeof v === 'string' && v.trim()) s.notes[k]=v.slice(0,800);
    }
    return s;
  }
  function read(storage) {
    return validate(JSON.parse(storage.getItem(KEY) || '{}'));
  }
  function edit(storage, fn) {
    const s = read(storage);
    fn(s);
    const valid = validate(s);
    storage.setItem(KEY,JSON.stringify(valid));
    return valid;
  }
  function matches(row, prefs) {
    const title=' '+norm([row.title,row.author,row.brand].join(' '))+' ';
    return prefs.brands.some(name=>title.includes(' '+norm(name)+' ')) ||
      prefs.authors.includes(row.author) || (Array.isArray(row.topics)?row.topics:[]).some(t=>prefs.topics.includes(t));
  }
  function related(target, rows, {cheaper=false,sameDen=false,limit=6}={}) {
    const candidates=[];
    for (const item of rows) {
      if (item.id===target.id || item.productKind!==target.productKind || item.source===target.source && target.source) continue;
      if (cheaper && !(Number.isFinite(target.priceRub)&&target.priceRub>0 && item.priceRub>0 &&
          item.priceRub<target.priceRub && !item.priceFrom && !target.priceFrom && item.availability==='in_stock')) continue;
      if (sameDen && (!target.den || item.den!==target.den)) continue;
      let score=0;
      const reasons=[];
      if (item.den && target.den) {
        if (item.den===target.den) {score+=10;reasons.push(item.den+' DEN');}
        else if (Math.abs(item.den-target.den)<=Math.max(3,target.den*.25)) {
          score+=3;reasons.push('Близкая плотность');
        }
      }
      for (const [key,points,labels] of [['finish',11,finishes],['pattern',7,patterns],['tone',5,tones]]) {
        if (item[key] && item[key]===target[key] && labels[item[key]]) {
          score+=points;reasons.push(labels[item[key]]);
        }
      }
      // A shared brand alone cannot stand in for a requested material, pattern or weight.
      if (!score && (target.den || target.finish || target.pattern || target.tone)) continue;
      if (item.brand && item.brand===target.brand) {score+=2;reasons.push('Та же марка');}
      if (!score) continue;
      if (item.gender!==target.gender && !['unisex','unknown'].includes(target.gender) &&
          !['unisex','unknown'].includes(item.gender)) continue;
      if (target.priceRub>0 && item.priceRub>0 && !target.priceFrom && !item.priceFrom &&
          Math.abs(item.priceRub-target.priceRub) <= target.priceRub*.25) {score+=2;reasons.push('Близкая цена');}
      if (item.image) score++;
      if (item.photos?.length) score++;
      candidates.push({item,score,reasons});
    }
    candidates.sort((a,b)=>b.score-a.score || (cheaper ? a.item.priceRub-b.item.priceRub : 0) || a.item.id.localeCompare(b.item.id));
    const brands = new Set();
    const distinct=[],rest=[];
    for (const c of candidates) {
      (brands.has(c.item.brand) ? rest : distinct).push(c);
      brands.add(c.item.brand);
    }
    return [...distinct,...rest].slice(0,limit);
  }
  function search(rows, query) {
    const words=norm(String(query).replace(/(\d+)\s*(?:ден|den)(?!\p{L})/giu,' $1den ')).split(' ').filter(Boolean);
    return rows.filter(r=>{
      const text=norm([r.title, r.sku, r.productKind, r.model, r.brand, r.composition,
        finishes[r.finish], patterns[r.pattern], tones[r.tone], ...(r.details || [])].join(' '));
      return words.every(t=>/^\d+den$/.test(t)? r.den===Number(t.slice(0,-3)):text.includes(t));
    });
  }
  function stats(records,price) {
    const complete=records.filter(v=>v?.date && v.note?.trim());
    const first=records.findIndex(v=>v?.defect && v.defect!=='none' && v.date && v.note?.trim());
    return {days:complete.length, washed:complete.filter(v=>v.washed).length,first:first<0?null:first+1,
      per:complete.length&&price>0 ? price/complete.length:null};
  }
  function batch({qty,one,fixed,sell,share,fee}) {
    const count=Math.floor(qty*share/100);
    // Whole kopecks for costs and tenths of a percent for the commission.
    const cents=Math.round(one*100)*qty+Math.round(fixed*100);
    const net=Math.round(sell*100)*(1000-Math.round(fee*10));
    const profit=Math.round(count*net/1000)-cents;
    return {count,sum:cents/100,profit:profit/100,threshold:cents===0?0:net>0?Math.ceil(cents*1000/net):null};
  }
  function issue(kind,key,value) {
    if (!['battle','question','review'].includes(kind) || !idOK(key) ||
        !Number.isInteger(value) || value<1 || value>({review:5,battle:2,question:3})[kind]) return '';
    const title='[TONKO '+kind+'] '+key+' '+value;
    const body=kind==='review'?'':'Мой голос в клубе ТОНКО';
    return 'https://github.com/big-arch/TOHKO/issues/new?'+new URLSearchParams({title,body});
  }
  // Normalised luma and colour. A nearest neighbour is a suggestion, never an authentication.
  function vector(rgb) {
    const luma=[], hue=[];
    for(let k=0;k<rgb.length;k+=3) {
      const r=rgb[k],g=rgb[k+1],b=rgb[k+2];
      luma.push(.299*r+.587*g+.114*b);hue.push(r-g,b-g);
    }
    const mean=luma.reduce((a,v)=>a+v,0)/luma.length;
    const sd=Math.max(16,Math.sqrt(luma.reduce((a,v)=>a+(v-mean)**2,0)/luma.length));
    return {luma:luma.map(x=>(x-mean)/sd), hue,mean,sd};
  }
  function distance(a,b) {
    let score=0;
    for(let i=0;i<a.luma.length;i++) {
      score+=Math.min(4,(a.luma[i]-b.luma[i])**2) + .00014*((a.hue[2*i]-b.hue[2*i])**2+(a.hue[2*i+1]-b.hue[2*i+1])**2);
    }
    return score/a.luma.length+((a.mean-b.mean)/190)**2+((a.sd-b.sd)/130)**2;
  }
  // Read only our own portable format. Never write a storage key supplied by a file.
  function transfer(storage, payload, pairs, write=false) {
    const fail=()=>{throw Error('Нужна копия коллекции ТОНКО в формате JSON.');};
    if(!payload || payload.edition!==1 || !Array.isArray(payload.purchases) || !payload.club ||
       typeof payload.club!=='object' || !Array.isArray(payload.club.wishes) || !Array.isArray(payload.club.album) ||
       payload.purchases.length>5000)fail();
    const current=read(storage),incoming=validate(payload.club),changes=new Map();
    let added=0,kept=0,observations=0;
    const safeText=(s,max)=>typeof s==='string'?s.trim().slice(0,max):'';
    const validDate=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(Date.parse(s))&&dayOf(Date.parse(s))===s;
    const existing=new Set(Array.from({length:storage.length},(_,i)=>storage.key(i)).filter(Boolean));
    const names=['date','shoes','wash','defect','belt','stretch','shade','note'];
    function addDays(id,records){
      if(!records)return;
      if(!Array.isArray(records)||records.length>10)fail();
      records.forEach((entry,i)=>{
        if(!entry||typeof entry!=='object')fail();
        const key=k=>pairs.prefix(id)+k+'-'+(i+1);
        if(names.some(n=>existing.has(key(n))))return;
        if(entry.date&&!validDate(entry.date))fail();
        let any=false;
        for(const name of names){
          const value=safeText(entry[name],name==='note'?1000:100);
          if(!value)continue;
          changes.set(key(name),value);any=true;
        }
        if(any)observations++;
      });
    }
    const reserved=new Set();
    for(const p of payload.purchases){
      if(!p||!pairs.prefix(p.id)||p.id===null||!safeText(p.title,140))fail();
      if(reserved.has(p.id)||existing.has(pairs.key(p.id))||[...existing].some(k=>k.startsWith(pairs.prefix(p.id)))){kept++;continue;}
      reserved.add(p.id);added++;
      const safe={id:p.id,created:Number.isSafeInteger(p.created)&&p.created>0&&p.created<=Date.now()?p.created:Date.now(),
        title:safeText(p.title,140),size:safeText(p.size,24),color:safeText(p.color,48),rare:p.rare===true,
        price:Number.isFinite(p.price)&&p.price>0&&p.price<=99999999?p.price:null,
        bought:validDate(p.bought)?p.bought:'',product:idOK(p.product)?p.product:'',
        thumbnail:typeof p.thumbnail==='string'&&/^assets\/(?:catalog|updates|packaging|packaging18-special|editorial|responsive|angles|choice|package-looks)\/[\w-]+\.(?:webp|jpg|png)$/.test(p.thumbnail)?p.thumbnail:''};
      changes.set(pairs.key(p.id),JSON.stringify(safe));
      addDays(p.id,p.records);
      const verdict=safeText(p.summary?.verdict,100);
      if(verdict)changes.set(pairs.prefix(p.id)+'verdict',verdict);
    }
    addDays(null,payload.diary);
    let saved=0;
    const general=pairs.prefix(null)+'verdict';
    const decision=safeText(payload.verdict,100);
    if(decision&&!existing.has(general)){
      changes.set(general,decision);saved++;
    }
    for(const k of [...fields,'album']){
      const fresh=incoming[k].filter(x=>!current[k].includes(x)&&x&&
        (k!=='wishes'||idOK(x))&&(k!=='album'||/^assets\/[\w-]+\/[\w-]+\.(webp|png|jpg)$/.test(x)));
      current[k].push(...fresh);saved+=fresh.length;
    }
    for(const name of ['ratings','votes']){
      for(const [id,value] of Object.entries(incoming[name])){
        if(id in current[name])continue;
        current[name][id]=value;saved++;
        if(name==='ratings'&&incoming.notes[id])current.notes[id]=incoming.notes[id];
      }
    }
    if(write){
      const inserted=[];
      try{
        for(const [key,value] of changes){
          if(storage.getItem(key)!=null)throw Error('Конфликт локальных данных');
          storage.setItem(key,value);inserted.push(key);
        }
        if(saved)storage.setItem(KEY,JSON.stringify(current));
      }catch{
        for(const k of inserted.reverse())storage.removeItem(k);
        throw Error('Перенос не завершён. Проверьте свободное место и разрешите хранение данных в браузере.');
      }
    }
    return {added,kept,observations,saved};
  }
  return {KEY,transfer,finishes,patterns,tones,norm,dayOf,week,rolling,validate,blank,read,edit,matches,
          related,search,stats,batch,issue,vector,distance,idOK};
});
