(() => {
  'use strict';
  const {$,$$,core,data,catalog,tights,board,ru,date,e,link,pair,picture,empty,card,videoCard,shots,read,edit,report,saveButton,revealHash,options}=window.TK;
  const today=catalog.get(data.pick);
  if(today){
    const shot=shots(today)[1]||shots(today)[0];
    $('#today-image').innerHTML=picture(shot?.src,today.title,'',true);
    $('#today-image').href=pair(today.id);
    $('#today-date').textContent=' · '+date(data.day);
    $('#pick-name').textContent=today.title;
    const prompt=today.pattern?'Присмотритесь к рисунку на сгибе колена и у щиколотки. Как меняется его масштаб?':
      today.finish?'Сравните блик в разных ракурсах. В каком из них свет ложится на ткань ровнее?':
      today.den<=25?'Посмотрите, как тонкое полотно пропускает свет на колене. В паспорте можно сопоставить эту пару с другими той же плотности.':
      'Сравните, как ткань выглядит на голени и при сгибе колена. Посмотрите, где заметнее меняется оттенок.';
    $('#pick-caption').textContent=(today.den?today.den+' DEN. ':'')+prompt;
    $('#today-actions').innerHTML=link(pair(today.id),'Открыть паспорт →','tk-btn tk-solid')+saveButton('wishes',today.id,'♡ Хочу такую','✓ В списке желаний','tk-text');
  }
  const videoRows=data.films.map(f=>({...f,kind:'video',topics:[...(f.topics||[]),...(/мужчин|мужск|парн/i.test(f.title)?['men']:[])]}));
  const articles=data.news.map(n=>({...n,topics:[...(n.topics||[]),...(n.men?['men']:[])],kind:'story'}));
  const arrivals=tights.map(r=>({product:r.id,brand:r.brand,author:r.brand,title:r.title,kind:'item',topics:r.gender==='men'?['men']:[],
    publishedAt:r.listedAt? r.listedAt+'T00:00:00Z':null,thumbnail:r.thumbnail}));
  const rows=[...articles,...videoRows,...arrivals].sort((a,b)=>(Date.parse(b.publishedAt)||0)-(Date.parse(a.publishedAt)||0));
  const weekly=core.rolling(rows);
  const markup=r=>r.product?card(catalog.get(r.product),r.publishedAt?'<p class="tk-small">На витрине с '+date(r.publishedAt)+'</p>':''):videoCard(r);
  $('#tk-date-note').textContent='Статьи и видео по дате публикации. У моделей указана дата появления на витрине. Материалов за неделю — '+weekly.length+'.';
  let filter='all',weekSize=8,feedSize=8;
  function renderWeek(){
    const match=weekly.filter(item=>filter==='all'||item.kind===filter);
    $('#recent').innerHTML=match.slice(0,weekSize).map(markup).join('')||empty('За семь дней новых материалов этой категории нет.','journal.html','К журналу →');
    $('#week-more').hidden=match.length<=weekSize;
  }
  const weekButtons=$$('#recent-controls button');
  weekButtons.forEach(b=>{
    b.textContent+=' · '+weekly.filter(item=>b.dataset.type==='all'||item.kind===b.dataset.type).length;
    b.onclick=()=>{
      weekSize=8;filter=b.dataset.type;
      weekButtons.forEach(btn=>btn.setAttribute('aria-pressed',String(btn===b)));
      renderWeek();
    };
  });
  function expand(button,container,getLimit,increment,render){
    button.onclick=()=>{const n=getLimit();increment();render();$$('.tk-card a',container)[n]?.focus({preventScroll:true});};
  }
  expand($('#week-more'),$('#recent'),()=>weekSize,()=>weekSize+=8,renderWeek);
  expand($('#feed-more'),$('#feed-list'),()=>feedSize,()=>feedSize+=8,renderFeed);
  renderWeek();
  const unique=values=>[...new Set(values.filter(Boolean))].sort((a,b)=>a.localeCompare(b,'ru'));
  const topics={men:'Мужчинам',business:'Индустрия',history:'История',reviews:'Обзоры',tryon:'Примерки',making:'Производство',styling:'Образы',asmr:'ASMR',choice:'Как выбрать'};
  $('#save-brand').innerHTML=options(unique(tights.map(r=>r.brand)),'Выбрать марку');
  $('#save-author').innerHTML=options(unique(data.films.map(v=>v.author)),'Выбрать автора');
  $('#save-topic').innerHTML='<option value="">Выбрать тему</option>'+Object.entries(topics).map(([k,t])=>'<option value="'+k+'">'+t+'</option>').join('');
  const editors={brands:$('#save-brand'),authors:$('#save-author'),topics:$('#save-topic')};
  for (const [group,input] of Object.entries(editors)){
    input.onchange=()=>{
      const key=input.value;if(!key)return;
      edit(s=>s[group].push(key),()=>{feedSize=8;renderFeed();});
      input.value='';
    };
  }
  function renderFeed(){
    const prefs=read();
    const tokens=Object.keys(editors).flatMap(k=>prefs[k].map(key=>[k,key]));
    $('#following').innerHTML=tokens.map(([k,t])=>'<button type="button" data-group="'+k+'" data-name="'+e(t)+'" aria-label="Отписаться от '+e(k==='topics'?topics[t]||t:t)+'">'+e(k==='topics'?topics[t]||t:t)+' ×</button>').join('');
    const results=tokens.length?rows.filter(row=>core.matches(row,prefs)):[];
    $('#feed-label').textContent=tokens.length?'Совпадений в архиве и новых выпусках · '+results.length:'Например, выберите Wolford или тему «Примерки».';
    $('#feed-list').innerHTML=results.slice(0,feedSize).map(markup).join('') || (tokens.length?empty('Пока нет материалов по вашему выбору.'):'');
    $('#feed-more').hidden=results.length<=feedSize;
  }
  $('#following').onclick=ev=>{
    const b=ev.target.closest('[data-group]');if(!b)return;
    const g=b.dataset.group;
    edit(s=>s[g]=s[g].filter(n=>n!==b.dataset.name),()=>{renderFeed();editors[g].focus({preventScroll:true});});
  };
  renderFeed();
  // Monday 00:00 in Moscow. Fixed contestants keep the same meaning throughout a weekly ballot.
  const duels=[
    ['archive-pkg-wolford','loretta-53989'],['label-les-9042454839515','label-swedish-9387360780617'],
    ['label-threads-7816410595417','label-swedish-10171534278985'],['loretta-164975','archive-pkg-wolford']
  ];
  const week=core.week(),index=Math.floor(Date.parse(week)/(7*86400000))%duels.length;
  const duel=duels[index].map(id=>catalog.get(id));
  const labels=['Как держится пояс за день','Когда появится первая затяжка','Как меняется блеск после стирки'];
  function ballot(type,choices,container){
    const key=type+':'+week,score=$('#'+type+'-score');
    const values=board.votes[key]||choices.map(()=>0);
    const total=values.reduce((a,b)=>a+b,0);
    const paint=()=>{
      const picked=read().votes[key];
      $$('button[data-pick]',container).forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.pick===picked)));
      score.innerHTML='<p class="tk-small">Общих голосов · '+total+(board.asOf?' · проверка '+date(board.asOf):'')+'</p>'+
        (total?choices.map((word,i)=>'<div class="tk-result"><span>'+e(word)+'</span><meter min="0" max="'+total+'" value="'+values[i]+'"></meter><strong>'+values[i]+'</strong></div>').join(''):'')+
        (picked?'<p>На этом устройстве выбрано «'+e(choices[picked-1])+'».</p><p class="tk-small">Чтобы голос вошёл в общий итог, отправьте готовую запись на GitHub. Ваша публикация будет открытой.</p>'+link(core.issue(type,week,picked),'Передать голос через GitHub ↗')+'<button type="button" class="tk-text" data-cancel>Убрать мой выбор здесь</button>':'<p class="tk-small">Выбор останется в браузере, пока вы сами не решите его опубликовать.</p>');
    };
    score.onclick=event=>{
      if(event.target.closest('[data-cancel]'))edit(s=>{delete s.votes[key];},()=>{
        paint();$('button[data-pick]',container)?.focus({preventScroll:true});
        report('Локальный выбор убран. Если вы голосовали на GitHub, отозвать голос можно там.');
      });
    };
    $$('button[data-pick]',container).forEach(b=>b.onclick=()=>edit(s=>s.votes[key]=+b.dataset.pick,paint));
    paint();return paint;
  }
  let paintBattle=()=>{};
  $('#battle-date').textContent='Неделя с '+date(week);
  if(duel.every(Boolean)){
    $('#duo').innerHTML=duel.map((r,i)=>{
      const s=shots(r);
      return '<article><a class="tk-vs" href="'+pair(r.id)+'">'+picture((s[1]||s[0])?.src,r.title)+'<h3>'+e(r.title)+' ↗</h3></a><button type="button" class="tk-btn" data-pick="'+(i+1)+'">Выбираю '+e(r.brand)+'</button></article>';
    }).join('');
    paintBattle=ballot('battle',duel.map(r=>r.brand),$('#duo'));
  }else $('#duo').innerHTML=empty('Одна из двух карточек сейчас недоступна. Голосование за тему открыто ниже.');
  $('#questions').innerHTML=labels.map((label,i)=>'<button type="button" class="tk-btn" data-pick="'+(i+1)+'">'+e(label)+'</button>').join('');
  const paintQuestion=ballot('question',labels,$('#questions'));
  const scores=Object.entries(board.ratings).filter(([id])=>catalog.has(id)).sort((a,b)=>b[1].sum/b[1].count-a[1].sum/a[1].count||b[1].count-a[1].count);
  $('#reader-reviews').innerHTML=(scores.length?'<h3>По оценкам клуба</h3><div class="tk-grid">'+scores.slice(0,8).map(([id,r])=>card(catalog.get(id),'<p class="tk-reason">'+ru(r.sum/r.count)+' из 5 · оценок '+r.count+'</p>')).join('')+'</div>':
    '<p class="tk-small">Общий рейтинг появится после первой публичной оценки. Ваши личные записи останутся в коллекции.</p>')+
    board.letters.filter(x=>catalog.has(x.product)).slice(0,6).map(l=>'<blockquote>'+link(pair(l.product),catalog.get(l.product).title)+'<p>'+e(l.text)+'</p>'+link('https://github.com/big-arch/TOHKO/issues/'+l.number,'Обсуждение ↗')+'</blockquote>').join('');
  document.addEventListener('tonko:change',()=>{renderFeed();paintBattle();paintQuestion();});
  window.addEventListener('pageshow',ev=>{if(ev.persisted){renderFeed();paintBattle();paintQuestion();}});
  revealHash();
})();
