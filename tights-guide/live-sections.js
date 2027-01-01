(() => {
  'use strict';
  const seed=document.getElementById('live-seed');if(!seed)return;
  let current,pending,download,checking=false,request=0;
  const node=(tag,text,cls)=>{const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;return e;};
  const safeUrl=value=>{try{const u=new URL(value,location.href);return u.protocol==='https:'||(u.origin===location.origin&&u.protocol==='http:');}catch{return false;}};
  const validate=(data,embedded=false)=>{if(data?.version!==1||!Array.isArray(data.items)||!Array.isArray(data.photos))throw Error('invalid data');data.items=data.items.filter(i=>typeof i.title==='string'&&typeof i.id==='string'&&safeUrl(i.url)&&i.url.startsWith('news.html#story-')&&i.ready&&((embedded&&data.preview&&!i.article)||(i.article?.summary&&Array.isArray(i.article.sections)&&i.article.sections.length)));return data;};
  try{current=validate(JSON.parse(seed.textContent),true);}catch{return;}
  const dateFormat=new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',year:'numeric'});
  const reviewFormat=new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',year:'numeric',timeZone:'Europe/Moscow'});
  const articleTime=value=>window.TonkoPublication?.timestamp?window.TonkoPublication.timestamp(value):(Number.isFinite(Date.parse(value))?Date.parse(value):null);
  const editionTime=item=>articleTime(item.reviewedAt)??articleTime(item.publishedAt)??-Infinity;
  const checkFormat=new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Moscow'});
  const topic=document.querySelector('[data-live-feed]')?.dataset.liveFeed;
  const subject=(item,name)=>Array.isArray(item.topics)&&item.topics.includes(name);
  const relevant=(item,name)=>name==='men'?item.men:['history','business'].includes(name)?subject(item,name):true;
  const signature=data=>data.topicRevisions?.[topic]||data.revision||JSON.stringify([data.items,data.highlights,data.photos.map(p=>[p.id,p.contentHash])]);
  const initialLimit=view=>view.filter==='picks'?(view.section.dataset.liveFeed==='home'?3:4):6;
  const views=[...document.querySelectorAll('[data-live-feed]')].map(section=>({section,filter:'picks',limit:section.dataset.liveFeed==='home'?3:4}));
  const shelf=document.querySelector('[data-profile-shelf]');
  const people=document.querySelector('[data-live-filter="profiles"]');
  function latestProfile(){
    const lead=current.highlights?.profiles?.[0];
    return lead?current.items.find(row=>row.id===lead&&row.profile):null;
  }
  function syncProfiles(){
    if(!people)return;
    const story=latestProfile();
    people.hidden=!story;
    if(!shelf)return;
    shelf.hidden=!story;
    if(!story)return;
    const link=shelf.querySelector('[data-profile-lead]');
    link.href=story.url;link.querySelector('strong').textContent=story.title;
    shelf.querySelector('[data-profile-more]').hidden=current.highlights.profiles.length<2;
  }
  if(shelf&&people){
    shelf.querySelector('[data-profile-lead]').addEventListener('click',event=>{
      if(event.ctrlKey||event.shiftKey||event.metaKey||event.altKey||!window.TonkoReader)return;
      const story=latestProfile();
      if(story){event.preventDefault();openItem(story);}
    });
    shelf.querySelector('[data-profile-more]').addEventListener('click',event=>{
      if(event.ctrlKey||event.shiftKey||event.metaKey||event.altKey)return;
      event.preventDefault();people.click();
      people.closest('[data-live-feed]').scrollIntoView({block:'start'});
      people.focus({preventScroll:true});
    });
  }
  function status(){
    for(const view of views){
      const e=view.section.querySelector('.live-status'),stamp=Date.parse(current.checkedAt),stale=!Number.isFinite(stamp)||Date.now()-stamp>60*60*1000;
      e.toggleAttribute('data-stale',stale);
      e.textContent=(stale?'Показан сохранённый выпуск. ':'')+(Number.isFinite(stamp)?`Источники проверены ${checkFormat.format(stamp)} МСК. `:'')+(current.sourcesFailed?'Часть источников недоступна. ':'')+'Дата публикации относится к источнику.';
    }
    const e=document.querySelector('.live-photo-status'),stamp=Date.parse(current.photoCheckedAt);
    if(e)e.textContent=(Number.isFinite(stamp)?`Проверено ${checkFormat.format(stamp)} МСК. `:'')+'Новые фотографии проверяются ежедневно.'+(Number.isFinite(stamp)&&Date.now()-stamp>72*60*60*1000?' Обновление задержалось.':'');
  }
  function render(view){
    const {section}=view,list=section.querySelector('.live-list');
    if(section.dataset.liveFeed==='journal'){
      syncProfiles();
      if(view.filter==='profiles'&&people?.hidden){view.filter='picks';view.limit=initialLimit(view);}
    }
    const selected=current.items.filter(i=>relevant(i,section.dataset.liveFeed)&&(
      ['picks','all'].includes(view.filter) || (view.filter==='ru' ? i.language==='ru' :
      view.filter==='translated' ? i.language!=='ru' : view.filter==='profiles' ? i.profile===true : subject(i,view.filter))));
    const languageButtons=section.querySelectorAll('[data-live-filter="ru"],[data-live-filter="translated"]');
    const languages=new Set(current.items.filter(i=>relevant(i,section.dataset.liveFeed)).map(i=>i.language==='ru'));
    for(const b of languageButtons){
      b.hidden=languages.size<2;
    }
    if(view.filter!=='all')selected.sort((a,b)=>editionTime(b)-editionTime(a));
    if(view.filter==='picks'){
      const order=current.highlights?.[section.dataset.liveFeed];
      if(Array.isArray(order)){
        const rank=new Map(order.map((id,i)=>[id,i]));
        selected.sort((a,b)=>(rank.get(a.id)??Infinity)-(rank.get(b.id)??Infinity));
      }
    }
    const fragment=document.createDocumentFragment();
    // Also reserve the home edition's photos when filtering or refreshing in place.
    const covers = new Set();
    if (section.dataset.liveFeed === 'home' || view.filter === 'picks') {
      for (const image of document.querySelectorAll('main img[src]')) {
        if (!section.contains(image)) covers.add(image.getAttribute('src'));
      }
    }
    for(const item of selected.slice(0,view.limit)){
      const article=node('article',null,'live-item');article.dataset.liveItem=item.id;
      if(item.image&&/^assets\/[a-zA-Z0-9/_\-.]+$/.test(item.image.src)&&!covers.has(item.image.src)){
        covers.add(item.image.src);
        const image=node('img');image.src=item.image.src;image.alt=item.image.alt||item.title;image.width=item.image.width;image.height=item.image.height;image.loading='lazy';image.decoding='async';if(item.image.srcset)image.srcset=item.image.srcset;image.sizes='(max-width:700px) 90vw, 40vw';
        const second=item.image.companion;
        if(second&&/^assets\/news\/[\w-]+\.(jpg|webp)$/.test(second.src)&&!covers.has(second.src)){
          const pair=node('div',null,'live-pair'),detail=node('img');
          detail.src=second.src;detail.alt=second.alt||'';detail.width=second.width;detail.height=second.height;
          detail.loading='lazy';detail.decoding='async';covers.add(second.src);
          pair.append(image,detail);article.append(pair);
        }else article.append(image);
      }
      const meta=node('div',null,'live-meta'),reviewed=articleTime(item.reviewedAt);
      if(reviewed!==null){
        const review=node('span','Обзор ТОНКО от ','live-edition');
        const when=node('time',reviewFormat.format(reviewed).replace(/\s*г\.$/,''));when.dateTime=item.reviewedAt;
        review.append(when);meta.append(review);
      }
      meta.append(node('span',item.source));
      const stamp=Date.parse(item.publishedAt);
      if(window.TonkoPublication)meta.append(window.TonkoPublication.create(item.publishedAt));
      else if(Number.isFinite(stamp)){const t=node('time','Опубликовано '+dateFormat.format(stamp));t.dateTime=item.publishedAt;meta.append(t);}else meta.append(node('span','Дата публикации не указана'));
      const heading=node('h3'),title=node('a',item.title),link=node('a',item.ready?'Читать на ТОНКО →':item.via?'Открыть через Google News ↗':'Полный текст у источника ↗','live-link');
      for(const a of [title,link]){a.href=item.url;if(!item.ready){a.target='_blank';a.rel='noopener noreferrer';}}
      for(const a of [title,link])a.addEventListener('click',event=>{if(window.TonkoReader&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey){event.preventDefault();openItem(item);}});
      heading.append(title);article.append(meta,heading);
      if(item.excerpt){const p=node('p',item.excerpt);p.lang=item.ready?'ru':item.language||'en';article.append(p);}
      article.append(link);fragment.append(article);
    }
    if(!selected.length)fragment.append(node('p','В этой подборке пока нет публикаций. Выберите «По дате источника».'));
    list.replaceChildren(fragment);section.querySelector('.live-more').hidden=view.limit>=selected.length;
    section.querySelectorAll('[data-live-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.liveFilter===view.filter)));
  }
  for(const view of views){
    view.section.querySelector('.live-filters').hidden=false;
    view.section.querySelectorAll('[data-live-filter]').forEach(b=>b.addEventListener('click',()=>{view.filter=b.dataset.liveFilter;view.limit=initialLimit(view);render(view);}));
    view.section.querySelector('.live-more').addEventListener('click',()=>{const previous=view.limit;view.limit+=6;render(view);if(view.section.querySelector('.live-more').hidden)view.section.querySelectorAll('.live-item h3 a')[previous]?.focus({preventScroll:true});});
    view.section.querySelector('.live-refresh').addEventListener('click',()=>{if(!pending)return;current=pending;pending=null;views.forEach(v=>{v.limit=initialLimit(v);render(v);v.section.querySelector('.live-refresh').hidden=true;});status();view.section.querySelector('[data-live-filter]').focus({preventScroll:true});});
    render(view);
  }
  status();
  // Cover stories are embedded. Fetch the shared issue only for a deeper read.
  // A static article fragment remains usable if this edition is offline or superseded.
  async function openItem(item, fromHistory=false){
    const ticket=++request;
    if(!window.TonkoReader)return;
    if(item.article){window.TonkoReader.open(item.article,fromHistory);return;}
    try {
      if(!download){
        download=fetch('data/live-feed.json?v='+encodeURIComponent(current.revision),{signal:AbortSignal.timeout(8500)})
          .then(r=>{if(!r.ok)throw Error('issue');return r.json();})
          .then(data=>validate(data))
          .finally(()=>{download=null;});
      }
      const edition=await download;
      if(ticket!==request)return;
      if(edition.revision===current.revision)current=edition;
      const match=edition.items.find(row=>row.id===item.id);
      if(!match)throw Error('article');
      window.TonkoReader.open(match.article,fromHistory);
    }catch{
      if(ticket===request){
        if(fromHistory)location.replace(item.url);
        else location.assign(item.url);
      }
    }
  }
  window.TonkoFeed={open(id){
    const item=current.items.find(i=>i.id===id);
    if(!item||!window.TonkoReader)return false;
    openItem(item);
    return true;
  }};
  const openFromUrl=()=>{
    ++request;
    const id=new URLSearchParams(location.search).get('news');
    const item=current.items.find(i=>i.id===id&&relevant(i,topic));
    if(item)openItem(item,true);
    else if(!id)window.TonkoReader?.close();
    else if(views.length&&/^[\w-]+$/.test(id))location.replace('news.html#story-'+id);
  };
  if(views.length){openFromUrl();addEventListener('popstate',openFromUrl);}
  const dated=document.querySelector('[data-edition-at]');
  const cover=document.querySelector('[data-cover-revision]');
  const issueLink=cover?.querySelector('.cover-refresh');
  const issueButton=document.querySelector('.edition-update');
  if(issueButton)issueButton.addEventListener('click',()=>location.reload());
  async function check(){
    if(document.hidden||checking||location.protocol==='file:')return;
    checking=true;
    try{
      const settings={cache:'no-store',signal:AbortSignal.timeout(15000)};
      const response=await fetch('data/feed-status.json?t='+Math.floor(Date.now()/60000),settings);
      if(!response.ok)throw Error('network');
      const stamp=await response.json();
      if(!/^[a-f0-9]{16}$/.test(stamp.revision))throw Error('revision');
      if(issueLink && /^[a-f0-9]{16}$/.test(stamp.coverRevision)){
        const {nextCover,coverRevision,shownRevision}=cover.dataset;
        const due=Number(nextCover)<=Date.now();
        issueLink.href='index.html?issue='+(due?nextCover:stamp.coverRevision);
        issueLink.hidden=!due && (stamp.coverRevision===coverRevision || stamp.coverRevision===shownRevision);
      }
      if(dated && issueButton) {
        const newer=Date.parse(stamp.issueDates?.[topic])>Date.parse(dated.dataset.editionAt);
        issueButton.hidden=!newer;
      }
      current.checkedAt=stamp.checkedAt;
      current.photoCheckedAt=stamp.photoCheckedAt;
      current.sourcesFailed=stamp.sourcesFailed;
      status();
      if(!views.length||stamp.revision===pending?.revision)return;
      if(signature(stamp)===signature(current)){
        pending=null;
        views.forEach(v=>v.section.querySelector('.live-refresh').hidden=true);
        return;
      }
      const updated=await fetch('data/live-feed.json?v='+stamp.revision,settings);
      if(!updated.ok)throw Error('network');
      const next=validate(await updated.json());
      if(next.revision!==stamp.revision)return;
      if(signature(next)!==signature(current)){
        pending=next;
        views.forEach(v=>v.section.querySelector('.live-refresh').hidden=false);
      }
    }catch{ /* The last readable edition stays visible while offline. */ }
    finally{checking=false;}
  }
  check();setInterval(check,60000);document.addEventListener('visibilitychange',()=>{if(!document.hidden){status();check();}});
})();
