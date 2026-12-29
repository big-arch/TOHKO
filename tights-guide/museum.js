(() => {
  'use strict';
  const {byId,$$,core,e,qs,pair,link,picture,empty,ru,revealHash}=window.TK;
  const prints=window.TONKO_PRINTS||[],file=byId('scan-file'),search=byId('pack-query'),hint=byId('scan-hint');
  const board=byId('scan-board'),preview=byId('scan-preview'),trim=byId('scan-trim'),more=byId('scan-more');
  const cache=new Map();
  function ref(row){
    if(!cache.has(row[0]))cache.set(row[0],core.vector(Uint8Array.from(atob(row[6]),v=>v.charCodeAt(0))));
    return cache.get(row[0]);
  }
  let photo=null,results=[],turn=0,serial=0,blobUrl='',count=6,ranked=[];
  const work=document.createElement('canvas');
  work.width=48;work.height=60;
  const ctx=work.getContext('2d',{willReadFrequently:true});
  const words=r=>core.norm([r[1],r[2],r[3]?r[3]+' DEN':''].join(' '));
  const normalized=new Map(prints.map(r=>[r[0],words(r)]));
  function render(append=false){
    const words=core.norm(search.value).split(' ').filter(Boolean);
    results=(photo?ranked:prints).filter(r=>words.every(w=>normalized.get(r[0]).includes(w)));
    if(!append){board.replaceChildren();count=6;}
    const start=board.childElementCount;
    if(!results.length)board.innerHTML=empty('Совпадений в архиве нет. Уберите часть слов или попробуйте другое написание марки.');
    else board.insertAdjacentHTML('beforeend',results.slice(start,count).map(([id,brand,title,den,img,model],pos)=>{
      const url='packaging.html?pack='+qs(id);
      return '<article class="tk-card"><a href="'+url+'"><div class="tk-card-image">'+picture(img,title)+'</div>'+
        '<div class="tk-cap">'+(photo?String(start+pos+1).padStart(2,'0')+' · ':'')+e(brand)+'</div><h3>'+e(title)+'</h3></a>'+
        (model?link(pair(model),'Паспорт модели →'):link(url,'Рассмотреть →'))+'</article>';
    }).join(''));
    more.hidden=count>=results.length;
    if(append)board.children[start]?.querySelector('a')?.focus({preventScroll:true});
    byId('scan-total').textContent=(photo?'По сходству с вашим снимком':'В алфавитном порядке')+' · '+ru(results.length);
  }
  prints.sort((a,b)=>a[1].localeCompare(b[1],'ru')||a[2].localeCompare(b[2],'ru'));
  function paint(canvas,context){
    const margin=+trim.value/100;
    const w=photo.naturalWidth,h=photo.naturalHeight;
    const cw=turn%2?canvas.height:canvas.width,ch=turn%2?canvas.width:canvas.height;
    context.save();context.fillStyle='white';context.fillRect(0,0,canvas.width,canvas.height);
    context.translate(canvas.width/2,canvas.height/2);context.rotate(turn*Math.PI/2);
    context.imageSmoothingEnabled=canvas!==work;
    context.drawImage(photo,w*margin,h*margin,w*(1-2*margin),h*(1-2*margin),-cw/2,-ch/2,cw,ch);
    context.restore();
  }
  function compare(){
    if(!photo)return;
    paint(preview,preview.getContext('2d'));paint(work,ctx);
    byId('scan-percent').textContent=trim.value+' %';
    const rgba=ctx.getImageData(0,0,48,60).data;
    const rgb=[];
    for(let y=0;y<10;y++)for(let x=0;x<8;x++){
      const cell=[0,0,0];
      for(let j=0;j<6;j++)for(let i=0;i<6;i++){
        const start=((y*6+j)*48+x*6+i)*4;
        for(let c=0;c<3;c++)cell[c]+=rgba[start+c];
      }
      rgb.push(...cell.map(n=>Math.round(n/36)));
    }
    const ours=core.vector(rgb);
    const scores=prints.map(r=>({r,d:core.distance(ref(r),ours)})).sort((x,y)=>x.d-y.d);
    ranked=scores.map(x=>x.r);
    hint.textContent=ours.sd<=16?'На снимке почти нет контраста. Сделайте кадр при ровном освещении.':
      (scores[0]?.d>.65?'Близкого совпадения может не быть. ':'')+'Сравните название, рисунок и цифры DEN под фотографиями.';
    render();
  }
  function dispose(){
    if(blobUrl)URL.revokeObjectURL(blobUrl);blobUrl='';
    photo=null;ranked=[];turn=0;trim.value='0';serial++;
    preview.getContext('2d').clearRect(0,0,preview.width,preview.height);
    ctx.clearRect(0,0,48,60);byId('scan-tools').hidden=true;
  }
  async function load(selected,sample){
    dispose();const request=serial;file.value='';search.value='';
    render();
    if(!sample&&(!selected||!/^image\/(jpeg|webp|png|avif)$/i.test(selected.type)||selected.size>20*1024*1024)){
      hint.textContent='Выберите JPEG, PNG, WebP или AVIF до 20 МБ.';return;
    }
    hint.textContent='Сравниваем обложки…';
    try{
      const image=new Image();
      if(sample)image.src=sample[4];else image.src=blobUrl=URL.createObjectURL(selected);
      await image.decode();if(request!==serial)return;
      if(!image.naturalWidth||!image.naturalHeight)throw Error('empty image');
      photo=image;byId('scan-tools').hidden=false;
      compare();
      if(sample)hint.textContent='Пример из архива. '+hint.textContent;
    }catch{
      if(request===serial){dispose();render();hint.textContent='Снимок не удалось прочитать. Попробуйте другой файл.';}
    }finally{
      if(request===serial&&blobUrl){URL.revokeObjectURL(blobUrl);blobUrl='';}
    }
  }
  file.onchange=()=>{if(file.files[0])load(file.files[0]);};
  byId('scan-sample').onclick=()=>load(null,prints.find(r=>r[0]==='pkg-681dde1271')||prints[0]);
  byId('scan-rotate').onclick=()=>{turn=(turn+1)%4;compare();};
  byId('scan-remove').onclick=()=>{dispose();file.value='';hint.textContent='Снимок удалён из памяти страницы.';render();file.focus();};
  trim.oninput=compare;search.oninput=()=>render();
  more.onclick=()=>{count+=12;render(true);};
  render();
  const dates=$$('#calendar article'),choices=$$('#calendar [data-event]'),label=byId('calendar-position');
  function show(index){
    const n=(index+dates.length)%dates.length;
    dates.forEach((p,i)=>p.hidden=n!==i);
    choices.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===n)));
    label.textContent=(n+1)+' / '+dates.length;
    byId('calendar-back').onclick=()=>show(n-1);
    byId('calendar-forward').onclick=()=>show(n+1);
  }
  choices.forEach((b,i)=>b.onclick=()=>show(i));
  const day=core.dayOf().slice(5);
  const upcoming=choices.findIndex(b=>b.dataset.event>=day);
  show(upcoming<0?0:upcoming);revealHash();
})();
