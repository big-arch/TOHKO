(() => {
  'use strict';
  const {$,core,params,e,link,empty,money,date,allRows,revealHash}=window.TK;
  const pairs=window.TonkoPairs;
  const picker=$('#lab-key'),form=$('#lab-entry'),field=k=>form.elements.namedItem(k);
  const keys=['date','shoes','wash','defect','belt','stretch','shade','note'];
  const status=$('#lab-status'),message=$('#lab-message');
  const defaultEntry='';
  const idFor=id=>pairs.prefix(id||null);
  const name=row=>[row.title,row.color,row.size].filter(Boolean).join(' · ');
  let id=params.get('pair')||defaultEntry,number=1,dirty=false,conflict=false,loaded='';
  const choices=()=>allRows().map(p=>[p.id,name(p)]);
  field('date').max=core.dayOf();
  function read(id){
    const prefix=idFor(id);
    if(!prefix || id && !pairs.get(localStorage,id))throw Error('Пара недоступна');
    return Array.from({length:10},(_,i)=>{
      const row=Object.fromEntries(keys.map(k=>[k,localStorage.getItem(prefix+k+'-'+(i+1))||'']));
      row.washed=['Вручную','В машине'].includes(row.wash);
      return row;
    });
  }
  const finished=r=>r.date && r.note.trim();
  const defect=r=>[...field('defect').options].find(o=>o.value===r.defect)?.textContent||'—';
  const table=(columns,rows)=>'<div tabindex="0" role="region" aria-label="Таблица наблюдений"><table><thead><tr>'+columns.map(t=>'<th scope="col">'+e(t)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(t=>'<td>'+t+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
  function compare(){
    const rows=allRows().map(p=>{
      const days=read(p.id),s=core.stats(days,p.price);
      if(!s.days)return null;
      return [link('lab.html?pair='+p.id+'#test',name(p)),s.days,s.washed,s.first||'—',s.per===null?'—':money(s.per)];
    }).filter(Boolean);
    $('#lab-comparison').innerHTML=rows.length?table(['Модель','Носки','Стирки','Первый дефект · носка','За носку'],rows):empty('Добавьте пару в гардероб и заполните дневник, чтобы сравнить результаты.','wardrobe.html#pairs','Мои пары →');
  }
  function render(auto=false){
    message.textContent='';
    let records,price;
    try{
      records=read(id);
      price=id?pairs.get(localStorage,id).price:null;
      compare();
    }catch{
      $('#lab-area').hidden=true;$('#diary-link').hidden=true;
      message.textContent='Эта пара недоступна на устройстве. Проверьте хранилище или выберите другой дневник.';
      return;
    }
    $('#lab-area').hidden=false;$('#diary-link').hidden=false;
    $('#diary-link').href='five-wears.html'+(id?'?pair='+id:'')+'#wear-diary';
    const s=core.stats(records,price);
    const metric=(k,v)=>'<div><dt>'+k+'</dt><dd>'+e(v)+'</dd></div>';
    $('#lab-stats').innerHTML=metric('Носок',s.days+' / 10')+metric('Стирок',s.washed)+metric('Первый дефект',s.first?'№ '+s.first:'—')+metric('За носку',s.per!=null?money(s.per):'—');
    if(auto)number=records.findIndex(v=>!finished(v))+1||10;
    $('#lab-days').innerHTML=records.map((r,i)=>'<button type="button" data-day="'+(i+1)+'" aria-label="Носка '+(i+1)+(finished(r)?', записана':'')+'" aria-pressed="'+(number===i+1)+'">'+(i+1)+(finished(r)?' ✓':'')+'</button>').join('');
    const record=records[number-1];
    form.reset();keys.forEach(k=>field(k).value=record[k]);
    loaded=JSON.stringify(record);
    dirty=conflict=false;
    $('#lab-clear').disabled=!keys.some(k=>record[k]);
    const log=records.map((r,i)=>finished(r)?[i+1,date(r.date),e(r.wash||'—'),e(defect(r)),e(r.belt||'—'),e(r.note)]:null).filter(Boolean);
    $('#lab-summary').innerHTML=log.length?table(['№','Дата','Стирка','Дефект','Пояс','Наблюдение'],log):'';
  }
  function menu(){
    const values=choices();
    const options=[['','Общий дневник без привязки'],...values];
    if(id&&!values.some(p=>p[0]===id))options.unshift([id,'Пара недоступна']);
    picker.innerHTML=options.map(([v,text])=>'<option value="'+e(v)+'">'+e(text)+'</option>').join('');
    picker.value=id;
  }
  function commit(clear=false){
    const prefix=idFor(id);
    if(!prefix)return;
    const backup=[];
    try{
      const records=read(id);
      if(conflict||loaded!==JSON.stringify(records[number-1])){
        status.textContent='Запись изменилась в другой вкладке. Скопируйте черновик и обновите страницу перед сохранением.';return;
      }
      for(const k of keys){
        const key=prefix+k+'-'+number,value=clear?'':field(k).value.trim();
        backup.push([key,localStorage.getItem(key)]);
        if(value)localStorage.setItem(key,value);
        else localStorage.removeItem(key);
      }
    }catch{
      for(const [k,v] of backup.reverse())try{if(v==null)localStorage.removeItem(k);else localStorage.setItem(k,v);}catch{}
      status.textContent='Записать изменения не удалось. Проверьте место в браузере и наличие пары.';return;
    }
    render();status.textContent=clear?'Запись удалена.':'Сохранено на этом устройстве · носка '+number+'.';
  }
  function leave(){return !dirty||confirm('Перейти без сохранения текущих изменений?');}
  picker.onchange=()=>{
    if(!leave()){picker.value=id;return;}
    id=picker.value;
    history.replaceState(null,'','lab.html'+(id?'?pair='+id:'')+'#test');
    status.textContent='';menu();render(true);
  };
  $('#lab-days').onclick=ev=>{
    const b=ev.target.closest('[data-day]');if(!b||!leave())return;
    number=+b.dataset.day;status.textContent='';render();
    $('#lab-days [aria-pressed=true]')?.focus({preventScroll:true});
  };
  form.oninput=()=>{dirty=true;field('note').setCustomValidity('');status.textContent='Есть несохранённые изменения.';};
  form.onsubmit=ev=>{
    ev.preventDefault();
    if(!field('note').value.trim()){field('note').setCustomValidity('Запишите наблюдение.');form.reportValidity();return;}
    commit();
  };
  $('#lab-clear').onclick=()=>{if(confirm('Удалить запись о носке № '+number+'? Изменения затронут и общий дневник этой пары.'))commit(true);};
  window.addEventListener('beforeunload',ev=>{if(dirty){ev.preventDefault();ev.returnValue=true;}});
  window.addEventListener('storage',ev=>{
    if(ev.key&&!ev.key.startsWith('tonko-five-wears.')&&!ev.key.startsWith('tonko-pair.'))return;
    if(dirty){
      try{conflict=loaded!==JSON.stringify(read(id)[number-1]);}catch{conflict=true;}
      if(conflict)status.textContent='Проверьте запись в другой вкладке. Ваш черновик сохранён в форме.';
    }else{menu();render();}
  });
  window.addEventListener('pageshow',ev=>{if(ev.persisted&&!dirty){menu();render();}});
  menu();render(true);revealHash();
})();
