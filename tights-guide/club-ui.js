(() => {
  'use strict';
  const core=window.TonkoClub;
  const directory=document.querySelector('.tk-toc');
  if(directory){
    directory.addEventListener('keydown',ev=>{
      if(ev.key==='Escape'&&directory.open){
        ev.preventDefault();
        directory.open=false;
        directory.querySelector('summary').focus();
      }
    });
    directory.addEventListener('click',ev=>{
      if(ev.target.closest('a'))directory.open=false;
    });
  }
  const $=(s,r=document)=>r.querySelector(s);
  const $$=(s,r=document)=>[...r.querySelectorAll(s)];
  const byId=id=>document.getElementById(id);
  document.addEventListener('focusin',ev=>{
    const target=ev.target;
    if(!target.closest?.('main.tk')||target.closest('dialog'))return;
    requestAnimationFrame(()=>{
      if(document.activeElement!==target||!target.matches(':focus-visible'))return;
      const line=document.querySelector('.portal-header')?.getBoundingClientRect().bottom||0;
      const box=target.getBoundingClientRect();
      if(box.top<line || box.bottom>window.innerHeight-3)target.scrollIntoView({behavior:'instant',block:'nearest'});
    });
  });
  const data=window.TONKO_CLUB || {films:[],news:[],links:{},board:{votes:{},ratings:{},letters:[]}};
  const items=window.TONKO_CATALOG?.items || [];
  const catalog=new Map(items.map(item=>[item.id,item]));
  const tights=items.filter(r=>r.productKind==='колготки');
  const params=new URLSearchParams(location.search);
  const fmt=new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2});
  const ru=n=>fmt.format(n);
  const money=n=>n!=null && Number.isFinite(n)?ru(n)+' ₽':'Цена не указана';
  const date=(s,year=true)=>s&&Number.isFinite(Date.parse(s))?new Date(s).toLocaleDateString('ru-RU',{
    timeZone:'Europe/Moscow',day:'numeric',month:'short',year:year?'numeric':undefined}):'Дата не указана';
  const e=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const qs=encodeURIComponent;
  const pair=id=>'passport.html?id='+qs(id);
  const route=id=>'videos.html?video='+qs(id)+'#video-player';
  const publicURL=s=>/^https:\/\/[^\s<>]+$/i.test(s||'')?s:'';
  const src=s=>/^assets\/[\w./%-]+$/u.test(s||'')&&!s.includes('..')&&!/\/loretta-(?:20274|284153|118952|284144|59191)(?:-|\.)/.test(s)?s:'';
  const link=(url,name,cls='tk-line')=>'<a class="'+cls+'" href="'+e(url)+'"'+(publicURL(url)?' target="_blank" rel="noopener noreferrer"':'')+'>'+e(name)+'</a>';
  const picture=(path,alt,cls='',eager=false)=>src(path)?'<img class="'+cls+'" src="'+e(path)+'" alt="'+e(alt)+'" '+(eager?'fetchpriority="high"':'loading="lazy"')+' decoding="async">':'<span class="tk-placeholder">Без снимка</span>';
  const empty=(s,url,label)=>'<div class="tk-empty"><p>'+e(s)+'</p>'+(url?link(url,label):'')+'</div>';
  const board=data.board;
  let noticeTimer;
  function report(message){
    const el=byId('tk-status');
    el.textContent=message;
    clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>el.textContent='',4300);
  }
  const allRows=()=>{try{return window.TonkoPairs.list(localStorage);}catch{return []}};
  const read=()=>{try{return core.read(localStorage)}catch{return core.blank()}};
  function edit(fn,after){
    try {core.edit(localStorage,fn);}
    catch {report('Не удалось сохранить изменения. Проверьте разрешения браузера и свободное место.');return false;}
    if(after)after();
    return true;
  }
  function savedButtons(){
    const s=read();
    $$('[data-save]').forEach(b=>{
      const yes=s[b.dataset.save].includes(b.dataset.key);
      b.setAttribute('aria-pressed',String(yes));
      b.textContent=yes?b.dataset.yes:b.dataset.no;
    });
  }
  function saveButton(group,key,no,yes,cls='tk-btn'){
    const on=read()[group].includes(key);
    return '<button type="button" class="'+cls+'" data-save="'+group+'" data-key="'+e(key)+'" data-no="'+e(no)+'" data-yes="'+e(yes)+'" aria-pressed="'+on+'">'+e(on?yes:no)+'</button>';
  }
  function card(r,extra='',details=''){
    const thumb=r.thumbnail||r.image;
    const meta=[r.den?r.den+' DEN':'',core.finishes[r.finish],r.priceRub?(r.priceFrom?'от ':'')+money(r.priceRub):''].filter(Boolean);
    return '<article class="tk-card"><a href="'+pair(r.id)+'"><div class="tk-card-image">'+picture(thumb,'')+'</div><div class="tk-cap">'+e(r.brand)+'</div><h3>'+e(r.model||r.title)+'</h3><p>'+e(meta.join(' · ')||r.productKind)+'</p></a>'+extra+details+'</article>';
  }
  function videoCard(v){
    const url=v.product?pair(v.product):v.url&&/^news\.html#story-[\w-]+$/.test(v.url)?v.url:route(v.id);
    const type=v.product?'Модель':v.url?'Журнал':'Видео';
    const meta=[type,v.language==='ru'?'на русском':v.language==='en'?'на английском':'',v.publishedAt?date(v.publishedAt):''].filter(Boolean);
    return '<article class="tk-card tk-story"><a href="'+e(url)+'"><div class="tk-frame">'+picture(v.thumbnail,'')+'</div><div class="tk-cap">'+e(meta.join(' · '))+'</div><h3>'+e(v.title)+'</h3><p>'+e(v.author)+'</p></a></article>';
  }
  function shots(item){
    if(!item)return [];
    const main=item.image&&!item.imageNeedsReview?[{image:item.image,thumbnail:item.thumbnail,alt:item.title,source:item.source}]:[];
    return main.concat(item.photos||[]).map(p=>({src:src(p.image||p.src),thumb:src(p.thumbnail||p.thumb||p.image||p.src),alt:p.alt||item.title,source:publicURL(p.source||item.source)}))
      .filter((p,i,arr)=>p.src&&i===arr.findIndex(other=>other.src===p.src));
  }
  const box=$('#tk-lightbox');
  const full=$('.tk-zoom img',box);
  let imgs=[],position=0,opener;
  function zoom(on){
    box.classList.toggle('is-zoomed',on);
    const b=$('[data-zoom-photo]',box);
    b.setAttribute('aria-pressed',String(on));
    b.textContent=on?'Целиком':'Увеличить';
    if(on)requestAnimationFrame(()=>{
      const z=$('.tk-zoom',box);
      z.scrollTo((z.scrollWidth-z.clientWidth)/2,(z.scrollHeight-z.clientHeight)/2);
    });
  }
  function frame(step=0){
    position=(position+step+imgs.length)%imgs.length;
    zoom(false);
    $('.tk-zoom',box).scrollTo(0,0);
    const shot=imgs[position];
    full.alt=shot.alt;full.src=shot.src;
    const text=$('.tk-lens-caption span',box);
    text.textContent=(imgs.length>1?(position+1)+' / '+imgs.length+' · ':'')+shot.alt+' ';
    if(shot.href)text.insertAdjacentHTML('beforeend',link(shot.href,'Паспорт →'));
    else if(shot.source)text.insertAdjacentHTML('beforeend',link(shot.source,'Источник ↗'));
    $$('[data-dir]',box).forEach(b=>b.disabled=imgs.length<=1);
  }
  function open(list,index=0,from=document.activeElement){
    if(!list.length)return;
    opener=from;imgs=list;position=index;
    frame();box.showModal();document.documentElement.classList.add('tk-reading');
  }
  $('[data-zoom-photo]',box).onclick=full.onclick=()=>zoom(!box.classList.contains('is-zoomed'));
  $('[data-close-photo]',box).onclick=()=>box.close();
  $$('[data-dir]',box).forEach(b=>b.onclick=()=>frame(+b.dataset.dir));
  box.onkeydown=ev=>{
    if(!['ArrowLeft','ArrowRight'].includes(ev.key)||box.classList.contains('is-zoomed'))return;
    ev.preventDefault();frame(ev.key==='ArrowLeft'?-1:1);
  };
  box.onclose=()=>{
    document.documentElement.classList.remove('tk-reading');full.removeAttribute('src');
    if(opener?.isConnected)opener.focus({preventScroll:true});
    imgs=[];
  };
  document.addEventListener('click',ev=>{
    const anchor=ev.target.closest('[data-open-photo]');
    if(anchor && !ev.metaKey && !ev.ctrlKey && !ev.shiftKey){
      ev.preventDefault();open([{src:anchor.getAttribute('href'),alt:$('img',anchor)?.alt||'Фотография ТОНКО'}],0,anchor);
    }
    const save=ev.target.closest('[data-save]');
    if(save){
      const group=save.dataset.save,key=save.dataset.key;
      edit(s=>{
        if(s[group].includes(key))s[group]=s[group].filter(x=>x!==key);
        else s[group].push(key);
      },()=>{savedButtons();document.dispatchEvent(new CustomEvent('tonko:change',{detail:{group,key}}));});
    }
  });
  window.addEventListener('storage',ev=>{
    if(!ev.key||ev.key===core.KEY){
      savedButtons();document.dispatchEvent(new CustomEvent('tonko:change',{detail:{group:'all'}}));
    }
  });
  window.addEventListener('pageshow',savedButtons);
  const options=(list,defaultText,selected='')=>'<option value="">'+e(defaultText)+'</option>'+list.map(x=>'<option value="'+e(x)+'"'+(selected===String(x)?' selected':'')+'>'+e(x)+'</option>').join('');
  function revealHash(){
    const target=byId(location.hash.slice(1));
    if(target)requestAnimationFrame(()=>target.scrollIntoView({block:'start',behavior:'instant'}));
  }
  window.TK={$,byId,$$,core,data,catalog,tights,items,params,board,ru,date,e,money,src,qs,pair,route,publicURL,link,picture,empty,card,videoCard,shots,
    open,options,read,edit,allRows,report,saveButton,savedButtons,revealHash};
})();
