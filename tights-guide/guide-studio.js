/* Guide advice is editorial. Photos are examples, never simulated product measurements. */
(() => {
  'use strict';
  const options = {
    occasion:['daily','evening','under','sport'], look:['sheer','opaque','pattern'],
    weather:['inside','mild','cold'], priority:['waist','seams','wear']
  };
  // Photographs illustrate a look or a detail, never a measured DEN value.
  // Each row goes from indoors to warm weather to a cool day.
  const outfits = {
    daily:{
      sheer:['outfit-soft-knit','outfit-street-leather','outfit-lace-lakeside'],
      opaque:['ss-argyle','golden-lady-studio','gabriella-arctic'],
      pattern:['noq-lace','outfit-pattern-walk','adrian-pattern']
    },
    evening:{
      sheer:['outfit-city-heels','cdr-gloss','wolford-5'],
      opaque:['golden-lady-studio','ss-argyle','swedish-rib'],
      pattern:['calzedonia-glitter','swedish-lace','noq-cocoa']
    },
    under:{
      sheer:['wolford-3','cdr-gemini','tummy'],
      opaque:['wolford-leggings-detail','wolford-leggings','gabriella-arctic'],
      pattern:['tezenis','calzedonia-glitter','ss-clara']
    }
  };
  const examples={
    daily:{
      sheer:'С трикотажем и юбкой попробуйте гладкую пару. Если туфли тёмные, сравните их с оттенком колготок у щиколотки.',
      opaque:'Подберите обувь в тон колготкам, чтобы переход у щиколотки был мягче. Согните колено и проверьте просвет.',
      pattern:'Оставьте между обувью и подолом хотя бы один целый мотив. Так легче понять, читается ли рисунок в движении.'
    },
    evening:{
      sheer:'К атласу попробуйте матовую пару. Если хочется блеска, посмотрите на голень при боковом свете и со вспышкой.',
      opaque:'К короткому платью примерьте плотную пару с туфлями того же цвета. Присядьте и проверьте, где виден край усиленного верха.',
      pattern:'К однотонному платью попробуйте выразительный рисунок. Отойдите от зеркала на два шага и оцените весь силуэт.'
    },
    under:{
      sheer:'Для скользящей подкладки попробуйте гладкое полотно без объёмного рисунка. Пройдитесь и посмотрите, свободно ли падает штанина.',
      opaque:'Проверьте, хватает ли места в колене для второго слоя. Для узких брюк сравните гладкую пару и легинсы без объёмных швов.',
      pattern:'К укороченным брюкам подберите мелкий узор. Сядьте и проверьте, какая часть рисунка открывается над обувью.'
    }
  };
  const priorities = {
    waist:['Пояс','Присядьте и наклонитесь. Если пояс скручивается, сравните другую высоту посадки.','conte-waist'],
    seams:['Швы','Встаньте боком к окну в облегающей одежде. Если видна линия шва, сравните плоский шов и бесшовную модель.','wolford-2'],
    wear:['Мысок','Проверьте усиление мыска и внутренние швы обуви. Значение DEN само по себе не защищает от зацепок.','toe']
  };
  function recommend({occasion,look,weather,priority}) {
    if (occasion==='sport') {
      const finish = {
        sheer:'Для лёгкого эффекта ищите сетчатые вставки на голени. Проверьте основное полотно в приседе.',
        opaque:'Проверьте непрозрачность в глубоком приседе при ярком свете.',
        pattern:'Сделайте выпад перед зеркалом. Посмотрите, не искажается ли узор на колене и бедре.'
      };
      const training = {
        inside:'Для зала проверьте свободу движений на двух привычных упражнениях.',
        mild:'Для тёплой улицы сравните длину до щиколотки и укороченную модель.',
        cold:'В прохладу сравните тайтсы с начёсом и гладкой изнанкой после разминки.'
      };
      const [detail,tip] = {
        waist:['Пояс','Поднимите колено и наклонитесь. Пояс должен остаться на месте.'],
        seams:['Швы','Сделайте выпад и проверьте швы на внутренней стороне бедра.'],
        wear:['Зоны трения','Проверьте участки, которые касаются скамьи, коврика или снаряда.']
      }[priority];
      return {title:'Спортивные легинсы',photo:'nike-leggings',intro:finish[look],
        label:{sheer:'Сетка на голени',opaque:'Плотная вязка',pattern:'Рисунок в движении'}[look],
        detail,detailPhoto:'nike-leggings',tips:[training[weather],tip],
        url:'leggings.html',link:'Сравнить спортивные модели →'};
    }
    const title={sheer:'Прозрачная пара',opaque:'Плотная пара',pattern:'Колготки с рисунком'}[look];
    const outside = {
      inside:'Проверьте посадку после нескольких минут в кресле.',
      mild:'На улице сравните прозрачность в тени и на солнце.',
      cold:look==='sheer'?'В прохладу для тепла понадобится дополнительный слой.':'За тепло отвечают также состав и вязка.'
    }[weather];
    const den = {sheer:occasion==='evening' && weather!=='cold'?10:20,opaque:weather==='cold'?80:40,pattern:weather==='cold'?40:20}[look];
    const rationale = {
      10:'10 DEN — отправная точка для едва заметного слоя.',
      20:look==='pattern'?'На тонком фоне лучше виден контраст узора с кожей.':'Начните с 20 DEN для мягкого перехода от кожи к обуви.',
      40:look==='pattern'?'Для прохлады попробуйте узор на более плотном фоне.':'При 40 DEN на сгибе ещё может быть видна кожа.',
      80:'Для более ровного тёмного тона попробуйте 80 DEN.'
    }[den];
    const print = look==='pattern' ? (occasion==='evening'?'star':weather==='cold'?'argyle':'dot') : 'plain';
    const query = new URLSearchParams({kind:'колготки',den});
    if (look==='pattern') query.set('q','фантазия');
    const [detail,tip,detailPhoto]=priorities[priority];
    const outfit=new URLSearchParams({den,print,cut:occasion==='under'?'shorts':occasion==='daily'?'midi':'mini',
      shoe:weather==='cold'?'boots':occasion==='evening'?'pumps':'loafers'});
    return {title,photo:outfits[occasion][look][options.weather.indexOf(weather)],intro:examples[occasion][look],
      detail,detailPhoto,tips:[rationale+' '+outside,tip],den,label:den+' DEN',
      url:'catalog.html?'+query+'#catalog-collection',link:'В каталог · '+den+' DEN →',
      fit:'fitting.html?'+outfit};
  }
  if (typeof module==='object' && module.exports) {module.exports={recommend,options};return;}
  const $ = id => document.getElementById(id);
  const form=$('studio-picker'), seed=$('guide-studio-data');
  if (!seed || !form) return;
  const config=JSON.parse(seed.textContent);
  const node=(tag,text,cls)=>{
    const e=document.createElement(tag);
    if (text) e.textContent=text;
    if (cls) e.className=cls;
    return e;
  };
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const root=$('content');
  const useKeyboard=()=>root.classList.add('studio-keys');
  addEventListener('keydown',useKeyboard,true);
  addEventListener('pointerdown',()=>root.classList.remove('studio-keys'),true);

  // The lens and its image translate in opposite directions at the same speed.
  const motifs=[...root.querySelectorAll('[data-motif]')];
  const lens=root.querySelector('.studio-lens'), tour=$('pattern-tour');
  const positions={dot:[32,8.5],net:[58,8.5],star:[74,8.5]};
  let timer, position=0;
  function showPattern(index){
    position=index;
    const button=motifs[index], key=button.dataset.motif;
    const [x,y]=positions[key];
    lens.style.setProperty('--motif-x',x);
    lens.style.setProperty('--motif-y',y);
    for(const b of motifs)b.setAttribute('aria-pressed',String(b===button));
    $('motif-fit').href='fitting.html?print='+key+'&den=20';
    $('motif-fit').textContent='Примерить '+({dot:'горошек',net:'сетку',star:'звёзды'})[key]+' →';
  }
  function stopTour(){
    clearTimeout(timer); timer=null;
    tour.textContent='▷ Показать узоры';
  }
  function startTour(){
    stopTour();
    if(reduced.matches || document.hidden)return;
    tour.textContent='Ⅱ Остановить';
    let left=motifs.length;
    const next=()=>{
      showPattern((position+1)%motifs.length);
      if (--left) timer=setTimeout(next,1350);
      else stopTour();
    };
    timer=setTimeout(next,950);
  }
  motifs.forEach((b,index)=>b.onclick=()=>{stopTour();showPattern(index);});
  tour.onclick=()=>timer?stopTour():startTour();
  showPattern(0);
  tour.hidden=reduced.matches;
  reduced.addEventListener('change',()=>{stopTour();tour.hidden=reduced.matches;});
  root.querySelector('.studio-cover').addEventListener('focusin',event=>{if(event.target!==tour)stopTour();});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stopTour();});
  if ('IntersectionObserver' in window) {
    let seen=!!location.hash;
    new IntersectionObserver(([entry])=>{
      if(entry.intersectionRatio<.5)stopTour();
      else if(!seen){seen=true;startTour();}
    },{threshold:[0,.5]}).observe(lens.parentElement);
  }

  const state=()=>Object.fromEntries(new FormData(form));
  const safeState=value=>value&&Object.entries(options).every(([k,allowed])=>allowed.includes(value[k]));
  const profile='tonko-guide-profile-v1', status=$('studio-save-status');
  function credit(p,label){
    const a=node('a',label||p.author+' ↗');
    if (p.source==='sources.html#photography') {a.href=p.source;return a;}
    if (!p.source.startsWith('https://')) return node('span',p.author);
    a.href=p.source;a.target='_blank';a.rel='noopener noreferrer';return a;
  }
  function photo(img,key){
    const p=config.photos[key];
    if(!p||img.getAttribute('src')===p.image)return;
    if(!reduced.matches && !root.classList.contains('studio-keys') && img.animate){
      img.getAnimations().filter(a=>a.id==='photo-in').forEach(a=>a.cancel());
      img.animate([{opacity:.65,translate:'0 4px'},{opacity:1,translate:'0 0'}],{id:'photo-in',duration:200,easing:'cubic-bezier(.23,1,.32,1)'});
    }
    img.alt=p.alt;img.width=p.width;img.height=p.height;img.srcset=p.srcset;img.src=p.image;
  }
  const gallery=key=>'lookbook.html#photo-'+key;
  // The guide contains more images than the standalone magnifier. Keep the
  // selection and the reader's scroll position while opening the original.
  const viewer=$('studio-zoom'), viewport=viewer.querySelector('div');
  const magnify=viewer.querySelector('footer button');
  function enlarge(active){
    magnify.setAttribute('aria-pressed',String(active));
    magnify.textContent=active?'Весь снимок':'Крупнее ×2';
    viewport.classList.toggle('is-large',active);
    viewport.scrollLeft=(viewport.scrollWidth-viewport.clientWidth)/2;
    viewport.scrollTop=(viewport.scrollHeight-viewport.clientHeight)/2;
  }
  magnify.onclick=()=>enlarge(!viewport.classList.contains('is-large'));
  viewport.onclick=magnify.onclick;
  viewer.querySelector('header button').onclick=()=>viewer.close();
  viewer.onclick=e=>{if(e.target===viewer)viewer.close();};
  function zoomLink(anchor,key){
    const p=config.photos[key];
    anchor.href=gallery(key);
    anchor.onclick=e=>{
      if(!viewer.showModal||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault();
      const image=node('img');
      image.alt=p.alt;
      image.width=p.width;
      image.height=p.height;
      image.src=p.image;
      viewport.replaceChildren(image);
      $('zoom-caption').textContent=p.alt;
      viewer.querySelector('a').href=p.image;
      viewer.showModal();
      enlarge(false);
    };
  }
  const fit=$('choice-fit');
  function render(changed){
    const answers=state(), choice=recommend(answers), box=$('studio-result');
    const {occasion,look,priority,weather}=answers;
    const sport=occasion==='sport', detail=$('choice-detail'), figure=$('studio-choice-photo');
    const heading=box.querySelector('.portal-eyebrow');
    heading.textContent=sport?choice.label:'Ориентир · '+choice.label;
    box.querySelector('h3').textContent=choice.title;
    $('choice-style').textContent=choice.intro;
    $('choice-weather').textContent=choice.tips[0];
    detail.querySelector('strong').textContent=choice.detail;
    detail.querySelector('span').textContent=choice.tips[1];
    detail.dataset.focus=priority;
    photo(detail.querySelector('img'),choice.detailPhoto);
    detail.querySelector('img').alt='';
    figure.dataset.photo=choice.photo;
    zoomLink(figure.querySelector('a'),choice.photo);
    photo(figure.querySelector('img'),choice.photo);
    const p=config.photos[choice.photo];
    figure.querySelector('figcaption').replaceChildren(node('span','Пример стиля · '),
      credit(p,p.source==='sources.html#photography'?'Подборка ТОНКО':undefined));
    const primary=box.querySelector('.studio-primary');
    primary.href=choice.url;
    primary.textContent=choice.link;

    if(choice.fit){
      fit.href=choice.fit;
      fit.textContent=occasion==='under'?'Примерить с шортами →':'Примерить →';
    }
    // Only offer tools that model the recommended garment.
    fit.hidden=sport;
    $('choice-next').hidden=sport;
    $('choice-lab').textContent='Образец '+choice.label+' в 3D ↓';
    const [topic,label] = look==='pattern'?['patterns','Как сочетать рисунки']:
      priority==='wear'?['product-card','Как читать этикетку']:['construction','Как проверить посадку'];
    $('choice-read').href='read-'+topic+'.html';
    $('choice-read').textContent=label+' →';

    const jump=form.querySelector('.studio-result-jump');
    photo(jump.querySelector('img'),choice.photo);
    photo(jump.querySelector('.jump-detail'),choice.detailPhoto);
    jump.querySelector('.jump-detail').alt='';
    jump.querySelector('img').alt='';
    jump.querySelector('strong').textContent=choice.title+' · '+choice.label.replace(' DEN','\u00a0DEN');
    const setting=key=>form.querySelector('input[name="'+key+'"]:checked + span').textContent;
    jump.querySelector('small').textContent=[setting('occasion'),setting('weather'),setting('priority')].join(' · ');
    const focus={priority:detail,weather:$('choice-weather'),look:$('choice-style'),occasion:heading}[changed];
    if(focus && !reduced.matches && !root.classList.contains('studio-keys') && focus.animate){
      for(const item of [focus,jump.querySelector('span')]){
        item.getAnimations().filter(a=>a.id==='tip-in').forEach(a=>a.cancel());
        item.animate([{opacity:.48,translate:'0 5px'},{opacity:1,translate:'0 0'}],
          {id:'tip-in',duration:240,easing:'ease-out'});
      }
    }
    figure.style.setProperty('--sport-x',{sheer:'5%',opaque:'22%',pattern:'34%'}[look]);
    figure.style.setProperty('--sport-scale',{inside:1,mild:1.12,cold:1.25}[weather]);
  }
  $('choice-lab').addEventListener('click',()=>{
    const answers=state(), {den}=recommend(answers);
    if (!den) return;
    $('lab-den').value=den;
    $('lab-den').dispatchEvent(new Event('input',{bubbles:true}));
    const sample=answers.look==='pattern'?'dot':'plain';
    $('den-lab').querySelector('[data-knit="'+sample+'"]').click();
  });
  try{
    const saved=JSON.parse(localStorage.getItem(profile));
    if(safeState(saved)){
      for(const name of Object.keys(options))form.elements.namedItem(name).value=saved[name];
      status.textContent='Ваш выбор восстановлен. Можно изменить любой ответ.';
    }
  }catch{}
  form.addEventListener('change',e=>{render(e.target.name);status.textContent='Новый выбор пока не сохранён.';});
  form.addEventListener('submit',e=>e.preventDefault());
  $('studio-save').onclick=()=>{
    try{
      localStorage.setItem(profile,JSON.stringify(state()));
      status.textContent='Сохранено в этом браузере.';
    }catch{status.textContent='Браузер не разрешил сохранение. Подбор продолжает работать.';}
  };
  form.addEventListener('reset',()=>{
    try{localStorage.removeItem(profile);status.textContent='Выбор сброшен.';}
    catch{status.textContent='Форма сброшена. Удалить сохранённые ответы не удалось.';}
    requestAnimationFrame(render);
  });
  render();
  const comparisons={
    den:{
      title:'Что надеть под короткую юбку?',
      sides:[
        ['wolford-1','10 DEN','Individual 10','Для мини подойдёт ровный прозрачный верх. Если юбка поднимется, у края подола не покажутся плотные «шортики».'],
        ['tummy','20 DEN','Tummy Control Top 20','Для поддержки в талии попробуйте модель с плотным верхом. Присядьте и проверьте, скрывает ли юбка его край.']
      ],
      note:'На голени обе пары прозрачные. Плотный верх у второй пары — особенность модели. По одной цифре DEN его не предсказать.',
      read:['construction','Как устроены пояс и ластовица']
    },
    surface:{
      title:'Какой блеск подойдёт к платью?',
      sides:[
        ['tummy','Матовые','Tummy Control Top 20','Свет мягко рассеивается. Попробуйте с атласным платьем или лаковой обувью, чтобы оставить главный блик на них.'],
        ['cdr-gloss','С блеском','Eterno Super Lucido','Вдоль голени видна светлая полоса. С матовым платьем такой блик станет акцентом, особенно в движении.']
      ],
      note:'На снимках разный свет и оттенок. Сравнивайте форму блика. Перед выходом повернитесь у окна, затем под лампой.',
      read:['light','Что меняется при боковом свете']
    },
    pattern:{
      title:'Какой узор видно издалека?',
      sides:[
        ['noq-lace','Кружево','NOQ','Мелкие завитки вблизи видны отдельно, издали собираются в общую фактуру. Примерьте с гладкой юбкой и простой обувью.'],
        ['adrian-pattern','Ромбы','Adrian','Крупные диагонали читаются на расстоянии. С бермудами оставьте над обувью место хотя бы для одного целого ромба.']
      ],
      note:'Оцените рисунок стоя и сидя. На сгибе колена линии расходятся, а подол может закрыть часть мотива.',
      read:['patterns','Как выбрать масштаб узора']
    }
  };
  const range=$('photo-boundary'), stage=$('studio-compare-stage'), mode=$('compare-mode');
  function boundary(){
    const v=Number(range.value);
    $('compare-front').style.clipPath='inset(0 '+(100-v)+'% 0 0)';
    $('compare-line').style.transform='translateX('+v+'%)';
    $('photo-boundary-value').value=v+'%';
    range.setAttribute('aria-valuetext',v+'% кадра 10 DEN, '+(100-v)+'% кадра 20 DEN');
  }
  function sideBySide(pair){
    stage.classList.toggle('is-pair',pair);
    mode.textContent=pair?'Наложить снимки':'Показать рядом';
    $('photo-control').hidden=$('compare-reset').hidden=pair;
    range.value=50;
    boundary();
  }
  function compare(key){
    const c=comparisons[key];
    if(!c)return;
    stage.dataset.pair=key;
    // Only this pair shares a pose and framing suitable for a wipe.
    mode.hidden=key!=='den';
    sideBySide(true);
    $('compare-title').textContent=c.title;
    $('compare-note').textContent=c.note;
    $('compare-verdict').replaceChildren();
    $('compare-credits').replaceChildren();
    c.sides.forEach(([id,label,model,tip],index)=>{
      const p=config.photos[id],zoom=$('compare-zoom').children[index];
      photo(stage.querySelectorAll('img')[index],id);
      zoomLink(zoom,id);
      stage.querySelectorAll('img')[index].parentElement.onclick=()=>{
        if (stage.classList.contains('is-pair')) zoom.click();
      };
      zoom.textContent=label+' ＋';
      zoom.setAttribute('aria-label','Увеличить фото · '+label+' · '+model);
      const verdict=node('p');
      verdict.append(node('strong',label),node('span',tip));
      $('compare-verdict').append(verdict);
      $('compare-credits').append(credit(p,model+' ↗'));
    });
    root.querySelectorAll('[data-compare]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.compare===key)));
    $('compare-read').href='read-'+c.read[0]+'.html';
    $('compare-read').textContent=c.read[1]+' →';
  }
  root.querySelectorAll('[data-compare]').forEach(b=>b.onclick=()=>compare(b.dataset.compare));
  range.oninput=boundary;
  $('compare-reset').onclick=()=>{range.value=50;boundary();};
  mode.onclick=()=>sideBySide(!stage.classList.contains('is-pair'));
  compare('den');
  function drag(event){
    const rect=stage.getBoundingClientRect();
    range.value=Math.round((event.clientX-rect.left)/rect.width*100);
    boundary();
  }
  stage.onpointerdown=event=>{
    if(!event.isPrimary||event.button!==0||stage.classList.contains('is-pair'))return;
    stage.setPointerCapture(event.pointerId);drag(event);
  };
  stage.onpointermove=event=>{if(stage.hasPointerCapture(event.pointerId))drag(event);};

  // The optional demonstration uses the same sample and scale as manual adjustment.
  const stretch=$('lab-stretch'), demo=$('stretch-demo');
  const comparison=root.querySelector('.den-comparison');
  let motion;
  function stopStretch(){
    if(motion){
      motion.cancel();
      $('den-lab').dispatchEvent(new CustomEvent('tonko-stretch'));
    }
    motion=null;
    comparison.classList.remove('is-stretching');
    demo.textContent=reduced.matches || !Element.prototype.animate?(stretch.value==='150'?'Снять растяжение':'Растянуть до 1,5×'):'Показать растяжение';
  }
  demo.onclick=()=>{
    if(motion){stopStretch();return;}
    if(reduced.matches || !Element.prototype.animate){
      stretch.value=stretch.value==='150'?100:150;
      stretch.dispatchEvent(new Event('input',{bubbles:true}));return;
    }
    const sample=comparison.querySelector('.variable i');
    const opacity=Number(sample.parentElement.style.getPropertyValue('--fabric-opacity'));
    const start=Number(stretch.value)/100, end=start>=1.25?1:1.5;
    const frame=s=>({opacity:Math.min(.93,opacity*start/s),transform:'scale('+s+')'});
    comparison.classList.add('is-stretching');
    demo.textContent='Остановить показ';
    motion=sample.animate([frame(start),frame(end),frame(start)],{duration:2700,easing:'cubic-bezier(.45,0,.55,1)'});
    motion.onfinish=stopStretch;
    $('den-lab').dispatchEvent(new CustomEvent('tonko-stretch',{detail:{animation:motion,end}}));
  };
  root.querySelector('.den-controls').addEventListener('input',stopStretch);
  root.querySelectorAll('[data-den]').forEach(b=>b.addEventListener('click',stopStretch));
  reduced.addEventListener('change',stopStretch);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stopStretch();});
  if('IntersectionObserver' in window)new IntersectionObserver(([entry])=>{
    if(!entry.isIntersecting)stopStretch();
  }).observe(comparison);
  stopStretch();

  const map=root.querySelector('.studio-map');
  const parts={waist:[50,7],seam:[50,16],gusset:[50,25],toe:[44,93],leg:[57,56]};
  function mark(key){
    const [x,y]=parts[key];
    map.style.setProperty('--x',x);
    map.style.setProperty('--y',y);
  }
  root.querySelectorAll('[data-part]').forEach(b=>b.addEventListener('click',()=>mark(b.dataset.part)));
  mark('waist');
  const clips=[...root.querySelectorAll('.studio-clip')];
  const pauseAll=except=>clips.forEach(c=>{const v=c.querySelector('video');if(v!==except)v.pause();});
  for(const clip of clips){const video=clip.querySelector('video'),start=clip.querySelector('.studio-video-start'),loop=clip.querySelector('[data-loop]'),status=clip.querySelector('.studio-video-status');
    loop.checked=!reduced.matches;video.loop=loop.checked;video.muted=true;video.controls=false;
    loop.addEventListener('change',()=>{video.loop=loop.checked;status.textContent=loop.checked?'Повтор включён. Остановить можно в плеере.':'Ролик остановится после одного просмотра.';});
    start.addEventListener('click',async()=>{try{pauseAll(video);if(!video.src)video.src=video.dataset.stream;else if(video.error)video.load();await video.play();video.controls=true;start.hidden=true;status.textContent=video.loop?'Видеопетля воспроизводится без звука.':'Видео воспроизводится без звука.';}catch{start.hidden=false;start.textContent='↻ Повторить запуск';status.textContent='Видео пока не загрузилось. Повторите запуск; фотография доступна.';}});
    video.addEventListener('play',()=>{pauseAll(video);status.textContent=video.loop?'Видеопетля воспроизводится без звука.':'Видео воспроизводится без звука.';});
    video.addEventListener('pause',()=>{if(video.currentTime>0&&!video.error)status.textContent=video.ended?'Ролик завершён. Можно посмотреть ещё раз.':'Пауза. Продолжить можно в плеере.';});
    video.addEventListener('ended',()=>{status.textContent='Ролик завершён. Можно посмотреть ещё раз.';start.textContent='↻ Посмотреть ещё раз';start.hidden=false;});
    video.addEventListener('error',()=>{video.controls=false;start.hidden=false;start.textContent='↻ Повторить запуск';status.textContent='Источник видео сейчас недоступен. Попробуйте позже.';});
    if('IntersectionObserver' in window)new IntersectionObserver(entries=>{if(!entries[0].isIntersecting)video.pause();},{threshold:0}).observe(video);
  }
  document.addEventListener('visibilitychange',()=>{if(document.hidden)pauseAll();});
  reduced.addEventListener('change',()=>{if(reduced.matches){pauseAll();clips.forEach(c=>{c.querySelector('video').loop=false;c.querySelector('[data-loop]').checked=false;});}});
  window.TonkoGuide={recommend};
})();
