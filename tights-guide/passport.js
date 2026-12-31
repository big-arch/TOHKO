(() => {
  'use strict';
  const {$,$$,byId,core,data,catalog,tights,items,params,board,ru,date,e,money,src,qs,pair,publicURL,link,picture,empty,card,videoCard,
    shots,open,read,edit,report,saveButton,revealHash}=window.TK;
  const requested=params.get('id'), model=catalog.get(requested);
  const node=$('#tk-passport'), find=$('#tk-find'), grid=$('#tk-index'),more=$('#tk-next');
  const filmIndex=new Map(data.films.map(f=>[f.id,f]));
  const fitURL=r=>'guide.html?sim=den%7E'+r.den+'_gloss%7E'+({gloss:3,matte:0,sparkle:3,satin:2}[r.finish]??1)+'#simulator';
  const relatedURL=r=>'catalog.html?'+new URLSearchParams({brand:r.brand});
  const hasFilm=r=>data.links[r.id]?.some(id=>filmIndex.has(id));
  const pool=[...tights].sort((a,b)=>value(b)-value(a)||a.brand.localeCompare(b.brand,'ru')||a.title.localeCompare(b.title,'ru'));
  function value(r){return (r.photos?.length?8:0)+(r.details?3:0)+(r.composition?4:0)+(r.image?1:0)+(hasFilm(r)?12:0);}
  function facts(r){
    const note=[];
    if(r.den)note.push(['Нить',r.den+' DEN']);
    if(r.sku)note.push(['Артикул продавца',r.sku]);
    if(r.composition)note.push(['Состав',r.composition]);
    if(r.details?.length)note.push(['Детали',r.details.join(' · ')]);
    if(r.finish)note.push([r.seriesSource?'Эффект по данным марки':'Эффект в названии',core.finishes[r.finish]]);
    if(r.pattern)note.push(['Рисунок',core.patterns[r.pattern]]);
    if(r.tone)note.push(['Вариант цвета',core.tones[r.tone]]);
    if(['women','men','unisex'].includes(r.gender))note.push(['Категория',{women:'Женская',men:'Мужская',unisex:'Унисекс'}[r.gender]]);
    if(r.listedAt)note.push(['На витрине с',date(r.listedAt)]);
    if(r.checkedAt)note.push([r.origin==='archive'?'Архив от':'Данные от',date(r.checkedAt)]);
    if(r.seriesChecked&&r.seriesSource!==r.source)note.push(['Серия у марки',date(r.seriesChecked)]);
    return '<dl class="tk-facts">'+note.map(([title,val])=>'<div><dt>'+e(title)+'</dt><dd>'+e(val)+'</dd></div>').join('')+'</dl>';
  }
  function prompt(r){
    if(r.origin==='archive'&&r.seriesSource)return 'На одном из снимков — конверт из архива. Рядом показана серия в актуальной съёмке марки. У разных выпусков конструкция может отличаться.';
    if(r.origin==='archive')return 'Сверьте оформление и название серии с вашей коробкой. Состав, пояс и размерная сетка могут отличаться у разных выпусков.';
    const hints=[];
    if(r.finish==='gloss'||r.finish==='satin')hints.push('Ищите на голени отражение источника света. Ширина блика меняется при повороте ноги.');
    if(r.pattern==='fishnet')hints.push('Сравните размер ячеек на голени и у щиколотки. При растяжении рисунок меняет масштаб.');
    if(r.pattern==='dots'||r.pattern==='stripe')hints.push('Посмотрите, как повторяется рисунок на колене и у щиколотки. В движении промежутки меняются.');
    if(r.gender==='men')hints.push('Проверьте длину от пояса до ластовицы и запас по росту. Сравните с таблицей этой модели.');
    if(r.details?.includes('Усиленный мысок'))hints.push('Если носите открытую обувь, проверьте, видна ли граница усиления у пальцев.');
    if(!hints.length && r.productKind==='колготки')hints.push(!r.den?'Сверьте маркировку на упаковке. Одна фотография при ярком свете может обмануть при выборе плотности.':r.den<=20?'У тонкой пары сравните просвет у щиколотки и на согнутом колене. На натянутом участке он заметнее.':'Примерьте пару сидя и пройдитесь. Обратите внимание, как восстанавливается ткань на коленях.');
    return hints.slice(0,2).join(' ')||'Перед покупкой проверьте таблицу размеров конкретной модели и высоту пояса.';
  }
  function review(r){
    const entry=read();
    const score=board.ratings[r.id];
    const shared=board.letters.filter(p=>p.product===r.id);
    const rating=entry.ratings[r.id];
    return '<section class="tk-section tk-columns" id="review"><div><p class="tk-cap">Клуб ТОНКО</p><h2>Ваше мнение</h2><p>'+
      (score?'Оценка клуба '+ru(score.sum/score.count)+' из 5 · голосов '+score.count:'У этой модели пока нет опубликованных оценок.')+'</p>'+
      shared.map(l=>'<blockquote>'+e(l.text)+'<br>'+link('https://github.com/big-arch/TOHKO/issues/'+l.number,l.stars+' из 5 · Обсуждение ↗')+'</blockquote>').join('')+
      '</div><form id="tk-review" class="tk-form"><fieldset><legend>Ваша оценка из пяти</legend><div class="tk-pills">'+
      [1,2,3,4,5].map(i=>'<label><input type="radio" required name="stars" value="'+i+'" '+(rating===i?'checked':'')+'><span>'+i+' ☆</span></label>').join('')+
      '</div></fieldset><label>Личная заметка<textarea name="note" maxlength="800" placeholder="Как сидит пояс? Что изменилось после стирки?">'+e(entry.notes[r.id])+'</textarea></label>'+
      '<div class="tk-actions"><button class="tk-btn tk-solid" type="submit">Сохранить здесь</button><button class="tk-text" type="button" id="remove-review" '+(rating?'':'hidden')+'>Удалить заметку и оценку</button></div>'+
      '<p role="status" class="tk-small" id="review-status">'+(rating?'Ваша оценка хранится на этом устройстве.':'Видите только вы. Данные сохраняются в браузере.')+'</p>'+
      '<div id="share-rating" '+(rating?'':'hidden')+'><p class="tk-small">Хотите поделиться? На GitHub откроется публичная форма с кодом модели и оценкой. Впишите там отдельный отзыв. Заметка останется здесь. Для публикации нужен аккаунт GitHub.</p><a class="tk-line" href="'+e(rating?core.issue('review',r.id,rating):'#')+'" target="_blank" rel="noopener noreferrer">Написать публичный отзыв ↗</a></div></form></section>';
  }
  function profile(r) {
    const photos=shots(r),films=(data.links[r.id]||[]).map(id=>filmIndex.get(id)).filter(Boolean);
    const name=e(r.model||r.title);
    document.title=r.title+' · Паспорт модели — ТОНКО';
    node.hidden=false;
    const price=r.priceRub?(r.priceFrom?'от ':'')+money(r.priceRub):r.origin==='archive'?'Из архива упаковок':'Без цены';
    const alt=(r.productKind==='колготки'&&[5,10,15,20,30,40,60,80,120,200].includes(r.den))?link(fitURL(r),'Сравнить '+r.den+' DEN в 3D →'):'';
    const official=(publicURL(r.seriesSource)&&r.seriesSource!==r.source?link(r.seriesSource,'Модель у марки ↗'):'')+
      (publicURL(r.source)?link(r.source,(r.sourceName||r.brand)+' ↗'):'');
    const pack=r.packageId?link('packaging.html?pack='+qs(r.packageId),'Упаковка →'):'';
    const outfit=window.TonkoLayer?.normalize(r,src)?link('underwear.html?leg='+qs(r.id)+'#looks','Подобрать бельё →'):'';
    const canBuy=r.priceRub>0&&!r.priceFrom;
    const head=photos.length?'<button class="tk-wall" type="button" aria-label="Рассмотреть фотографию крупно"></button><div class="tk-strip">'+
      (photos.length>1?photos.map((p,i)=>'<button type="button" data-shot="'+i+'" aria-label="Ракурс '+(i+1)+'">'+picture(p.thumb,'')+'</button>').join(''):'')+'</div><figcaption id="tk-credit"></figcaption>':empty('Подтверждённого снимка в архиве пока нет.',r.source,'Посмотреть у источника ↗');
    node.innerHTML='<div class="tk-between tk-breadcrumb">'+link('passport.html','← Все паспорта')+link(relatedURL(r),'Другие модели '+r.brand+' →')+'</div>'+
      '<div class="tk-pair"><figure>'+head+'</figure><div><p class="tk-cap">'+e(r.brand)+' · '+e(r.productKind)+'</p><h1>'+name+'</h1>'+
      '<p class="tk-price">'+e(price)+(r.availability==='out_of_stock'?' · нет в наличии':'')+'</p>'+facts(r)+
      '<p>'+e(prompt(r))+'</p><div class="tk-links">'+outfit+pack+alt+official+'</div>'+
      '<div class="tk-actions">'+saveButton('wishes',r.id,'♡ В список желаний','✓ В списке желаний')+saveButton('brands',r.brand,'Подписаться на марку','✓ Слежу за маркой','tk-text')+'</div><div id="tk-pair-form"></div>'+
      '<div class="tk-links">'+link('#similar','Найти похожие ↓')+link('#review','Оценить ↓')+(films.length?link('#films','Видео · '+films.length+' ↓'):'')+'</div>'+
      '<p class="tk-small">Характеристики приведены по источнику. Для покупки проверьте актуальную цену и размер у продавца. '+(alt?'В 3D показан пример плотности.':'')+'</p></div></div>'+
      (films.length?'<section class="tk-section" id="films"><p class="tk-cap">Смотрим на ТОНКО</p><h2>Обзоры серии</h2><p>Выпуски и цвета у авторов могут отличаться от карточки.</p><div class="tk-grid">'+films.map(videoCard).join('')+'</div></section>':'')+
      '<section class="tk-section" id="similar"><p class="tk-cap">По указанным характеристикам</p><h2>Чем заменить</h2><div class="tk-actions" id="compare-filters">'+
      (r.den?'<label><input type="checkbox" name="den"> Только '+r.den+' DEN</label>':'')+
      (canBuy?'<label><input type="checkbox" name="cheaper"> Дешевле '+money(r.priceRub)+'</label>':'')+
      '</div><div id="same" class="tk-grid"></div><p class="tk-small">Под карточками указаны совпадения. Оттенок, посадку и эффект лучше сверить на фото. Источник цен — «Лоретта».</p></section>'+review(r);
    function select(i) {
      const shot=photos[i], img=$('.tk-wall',node);
      img.innerHTML=picture(shot.src,shot.alt,'',true)+'<span aria-hidden="true">＋</span>';
      img.onclick=()=>open(photos,i,img);
      $$('[data-shot]',node).forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.shot===i)));
      $('#tk-credit').innerHTML=(i+1)+' / '+photos.length+' &nbsp; '+e(shot.alt)+' '+(shot.source?link(shot.source,'Источник ↗'):'');
    }
    if(photos.length)select(r.seriesSource&&r.source!==r.seriesSource?Math.max(0,photos.findIndex(s=>s.source===r.seriesSource)):0);
    $$('[data-shot]',node).forEach(b=>b.onclick=()=>select(+b.dataset.shot));
    window.TonkoPairs.product(byId('tk-pair-form'),r);
    const compare=()=>{
      const results=core.related(r,items,{limit:4,cheaper:!!$('#compare-filters [name=cheaper]:checked'),sameDen:!!$('#compare-filters [name=den]:checked')});
      $('#same').innerHTML=results.map(({item,reasons})=>card(item,'<p class="tk-reason">'+e(reasons.join(' · '))+'</p>')).join('')||empty('С таким набором свойств совпадений нет. Снимите одно из ограничений.','catalog.html','Вернуться в каталог →');
    };
    $('#compare-filters').onchange=compare;compare();
    const form=$('#tk-review'),status=$('#review-status'),share=$('#share-rating'),remove=$('#remove-review');
    form.onchange=ev=>{if(ev.target.name==='stars')share.hidden=true;};
    form.onsubmit=ev=>{
      ev.preventDefault();
      const value=Number(form.elements.stars.value);
      edit(s=>{s.ratings[r.id]=value;s.notes[r.id]=form.elements.note.value.trim();},()=>{
        status.textContent='Сохранено на этом устройстве · '+value+' из 5.';
        remove.hidden=share.hidden=false;
        $('a',share).href=core.issue('review',r.id,value);
      });
    };
    remove.onclick=()=>{if(confirm('Удалить личную оценку и заметку с этого устройства?'))edit(s=>{
      delete s.ratings[r.id];delete s.notes[r.id];
    },()=>{
      $$('[name=stars]',form).forEach(b=>b.checked=false);form.elements.note.value='';
      remove.hidden=share.hidden=true;status.textContent='Запись удалена с устройства.';$('[name=stars]',form).focus();
    });};
    $('#tk-find-title').outerHTML='<h2 id="tk-find-title">Найти другую пару</h2>';
    $('.tk-discovery').classList.add('tk-section');
  }
  if(model)profile(model);
  else if(requested){node.hidden=false;node.innerHTML=empty('Нужной модели больше нет в текущем каталоге. Попробуйте поиск по названию.');}
  if(!model){
    find.elements.search.value=params.get('q')||'';
    for(const key of ['feature','finish'])if([...find.elements[key].options].some(x=>x.value===params.get(key)))find.elements[key].value=params.get(key);
  }
  let limit=model?4:12;
  function show(){
    const {feature,finish,search}=find.elements;
    if(!model&&!requested){
      const url=new URL(location.href);
      for(const [k,v] of [['q',search.value.trim()],['finish',finish.value],['feature',feature.value]]){
        if(v)url.searchParams.set(k,v);else url.searchParams.delete(k);
      }
      if(url.href!==location.href)history.replaceState(null,'',url);
    }
    const matches=core.search(pool,search.value).filter(r=>(!finish.value||finish.value===r.finish) &&
      (!feature.value||({angles:!!r.photos?.length,spec:!!r.composition,pack:!!r.packageId,video:hasFilm(r),men:r.gender==='men'})[feature.value]));
    const visible=matches.slice(0,limit);
    grid.innerHTML=visible.map(r=>card(r,r.photos?.length?'<p class="tk-small">'+shots(r).length+' фото</p>':'')).join('')||empty('Ничего не найдено. Уберите фильтр или часть названия.');
    more.hidden=matches.length<=limit;
    $('#tk-total').textContent='Показано '+visible.length+' из '+matches.length;
  }
  find.oninput=()=>{limit=12;show();};
  find.onsubmit=ev=>{ev.preventDefault();show()};
  find.onreset=()=>requestAnimationFrame(()=>{limit=model?4:12;show();});
  more.onclick=()=>{const n=limit;limit+=12;show();$$('.tk-card a',grid)[n]?.focus({preventScroll:true});};
  show();revealHash();
})();
