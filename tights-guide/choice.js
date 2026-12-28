/* Photography and the opt-in YouTube player on guide.html. */
(() => {
  'use strict';
  const one = (s, root=document) => root.querySelector(s);
  const all = (s, root=document) => Array.from(root.querySelectorAll(s));
  const api = window.TonkoGuide, library = one('#examples');
  if (!library || !api) return;
  const {photos,covers}=JSON.parse(one('#guide-studio-data').textContent);
  const {photo,zoomLink}=api;
  const params = new URL(location.href).searchParams;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const touch = () => document.documentElement.clientWidth < 761;

  // All arrows refer to a second view of the same garment.
  function swap(anchor,key) {
    if (!Object.hasOwn(photos,key)) return;
    photo(one('img',anchor),key);
    anchor.dataset.choiceShot=key;
    anchor.setAttribute('aria-label','Увеличить · '+photos[key].alt);
    zoomLink(anchor,key);
  }
  const hero=one('.choice-diptych'), controls=one('.choice-arrows',hero);
  let coverIndex=0;
  function setCover(n) {
    coverIndex=(n+covers.length)%covers.length;
    const [a,b,caption]=covers[coverIndex];
    all('[data-choice-shot]',hero).forEach((anchor,i)=>{
      anchor.dataset.angles=a+' '+b;
      swap(anchor,i?b:a);
    });
    const link=one('figcaption a',hero);
    link.href='catalog.html?product='+encodeURIComponent(photos[a].product);
    link.textContent=photos[a].author+' · '+caption+' →';
    one('span',controls).textContent=String(coverIndex+1).padStart(2,'0')+' / '+String(covers.length).padStart(2,'0');
  }
  controls.hidden=false;
  all('[data-step]',controls).forEach(b=>b.onclick=()=>setCover(coverIndex+Number(b.dataset.step)));
  setCover(0);

  const topics=all('[data-story]',library), angles=all('[data-angle]',library);
  const panels=all('[data-panel]',library);
  let group=0, angle=params.get('view')==='second'?1:0;
  const next=one('.choice-next');
  function update(write=true) {
    const topic=topics[group].dataset.story;
    topics.forEach((el,i)=>el.setAttribute('aria-pressed',String(group===i)));
    angles.forEach((el,i)=>el.setAttribute('aria-pressed',String(angle===i)));
    panels.forEach((p,i)=>{p.hidden=i!==group;});
    all('[data-angles]',panels[group]).forEach(el=>swap(el,el.dataset.angles.split(' ')[angle]));
    next.textContent='Дальше · '+topics[(group+1)%topics.length].textContent+' →';
    if(write){
      const url=new URL(location.href);
      url.searchParams.set('photos',topic);
      if(angle)url.searchParams.set('view','second');else url.searchParams.delete('view');
      url.hash='examples';
      history.replaceState(history.state,'',url);
    }
  }
  all('.choice-chips,.choice-view,.choice-tail',library).forEach(el=>el.hidden=false);
  function readLocation(){
    const url=new URL(location.href), hash=url.hash.slice(1);
    const requested=hash.startsWith('examples-')?hash.slice(9):url.searchParams.get('photos');
    group=Math.max(0,topics.findIndex(b=>b.dataset.story===requested));
    angle=url.searchParams.get('view')==='second'?1:0;
    update(false);
  }
  readLocation();
  window.addEventListener('popstate',readLocation);
  topics.forEach((t,i)=>t.onclick=()=>{group=i;update();});
  angles.forEach((b,i)=>b.onclick=()=>{angle=i;update();});
  next.onclick=()=>{
    group=(group+1)%topics.length;update();
    topics[group].focus({preventScroll:true});
    library.scrollIntoView({behavior:reduce.matches?'instant':'smooth',block:'start'});
  };
  // Only a deliberate click can create a connection to the YouTube embed.
  const queue=all('.choice-film'), screen=one('#choice-screen');
  const play=one('.choice-play',screen), info=one('.choice-film-info'), close=one('button',info);
  const languages={ru:'На русском',en:'На английском',none:'Без речи',original:'Язык оригинала'};
  const notes=all('[data-film-note]',one('#motion-room'));
  let selected=0;
  function select(i){
    selected=i;
    const link=queue[selected], thumb=one('img',link);
    screen.replaceChildren(play);close.hidden=true;
    play.href=link.href;
    for(const article of notes){
      article.hidden=article.dataset.filmNote!==link.dataset.film;
      if(article.hidden) article.open=false;
    }
    const poster=one('img',play);
    poster.src=thumb.src;poster.width=thumb.width;poster.height=thumb.height;
    const name=one('strong',link).textContent;
    play.setAttribute('aria-label','Смотреть на сайте · '+name);
    one('h3',info).textContent=name.replace(/(\d+) DEN/g,'$1\u00A0DEN');
    one('.choice-by',info).textContent=link.dataset.by+' · '+languages[link.dataset.lang]+' · YouTube';
    one('.choice-note',info).textContent=link.dataset.advice;
    queue.forEach((row,index)=>{
      if(index===i)row.setAttribute('aria-current','true');else row.removeAttribute('aria-current');
    });
  }
  function start(){
    const video=queue[selected].dataset.film;
    if(!/^[\w-]{11}$/.test(video))return;
    const frame=document.createElement('iframe');
    frame.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';
    frame.title=one('h3',info).textContent+' · YouTube';
    frame.referrerPolicy='strict-origin-when-cross-origin';
    frame.allowFullscreen=true;
    frame.src='https://www.youtube.com/embed/'+video+'?playsinline=1&autoplay=1&rel=0';
    screen.replaceChildren(frame);close.hidden=false;
    frame.focus({preventScroll:true});
    const bounds=screen.getBoundingClientRect();
    if(touch()||bounds.top<90||bounds.bottom>innerHeight)screen.scrollIntoView({block:'center',behavior:'instant'});
  }
  const go=(e,i)=>{
    if (e.ctrlKey||e.metaKey||e.shiftKey||e.altKey) return;
    e.preventDefault();select(i);start();
    const u=new URL(location.href);u.searchParams.set('film',queue[i].dataset.film);u.hash='motion-room';history.replaceState(history.state,'',u);
  };
  queue.forEach((link,i)=>{
    link.setAttribute('aria-label','Смотреть на сайте · '+one('strong',link).textContent);
    link.addEventListener('click',e=>go(e,i));
  });
  play.addEventListener('click',e=>go(e,selected));
  close.onclick=()=>{select(selected);play.focus({preventScroll:true});};
  window.addEventListener('pagehide',()=>{if(!close.hidden)select(selected);});
  select(Math.max(0,queue.findIndex(el=>el.dataset.film===params.get('film'))));
})();