/* One camera and one light for the two finishes. */
(() => {
'use strict';
const root=document.getElementById('tk-gloss');
const $=s=>root.querySelector(s);
const home='';
const items=[
 {label:'Матовые',tag:'Матовый эффект',level:0,series:'FALKE Pure Matt 20',brand:'FALKE',model:'Pure Matt 20',product:'label-falke-43120',video:'hl3wGhxh2m0',pic:'assets/angles/pure-0.jpg',ref:'https://www.falke.com/us_en/p/pure-matt-20-den-women-tights/43120_4409/',official:'У марки · 43120',copy:'Есть ли граница у блика на икре? Посмотрите сравнение с сатином, а затем более плотные пары. Здесь показан артикул 43120. В обзоре может быть другая версия серии.'},
 {label:'Сатин',tag:'Сатиновый блеск',level:2,series:'Wolford Satin Touch 20',brand:'Wolford',model:'Satin Touch 20',product:'archive-pkg-wolford',video:'REwCM0ebW44',pic:'assets/angles/satin-0.jpg',ref:'https://us.wolford.com/en-us/satin-touch-20-tights-14776.7005.html',official:'У марки',copy:'Сначала посмотрите на чёрную пару, затем на оттенки какао и тёмного красного. На каком цвете легче заметить мягкий блик при повороте?'},
 {label:'Глянец',tag:'Яркий глянец',level:3,series:'Cecilia de Rafael Eterno Super Lucido 20',brand:'Cecilia de Rafael',model:'Eterno Super Lucido 20',product:'loretta-164975',video:'n-hXnIRF8wk',pic:'assets/angles/cdr-en-2.jpg',ref:'https://ceciliaderafael.com/en/tights/eterno-super-lucido-20/',official:'У марки',copy:'Найдите узкую светлую полосу вдоль голени. Сравните её с бликом на шоколадной паре той же плотности и в более тонкой версии 10 DEN.'}
];
const tab='',movie='<svg width="17" height="17" aria-hidden="true"><use href="#movie"/></svg>';
const prodLink=i=>home+'passport.html?id='+items[i].product;
const vidLink=i=>home+'videos.html?video='+items[i].video+'#video-player';
const editions=[
 [['20 DEN · Сравнение с сатином','Cute KR'],['50 DEN · Fjord','Nylon Bea','iDCV-dPl6YQ'],['50 DEN · Roan Rouge','Nylon Bea','-bh28vspy2I']],
 [['20 DEN · Чёрный','Blossom Mayy'],['20 DEN · Soft Cacao','TightsTV','RFA_CCprHag'],['20 DEN · Midnight Red','Nylon Bea','7mK8iJpvusA']],
 [['20 DEN · Образ в движении','TightsTV'],['20 DEN · Шоколадный','Dasha Daiz','2hZMvW19lHk'],['10 DEN · Примерка','Nubia Sweet','m_iCRKFT7eU']]
];
const seriesLinks=(i)=>editions[i].map(([tag,author,code])=>{
 const name=items[i].brand+' '+items[i].model.replace(/ 20$/,'');
 const address=home+'videos.html?video='+(code||items[i].video)+'#video-player';
 return '<a href="'+address+'"'+tab+' aria-label="'+name+' · '+tag+' · '+author+'">'+movie+'<span>'+tag+'<small>'+author+'</small></span><span aria-hidden="true" class="go">↗</span></a>'
}).join('');
$('#cards').innerHTML=items.map((t,i)=>'<article><a class="cover" href="'+prodLink(i)+'"'+tab+'><img loading="lazy" alt="Серия '+t.series+' в каталоге ТОНКО" src="'+t.pic+'"></a><p class="cap">0'+(i+1)+' &nbsp; / &nbsp; '+t.tag+'</p><h3>'+t.brand+'<br>'+t.model+'</h3><p>'+t.copy+'</p><div class="films">'+seriesLinks(i)+'</div><div class="row"><a href="'+prodLink(i)+'"'+tab+' aria-label="Карточка '+t.series+'">Паспорт</a><a href="'+t.ref+'" target="_blank" rel="noopener noreferrer" aria-label="Сайт '+t.brand+' — '+t.official+'">'+t.official+' ↗</a></div></article>').join('');
const angle=$('#angle'),canvas=$('#model'),zoom=$('#zoom'),quiz=$('#play'),start=$('#start'),next=$('#next'),question=$('#question'),answers=$('.answers'),message=$('#result');
const pair=[0,2],samples=Array.from($('#samples').children);
let zoomed=false,draw=null,small=false,game=null,queued=false,drag=null;
const current=()=>game?game.rounds[game.index]:pair;
const show=()=>{
 const picks=current();
 const concealed=game&&!game.answered;
 const label='Слева — '+items[picks[0]].tag.toLowerCase()+', справа — '+items[picks[1]].tag.toLowerCase();
 canvas.setAttribute('aria-label',concealed?'Сравните блик слева и справа на 3D-модели':label);
 samples.forEach((e,j)=>e.className='v'+picks[j]);
 for(let side=0;side<2;side++){
  const i=pair[side], name=$('#name'+side),video=$('#video'+side);
  name.href=prodLink(i);name.textContent=items[i].series;
  video.href=vidLink(i);video.setAttribute('aria-label','Видео на ТОНКО — '+items[i].series);
 }
 request();
};
function request(){
 $('#degrees').textContent=small?(Math.round((Number(angle.value)+28)*100/56)+'%'):((angle.value>0?'+':'')+angle.value+'°');
 angle.setAttribute('aria-valuetext',$('#degrees').textContent);
 if(small)$('#samples').style.setProperty('--shift',(50+Number(angle.value)*1.6)+'%');
 if(queued||!draw)return;
 queued=true;requestAnimationFrame(()=>{queued=false;if(draw)draw()});
}
$('#fields').innerHTML=['Слева','Справа'].map((side,j)=>'<fieldset><legend><span class="badge">'+['А','Б'][j]+'</span>'+side+'</legend><div class="choices">'+items.map((t,i)=>'<label><input type="radio" name="side'+j+'" data-leg="'+j+'" value="'+i+'"'+(i===pair[j]?' checked':'')+'><span><i class="sw v'+i+'" aria-hidden="true"></i>'+t.label+'</span></label>').join('')+'</div><div class="pick"><a id="name'+j+'"'+tab+'></a><a id="video'+j+'"'+tab+'>'+movie+'Видео</a></div></fieldset>').join('');
$('#fields').addEventListener('change',e=>{pair[Number(e.target.dataset.leg)]=Number(e.target.value);show()});
angle.addEventListener('input',request);
$('#reset').onclick=()=>{angle.value=0;request()};
function toggleZoom(on){
 zoomed=on;
 root.dataset.zoom=on?'yes':'no';
 zoom.setAttribute('aria-pressed',String(on));
 zoom.querySelector('span').textContent=on?'Весь образ':'Крупно';
 zoom.title=on?'Весь образ':'Крупный план';
 $('#plus').style.display=on?'none':'';
 request();
}
zoom.onclick=()=>toggleZoom(!zoomed);
canvas.onpointerdown=e=>{if(!e.isPrimary||e.button!==0)return;canvas.setPointerCapture(e.pointerId);drag={x:e.clientX,yaw:+angle.value,id:e.pointerId}};
canvas.onpointermove=e=>{if(!drag||drag.id!==e.pointerId)return;angle.value=String(Math.round(drag.yaw-(e.clientX-drag.x)*105/canvas.clientWidth));request()};
canvas.onlostpointercapture=e=>{if(drag?.id===e.pointerId)drag=null};
const gameLead=()=>small?'Сравните два образца и выберите тот, у которого блик ярче.':'Поверните модель или рассмотрите ткань крупным планом. Выберите сторону с более ярким бликом.';
const initialLead=$('#intro').textContent;
function positionGame(){
 if(!matchMedia('(max-width:795px)').matches)return;
 const box=$('.studio').getBoundingClientRect();
 if(box.top<parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop||"0")||quiz.getBoundingClientRect().bottom>innerHeight)window.scrollTo({top:window.scrollY+box.top-(parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)||80),behavior:'instant'});
}
function prepare(){
 game.answered=false;angle.value=0;
 $('#round').textContent='Раунд '+(game.index+1)+' из 3';
 question.textContent='Где блик ярче?';
 message.textContent='Выберите А или Б. Названия откроются после ответа.';
 answers.hidden=false;next.hidden=true;
 show();question.focus({preventScroll:true});positionGame();
}
start.onclick=()=>{
 const rounds=[[0,2],[0,1],[1,2]].map(t=>Math.random()<.5?t.reverse():t);
 game={index:0,score:0,rounds,saveZoom:zoomed,saveYaw:angle.value};
 $('#compare').hidden=true;quiz.hidden=false;
 $('#intro').textContent=gameLead();
 if(!small)toggleZoom(true);
 prepare();
};
function answer(j){
 if(!game||game.answered)return;
 game.answered=true;
 const picks=current(),better=Number(picks[1]>picks[0]),ok=j===better;
 if(ok)game.score++;
 $('#round').textContent='Угадано '+game.score+' из '+(game.index+1);
 question.textContent=(ok?'Верно! ':'')+'Ярче '+(better?'справа':'слева');
 message.textContent='А — '+items[picks[0]].tag.toLowerCase()+', Б — '+items[picks[1]].tag.toLowerCase()+'. '+(Math.max(...picks)===2?'У глянца яркая полоса с чёткими краями.':'На сатине виден мягкий широкий блик. У матовой ткани переход в тень плавнее.');
 answers.hidden=true;next.hidden=false;next.textContent=game.index<2?'Следующий раунд →':'К сравнению · '+game.score+' из 3';
 show();next.focus({preventScroll:true});positionGame();
}
answers.querySelectorAll('button').forEach(b=>b.onclick=()=>answer(+b.dataset.answer));
function endGame(){
 angle.value=game.saveYaw;toggleZoom(game.saveZoom&&!small);
 game=null;$('#compare').hidden=false;quiz.hidden=true;
 $('#intro').textContent=small?'Выберите два эффекта. Сдвигайте блик на образцах и сравнивайте ширину светлой полосы.':initialLead;
 show();start.focus({preventScroll:true});
 if(matchMedia('(max-width:795px)').matches)$('.studio').scrollIntoView({block:'start'});
}
next.onclick=()=>{if(!game||!game.answered)return;if(game.index===2)return endGame();game.index++;prepare()};
$('#leave').onclick=endGame;
function fallback(){
 draw=null;small=true;canvas.hidden=true;zoom.hidden=true;$('#samples').hidden=false;
 $('#turnLabel').textContent='Блик';angle.setAttribute('aria-label','Сдвинуть блик');$('#reset').setAttribute('aria-label','Вернуть блик в центр');$('#reset').title='Вернуть блик в центр';
 $('#noGL').hidden=false;$('#intro').textContent=game?gameLead():'Выберите два эффекта. Сдвигайте блик на образцах и сравнивайте ширину светлой полосы.';
 $('#disclosure').textContent='В видео под образцами можно посмотреть, как выглядят три пары в движении.';
 toggleZoom(false);root.dataset.state='samples';show();
}
async function init(){
 const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'});
 if(!gl)return fallback();
 const [model,engine]=await Promise.all([import('./guide-figure.mjs?v='+root.dataset.figure),import('./guide-renderer.mjs?v='+root.dataset.engine)]);
 const studio=engine.createStudio(canvas,gl,model);
 const base={kind:'tights',tint:'#16141c',skin:'#ecb797',pattern:'plain',den:20,knit:1,band:'lace',toe:1,cut:'slit',length:32,folds:20,check:0,wool:'#17161c',stance:'straight',shoe:'pump',heel:10,light:'studio',tension:35,elastic:55,pitch:8};
 draw=()=>{
  const view=zoomed?'shin':'all',picks=current();
  const s={...base,view,patent:'#5a1128',gloss:items[picks[0]].level,glossB:items[picks[1]].level};
  const {width,height}=canvas.getBoundingClientRect();
  if(width<2||height<2)return;
  const pose=engine.framing(s,model);
  studio.draw(s,{width,height,dpr:Math.min(2,Math.max(devicePixelRatio,1.4),1600/height),pose,yaw:+angle.value,pitch:s.pitch,zoom:1,wind:0,time:0,power:0});
 };
 canvas.addEventListener('webglcontextlost',fallback,{once:true});
 draw();
 root.dataset.state='3d';
 new ResizeObserver(request).observe(canvas);
}
show();
init().catch(err=>{console.warn('ТОНКО',err);fallback()});
})();
