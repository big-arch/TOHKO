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
      sheer:['t48_6','t46_5','sw8_1'],
      opaque:['t49_2','l50_3','sn108_2'],
      pattern:['l39_0','t11_6','sw7_1']
    },
    evening:{
      sheer:['wolford-5','l34_3','t23_1'],
      opaque:['sw27_0','l50_0','sn38_0'],
      pattern:['sw14_0','sw45_0','sw9_1']
    },
    under:{
      sheer:['wolford-3','t5_5','t31_6'],
      opaque:['l50_5','t49_6','sw0_1'],
      pattern:['l20_3','t17_3','sh1_5']
    },
    sport:{
      sheer:['gym-wea27_0','gym-wea26_1','gym-sna175_0'],
      opaque:['gym-wea89_0','sn66_3','k47_0'],
      pattern:['m0_0','m18_0','gym-wea90_0']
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
    waist:['Пояс','Присядьте и наклонитесь. Если пояс скручивается, сравните другую высоту посадки.','l80_0'],
    seams:['Швы','Встаньте боком к окну в облегающей одежде. Если видна линия шва, сравните плоский шов и бесшовную модель.','wolford-2'],
    wear:['Мысок','Проверьте усиление мыска и внутренние швы обуви. Значение DEN само по себе не защищает от зацепок.','t37_5']
  };
  function recommend({occasion,look,weather,priority}) {
    if (occasion==='sport') {
      const finish = {
        sheer:'Для лёгкого комплекта примерьте тонкие тайтсы. Обязательно проверьте, насколько ткань просвечивает в приседе.',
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
      return {title:'Спортивные легинсы',photo:outfits.sport[look][options.weather.indexOf(weather)],intro:finish[look],
        label:{sheer:'Лёгкая ткань',opaque:'Плотная вязка',pattern:'Рисунок в движении'}[look],
        detail,detailPhoto:{waist:'gym-wea89_3',seams:'m18_1',wear:'k102_2'}[priority],tips:[training[weather],tip],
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
  const gallery=key=>config.photos[key].image;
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
  const switcher=$('choice-switch');
  // An angle always belongs to the same catalogue item. Some products have a
  // single photo, in which case the control stays hidden.
  const productPhotos=new Map();
  for(const [key,p] of Object.entries(config.photos)){
    if(!p.product)continue;
    if(!productPhotos.has(p.product))productPhotos.set(p.product,[]);
    productPhotos.get(p.product).push(key);
  }
  const onPhoto=p=>p.author+(p.den?' · '+p.den+' DEN':'');
  let angles=[], index=0;
  function showFull() {
    const p=config.photos[angles[index]], image=node('img');
    image.alt=p.alt;
    image.width=p.width;
    image.height=p.height;
    image.src=p.image;
    viewport.replaceChildren(image);
    $('zoom-caption').textContent=p.product?p.alt+' · '+onPhoto(p):p.alt;
    viewer.querySelector('a').href=p.image;
    switcher.hidden=angles.length<2;
    switcher.textContent=index?'Первый ракурс':'Другой ракурс';
    if (!viewer.open) viewer.showModal();
    enlarge(false);
  }
  switcher.onclick=()=>{index=1-index;showFull();};
  viewer.addEventListener('keydown',e=>{
    if(angles.length===2&&!viewport.classList.contains('is-large')&&['ArrowLeft','ArrowRight'].includes(e.key)){
      e.preventDefault();switcher.click();
    }
  });
  function zoomLink(anchor,key){
    anchor.href=gallery(key);
    anchor.onclick=e=>{
      if (!viewer.showModal||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault();
      const alternates=productPhotos.get(config.photos[key].product)||[];
      angles=anchor.dataset.angles?anchor.dataset.angles.split(' '):[key,...alternates.filter(k=>k!==key)].slice(0,2);
      index=Math.max(0,angles.indexOf(key));
      showFull();
    };
  }
  const fit=$('choice-fit');
  function render(changed){
    const answers=state(), choice=recommend(answers), box=$('studio-result');
    const {occasion,look,priority,weather}=answers;
    const sport=occasion==='sport', detail=$('choice-detail'), figure=$('studio-choice-photo');
    const heading=box.querySelector('.portal-eyebrow');
    for(const [key,label] of Object.entries(sport
        ? {sheer:'Лёгкая ткань',opaque:'Плотная ткань',pattern:'Рисунок'}
        : {sheer:'Прозрачность',opaque:'Плотная фактура',pattern:'Рисунок'})){
      form.querySelector('input[name="look"][value="'+key+'"] + span').textContent=label;
    }
    heading.textContent=sport?choice.label:'Ориентир · '+choice.label;
    box.querySelector('h3').textContent=choice.title;
    $('choice-style').textContent=choice.intro;
    $('choice-weather').textContent=choice.tips[0];
    const detailPhoto=config.photos[choice.detailPhoto];
    detail.querySelector('strong').textContent=choice.detail+' · '+detailPhoto.author;
    detail.querySelector('a').setAttribute('aria-label','Увеличить деталь · '+detailPhoto.alt);
    detail.querySelector('p span').textContent=choice.tips[1];
    zoomLink(detail.querySelector('a'),choice.detailPhoto);
    detail.dataset.focus=priority;
    photo(detail.querySelector('img'),choice.detailPhoto);
    detail.querySelector('img').alt='';
    figure.dataset.photo=choice.photo;
    zoomLink(figure.querySelector('a'),choice.photo);
    photo(figure.querySelector('img'),choice.photo);
    const p=config.photos[choice.photo];
    const modelLink=p.product?node('a','На фото · '+onPhoto(p)+' →'):credit(p,'На фото · '+onPhoto(p)+' ↗');
    if(p.product){
      modelLink.href='catalog.html?product='+encodeURIComponent(p.product);
      modelLink.title=p.author+' '+p.model;
      modelLink.setAttribute('aria-label','В каталоге · '+p.model+' · '+onPhoto(p));
    }
    figure.querySelector('figcaption').replaceChildren(modelLink);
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
    $('choice-sim').textContent='Примерить '+choice.label+' в 3D ↑';
    $('choice-lab').textContent='К образцам ткани ↓';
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
    const also=$('choice-also');
    const suggestions={
      daily:{
        sheer:['t5_1','t43_7','t31_6'],opaque:['l50_5','t10_3','sw0_0'],pattern:['sw6_3','sh2_5','sw45_0']
      },
      evening:{
        sheer:['t23_1','l34_0','sw27_3'],opaque:['l50_3','t49_6','sw0_0'],pattern:['t11_4','l20_1','l39_1']
      },
      under:{
        sheer:['n3_7','n11_3','t48_3'],opaque:['sw7_0','n4_4','t10_3'],pattern:['t37_5','sw6_1','t11_4']
      },
      sport:{
        sheer:['gym-wea26_0','gym-sna179_7','gym-sna182_5'],opaque:['gym-sna179_5','gym-wea26_2','k102_4'],pattern:['m0_2','m21_2','gym-wea90_1']
      }
    }[occasion][look];
    if(also.dataset.group!==occasion+look){
      also.dataset.group=occasion+look;
      also.querySelector('div').replaceChildren(...suggestions.map(key=>{
        const link=node('a'),pane=node('div',null,'choice-shot'),image=node('img'),p=config.photos[key];
        image.loading='lazy';image.decoding='async';image.sizes='(max-width: 760px) 31vw, 28vw';
        photo(image,key);image.alt='';
        pane.append(image,node('span','＋'));link.append(pane,node('p',p.alt));
        zoomLink(link,key);
        return link;
      }));
      also.hidden=false;
    }
    const focus={priority:detail,weather:$('choice-weather'),look:$('choice-style'),occasion:heading}[changed];
    if(focus && !reduced.matches && !root.classList.contains('studio-keys') && focus.animate){
      for(const item of [focus,jump.querySelector('span')]){
        item.getAnimations().filter(a=>a.id==='tip-in').forEach(a=>a.cancel());
        item.animate([{opacity:.48,translate:'0 5px'},{opacity:1,translate:'0 0'}],
          {id:'tip-in',duration:240,easing:'ease-out'});
      }
    }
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
      title:'Сколько видно кожи в чёрных колготках?',
      sides:[
        ['t48_3','20 DEN','Threads Sheer','Кожа заметна по всей длине. Для лёгкого перехода к чёрным туфлям начните с этой пары.'],
        ['t49_6','60 DEN','Threads Opaque','Оттенок выглядит ровнее. Попробуйте плотную пару, если хотите связать тёмный подол и обувь.']
      ],
      note:'Согните колено перед зеркалом. Если на сгибе светлее, чем хотелось, попробуйте более плотную вязку.',
      read:['light','Как освещение меняет цвет']
    },
    hem:{
      title:'Будет ли виден плотный верх под мини?',
      sides:[
        ['wolford-1','10 DEN','Wolford Individual','У этой модели тонкий верх. Если подол поднимется, на бедре не появится контрастная поперечная линия.'],
        ['sw54_2','20 DEN','Swedish Stockings Tuva','У Tuva заметен переход от плотной верхней части к прозрачной. Проверьте, где край окажется, когда вы сядете.']
      ],
      note:'Плотность верха зависит от конструкции модели. Измерьте расстояние от талии до края усиления и сравните с длиной юбки.',
      read:['construction','Как устроены пояс и ластовица']
    },
    surface:{
      title:'Какой блеск подойдёт к платью?',
      sides:[
        ['sh26_2','Мягкий свет','Sheertex Classic','Ткань мягко рассеивает свет. Сочетайте такую поверхность с атласным платьем, если хотите оставить блик на платье.'],
        ['l34_2','Глянец','Les Belles Semi Gloss','На голени видна светлая полоса. Попробуйте такую пару с матовым платьем или шерстяными шортами.']
      ],
      note:'На снимках разное освещение. Сравнивайте форму блика. Перед выходом повернитесь у окна, затем под лампой.',
      read:['light','Что меняется при боковом свете']
    },
    pattern:{
      title:'Какой узор оставить над обувью?',
      sides:[
        ['t17_3','Горошек','Threads Polka Dot','Небольшие точки видны даже в узкой полоске между брюками и лоферами. Повторите их масштаб в украшениях.'],
        ['t11_4','Цветы','Threads Floral Fishnet','Крупному мотиву нужно больше места. Примерьте с однотонной юбкой и обувью без заметных деталей.']
      ],
      note:'Оцените рисунок стоя и сидя. На сгибе колена линии расходятся, а подол может закрыть часть мотива.',
      read:['patterns','Как выбрать масштаб узора']
    },
    tone:{
      title:'Как цвет меняет впечатление от одной модели?',
      sides:[
        ['b7_2','Нейтральный','Better Tights','Спокойный оттенок почти сливается с кожей. Посмотрите на переход цвета от колена к лодыжке.'],
        ['b7_0','Ягодный','Better Tights','При той же плотности цвет сразу заметен. Для сдержанного сочетания попробуйте графитовую юбку и винные туфли.']
      ],
      note:'В обеих парах 15 DEN. Нажмите «Наложить снимки» и передвигайте границу, чтобы увидеть разницу в цвете.',
      read:['light','Как проверить тон при разном свете']
    },
    men:{
      title:'Какой край будет виден над кроссовками?',
      sides:[
        ['n3_7','С носком','NYLO 10D','Тонкое полотно переходит в более плотную стопу. Присядьте и проверьте, где проходит линия перехода над обувью.'],
        ['n4_4','Плотные','NYLO 120D','Тёмная пара даёт сплошной силуэт. Проверьте, хватает ли длины, когда вы садитесь и поднимаете бедро.']
      ],
      note:'Начните с длины шорт. С бермудами видна в основном голень, с короткими шортами важна и конструкция верха колготок.',
      read:['construction','Как проверить швы и посадку']
    }
  };
  const range=$('photo-boundary'), stage=$('studio-compare-stage'), mode=$('compare-mode');
  function boundary(){
    const v=Number(range.value);
    $('compare-front').style.clipPath='inset(0 '+(100-v)+'% 0 0)';
    $('compare-line').style.transform='translateX('+v+'%)';
    $('photo-boundary-value').value=v+'%';
    range.setAttribute('aria-valuetext',v+'% нейтрального оттенка, '+(100-v)+'% ягодного');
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
    // The two colours of Better Tights share a sufficiently similar framing.
    mode.hidden=key!=='tone';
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
    const focus={waist:'l80_0',seam:'sh1_2',gusset:'wolford-2',toe:'t10_5',leg:'n11_3'}[key];
    const anchor=$('choice-inspect');
    photo(anchor.querySelector('img'),focus);
    zoomLink(anchor,focus);
    anchor.dataset.choiceShot=focus;
  }
  root.querySelectorAll('[data-part]').forEach(b=>b.addEventListener('click',()=>mark(b.dataset.part)));
  mark('waist');
  window.TonkoGuide={recommend,photo,zoomLink};
})();
