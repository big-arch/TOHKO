(() => {
  'use strict';
  const {byId,core,ru,money,date,report,revealHash}=window.TK;
  const form=byId('economy'),result=byId('economy-summary');
  const metric=(name,value)=>'<div><dt>'+name+'</dt><dd>'+value+'</dd></div>';
  function compute(){
    byId('sold-label').value=form.elements.share.value+' %';
    if(!form.checkValidity()){
      result.textContent='Проверьте выделенные значения. Укажите целый тираж от одной пары, цену выше нуля и комиссию от 0 до 100 %.';
      return;
    }
    const args=Object.fromEntries([...new FormData(form)].map(([k,v])=>[k,+v]));
    const {qty,sell,fee}=args,{count,sum,profit,threshold}=core.batch(args);
    const balance=threshold==null?(sum?'При такой комиссии вся выручка уйдёт площадке.':'В этом примере нет ни выручки после комиссии, ни затрат.'):
      threshold>qty?'Даже весь тираж не покроет затраты. При этой цене потребуется пар: '+ru(threshold)+'.':
      'Порог окупаемости — '+ru(threshold)+' из '+ru(qty)+' пар.'+(threshold>count?' Осталось продать ещё '+ru(threshold-count)+'.':' Затраты покрыты.');
    result.innerHTML='<p class="tk-cap">После комиссии и затрат на весь тираж</p>'+
      '<strong>'+money(profit)+'</strong><p>'+balance+'</p>'+
      '<dl class="tk-metrics">'+metric('Продано, пар',ru(count))+metric('В остатке',ru(qty-count))+metric('Выручка',money(count*sell))+
      metric('Комиссия',money(count*sell*fee/100))+metric('Все затраты',money(sum))+metric('На одну пару',money(sum/qty))+'</dl>';
  }
  form.addEventListener('input',compute);form.onsubmit=ev=>{ev.preventDefault();compute();};
  form.onreset=()=>requestAnimationFrame(compute);compute();

  const raw=window.TONKO_MARKET||[],picker=byId('market-den'),period=byId('market-range'),knob=byId('market-day'),plot=byId('plot');
  const apply=byId('market-apply'),numbers=byId('market-record'),delta=byId('market-delta'),table=byId('market-table');
  const choices=[...new Set(raw.flatMap(day=>Object.keys(day.groups)))].filter(v=>/^\d+$/.test(v)).sort((a,b)=>a-b);
  picker.innerHTML='<option value="all">Все колготки</option>'+choices.map(n=>'<option value="'+n+'">'+n+' DEN</option>').join('');
  let series=[],coords=[];
  const point=()=>series[+knob.value];
  function highlight(){
    const i=+knob.value,today=point();
    if(!today)return;
    const prev=series[0];
    const diff=today.median-prev.median;
    const label=date(today.day)+' · '+money(today.median);
    knob.setAttribute('aria-valuetext',label);
    byId('market-dot').setAttribute('cx',coords[i].x);byId('market-dot').setAttribute('cy',coords[i].y);
    byId('market-stick').setAttribute('x1',coords[i].x);byId('market-stick').setAttribute('x2',coords[i].x);
    numbers.innerHTML='<dl class="tk-metrics">'+metric('Наблюдение',date(today.day))+metric('Медиана',money(today.median))+
      metric('Моделей',ru(today.count))+metric('Марок',ru(today.brands))+metric('Минимум',money(today.min))+metric('Максимум',money(today.max))+'</dl>';
    delta.textContent=i?'Относительно '+date(prev.day)+' медиана '+(diff===0?'не изменилась.':(diff>0?'выше':'ниже')+' на '+money(Math.abs(diff))+'.'):'Первое наблюдение периода.';
  }
  function chart(){
    const now=Date.parse(raw.at(-1)?.day),group=picker.value,n=+period.value;
    series=raw.filter(r=>r.groups[group]&&(!n||Date.parse(r.day)>now-n*86400000)).map(r=>({...r.groups[group],day:r.day}));
    byId('market-pairs').href='catalog.html?kind=колготки'+(group==='all'?'':'&den='+group);
    knob.disabled=series.length<2;apply.disabled=!series.length;
    if(!series.length){plot.textContent='За этот период нет полных наблюдений.';numbers.replaceChildren();delta.replaceChildren();table.replaceChildren();
      byId('market-from').textContent=byId('market-to').textContent='';return;}
    const first=series[0],last=series.at(-1),span=Date.parse(last.day)-Date.parse(first.day);
    byId('market-from').textContent=date(first.day);byId('market-to').textContent=date(last.day);
    knob.max=String(series.length-1);knob.value=knob.max;
    const peak=Math.ceil(Math.max(...series.map(r=>r.median))/100)*100;
    coords=series.map(r=>({x:span?15+970*(Date.parse(r.day)-Date.parse(first.day))/span:500,y:236-205*r.median/peak}));
    const path=coords.map(q=>q.x.toFixed(2)+','+q.y.toFixed(2)).join(' ');
    const dots=coords.map(q=>'<circle cx="'+q.x+'" cy="'+q.y+'" r="3" />').join('');
    plot.innerHTML='<span>'+money(peak)+'</span><svg viewBox="0 0 1000 250" aria-hidden="true" preserveAspectRatio="none">'+
      '<path d="M15 31H985 M15 133.5H985 M15 236H985" stroke="currentColor" opacity=".22"/>'+
      '<polygon fill="currentColor" opacity=".07" points="'+coords[0].x+',236 '+path+' '+coords.at(-1).x+',236"/>'+
      '<polyline points="'+path+'" fill="none" stroke="currentColor" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'+
      '<g fill="currentColor">'+dots+'</g><line id="market-stick" y1="18" y2="236" stroke="currentColor" stroke-dasharray="6 4" />'+
      '<circle id="market-dot" cy="0" cx="0" r="9" stroke="white" stroke-width="3" fill="currentColor"/></svg><span>0 ₽</span>';
    table.innerHTML=series.slice().reverse().map(d=>'<tr><th scope="row">'+date(d.day)+'</th>'+[d.count,d.brands,d.min,d.median,d.max].map(v=>'<td>'+ru(v)+'</td>').join('')+'</tr>').join('');
    highlight();
  }
  function over(ev){
    if(!series.length)return;
    const rect=plot.getBoundingClientRect(),x=(ev.clientX-rect.left)/rect.width*1000;
    const index=coords.reduce((best,p,i)=>Math.abs(p.x-x)<Math.abs(coords[best].x-x)?i:best,0);
    if(+knob.value!==index){knob.value=String(index);highlight();}
  }
  plot.onpointermove=ev=>{if(ev.pointerType==='mouse'||ev.buttons)over(ev);};
  plot.onpointerdown=over;picker.onchange=period.onchange=chart;knob.oninput=highlight;
  apply.onclick=()=>{
    if(!point())return;
    const input=form.elements.sell;
    input.value=String(point().median);compute();
    byId('cost').scrollIntoView({block:'start',behavior:'instant'});input.focus({preventScroll:true});
    report('В расчёт внесена медиана за '+date(point().day)+'.');
  };
  chart();revealHash();
})();
