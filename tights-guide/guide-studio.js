/* Guide advice is editorial. Photos are examples, never simulated product measurements. */
(() => {
  'use strict';
  const options = {
    occasion:['daily','evening','under','sport'], look:['sheer','opaque','pattern'],
    weather:['inside','mild','cold'], priority:['waist','seams','wear']
  };
  const priorities = {
    waist:'Присядьте и наклонитесь. Если пояс скручивается, сравните другую высоту посадки.',
    seams:'Наденьте свою обувь и одежду. Проверьте, где проходит шов и не давит ли он.',
    wear:'Проверьте усиление мыска и внутренние швы обуви. Большее число DEN само по себе не защищает от зацепок.'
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
        cold:'Для прохлады сравните тайтсы с начёсом и гладкой изнанкой. Важно, как вы ощущаете их после разминки.'
      };
      return {title:'Спортивные легинсы или тайтсы',photo:'nike-leggings',intro:training[weather],
        tips:[finish[look],{waist:'Поднимите колено и наклонитесь. Пояс должен остаться на месте.',
          seams:'Проверьте швы на внутренней стороне бедра в движении.',
          wear:'Посмотрите, где ткань касается скамьи, коврика или снаряда. Проверьте плотность этих участков.'}[priority]],
        url:'leggings.html',link:'Сравнить спортивные модели →'};
    }
    const style = {
      sheer:{title:'Прозрачная пара',photo:'wolford-1',tip:'Сравните оттенок на голени и на согнутом колене при дневном свете.'},
      opaque:{title:'Плотная пара',photo:'swedish-rib',tip:'Согните колено. Проверьте, насколько равномерно полотно закрывает кожу на сгибе.'},
      pattern:{title:'Колготки с рисунком',photo:'campaign-red',tip:'Проверьте, где узор встречается с краем одежды и верхом обуви.'}
    }[look];
    const intro = {
      daily:'Пройдитесь и присядьте в привычной обуви. Проверьте, не сползает ли пара.',
      evening:'Посмотрите на пару в вечернем свете. Блики могут изменить вид даже гладкой поверхности.',
      under:'Сядьте в брюках. Проверьте, не цепляются ли ткани друг за друга и не мешают ли два пояса.'
    }[occasion];
    const outside = {
      inside:'В помещении оцените комфорт после нескольких минут в полном образе.',
      mild:'Для тёплой улицы сравните ощущения на солнце и в тени.',
      cold:look==='sheer'?'Для прохлады добавьте тёплый слой или сравните с плотной парой. Прозрачные колготки не гарантируют тепла.':'В прохладу проверьте состав и вязку. По числу DEN нельзя определить, насколько вам будет тепло.'
    }[weather];
    const den = {sheer:occasion==='evening' && weather!=='cold'?10:20,opaque:weather==='cold'?80:40,pattern:weather==='cold'?40:20}[look];
    const print = look==='pattern' ? (occasion==='evening'?'star':'dot') : 'plain';
    const query = new URLSearchParams({kind:'колготки',den});
    if (look==='pattern') query.set('q','фантазия');
    return {title:style.title, photo:occasion==='under' && look==='sheer'?'style-nylo-white-shirt':style.photo, intro, tips:[style.tip,outside,priorities[priority]],den,
      url:'catalog.html?'+query+'#catalog-collection',link:'В каталог · '+den+' DEN →',
      fit:'fitting.html?den='+den+'&print='+print};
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
  function link(text,url,cls){
    const a=node('a',text,cls);a.href=url;return a;
  }
  function render(){
    const choice=recommend(state()),box=$('studio-result'),list=node('ul');
    choice.tips.forEach(t=>list.append(node('li',t)));
    const hint=choice.den?'Начните с '+choice.den+' DEN':'Для тренировки';
    box.replaceChildren(node('p',hint,'portal-eyebrow'),node('h3',choice.title),node('p',choice.intro),list,
      link(choice.link,choice.url,'studio-primary'));
    if(choice.fit)box.append(link('В примерочную →',choice.fit));
    form.querySelector('.studio-result-jump').textContent=(choice.den?choice.title+' · '+choice.den+' DEN':'Спортивные легинсы')+' ↓';
    const figure=$('studio-choice-photo');
    photo(figure.querySelector('img'),choice.photo);
    figure.querySelector('figcaption').replaceChildren(node('span','Пример фактуры · '),credit(config.photos[choice.photo]));
  }
  try{
    const saved=JSON.parse(localStorage.getItem(profile));
    if(safeState(saved)){
      for(const name of Object.keys(options))form.elements.namedItem(name).value=saved[name];
      status.textContent='Ваш выбор восстановлен. Можно изменить любой ответ.';
    }
  }catch{}
  form.addEventListener('change',()=>{render();status.textContent='Новый выбор пока не сохранён.';});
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
    surface:{front:'wolford-3',back:'cdr-gloss',title:'Как полотно ловит свет',note:'Слева — фактура Wolford Individual 10, справа — блеск в съёмке Cecilia de Rafael. Рассмотрите блики и участки натяжения. Различается и освещение: это примеры, а не лабораторное сравнение.',labels:['Фактура · Wolford','Блеск · Cecilia de Rafael']},
    den:{front:'wolford-1',back:'tummy',title:'10 и 20 DEN на реальных моделях',note:'Слева — Wolford Individual 10, справа — Tummy Control Top 20. У второй модели другая верхняя часть. Сравнивайте прозрачность и конструкцию отдельно: эффект нельзя объяснить только числом DEN.',labels:['10 DEN · Individual 10','20 DEN · Tummy Control Top']},
    pattern:{front:'noq-lace',back:'ss-argyle',title:'Разный ритм рисунка',note:'Кружево NOQ и геометрия Swedish Stockings по-разному распределяют акценты. Сравните масштаб рисунков и посмотрите, где линии расходятся на сгибе.',labels:['Кружево · NOQ','Ромбы · Swedish Stockings']}
  };
  const range=$('photo-boundary'), stage=$('studio-compare-stage'), mode=$('compare-mode');
  function boundary(){
    const v=Number(range.value);
    $('compare-front').style.clipPath='inset(0 '+(100-v)+'% 0 0)';
    $('compare-line').style.transform='translateX('+v+'%)';
    $('photo-boundary-value').value=v+'%';
    range.setAttribute('aria-valuetext',v+'% левой фотографии');
  }
  function compare(key){
    const c=comparisons[key];
    if(!c)return;
    stage.dataset.pair=key;
    photo($('compare-front').querySelector('img'),c.front);
    photo($('compare-back'),c.back);
    $('compare-title').textContent=c.title;
    $('compare-note').textContent=c.note;
    $('compare-credits').replaceChildren(credit(config.photos[c.front],c.labels[0]+' ↗'),credit(config.photos[c.back],c.labels[1]+' ↗'));
    root.querySelectorAll('[data-compare]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.compare===key)));
    root.querySelector('.studio-compare-copy>a').href='textures.html?photo='+c.front;
    range.value=50;boundary();
  }
  root.querySelectorAll('[data-compare]').forEach(b=>b.onclick=()=>compare(b.dataset.compare));
  range.oninput=boundary;
  $('compare-reset').onclick=()=>{range.value=50;boundary();};
  mode.onclick=()=>{
    const pair=stage.classList.toggle('is-pair');
    mode.setAttribute('aria-pressed',String(pair));
    mode.textContent=pair?'Вернуть ползунок':'Рядом';
    $('photo-control').hidden=$('compare-reset').hidden=pair;
  };
  compare('surface');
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
