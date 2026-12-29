(() => {
  'use strict';
  const {byId,$$,data,catalog,tights,e,params,pair,link,picture,empty,shots,open,saveButton,read,ru,videoCard,revealHash}=window.TK;
  const featured=['loretta-164975','label-swedish-10171534278985','label-wolford-14978','label-snag-8011430461482','label-falke-43120','label-swedish-10252169478473','archive-pkg-wolford','label-nylo-15355738259828','label-swedish-9387360780617','label-hose-7370166599840','label-snag-8011462639658'];
  const rows=tights.filter(r=>r.photos?.length);
  // Cycle brands before repeating the camera angle. Avoid opening the album on a packaging scan.
  const queue=new Map();
  rows.forEach(r=>{
    if(!queue.has(r.brand))queue.set(r.brand,[]);
    if(!featured.includes(r.id))queue.get(r.brand).push(r);
  });
  const order=featured.map(i=>catalog.get(i)).filter(Boolean);
  while([...queue.values()].some(list=>list.length))for(const list of queue.values())if(list.length)order.push(list.shift());
  const groups=order.map(r=>{
    const photos=shots(r).filter(p=>r.origin==='label'||p.src.startsWith('assets/package-looks/')||p.src.startsWith('assets/angles/'));
    if(photos.length>1 && !r.seriesSource && (r.gender!=='men'||r.id==='label-nylo-15390568743284'))photos.push(photos.shift());
    return photos.map(p=>({...p,href:pair(r.id),model:r}));
  });
  const all=[],unique=new Set();
  for(let i=0;i<Math.max(0,...groups.map(a=>a.length));i++)for(const g of groups){
    const p=g[i];if(p&&!unique.has(p.src)){unique.add(p.src);all.push(p);}
  }
  const tests={
    all:()=>true,gloss:r=>['sparkle','gloss','satin'].includes(r.finish),sparkle:r=>r.finish==='sparkle',
    pattern:r=>r.pattern,light:r=>r.den&&r.den<=20,dense:r=>r.den>=60,men:r=>r.gender==='men'
  };
  const buttons=$$('#album-filters button'),wall=byId('album-wall');
  let filter=params.get('view')||params.get('finish')||'all';
  if(!buttons.some(b=>b.dataset.choice===filter))filter='all';
  let list=[],shown=16;
  function draw(append=false){
    const favorites=new Set(read().album);
    list=all.filter(p=>filter==='saved'?favorites.has(p.src):tests[filter](p.model));
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.choice===filter)));
    byId('album-count').textContent='Фотографий: '+ru(list.length)+' · моделей: '+ru(new Set(list.map(p=>p.model.id)).size);
    if(!append)wall.replaceChildren();
    const start=wall.childElementCount;
    wall.insertAdjacentHTML('beforeend',list.slice(start,shown).map((p,i)=>{
      const r=p.model,caption=[r.brand,r.den?r.den+' DEN':''].filter(Boolean).join(' · ');
      return '<article><button class="tk-open" data-index="'+(start+i)+'" aria-label="'+e('Увеличить · '+p.alt)+'">'+picture(p.thumb,p.alt,'',start+i<3)+'</button>'+
      '<div class="tk-between">'+link(p.href,caption+' ↗','tk-name')+saveButton('album',p.src,'+ В альбом','В альбоме ✓','tk-mark')+'</div></article>';
    }).join(''));
    if(!list.length)wall.innerHTML=empty(filter==='saved'?'Сохраните понравившиеся кадры кнопкой «В альбом» под фотографией.':'В этой подборке пока нет снимков.','album.html','Все фотографии →');
    byId('album-more').hidden=shown>=list.length;
    if(append)wall.children[start]?.querySelector('button')?.focus({preventScroll:true});
  }
  buttons.forEach(b=>b.onclick=()=>{
    filter=b.dataset.choice;shown=16;draw();
    const u=new URL(location.href);u.searchParams.delete('finish');u.searchParams.delete('view');
    if(filter!=='all')u.searchParams.set('view',filter);
    u.hash='gallery';history.replaceState(null,'',u);
  });
  document.addEventListener('tonko:change',ev=>{
    if(filter==='saved'&&['album','all'].includes(ev.detail.group)){
      const at=$$('[data-save="album"]').indexOf(document.activeElement);draw();
      if(at>=0){const left=$$('[data-save="album"]');(left[Math.min(at,left.length-1)]||buttons.at(-1)).focus({preventScroll:true});}
    }
  });
  wall.onclick=ev=>{const b=ev.target.closest('[data-index]');if(b)open(list,+b.dataset.index,b);};
  byId('album-more').onclick=()=>{shown+=16;draw(true);};draw();

  const quiz=[
    ['label-hose-7370166599840',0,[15,30,60],'Сравните тон у щиколотки и на колене. В сгибе ткань кажется плотнее.'],
    ['label-swedish-10171534278985',1,[15,20,40],'У Tora блестящие нити ловят свет даже там, где видно кожу. Блик легко принять за плотное покрытие.'],
    ['label-snag-8011462639658',1,[15,30,80],'Сливовый цвет заметен и в полупрозрачном слое. Насыщенный оттенок не всегда означает высокий DEN.'],
    ['label-swedish-9387360780617',0,[20,40,60],'У Sanna широкая светлая полоса идёт вдоль голени. Контраст с ней усиливает глубину тёмного оттенка.'],
    ['label-nylo-15355738259828',0,[40,80,120],'Посмотрите на согнутое колено. Там полотно растянуто сильнее, но общий тон остаётся тёмным.'],
    ['label-snag-8051438518314',1,[20,50,80],'Взгляд сразу ловит светлые бусины. Если мысленно закрыть их, легче увидеть фон.'],
    ['label-better-6690332901509',0,[15,50,100],'Розовый цвет при ярком освещении кажется легче. Смотрите, насколько хорошо виден контур ноги под трикотажем.'],
    ['label-fleecy-7448850169898',0,[20,60,100],'Кофейный оттенок близок к цвету кожи. Тёплые колготки могут выглядеть тоньше, чем ожидаешь.'],
    ['label-tights-15753071853894',0,[20,60,120],'Рисунок в клетку скрывает переходы между освещёнными участками и тенью. Смотрите на фон между полосами.'],
    ['label-nylo-15390568743284',0,[10,30,60],'Обратите внимание на голень. У этой пары плотный носок и тонкая основная часть.']
  ].filter(([id,i,values])=>values.includes(catalog.get(id)?.den)&&shots(catalog.get(id))[i]);
  let deck=[],round=0,correct=0,answered=false;
  const choices=byId('guess-options'),detail=byId('guess-detail'),next=byId('guess-next'),prompt=byId('guess-prompt');
  function play(first=false){
    if(round===0){
      deck=quiz.slice();
      for(let i=deck.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[deck[i],deck[j]]=[deck[j],deck[i]];}
      deck=deck.slice(0,5);correct=0;
    }
    if(!deck.length){byId('guess').hidden=true;return;}
    const [id,i,values,why]=deck[round],r=catalog.get(id),p=shots(r)[i];
    answered=false;next.hidden=true;detail.replaceChildren();
    prompt.textContent='Какую плотность указывает марка?';
    byId('round').textContent='Кадр '+(round+1)+' из '+deck.length+' · верно '+correct;
    byId('guess-photo').innerHTML=picture(p.src,'Сравните просвет ткани на разных участках. Фотография '+(round+1));
    choices.innerHTML=values.map(v=>'<button type="button" class="tk-btn" data-den="'+v+'">'+v+' DEN</button>').join('');
    if(!first)choices.firstElementChild.focus({preventScroll:true});
    choices.onclick=ev=>{
      const b=ev.target.closest('button');if(!b||answered)return;answered=true;
      const win=+b.dataset.den===r.den;if(win)correct++;
      $$('button',choices).forEach(x=>{x.disabled=true;x.classList.toggle('is-correct',+x.dataset.den===r.den);if(x===b&&!win)x.classList.add('is-wrong');});
      detail.innerHTML='<h3>'+(win?'Верно! ':'Ответ — ')+r.den+' DEN</h3><p>'+e(why)+'</p>'+link(pair(id),r.title+' →');
      next.hidden=false;next.textContent=round+1<deck.length?'Следующий кадр →':'Мой результат →';next.focus({preventScroll:true});
    };
  }
  next.onclick=()=>{
    if(round===deck.length){round=0;play();return;}
    if(++round<deck.length){play();return;}
    choices.replaceChildren();byId('round').textContent='Результат';
    prompt.textContent='Правильных ответов — '+correct+' из '+deck.length+'.';
    detail.innerHTML='<p>Ещё раз рассмотрите пары в подборке.</p><div class="tk-list">'+deck.map(([id])=>link(pair(id),catalog.get(id).title+' · '+catalog.get(id).den+' DEN')).join('')+'</div>';
    next.textContent='Сыграть ещё раз ↻';
  };
  play(true);
  byId('asmr').innerHTML=['tSa26mVW5gM','QpApOq2Q0l8','TVDNAIs4N7Q'].map(id=>data.films.find(v=>v.id===id)).filter(Boolean).map(videoCard).join('');
  revealHash();
})();
