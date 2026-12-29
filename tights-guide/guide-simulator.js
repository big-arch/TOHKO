/* A self-contained fitting session. Only the parameters the reader chooses to
   share go in a link. Renderers load on approach, never in the guide's head. */
(() => {
  'use strict';
  const base={
    kind:'tights',tint:'#16141c',skin:'#ecb797',pattern:'plain',den:20,gloss:2,knit:1,
    band:'lace',toe:1,cut:'slit',length:32,folds:20,check:0,wool:'#17161c',stance:'straight',shoe:'pump',heel:10,patent:'#100e17',
    light:'studio',tension:35,elastic:55,view:'all',wind:0,yaw:0,pitch:8,zoom:1
  };
  const presets=[
    ['Вуаль',15,'#c99265',1],['Классика',20,base.tint,2],
    ['Сияние',30,'#353441',4],['Плотные',120,'#100f17',0]
  ];
  const colours={
    tint:[[base.tint,'Чёрный'],['#353441','Графит'],['#593026','Кофе'],['#c99265','Бежевый'],
      ['#f7ecda','Молочный'],['#751838','Бордо'],['#193974','Синий']],
    patent:[[base.patent,'Чёрный'],['#571024','Бордовый'],['#ab1825','Алый'],['#583225','Шоколадный'],
      ['#bf8c74','Бежевый'],['#e6d7c0','Айвори'],['#162144','Синий']],
    wool:[[base.wool,'Ночной синий'],['#17161c','Чёрный'],['#686876','Дымчатый'],
      ['#71283b','Вишня'],['#305247','Хвоя'],['#b58e71','Кэмел'],['#dbcbb1','Песочный']],
    skin:[['#f7d6bd','Фарфор'],[base.skin,'Светлый'],['#d4956b','Золотистый'],
      ['#b17351','Оливковый'],['#864f38','Бронзовый'],['#5d3427','Тёмный'],['#38201b','Глубокий']]
  };
  const fields={
    kind:['Изделие',[['tights','Колготки'],['stockings','Чулки'],['overknee','Гольфины']]],
    den:['Плотность нити, DEN',[5,10,15,20,30,40,60,80,120,200]],
    tint:['Цвет',colours.tint],
    gloss:['Блеск',[[0,'Матовый'],[1,'Мягкий'],[2,'Сатин'],[3,'Глянец'],[4,'Лак']]],
    pattern:['Рисунок',[['plain','Гладкие'],['dot','Горошек'],['net','Сетка'],['seam','Шов'],['rib','Рубчик']]],
    band:['Верхний край',[['plain','Тонкий'],['piping','Плотный'],['lace','Кружево']]],
    skin:['Тон кожи',colours.skin],
    stance:['Положение ног',[['straight','Прямо'],['step','Полушаг'],['wide','Шире']]],
    cut:['Одежда',[['slit','С разрезом'],['skirt','Плиссе'],['shorts','Шорты']]],
    length:['Длина юбки, см',[32,37,42,50]],
    folds:['Складки',[12,16,20,24,32]],
    wool:['Цвет одежды',colours.wool],
    check:['Клетка',[[0,'Без клетки'],[1,'Лесная'],[2,'Вишнёвая'],[3,'Песочная']]],
    shoe:['Обувь',[['pump','Шпильки'],['loafer','Лоферы'],['flat','Балетки'],['bare','Без обуви']]],
    heel:['Высота каблука',[[7,'7 см'],[10,'10 см']]],
    patent:['Цвет лодочек',colours.patent],
    toe:['Мысок',[[0,'Прозрачный'],[1,'Усиленный']]],
    light:['Свет',[['studio','Студийный'],['window','Боковой'],['evening','Контровой']]],
    wind:['Ветер',[[0,'Штиль'],[1.6,'Лёгкий'],[3.6,'Порывы']]],
    knit:['Петли полотна',[[1.4,'Мелкие'],[1,'Средние'],[.46,'Крупные']]],
    view:['Ракурс',[['all','Весь образ'],['hem','Юбка'],['band','Край'],['knee','Колено'],['shin','Голень'],['foot','Стопа']]]
  };
  const sliders={elastic:'Скорость возврата',tension:'Натяжение ткани'};
  const limits={elastic:[0,100],tension:[0,100],yaw:[-180,180],pitch:[2,24],zoom:[.82,3.2]};
  const tabs=[
    ['Ткань',['kind','den','tint','gloss','pattern','band']],
    ['Образ',['stance','shoe','heel','patent','toe','cut','length','folds','wool','check','skin']],
    ['Движение',['light','wind','knit','tension','elastic']]
  ];
  const clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
  const wrap=n=>((n+180)%360+360)%360-180;
  const isColor=v=>/^#[0-9a-f]{6}$/i.test(v);
  const options=name=>fields[name][1].map(item=>Array.isArray(item)?item:[item,String(item)]);
  function preset(index){
    const [,den,tint,gloss]=presets[index];
    return {den,tint,gloss,pattern:'plain',knit:1};
  }
  function encode(s,href){
    const url=new URL(href);
    url.search='';url.hash='simulator';
    const pairs=[];
    for(const key of Object.keys(base)){
      let val=s[key];
      if(Object.hasOwn(limits,key))val=Number(val.toFixed(2));
      if(base[key]!==val)pairs.push(key+'~'+String(val).replace('#',''));
    }
    if(pairs.length)url.searchParams.set('sim',pairs.join('_'));
    return url.href;
  }
  function decode(search){
    const s={...base};
    const packed=new URLSearchParams(search).get('sim')||'';
    for(const field of packed.slice(0,620).split('_')){
      const [key,v]=field.split('~');
      if(!Object.hasOwn(base,key)||!v)continue;
      if(Object.hasOwn(colours,key)){
        if(isColor('#'+v))s[key]='#'+v.toLowerCase();
      }else if(Object.hasOwn(limits,key)){
        const n=Number(v), [min,max]=limits[key];
        if(Number.isFinite(n)&&n>=min&&n<=max)s[key]=key==='zoom'?n:Math.round(n);
      }else{
        const selected=options(key).find(([x])=>String(x)===v);
        if(selected)s[key]=selected[0];
      }
    }
    return s;
  }
  function covered(s){
    const hem=102-s.length+(s.cut==='shorts'?7:0);
    return s.kind!=='tights'&&hem<(s.kind==='stockings'?68:60);
  }
  // A cutaway detail should not overwrite the outfit the reader selected.
  function shown(s){
    return s.view==='band'&&covered(s)?{...s,cut:'shorts',length:32}:s;
  }
  function guidance(s) {
    if(shown(s)!==s)return 'Здесь верхний край показан с короткими шортами. Вернитесь к общему плану, чтобы увидеть выбранную одежду.';
    if(s.view==='foot'&&s.shoe==='pump')return 'На вкладке «Образ» смените высоту каблука. Сравните изгиб стопы и посмотрите, где край лодочек встречается с колготками.';
    if(s.view==='foot'&&s.shoe==='bare')return s.toe?
      'Усиленный мысок виден по более плотной полосе. Сравните его с прозрачным на вкладке «Образ».':
      'Прозрачный мысок меньше выделяется в открытой обуви. Проверьте на фото, где заканчивается шов.';
    if(s.pattern==='seam')return 'Поверните модель спиной. Сравните, как линия шва проходит по икре и где она встречается с пяткой.';
    if(s.view==='shin'&&s.zoom>1.8)return 'Петли показаны в условном масштабе. Переключите их размер на вкладке «Движение» и сравните поверхность на одном участке голени.';
    if(s.view==='hem'&&s.cut==='slit')return 'Боковой разрез открывает часть бедра. Посмотрите, как он смотрится с разной длиной юбки и в полушаге.';
    if(s.view==='hem')return 'Поводите за край одежды. На вкладке «Образ» можно менять длину и сравнивать сочетания с обувью.';
    if(s.kind!=='tights')return (s.kind==='stockings'?'Чулки заканчиваются на бедре. ':'Гольфины заканчиваются выше колена. ')+
      (covered(s)?'Одежда закрывает край. Нажмите «Край», чтобы увидеть его с короткими шортами.':'Выберите ракурс «Край» и сравните тонкую, плотную и кружевную отделку.');
    if(s.pattern==='net')return 'Приблизьте голень и потяните сетку вбок. Обратите внимание на форму ячеек на натянутом участке.';
    if(s.pattern==='dot')return 'Сравните горошек на икре и у щиколотки. При растяжении расстояние между точками увеличивается.';
    if(s.pattern==='rib')return 'Поверните модель к боковому свету. Посмотрите, как меняется ширина рельефных дорожек от икры к щиколотке.';
    if(s.gloss>=3)return 'Поверните модель под светом. На округлой части голени блик заметнее. Смените покрытие на матовое в том же ракурсе.';
    if(s.den<20)return 'Сравните цвет колготок на разных тонах кожи во вкладке «Образ». Сквозь тонкое полотно виднее оттенок основы.';
    if(s.den<40)return 'На икре ткань кажется светлее, чем у щиколотки. Потяните её вбок и посмотрите на просвет.';
    if(s.den<80)return 'Приблизьте колено и сравните с 20 DEN при том же свете. Важно, насколько ровно ложится цвет на сгибе.';
    return 'Здесь тон кожи почти не виден. Переключите блеск с матового на глянцевый и сравните силуэт при боковом свете.';
  }
  if(typeof module==='object'&&module.exports){
    module.exports={base,encode,decode,options,preset,fields,guidance,shown};return;
  }

  const $=id=>document.getElementById(id), shell=$('sim-shell'),canvas=$('sim-canvas');
  if(!shell||!canvas)return;
  const one=sel=>shell.querySelector(sel),all=sel=>Array.from(shell.querySelectorAll(sel));
  const seed=JSON.parse($('guide-studio-data').textContent);
  const motion=matchMedia('(prefers-reduced-motion: reduce)');
  let state=decode(location.search), mode='pull',tab=0,spin=false;
  if(motion.matches)state.wind=0;
  const node=(tag,cls='',text='')=>{
    const el=document.createElement(tag); el.className=cls;el.textContent=text;return el;
  };
  function button(text,cls=''){
    const b=node('button',cls,text);b.type='button';return b;
  }
  const pressed=(el,on)=>el.setAttribute('aria-pressed',String(on));
  const groupNodes={};
  function fieldset(name){
    const field=node('fieldset','sim-field sim-'+name);
    groupNodes[name]=field;
    const title=node('legend','',fields[name][0]);
    const grid=node('div','sim-options');
    field.append(title,grid);
    const coloursHere=Object.hasOwn(colours,name);
    if(coloursHere){
      grid.classList.add('sim-colours');
      title.append(node('span'));
    }
    const list=options(name);
    grid.style.setProperty('--columns',Math.min(5,list.length));
    for(const [value,label] of list){
      const item=node('label');
      const input=node('input');
      input.type='radio';input.name='sim-'+name;input.value=value;
      const visual=node('span','',label);
      if(coloursHere){
        item.title=label;
        visual.style.setProperty('--swatch',value);
        visual.replaceChildren(node('span','sim-sr',label));
      }
      input.addEventListener('change',()=>{
        const data={[name]:value};
        if(state.view==='band'&&['cut','length','folds'].includes(name))data.view='all';
        if(name==='check'&&value)data.wool=['','#305247','#71283b','#b58e71'][value];
        if(name==='kind'&&value==='tights'&&state.view==='band')data.view='all';
        if(name==='pattern'&&value==='seam')data.yaw=169;
        if(name==='toe'){data.view='foot';data.zoom=1;}
        change(data);
      });
      item.append(input,visual);grid.append(item);
    }
    if(coloursHere) {
      const custom=node('input','sim-custom');
      custom.type='color';custom.setAttribute('aria-label',fields[name][0]+' — свой оттенок');
      custom.title='Свой оттенок';
      custom.oninput=()=>change({[name]:custom.value});
      grid.append(custom);
    }
    return field;
  }
  function slider(name) {
    const row=node('div','sim-slider');
    const input=node('input'),label=node('label','',sliders[name]),output=node('output');
    input.type='range';input.id='sim-'+name;input.min=0;input.max=100;
    label.htmlFor=input.id;output.htmlFor.add(input.id);
    label.append(output);row.append(label,input);
    input.oninput=()=>change({[name]:Number(input.value)});
    groupNodes[name]=row;
    return row;
  }
  function initUI(){
    const samples=node('div','sim-presets');
    samples.setAttribute('role','group');samples.setAttribute('aria-label','Готовые сочетания');
    presets.forEach(([name,den],i)=>{
      const item=button('');
      item.append(node('i'),node('span','',name),node('small','',den+' DEN'));
      item.onclick=()=>change(preset(i));
      samples.append(item);
    });
    tabs.forEach(([name,fields],i)=>{
      const b=button(name);b.setAttribute('role','tab');b.id='sim-tab-'+i;
      const pane=node('div','sim-pane');
      pane.id='sim-sheet-'+i;
      pane.setAttribute('role','tabpanel');
      pane.setAttribute('aria-labelledby',b.id);
      b.setAttribute('aria-controls',pane.id);
      b.onclick=()=>selectTab(i);
      b.onkeydown=e=>{
        const step={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:tabs.length-1}[e.key];
        if(step===undefined)return;
        e.preventDefault();selectTab((step+tabs.length)%tabs.length);$('sim-tab-'+tab).focus();
      };
      one('.sim-tabs').append(b);one('.sim-sheets').append(pane);
      if(!i)pane.append(samples);
      for(const key of fields)pane.append(Object.hasOwn(sliders,key)?slider(key):fieldset(key));
      if(i===2){
        const auto=button('Вращать автоматически','sim-auto sim-turntable');
        auto.onclick=()=>{spin=!spin;sync();request();};
        const help=node('p','sim-help','Для проверки натяжения потяните за ткань. Чем оно выше, тем меньше растягивается полотно при том же движении.');
        const keys=node('details','sim-keyboard');
        keys.append(node('summary','','Управление с клавиатуры'),node('p','','Перейдите на модель клавишей Tab. '+$('sim-keys').textContent));
        const macro=button('Рассмотреть вязку','sim-auto sim-macro');
        macro.onclick=()=>change({view:'shin',zoom:2.05});
        const buttons=node('div','sim-compare-yarn');
        buttons.append(macro,auto);
        pane.append(buttons,help,keys);
      }
    });
    for(const [id,label] of options('view')){
      const b=button(label);b.dataset.viewId=id;
      b.onclick=()=>{
        if(id==='band'&&covered(state)){
          change({view:id,zoom:1});
          $('sim-note').textContent='Шорты показаны только для просмотра края';
        }else change({view:id,zoom:1});
      };
      one('.sim-angles').append(b);
    }
    all('[data-tool]').forEach(b=>b.onclick=()=>{mode=b.dataset.tool;sync();});
    selectTab(0);
  }
  function selectTab(index){
    tab=index;
    tabs.forEach((_,i)=>{
      const b=$('sim-tab-'+i);
      b.tabIndex=i===index?0:-1;
      b.setAttribute('aria-selected',String(i===index));
      $('sim-sheet-'+i).hidden=i!==index;
    });
  }

  function sync(){
    for(const [name,field] of Object.entries(groupNodes)){
      if(Object.hasOwn(sliders,name)){
        field.querySelector('input').value=state[name];
        field.querySelector('output').value=state[name]+' / 100';
        continue;
      }
      field.querySelectorAll('input[type=radio]').forEach(r=>r.checked=r.value===String(state[name]));
      if(Object.hasOwn(colours,name)){
        const option=options(name).find(([x])=>x===state[name]);
        field.querySelector('legend span').textContent=option?.[1]||state[name];
        const custom=field.querySelector('.sim-custom');
        custom.value=state[name];custom.classList.toggle('chosen',!option);
      }
    }
    groupNodes.band.hidden=state.kind==='tights';
    groupNodes.folds.hidden=state.cut!=='skirt';
    groupNodes.heel.hidden=groupNodes.patent.hidden=state.shoe!=='pump';
    groupNodes.toe.hidden=state.shoe!=='bare';
    groupNodes.length.querySelector('legend').textContent=state.cut!=='shorts'?'Длина юбки, см':'Длина шорт, см';
    groupNodes.length.querySelectorAll('label span').forEach((n,i)=>{
      n.textContent=String(options('length')[i][0]-(state.cut==='shorts'?7:0));
    });
    all('.sim-presets button').forEach((b,i)=>pressed(b,Object.entries(preset(i)).every(([k,v])=>state[k]===v)));
    all('.sim-angles button').forEach(b=>{
      const k=b.dataset.viewId;
      b.hidden=k==='band'&&state.kind==='tights';
      if(k==='hem')b.textContent=state.cut!=='shorts'?'Юбка':'Шорты';
      if(k==='band'){
        b.title=covered(state)?'Показать край с короткими шортами':'Верхний край';
        b.setAttribute('aria-label',b.title);
      }
      pressed(b,state.view===k);
    });
    all('[data-tool]').forEach(b=>pressed(b,b.dataset.tool===mode));
    canvas.dataset.tool=mode;
    one('.sim-stage').classList.toggle('sim-feet',state.view==='foot');
    const auto=one('.sim-turntable');
    auto.textContent=spin?'Остановить вращение':'Вращать автоматически';
    pressed(auto,spin);
    $('sim-hint').textContent=mode==='pull'?
      'Потяните ткань на ноге и отпустите. Ведите по фону, чтобы повернуть модель.':
      'Ведите по модели для поворота. Меняйте масштаб двумя пальцами или кнопками + и −.';
    if(shown(state)!==state)$('sim-hint').textContent='Край показан с короткими шортами. «Весь образ» вернёт выбранную одежду.';
    $('sim-den').textContent=state.den;
    $('sim-advice').textContent=guidance(state);
    const current=['kind','tint','pattern','gloss','view','shoe','stance'].map(k=>options(k).find(([x])=>x===state[k])?.[1]||'Свой цвет');
    if(state.view==='hem'&&state.cut==='shorts')current[4]='Шорты';
    if(state.shoe==='pump'){
      const color=options('patent').find(([v])=>v===state.patent)?.[1]||'Свой цвет';
      current[5]='Лодочки, каблук '+state.heel+' см, цвет — '+color.toLowerCase();
    }
    canvas.setAttribute('aria-label','3D-модель. '+current[0]+', '+state.den+' DEN. '+current.slice(1).join(', '));
    const catalog=$('sim-catalog');
    if(state.kind==='tights'&&seed.catalogDen.includes(state.den)){
      catalog.href='catalog.html?'+new URLSearchParams({kind:'колготки',den:state.den})+'#catalog-collection';
      catalog.textContent='В каталоге · '+state.den+' DEN →';
    }else{
      catalog.href='#examples';catalog.textContent='Смотреть фотографии ↓';
    }
    $('sim-compare').hidden=state.den>120;
    $('sim-compare').textContent=state.den===20?'В лабораторию DEN ↓':'Сравнить с 20 DEN ↓';
    $('sim-share').hidden=true;
    $('sim-note').textContent='';
  }

  const dialog=$('sim-dialog'), desk=one('.sim-layout');
  const status=$('sim-load'),fallback=$('sim-backup');
  let engine,studio,model,preview,loading=false,visible=false,disconnected=false,failed=false;
  let raf=0,tick=0,windTime=0,contact=null,effect=null,flight=null;
  let pose,previousYaw=state.yaw;
  const rect=()=>canvas.getBoundingClientRect();
  const pointers=new Map();
  const request=()=>{
    if(!raf&&visible&&!document.hidden&&studio&&!disconnected)raf=requestAnimationFrame(paint);
  };
  function clearTug(){
    contact=effect=null;
    canvas.classList.remove('sim-held');
    canvas.removeAttribute('data-stretching');
  }
  function change(changes,instant=false) {
    const old=state;
    state={...state,...changes};
    if(state.kind==='tights'&&state.view==='band')state.view='all';
    if(state.view!==old.view&&changes.zoom===undefined)state.zoom=1;
    if(old.view!==state.view||old.zoom!==state.zoom||old.yaw!==state.yaw||old.shoe!==state.shoe||old.heel!==state.heel||old.stance!==state.stance||
       old.length!==state.length||old.folds!==state.folds||old.cut!==state.cut||old.kind!==state.kind||instant){
      clearTug();spin=false;
      if(studio){
        const end=engine.framing(state,model);
        if(instant||motion.matches){flight=null;pose=end;previousYaw=state.yaw;}
        else flight={from:pose,to:end,start:performance.now(),fromYaw:previousYaw,
          delta:wrap(state.yaw-previousYaw),zoom:old.zoom};
      }
    }
    sync();request();
  }
  function haltTurn(){
    if(spin){spin=false;sync();}
    if(flight){flight=null;pose=engine.framing(state,model);state.yaw=previousYaw;}
  }
  function move(yaw,pitch,zoom){
    haltTurn();
    state.yaw=previousYaw=wrap(yaw);state.pitch=clamp(pitch,...limits.pitch);state.zoom=clamp(zoom,...limits.zoom);
    $('sim-share').hidden=true;$('sim-note').textContent='';
    request();
  }
  function magnify(by){move(state.yaw,state.pitch,state.zoom*by);}
  function resetView(){
    change({view:'all',yaw:base.yaw,pitch:base.pitch,zoom:1});
  }
  function release(){
    if(contact?.hit&&canvas.dataset.stretching){
      brush(.034,true);
      effect={start:performance.now(),type:'release'};
    }
    contact=null;
    canvas.classList.remove('sim-held');
    request();
  }
  function stretch(hit,dx,dy) {
    brush(Math.hypot(dx-(contact?.dx||0),dy-(contact?.dy||0)));
    if(contact){contact.dx=dx;contact.dy=dy;}
    studio.pull(hit,dx,dy,state);
    canvas.dataset.stretching=hit.panel.kind;
    request();
  }
  function demo(){
    if(!studio||disconnected)return;
    if(flight||state.view==='hem'||state.view==='band'||state.view==='foot'){
      change({view:'all',zoom:1},true);
    }
    haltTurn();clearTug();
    effect={type:'demo',start:performance.now()};
    request();
  }
  function animate(now){
    let force=contact?.hit&&canvas.dataset.stretching?1:0;
    if(effect){
      const elapsed=Math.max(0,(now-effect.start)/1000);
      if(effect.type==='demo'){
        if(!effect.hit){
          // Paint the target pose first, so picking never uses an earlier zoom.
          effect.hit=studio.target(state);
          if(!effect.intro&&effect.hit)brush(.034);
          if(!effect.hit){clearTug();return 0;}
        }
        const dist=effect.intro ? .24 : state.view==='all' ? .31 : .54;
        const progress=motion.matches?1:1-(1-clamp(elapsed/.42,0,1))**2;
        if(!effect.extended){
          studio.pull(effect.hit,-dist*progress,.027*progress,state);
          effect.extended=progress===1;
          canvas.dataset.stretching=effect.hit.panel.kind;
        }
        if(!effect.intro&&elapsed>=.92&&!effect.sounded){effect.sounded=true;brush(.03,true);}
        force=elapsed<.92?1:(motion.matches?0:model.recoil(elapsed-.92,state.elastic));
      }else if(effect.type==='release'){
        force=motion.matches?0:model.recoil(elapsed,state.elastic);
      }
      if(force===0)clearTug();
    }
    return force;
  }

  function paint(now){
    raf=0;
    if(!visible||document.hidden||disconnected||!studio)return;
    const {width,height}=rect();
    if(!width||!height)return;
    const delta=tick?clamp((now-tick)/1000,0,.05):0;
    tick=now;
    let zoom=state.zoom;
    if(flight){
      const t=clamp((now-flight.start)/460,0,1),ease=t*t*(3-2*t);
      pose=flight.from.map((v,i)=>v+(flight.to[i]-v)*ease);
      previousYaw=flight.fromYaw+flight.delta*ease;
      zoom=flight.zoom+(zoom-flight.zoom)*ease;
      if(t===1)flight=null;
    }else if(spin&&!contact){
      state.yaw=previousYaw=wrap(state.yaw+delta*21);
    }
    if(state.wind)windTime+=delta;
    const detailed=state.view!=='all'||zoom>1.15;
    one('.sim-stage').classList.toggle('sim-close',detailed);
    const frame={
      width,height,dpr:Math.min(1.6,window.devicePixelRatio||1,1540/width,1400/height),
      pose,yaw:previousYaw,pitch:state.pitch,zoom,wind:state.wind,time:windTime,power:0
    };
    try{
      const look=shown(state);
      if(effect?.type==='demo'&&!effect.hit)studio.draw(look,frame);
      frame.power=animate(now);
      studio.draw(look,frame);
    }catch(e){unavailable(e);return;}
    if(!fallback.hidden){
      fallback.hidden=true;
      $('choice-sim').hidden=false;
      one('.sim-actions').hidden=one('.sim-fine').hidden=false;
      shell.classList.remove('sim-pending');
      preview?.observe(canvas);
    }
    if(effect||flight||spin||state.wind)request();
    else tick=0;
  }
  function cancel(){
    cancelAnimationFrame(raf);raf=tick=0;pointers.clear();clearTug();
  }
  function unavailable(error){
    cancel();quiet();failed=true;
    if(dialog.open)dialog.close();
    studio?.dispose();studio=null;
    $('choice-sim').hidden=true;
    desk.hidden=one('.sim-actions').hidden=one('.sim-fine').hidden=true;
    shell.classList.remove('sim-pending');
    status.textContent='На этом устройстве 3D пока недоступно. Здесь два ракурса одной пары. Нажмите на фото для увеличения или перейдите к сравнению тканей ниже.';
    fallback.hidden=false;
    if(error)console.warn('ТОНКО · 3D',error.message);
  }
  async function open(){
    if(loading||studio||disconnected||failed)return;
    loading=true;
    try{
      const context=canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'});
      if(!context){unavailable();return;}
      status.textContent='Загружаем 3D-модель…';
      const load=name=>import('./'+name+'?v='+seed.simulator[name]);
      [model,engine]=await Promise.all([load('guide-figure.mjs'),load('guide-renderer.mjs')]);
      if(disconnected)return;
      studio=engine.createStudio(canvas,context,model);
      shell.classList.add('sim-pending');
      desk.hidden=false;pose=engine.framing(state,model);
      request();
    }catch(e){unavailable(e);}
    finally{loading=false;}
  }

  function pinch(){
    const [a,b]=Array.from(pointers.values());
    return Math.max(1,Math.hypot(a.x-b.x,a.y-b.y));
  }
  canvas.onpointerdown=e=>{
    if(!studio||e.button!==0||pointers.size>=2)return;
    const x=e.clientX,y=e.clientY;
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,{x,y});haltTurn();clearTug();
    if(pointers.size===2){contact={pinch:pinch(),zoom:state.zoom};request();return;}
    const r=rect();
    const hit=mode==='pull'&&studio.pick(2*(x-r.left)/r.width-1,1-2*(y-r.top)/r.height,state);
    contact={x,y,hit,yaw:state.yaw,pitch:state.pitch};
    canvas.classList.add('sim-held');
    request();
  };
  canvas.onpointermove=e=>{
    if(!contact||!pointers.has(e.pointerId))return;
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(contact.pinch){move(state.yaw,state.pitch,contact.zoom*pinch()/contact.pinch);return;}
    const dx=e.clientX-contact.x,dy=e.clientY-contact.y;
    const r=rect();
    if(contact.hit)stretch(contact.hit,2*dx/r.height,-2*dy/r.height);
    else move(contact.yaw-260*dx/r.width,contact.pitch+50*dy/r.height,state.zoom);
  };
  function pointerEnd(e) {
    if(!pointers.delete(e.pointerId))return;
    if(!pointers.size||contact?.pinch)release();
  }
  canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=pointerEnd;
  canvas.addEventListener('wheel',e=>{
    // Normal page scrolling works until the visitor explicitly focuses the canvas.
    if(document.activeElement!==canvas||e.ctrlKey||e.metaKey)return;
    e.preventDefault();
    magnify(Math.exp(-clamp(e.deltaY,-100,100)*.0022));
  },{passive:false});
  const keys={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]};
  canvas.onkeydown=e=>{
    if(!studio||e.ctrlKey||e.altKey||e.metaKey)return;
    const dir=keys[e.key];
    if(dir){
      if(e.shiftKey){
        if(e.repeat){e.preventDefault();return;}
        haltTurn();clearTug();
        const hit=studio.target(state);
        if(hit){
          contact={hit,key:e.key};
          stretch(hit,dir[0]*.32,dir[1]*.25);
        }
      }else move(state.yaw+dir[0]*10,state.pitch+dir[1]*3,state.zoom);
    }else if(e.key==='+'||e.key==='=')magnify(1.2);
    else if(e.key==='-'||e.key==='−')magnify(1/1.2);
    else if(e.key==='Home')resetView();
    else if(e.key==='Enter'||e.key===' '){if(!e.repeat)demo();}
    else return;
    e.preventDefault();
  };
  canvas.onkeyup=e=>{if(contact?.key&&(e.key===contact.key||e.key==='Shift'))release();};
  canvas.onblur=()=>{if(contact?.key)release();};
  window.addEventListener('blur',()=>{if(contact){pointers.clear();release();}});
  canvas.addEventListener('webglcontextlost',event=>{
    event.preventDefault();disconnected=true;unavailable();
  });
  canvas.addEventListener('webglcontextrestored',()=>{disconnected=failed=false;open();});

  const action=type=>one('[data-do="'+type+'"]');
  // Short, filtered noise bursts follow fabric speed. Nothing is started
  // on load, and a shared look never enables sound on the receiving device.
  const sound=action('sound');
  const Context=window.AudioContext||window.webkitAudioContext;
  let audio=null,grain=null,lastRustle=-1;
  sound.hidden=!Context;
  function quiet(){
    audio?.close().catch(()=>{});
    audio=grain=null;lastRustle=-1;
    pressed(sound,false);sound.title='Включить шорох ткани';
  }
  function brush(speed,release=false){
    if(!audio||audio.state!=='running'||speed<.003)return;
    const time=audio.currentTime;
    if(!release&&time-lastRustle<.05)return;
    lastRustle=time;
    const src=audio.createBufferSource(),filter=audio.createBiquadFilter(),gain=audio.createGain();
    const volume=clamp(speed*2,.012,.075);
    src.buffer=grain;
    src.playbackRate.value=.85+.4*Math.random();
    filter.type='bandpass';filter.Q.value=release?1.15:.73;
    const hz=(release?1580:3280)-Math.min(700,state.den*4.2);
    filter.frequency.setValueAtTime(hz,time);
    filter.frequency.exponentialRampToValueAtTime(hz*.47,time+.115);
    gain.gain.setValueAtTime(0,time);
    gain.gain.linearRampToValueAtTime(volume,time+(release ? .008 : .028));
    gain.gain.exponentialRampToValueAtTime(.0001,time+(release ? .155 : .22));
    src.connect(filter).connect(gain).connect(audio.destination);
    src.start(time,Math.random()*.11);src.stop(time+.25);
  }
  sound.onclick=async()=>{
    if(audio){quiet();return;}
    try{
      const ctx=audio=new Context();
      grain=ctx.createBuffer(1,Math.floor(ctx.sampleRate*.56),ctx.sampleRate);
      const data=grain.getChannelData(0);
      for(let i=0;i<data.length;i++)data[i]=Math.random()*2-1;
      await ctx.resume();
      if(audio!==ctx)return;
      pressed(sound,true);sound.title='Выключить шорох ткани';
      brush(.023);
    }catch{
      quiet();$('sim-note').textContent='Браузер не разрешил звук';
    }
  };
  window.addEventListener('pagehide',quiet);
  action('closer').onclick=()=>magnify(1.19);
  action('further').onclick=()=>magnify(1/1.19);
  action('home').onclick=resetView;
  action('demo').onclick=demo;
  action('reset').onclick=()=>{
    mode='pull';quiet();selectTab(0);change({...base},true);
    $('sim-note').textContent='Исходный образ восстановлен';
  };
  action('share').onclick=async()=>{
    if(spin)haltTurn();
    const link=encode(state,location.href);
    try{
      await navigator.clipboard.writeText(link);
      $('sim-note').textContent='Ссылка на образ скопирована';
    }catch{
      $('sim-share').hidden=false;
      $('sim-link').value=link;$('sim-link').select();
    }
  };
  $('sim-compare').onclick=()=>{
    const den=$('lab-den');
    den.value=state.den;
    den.dispatchEvent(new Event('input',{bubbles:true}));
    const knit=['dot','net'].includes(state.pattern)?state.pattern:'plain';
    $('den-lab').querySelector('[data-knit="'+knit+'"]').click();
  };
  // Wait for the shell to return to its normal place in the guide before
  // following a link to a different chapter from the modal.
  one('.sim-paths').addEventListener('click',e=>{
    const link=e.target.closest('a[href^="#"]');
    if(!dialog.open||!link||e.shiftKey||e.altKey||e.ctrlKey||e.metaKey)return;
    e.preventDefault();
    dialog.addEventListener('close',()=>{
      location.hash=link.hash;
      document.getElementById(link.hash.slice(1))?.scrollIntoView({block:'start'});
    },{once:true});
    dialog.close();
  });
  const expand=action('expand');
  function expanded(active){
    expand.title=active?'Выйти из полноэкранного режима':'На весь экран';
    expand.setAttribute('aria-label',expand.title);
    document.documentElement.classList.toggle('sim-open',active);
    expand.focus({preventScroll:true});dock();request();
  }
  expand.onclick=()=>{
    if(dialog.open)dialog.close();
    else {
      dialog.append(shell);
      dialog.showModal();expanded(true);
    }
  };
  dialog.addEventListener('close',()=>{
    dialog.before(shell);
    expanded(false);
  });
  if(state.kind==='tights'&&state.view==='band')state.view='all';
  initUI();sync();
  // Reserve the final layout before anchor scrolling. The photo fallback
  // shares its grid cell while the camera and GPU shaders are being prepared.
  shell.classList.add('sim-pending');
  desk.hidden=one('.sim-actions').hidden=one('.sim-fine').hidden=false;
  all('#sim-backup [data-choice-shot]').forEach(anchor=>{
    anchor.dataset.angles='t48_6 t48_3';
    window.TonkoGuide?.zoomLink(anchor,anchor.dataset.choiceShot);
  });
  const suggested=$('choice-sim');
  suggested.hidden=typeof WebGL2RenderingContext==='undefined'||!window.TonkoGuide;
  suggested.onclick=()=>{
    const answers=Object.fromEntries(new FormData($('studio-picker')));
    const {den}=window.TonkoGuide.recommend(answers);
    if(!den)return;
    selectTab(0);
    change({kind:'tights',den,pattern:answers.look==='pattern'?'dot':'plain',
      view:'all',zoom:1,yaw:base.yaw,pitch:base.pitch},true);
  };
  motion.addEventListener('change',()=>{
    if(motion.matches){spin=false;state.wind=0;change({},true);}
  });
  document.addEventListener('visibilitychange',()=>{if(document.hidden)cancel();else request();});
  window.addEventListener('pagehide',cancel);
  window.addEventListener('pageshow',request);
  // Retain the original grid row when the view docks. Scrolling a focused
  // control to the middle of a small screen must never hide it under the model.
  // Show the gesture once, only when most of the scene actually enters
  // the viewport. A touch or key takes precedence immediately.
  if('IntersectionObserver' in window&&!motion.matches&&!navigator.connection?.saveData&&
     !new URLSearchParams(location.search).has('sim')){
    preview=new IntersectionObserver(([entry])=>{
      if(!studio||entry.intersectionRatio<.60)return;
      preview?.disconnect();preview=null;
      if(document.hidden||motion.matches||effect||contact)return;
      effect={type:'demo',start:performance.now(),intro:true};request();
    },{threshold:.60});
    function interrupt(){
      preview?.disconnect();preview=null;
      if(effect?.intro){clearTug();request();}
    }
    shell.addEventListener('pointerdown',interrupt,{capture:true,once:true});
    shell.addEventListener('keydown',interrupt,{capture:true,once:true});
  }
  const compact=matchMedia('(max-width: 900px) and (min-height: 691px)');
  const view=one('.sim-view');
  function dock(){
    if(!visible||desk.hidden)return;
    const y=dialog.open?0:Number.parseFloat(getComputedStyle(view).top)||0;
    const active=compact.matches&&desk.getBoundingClientRect().top<y-2;
    view.classList.toggle('sim-docked',active);
  }
  window.addEventListener('scroll',dock,{passive:true});
  dialog.addEventListener('scroll',dock,{passive:true});
  new ResizeObserver(()=>{dock();request();}).observe(canvas);
  if('IntersectionObserver' in window){
    const monitor=new IntersectionObserver(entries=>{
      visible=entries[entries.length-1].isIntersecting;
      if(!visible){cancel();return;}
      if(!studio)open();else {dock();request();}
    },{rootMargin:'90px 0px'});
    monitor.observe(shell);
  }else{visible=true;open();}
})();
