(() => {
  'use strict';
  const {$,core,catalog,read,report,e,money,date,link,picture,card,empty,saveButton,revealHash}=window.TK;
  const api=window.TonkoPairs;
  let owned=[];
  const entryKeys=['date','note','shoes','wash','defect','belt','shade','stretch'];
  function diary(id){
    const get=k=>localStorage.getItem(api.prefix(id)+k)||'';
    return Array.from({length:10},(_,i)=>Object.fromEntries(entryKeys.map(k=>[k,get(k+'-'+(i+1))])));
  }
  function refresh(){
    try{
      owned=api.list(localStorage).map(p=>{
        const records=diary(p.id);
        return {...p,records,summary:api.summary(localStorage,p.id),stats:core.stats(records,p.price)};
      });
      const priced=owned.filter(p=>p.price>0);
      const cost=priced.reduce((a,b)=>a+Number(b.price),0);
      const data=read();
      const metric=(label,value)=>'<div><dt>'+label+'</dt><dd>'+e(value)+'</dd></div>';
      $('#totals').innerHTML=metric('Пар',owned.length)+metric('Редких',owned.filter(p=>p.rare).length)+metric('С ценой',priced.length)+metric('Потрачено по записям',money(cost));
      $('#export-mine').disabled=!owned.length&&!data.wishes.length&&!Object.keys(data.ratings).length&&!data.brands.length&&!data.authors.length&&!data.topics.length&&!data.album.length&&!Object.keys(data.votes).length&&!localStorage.getItem(api.prefix(null)+'verdict')&&!diary(null).some(day=>Object.values(day).some(Boolean));
      const build=(id,extra,actions='')=>{
        const item=catalog.get(id);
        return item?card(item,extra,actions):'<article class="tk-card"><h3>Карточка снята с витрины</h3><p>'+e(id)+'</p>'+extra+actions+'</article>';
      };
      $('#tk-wishes').innerHTML=data.wishes.slice().reverse().map(id=>build(id,'',saveButton('wishes',id,'Вернуть','Убрать из желаний','tk-text'))).join('')||empty('Нажмите «В список желаний» в паспорте модели.','passport.html','Выбрать первую пару →');
      $('#tk-notes').innerHTML=Object.entries(data.ratings).reverse().map(([id,value])=>build(id,'<p class="tk-reason">'+value+' из 5</p><p class="tk-comment">'+e(data.notes[id])+'</p>')).join('')||empty('Сохраните оценку любой пары в её паспорте. Видите только вы.');
      render();
    }catch{
      $('#tk-owned').innerHTML=empty('Не удалось прочитать данные. Проверьте доступ браузера к хранилищу сайта.');
      $('#export-mine').disabled=true;
    }
  }
  function render(){
    const query=core.norm($('#my-query').value), type=$('#my-kind').value;
    const stamp=r=>Date.parse(r.bought)||r.created;
    const selected=owned.filter(p=>core.norm([p.title,p.size,p.color].join(' ')).includes(query)&&(!type||(type==='rare'?p.rare:p.stats.days>0)));
    selected.sort(({date:(a,b)=>stamp(b)-stamp(a),price:(a,b)=>(b.price||0)-(a.price||0),use:(a,b)=>b.stats.days-a.stats.days,brand:(a,b)=>a.title.localeCompare(b.title,'ru')})[$('#my-order').value]);
    $('#tk-owned').innerHTML=selected.map(p=>{
      const lab='lab.html?pair='+p.id+'#test';
      const meta=[p.rare?'Редкая пара':'',p.bought?'Покупка '+date(p.bought):'Добавлена '+date(new Date(p.created).toISOString()),p.color,p.size,p.price?money(p.price):''].filter(Boolean);
      return '<article class="tk-log">'+picture(p.thumbnail,'')+'<div><p class="tk-cap">'+e(meta.join(' · '))+'</p><h3>'+e(p.title)+'</h3><p>Носок по дневнику · '+p.stats.days+
        (p.stats.per!=null?' · '+money(p.stats.per)+' за носку':'')+'</p></div><div class="tk-links">'+link(lab,'Дневник →')+
        (p.product?link('passport.html?id='+encodeURIComponent(p.product),'Паспорт'):'')+link('wardrobe.html#pair-'+p.id,'Изменить')+'</div></article>';
    }).join('')||empty(owned.length?'Нет пар по этим условиям.':'Здесь пока нет пар. Выберите в паспорте «Добавить в Мои пары».','wardrobe.html#pairs','Открыть гардероб →');
  }
  $('#my-query').oninput=render;$('#my-kind').onchange=render;$('#my-order').onchange=render;
  $('#export-mine').onclick=()=>{
    try{
      const file=new Blob([JSON.stringify({edition:1,created:core.dayOf(),club:read(),purchases:owned,diary:diary(null),verdict:localStorage.getItem(api.prefix(null)+'verdict')||''},null,2)],{type:'application/json'});
      const a=document.createElement('a');a.download='tonko-'+core.dayOf()+'.json';a.href=URL.createObjectURL(file);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
    }catch{report('Не удалось подготовить файл.');}
  };
  const upload=$('#restore-file'),apply=$('#restore-go'),cancel=$('#restore-cancel'),result=$('#restore-result');
  let candidate=null,request=0;
  function clear(resetFile=true){
    if(resetFile)upload.value='';
    candidate=null;apply.hidden=cancel.hidden=true;request++;
  }
  function describe(summary){
    return 'Новых пар — '+summary.added+', записей о носке — '+summary.observations+
      ', сохранений и подписок — '+summary.saved+'. Уже есть в коллекции — '+summary.kept+'.';
  }
  function error(exc){
    clear();
    result.textContent=exc instanceof SyntaxError?'Проверьте файл. Не удалось прочитать JSON.':
      exc instanceof Error&&exc.name==='Error'?exc.message:'Не удалось открыть копию в этом браузере.';
  }
  upload.onchange=async()=>{
    const file=upload.files[0];clear(false);
    result.textContent='';
    if(!file)return;
    if(file.size>8*1024*1024){result.textContent='Файл больше 8 МБ. Выберите копию коллекции ТОНКО.';return;}
    const id=request;
    try{
      const data=JSON.parse(await file.text());if(id!==request)return;
      const summary=core.transfer(localStorage,data,api);
      if(!summary.added&&!summary.saved&&!summary.observations){
        clear();result.textContent='Новых записей нет. На устройстве ничего не изменилось.';return;
      }
      candidate=data;result.textContent=describe(summary)+' Для переноса нажмите «Добавить записи».';
      apply.hidden=cancel.hidden=false;
    }catch(exc){if(request===id)error(exc);}
  };
  apply.onclick=()=>{
    if(!candidate)return;
    try{
      const summary=core.transfer(localStorage,candidate,api,true);clear();refresh();
      result.textContent='Перенос завершён. '+describe(summary);upload.focus({preventScroll:true});
    }catch(exc){error(exc);}
  };
  cancel.onclick=()=>{clear();result.textContent='Перенос отменён.';upload.focus({preventScroll:true});};
  document.addEventListener('tonko:change',refresh);
  window.addEventListener('storage',ev=>{if(!ev.key||ev.key.startsWith('tonko-'))refresh();});
  window.addEventListener('pageshow',ev=>{if(ev.persisted)refresh();});
  refresh();revealHash();
})();
