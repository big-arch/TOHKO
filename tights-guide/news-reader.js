/* A small on-site reader. Publisher HTML is never inserted into the page. */
(() => {
  'use strict';
  const el = (tag, text, cls) => { const n=document.createElement(tag); if(text)n.textContent=text; if(cls)n.className=cls; return n; };
  const dialog = el('dialog', '', 'news-reader');
  dialog.setAttribute('aria-labelledby', 'reader-title');
  const close = el('button', 'Закрыть ×', 'reader-close'); close.type='button'; close.autofocus=true;
  const body=el('div', '', 'reader-body'); dialog.append(close, body); document.body.append(dialog);
  let returnFocus=null, previousOverflow='', openedFromURL=false, closingFromHistory=false;
  function link(label,value,cls){
    try{const u=new URL(value,location.href);if(u.protocol!=='https:'&&u.origin!==location.origin)return null;
      const a=el('a',label,cls);a.href=u.href;if(u.origin!==location.origin){a.target='_blank';a.rel='noopener noreferrer';}return a;
    }catch{return null;}
  }
  function films(item,copy){
    if(!Array.isArray(item.relatedFilms))return;
    const list=el('section','','reader-films');
    for(const film of item.relatedFilms){
      if(!/^[\w-]{1,96}$/.test(film?.id||'')||!/^assets\/[\w/-]+\.(?:jpg|jpeg|webp|png)$/.test(film.thumbnail||''))continue;
      const a=el('a');a.href='videos.html?video='+film.id+'#video-player';
      const thumb=el('img');thumb.src=film.thumbnail;thumb.alt='';thumb.loading='lazy';thumb.decoding='async';
      a.append(thumb,el('span',film.title));if(film.duration)a.append(el('small',film.duration));
      list.append(a);
    }
    if(list.childElementCount){list.prepend(el('h3','Смотреть на ТОНКО'));copy.append(list);}
  }
  function content(item) {
    const sections=Array.isArray(item.sections)?item.sections:[],expanded=sections.length>0;
    const words=[item.summary||item.excerpt||'',...sections.flatMap(s=>s.paragraphs||[])].join(' ').trim().split(/\s+/).length;
    const article=el('article','','reader-article'),head=el('header','','reader-head');
    const meta=el('p','','news-meta');
    meta.append(el('span',item.source),window.TonkoPublication.create(item.publishedAt),el('span',`${expanded?Math.max(1,Math.ceil(words/160))+' мин чтения':'Короткая новость'}${item.ai?' · AI-пересказ':''}`));
    const review=item.localSummary;
    const stamp=review?.editorialReviewAt||(review?.reviewPass&&review.generatedAt);
    const date=window.TonkoPublication.timestamp?.(stamp);
    const rubric=el('p',item.ai?'ТОНКО / Новости':expanded?'ТОНКО / Разбор':'ТОНКО / Лента','portal-eyebrow');
    if(Number.isFinite(date)){
      const label=new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',year:'numeric',timeZone:'Europe/Moscow'}).format(date);
      const when=el('time',label.replace(/\s*г\.$/,''));when.dateTime=stamp;
      rubric.replaceChildren('Обзор ТОНКО от ',when);
    }
    head.append(rubric,meta);
    const heading=el('h2',item.displayTitle||item.title);heading.id='reader-title';heading.lang=item.displayTitle?'ru':item.language;head.append(heading);
    const lead=el('p',item.summary||item.excerpt||'Издание опубликовало материал на эту тему. В его ленте доступен только заголовок; развёрнутый текст для чтения на ТОНКО пока не подготовлен.','reader-excerpt');lead.lang=item.summary?'ru':item.language;head.append(lead);
    const layout=el('div','','news-story-layout'),copy=el('div','','reader-copy');
    const photo=item.illustration;
    if(photo&&typeof photo.src==='string'&&(photo.src.startsWith('assets/')||photo.src.startsWith('https://'))){
      const visual=el('figure','','reader-visual'),img=el('img');img.src=photo.src;img.alt=photo.alt||'';img.decoding='async';
      if(Number.isInteger(photo.width)&&photo.width>0&&Number.isInteger(photo.height)&&photo.height>0){img.width=photo.width;img.height=photo.height;}
      img.addEventListener('error',()=>visual.remove());
      const caption=el('figcaption',photo.caption||'Иллюстрация к публикации.');
      const credit=link('Источник фотографии ↗',photo.source,'reader-image-source');if(credit)caption.append(credit);
      const second=photo.companion;
      if(second&&/^assets\/news\/[\w-]+\.(jpg|webp)$/.test(second.src||'')&&
          Number.isInteger(second.width)&&second.width>0&&Number.isInteger(second.height)&&second.height>0){
        const detail=el('img');detail.src=second.src;detail.alt=second.alt||'';detail.decoding='async';
        detail.width=second.width;detail.height=second.height;
        visual.classList.add('reader-pair');
        detail.addEventListener('error',()=>{visual.classList.remove('reader-pair');detail.remove();});
        visual.append(img,detail,caption);
      }else visual.append(img,caption);
      layout.append(visual);
    }
    sections.forEach(s=>{const section=el('section');if(s.heading)section.append(el('h3',s.heading));(s.paragraphs||[]).forEach(p=>section.append(el('p',p)));copy.append(section);});
    films(item,copy);
    // Match only explicit cues from the headline. Links and advice come from
    // our own template, never publisher HTML or fields supplied by the feed.
    const wordsInTitle=heading.textContent.toLowerCase().match(/[а-яёa-z0-9]+/g)||[];
    const tips=document.getElementById('reader-tips')?.content.children||[];
    for(const tip of tips){
      const cues=tip.dataset.cues.split(' ');
      if(wordsInTitle.some(word=>cues.some(prefix=>word.startsWith(prefix)))){
        copy.append(tip.cloneNode(true));
        break;
      }
    }
    const credits=el('footer','','reader-credits');
    credits.append(el('p',item.ai?'Автоматический пересказ ТОНКО с помощью AI по тексту источника. Может содержать неточности; подробности и актуальные условия — в оригинале.':expanded?'Разбор ТОНКО по указанным источникам. Рекомендации редакции отделены от сообщений изданий.':'Короткий анонс из ленты источника. Полный текст издания здесь не перепечатывается.','reader-credit'));
    if(item.localSummary)credits.firstElementChild.textContent='Самостоятельный обзор ТОНКО по материалу указанного источника. Подготовлен на русском с помощью локальной модели; возможны неточности. Дата относится к оригинальной публикации.';
    if(item.localSummary?.sourceExcerpt)credits.firstElementChild.append(' Обзор подготовлен по фрагменту длинного материала и не охватывает весь оригинал.');
    const source=link(`Первоисточник: ${item.source} ↗`,item.publisherUrl||item.url,'reader-source');if(source)credits.append(source);
    (item.references||[]).forEach(ref=>{const a=link(ref.label+' ↗',ref.url,'reader-source');if(a)credits.append(a);});
    if(item.via&&!item.publisherUrl)credits.append(el('p','Ссылка на первоисточник проходит через Google News.','reader-credit'));
    copy.append(credits);layout.append(copy);article.append(head,layout);return article;
  }
  function dismiss(){if(dialog.open)dialog.close();}
  dialog.addEventListener('close',()=>{
    document.documentElement.style.overflow=previousOverflow;
    if(!closingFromHistory){const url=new URL(location.href); url.searchParams.delete('news');history.replaceState(null,'',url);}
    closingFromHistory=false;
    returnFocus?.focus({preventScroll:true}); openedFromURL=false;
  });
  close.addEventListener('click',dismiss);
  dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dismiss();}});
  window.TonkoReader={close(){if(dialog.open){closingFromHistory=true;dialog.close();}},open(item, fromURL=false){
    if(!item||!item.summary||!Array.isArray(item.sections)||!item.sections.length)return;
    if(!dialog.open){returnFocus=document.activeElement;previousOverflow=document.documentElement.style.overflow;dialog.showModal();}
    body.replaceChildren(content(item));dialog.scrollTop=0;document.documentElement.style.overflow='hidden';close.focus();
    const url=new URL(location.href);url.searchParams.set('news',item.id);
    if(!fromURL&&!openedFromURL)history.pushState(null,'',url);else history.replaceState(null,'',url);
    openedFromURL=true;
  }};
})();
