/* Load Three.js only when the sample is on screen. The CSS lab works on its own. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const lab=$('den-lab'), canvas=$('fabric-scene');
  if (!lab || !canvas) return;
  const version=JSON.parse($('guide-studio-data').textContent).fabricVersion;
  const stage=lab.querySelector('.fabric-stage'), flat=$('fabric-flat'), depth=$('fabric-depth');
  const angle=$('fabric-angle'), stretch=$('lab-stretch'), status=$('fabric-status');
  const swatch=lab.querySelector('.fabric-swatch.reference');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const flatHint=status.textContent;
  const state={knit:'plain',light:'soft'};
  let view=null, loading=false, onscreen=false, frame=0, intro=null, demo=null;
  let wantsDepth=!navigator.connection?.saveData, first=true;
  let width=0, height=0;

  function mode(active, message){
    flat.setAttribute('aria-pressed',String(!active));
    depth.setAttribute('aria-pressed',String(active));
    stage.classList.toggle('has-depth',active);
    canvas.hidden=$('fabric-tools').hidden=$('fabric-orbit').hidden=!active;
    status.textContent=message || (active?'Поверните ткань пальцем, мышью или ползунком.':flatHint);
    if(!active){
      intro=null;
      cancelAnimationFrame(frame);
      frame=0;
    }
  }
  function fallback(){
    wantsDepth=false;
    view?.dispose();
    view=null;
    mode(false,'3D недоступно. На схеме можно менять плотность, растяжение и оттенок.');
  }
  function schedule(){
    if(!frame && view && !canvas.hidden && onscreen && !document.hidden)frame=requestAnimationFrame(paint);
  }
  function measure(){
    width=stage.clientWidth;
    height=swatch.clientHeight;
    schedule();
  }
  function paint(time){
    frame=0;
    if(!view || !width || !height || !onscreen || canvas.hidden || document.hidden)return;
    let sweep=0;
    if(intro!==null){
      const t=Math.min(1,Math.max(0,(time-intro)/1900));
      sweep=1.55*Math.sin(t*Math.PI)**2;
      if(t===1)intro=null;
    }
    let tension=Number(stretch.value)/100;
    if(demo){
      const progress=demo.animation.effect.getComputedTiming().progress;
      if(progress!=null)tension+=(demo.end-tension)*(1-Math.abs(2*progress-1));
    }
    try {
      view.draw({...state,width,height,sweep,tension,angle:Number(angle.value),
        den:Number($('lab-den').value),tone:$('lab-tone').value});
    } catch {fallback();return;}
    if(intro!==null || demo?.animation.playState==='running')schedule();
  }
  async function activate(){
    if(!wantsDepth || !onscreen || loading || document.hidden)return;
    if(!view){
      loading=true;
      status.textContent='Загружаем 3D-образцы…';
      try{
        const context=canvas.getContext('webgl2',{alpha:false,antialias:false,powerPreference:'low-power'});
        if(!context || context.isContextLost())throw new Error('WebGL 2');
        const {makeFabric}=await import('./guide-fabric.mjs?v='+version);
        if(context.isContextLost())throw new Error('WebGL context lost');
        view=makeFabric(canvas,context);
      }catch{fallback();return;}
      finally{loading=false;}
    }
    if(!wantsDepth || !onscreen || document.hidden)return;
    mode(true);
    measure();
    if(first && !reduced.matches && !document.hidden && !demo)intro=performance.now();
    first=false;
  }
  depth.onclick=()=>{wantsDepth=true;activate();};
  flat.onclick=()=>{wantsDepth=false;mode(false);};
  lab.querySelector('.fabric-switch').hidden=false;
  canvas.addEventListener('webglcontextlost',event=>{
    event.preventDefault();
    fallback();
  });
  canvas.addEventListener('webglcontextrestored',()=>{
    status.textContent='3D снова доступно. Выберите «Ткань в 3D», чтобы вернуться.';
  });
  function visibility(show){
    onscreen=show;
    if(!show || document.hidden){
      intro=null;
      cancelAnimationFrame(frame);
      frame=0;
    }else if(wantsDepth)activate();
  }
  if('IntersectionObserver' in window){
    new IntersectionObserver(([entry])=>visibility(entry.isIntersecting)).observe(stage);
  }else visibility(true);
  document.addEventListener('visibilitychange',()=>visibility(onscreen));
  if('ResizeObserver' in window)new ResizeObserver(measure).observe(swatch);
  else addEventListener('resize',measure);
  function update(){
    intro=null;
    $('fabric-degrees').value=angle.value+'°';
    angle.setAttribute('aria-valuetext',angle.value+'°');
    schedule();
  }
  reduced.addEventListener('change',update);
  lab.addEventListener('input',update);
  lab.querySelectorAll('[data-den]').forEach(b=>b.addEventListener('click',update));
  lab.addEventListener('tonko-stretch',event=>{demo=event.detail;update();});
  for(const key of ['knit','light']){
    const buttons=lab.querySelectorAll('[data-'+key+']');
    for(const button of buttons)button.onclick=()=>{
      state[key]=button.dataset[key];
      for(const b of buttons)b.setAttribute('aria-pressed',String(b===button));
      update();
    };
  }

  $('fabric-zero').onclick=()=>{angle.value=0;update();};
  let origin=0;
  canvas.onpointerdown=event=>{
    if(event.button!==0 || !event.isPrimary)return;
    canvas.setPointerCapture(event.pointerId);
    origin=Number(angle.value)-event.clientX*110/width;
    update();
  };
  canvas.onpointermove=event=>{
    if(!event.isPrimary || !canvas.hasPointerCapture(event.pointerId))return;
    angle.value=String(Math.round(origin+event.clientX*110/width));
    update();
  };
})();
