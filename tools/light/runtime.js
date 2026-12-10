// Рантайм светлого движка: строит сцены из D.B и рисует кадр по времени setT(t). Всё детерминировано (кадры можно снимать в любом порядке).
const NS='http://www.w3.org/2000/svg';
const SFX=[]; window.SFX=SFX; const sfx=(t,k)=>{if(t!=null)SFX.push({t:+t.toFixed(3),k})};
const mk=(tag,attrs,par)=>{const e=document.createElementNS(NS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);if(par)par.appendChild(e);return e};
const div=(html,css,par)=>{const e=document.createElement('div');e.innerHTML=html;e.style.cssText=css;if(par)par.appendChild(e);return e};
const COL={pink:'#ff3d8b',violet:'#7a4bff',mint:'#13b894',yellow:'#ffc531',blue:'#2f7bff',red:'#ff2d55',ink:'#17123a',orange:'#ff8a1f'};
const TH=D.theme||{}; Object.assign(COL,TH.col||{}); const OUT=TH.outline||'#fff';
const C=c=>COL[c]||c||COL.violet;
const UNT=(o,t)=>o.until==null?1:cl(1-(t-o.until)/.35);
function partial(G,L){const out=[G[0]];let acc=0;for(let k=1;k<G.length;k++){const s=Math.hypot(G[k][0]-G[k-1][0],G[k][1]-G[k-1][1]);
  if(acc+s>=L){const u=(L-acc)/(s||1);out.push([G[k-1][0]+u*(G[k][0]-G[k-1][0]),G[k-1][1]+u*(G[k][1]-G[k-1][1])]);return out}acc+=s;out.push(G[k])}return out}
let seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
const UPD=[];const FIT=[]; // функции обновления: f(t)

// ---------- общие слои: kinetic-строки, эмодзи, карточки ----------
function layers(i,b,root){
  (b.lines||[]).forEach((ln,li)=>{
    const row0=div('',`position:absolute;left:0;right:0;top:${ln.y}px;text-align:center;font:900 ${ln.size||120}px Inter;letter-spacing:-3px;line-height:1.05;white-space:nowrap;color:${C(ln.c||'ink')}`,root);
    const row=document.createElement('span');row.style.display='inline-block';row0.appendChild(row);FIT.push([row0,row,ln.max||1000]);
    ln.words.forEach((w,wi)=>{
      const s=document.createElement('span');s.className='w';s.style.color=C(w.c||ln.c||'ink');
      if(w.grad){s.style.background=`linear-gradient(90deg,${C('pink')},${C('violet')})`;s.style.webkitBackgroundClip='text';s.style.color='transparent'}
      s.textContent=w.x; row.appendChild(s);
      let m=null; if(w.mk){m=document.createElement('i');m.className='mk';m.style.background=C(w.mk);m.style.opacity=.55;s.appendChild(m)}
      const t0=w.t; if(w.mk||w.big) sfx(t0,'pop');
      const rot=(wi%2?1:-1)*(8+rnd()*8);
      UPD.push(t=>{const p=(t-t0)/.42; s.style.opacity=cl(p*3);
        s.style.transform=`translateY(${(1-eo(p))*60}px) scale(${.2+.8*back(p)}) rotate(${rot*(1-eo(p))}deg)`;
        if(m)m.style.transform=`scaleX(${eo((t-t0-.18)/.3)})`;});
    });
  });
  (b.emoji||[]).forEach((e,j)=>{
    const el=div(e.e,`position:absolute;left:${e.x}px;top:${e.y}px;font-size:${e.size||150}px;filter:drop-shadow(0 14px 18px rgba(0,0,0,.2));transform-origin:50% 80%`,root);
    sfx(e.t,'pop'); const ph=rnd()*6;
    UPD.push(t=>{const p=(t-e.t)/.6; el.style.opacity=cl(p*4);
      el.style.transform=`scale(${elas(p)}) rotate(${Math.sin(t*3+ph)*10}deg) translateY(${Math.sin(t*2.2+ph)*10}px)`;});
  });
  (b.cards||[]).forEach((c,j)=>{
    const num=c.num?`<span style="display:inline-flex;width:78px;height:78px;border-radius:50%;background:${C(c.color||'pink')};color:#fff;align-items:center;justify-content:center;font:900 46px Inter;margin-right:22px;flex:none">${c.num}</span>`:'';
    const el=div(`<div class="cardx" style="display:flex;align-items:center">${num}<span>${c.text}</span></div>`,
      `position:absolute;left:${c.x}px;top:${c.y}px;${c.w?'width:'+c.w+'px;':''}background:#fff;border-radius:30px;box-shadow:0 22px 50px rgba(40,20,110,.2);padding:22px 32px;font:800 ${c.size||48}px Inter;color:#17123a;border-left:14px solid ${C(c.color||'pink')}`,root);
    sfx(c.t,'whoosh'); const dir=c.from==='left'?-1:1;
    UPD.push(t=>{const p=(t-c.t)/.55; el.style.opacity=cl(p*3);
      el.style.transform=`translateX(${dir*(1-eo(p))*700}px) rotate(${dir*(1-back(p))*-14+Math.sin(t*1.6+j)*1.2}deg)`;});
  });
  (b.photos||[]).forEach((ph,j)=>{const el=div(`<img src="${ph.img}">${ph.cap?`<div class="cap">${ph.cap}</div>`:''}`,`left:${ph.x}px;top:${ph.y}px;width:${ph.w||360}px;z-index:4`,root);el.className='photo';
    sfx(ph.t,'whoosh');const r0=ph.rot!=null?ph.rot:(j%2?6:-6),dir=ph.from==='left'?-1:ph.from==='top'?0:1;
    UPD.push(t=>{const p=(t-ph.t)/.6;const o=cl(p*4)*UNT(ph,t);el.style.opacity=o;
      el.style.transform=`translate(${dir*(1-eo(p))*900}px,${(dir===0?(1-eo(p))*-900:0)+Math.sin(t*1.5+j)*6}px) rotate(${r0+(1-back(p))*dir*25+Math.sin(t*1.1+j)*1.5}deg) scale(${ph.pulse?1+.03*Math.sin(t*5):1})`})});
  (b.bubbles||[]).forEach((bb,j)=>{const el=div(bb.text,`left:${bb.x}px;top:${bb.y}px;${bb.w?'width:'+bb.w+'px;':''}${bb.size?'font-size:'+bb.size+'px;':''}${bb.bg?'background:'+C(bb.bg)+';':''}${bb.c?'color:'+C(bb.c)+';':''}z-index:5;transform-origin:${bb.tail==='br'?'85%':'15%'} 110%`,root);
    el.className='bubble '+(bb.tail||'');sfx(bb.t,'pop');
    UPD.push(t=>{const p=(t-bb.t)/.45;el.style.opacity=cl(p*5)*UNT(bb,t);el.style.transform=`scale(${elas(p)}) rotate(${(bb.rot||0)+Math.sin(t*2+j)*1.2}deg)`})});
  (b.bursts||[]).forEach((bu,j)=>{const S=bu.size||300,n=bu.n||14;let pts='';for(let k=0;k<n*2;k++){const a=k/(n*2)*Math.PI*2,r=(k%2?.62:1)*S/2*(k%4==1?.9:1);pts+=`${S/2+Math.cos(a)*r},${S/2+Math.sin(a)*r} `}
    const el=div(`<svg width="${S}" height="${S}" style="position:absolute;left:0;top:0;overflow:visible"><polygon points="${pts}" fill="${C(bu.color||'yellow')}" stroke="${TH.outline||'#17123a'}" stroke-width="8" stroke-linejoin="round"/></svg><div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:900 ${bu.fs||S*.22}px Inter;color:${C(bu.c||'ink')};white-space:nowrap;letter-spacing:-1px">${bu.text||''}</div>`,
      `position:absolute;left:${bu.x}px;top:${bu.y}px;width:${S}px;height:${S}px;z-index:5`,root);sfx(bu.t,'stamp');SH.push(bu.t);
    UPD.push(t=>{const p=(t-bu.t)/.35;el.style.opacity=cl(p*6)*UNT(bu,t);el.style.transform=`scale(${elas(p)*(1+.04*Math.sin(t*9))}) rotate(${(bu.rot||-8)+Math.sin(t*3+j)*4}deg)`})});
  if(b.stamp){const s=b.stamp;
    const el=div(s.text,`position:absolute;left:50%;top:${s.y||560}px;white-space:nowrap;font:900 ${s.size||160}px Inter;letter-spacing:-4px;color:${C(s.color||'red')};border:16px solid ${C(s.color||'red')};border-radius:30px;padding:0 40px;background:rgba(255,255,255,.9);white-space:nowrap`,root);
    sfx(s.t,'stamp'); SH.push(s.t); FIT.push([el,el,980,1]);
    UPD.push(t=>{const p=(t-s.t)/.28; el.style.opacity=cl(p*5);
      el.style.transform=`translate(-50%,-50%) rotate(${s.rot||-9}deg) scale(${3.2-2.2*eo(p)})`;});
  }
  if(b.confetti){const t0=b.confetti; sfx(t0,'end');
    for(let k=0;k<70;k++){const x=rnd()*1080,vx=(rnd()-.5)*300,vy=-600-rnd()*700,col=Object.values(COL)[k%8],r=rnd()*360,sz=14+rnd()*16;
      const el=div('',`position:absolute;left:0;top:0;width:${sz}px;height:${sz*.6}px;background:${col};border-radius:3px`,root);
      UPD.push(t=>{const d=t-t0; if(d<0){el.style.opacity=0;return}
        el.style.opacity=d>3?0:1; const y=1150+vy*d+700*d*d; el.style.transform=`translate(${x+vx*d}px,${y}px) rotate(${r+d*500}deg)`;});}
  }
}

// ---------- график: линия рисуется, бейджи, уровни, зоны, камера ----------
function chart(i,b,root){
  const svg=$('cs'+i), cam=$('cam'+i);
  const CD=b.candles||null; // [[o,h,l,c],...] — светлые свечи, x = номер свечи
  const pts=b.pts||(CD?CD.map((c,k)=>[k,c[3]]):[]), xs=pts.map(p=>p[0]).concat(CD?[0,CD.length-1]:[]), ys=pts.map(p=>p[1]).concat(CD?CD.flatMap(c=>[c[1],c[2]]):[]);
  const R=b.box||[90,200,990,1020]; const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
  const X=x=>R[0]+(x-x0)/(x1-x0||1)*(R[2]-R[0]), Y=y=>R[3]-(y-y0)/(y1-y0||1)*(R[3]-R[1]);
  const P2=pts.map(p=>[X(p[0]),Y(p[1])]);
  const defs=mk('defs',{},svg);
  const g=mk('linearGradient',{id:'lg'+i,x1:0,x2:1},defs);mk('stop',{offset:0,'stop-color':C(b.c0||'pink')},g);mk('stop',{offset:1,'stop-color':C(b.c1||'violet')},g);
  const f=mk('filter',{id:'gl'+i,x:'-20%',y:'-20%',width:'140%',height:'140%'},defs);mk('feGaussianBlur',{stdDeviation:12},f);
  // зоны и уровни — под линией
  const zl=mk('g',{},cam), ll=mk('g',{},cam);
  (b.zones||[]).forEach(z=>{const r=mk('rect',{x:X(z.x0),y:Y(z.y1),width:X(z.x1)-X(z.x0),height:Y(z.y0)-Y(z.y1),rx:18,fill:C(z.color||'pink')},zl);
    const tx=mk('text',{x:(X(z.x0)+X(z.x1))/2,y:Y(z.y1)-18,'text-anchor':'middle','font-family':'Inter','font-weight':900,'font-size':z.size||44,fill:C(z.color||'pink')},zl);tx.textContent=z.text||'';
    sfx(z.t,'ding');UPD.push(t=>{const p=eo((t-z.t)/.4);const bl=z.blink?(.75+.25*Math.sin(t*9)):1;r.setAttribute('opacity',.32*p*bl*UNT(z,t));tx.setAttribute('opacity',p*UNT(z,t));
      r.setAttribute('transform',`translate(0 ${(1-p)*40})`)});});
  (b.levels||[]).forEach(l=>{const y=Y(l.y),c=C(l.color||'red');
    const ln=mk('line',{x1:R[0]-40,x2:R[2]+40,y1:y,y2:y,stroke:c,'stroke-width':6,'stroke-dasharray':'22 14','stroke-linecap':'round'},ll);
    const L=R[2]-R[0]+80;
    const pill=mk('g',{},ll);const w=(l.text||'').length*25+50;if(!l.text)pill.style.display='none';
    const pr=mk('rect',{x:(l.lx||R[0]),y:y+(l.below?16:-74),width:w,height:58,rx:TH.pill_r!=null?TH.pill_r:29,fill:c},pill);if(TH.outline){pr.setAttribute('stroke',TH.outline);pr.setAttribute('stroke-width',5)}
    const tx=mk('text',{x:(l.lx||R[0])+w/2,y:y+(l.below?57:-33),'text-anchor':'middle','font-family':'Inter','font-weight':900,'font-size':36,fill:'#fff'},pill);tx.textContent=l.text||'';
    sfx(l.t,'whoosh');UPD.push(t=>{const p=eo((t-l.t)/.6);ln.setAttribute('stroke-dasharray',`22 14`);ln.style.clipPath=`inset(0 ${100-100*p}% 0 0)`;ln.setAttribute('opacity',p>0?UNT(l,t):0);
      const q=back((t-l.t-.3)/.4);pill.setAttribute('opacity',cl((t-l.t-.3)*5)*UNT(l,t));pill.setAttribute('transform',`translate(${(1-q)*-300} 0)`)});});
  // свечи (появляются слева направо за reveal.dur с reveal.t)
  if(CD){const cg=mk('g',{},cam);const w=Math.max(4,(R[2]-R[0])/CD.length*0.62);const rv=b.reveal||{t:b.at,dur:1.2};sfx(rv.t,'whoosh');
    CD.forEach((c,k)=>{const up=c[3]>=c[0],col=up?(TH.up||'#13b894'):(TH.down||'#ff2d55'),x=X(k);
      const wk=mk('line',{x1:x,x2:x,y1:Y(c[1]),y2:Y(c[2]),stroke:col,'stroke-width':Math.max(2,w*0.16),'stroke-linecap':'round'},cg);
      const top=Y(Math.max(c[0],c[3])),bot=Y(Math.min(c[0],c[3]));
      const bd=mk('rect',{x:x-w/2,y:top,width:w,height:Math.max(3,bot-top),rx:Math.min(6,w/3),fill:col},cg);if(TH.cstroke){bd.setAttribute('stroke',TH.outline||'#111');bd.setAttribute('stroke-width',TH.cstroke);wk.setAttribute('stroke',TH.outline||'#111')}
      const tk=rv.t+rv.dur*k/CD.length;
      UPD.push(t=>{const p=back((t-tk)/.35);const o=cl((t-tk)*8)*(b.candles_until==null?1:cl(1-(t-b.candles_until)/.4));
        [wk,bd].forEach(e=>{e.setAttribute('opacity',o);e.setAttribute('transform',`translate(0 ${(1-Math.min(1,p))*40})`)})});});}
  // линия: подсветка + основная
  let d='M'+P2.map(p=>p.join(',')).join(' L');
  const glow=mk('path',{d,fill:'none',stroke:`url(#lg${i})`,'stroke-width':26,opacity:.35,filter:`url(#gl${i})`,'stroke-linejoin':'round','stroke-linecap':'round'},cam);
  const main=mk('path',{d,fill:'none',stroke:`url(#lg${i})`,'stroke-width':12,'stroke-linejoin':'round','stroke-linecap':'round'},cam);
  const cum=[0];for(let k=1;k<P2.length;k++)cum.push(cum[k-1]+Math.hypot(P2[k][0]-P2[k-1][0],P2[k][1]-P2[k-1][1]));
  const TL=cum[cum.length-1];[glow,main].forEach(e=>{e.setAttribute('stroke-dasharray',TL+' '+TL)});
  const tip=mk('circle',{r:16,fill:'#fff',stroke:C(b.c1||'violet'),'stroke-width':8},cam);
  const draws=b.draw||[]; // [{t, to:index, dur}]
  draws.forEach(dw=>sfx(dw.t,'tick'));
  const lenAt=t=>{let L=0;for(const dw of draws){const from=L;const target=cum[dw.to];if(t<dw.t)return from;const p=eio((t-dw.t)/(dw.dur||.8));L=from+(target-from)*p;if(p<1)return L}return L};
  const ptAt=L=>{for(let k=1;k<cum.length;k++)if(L<=cum[k]+1e-6){const u=(L-cum[k-1])/(cum[k]-cum[k-1]||1);return[P2[k-1][0]+u*(P2[k][0]-P2[k-1][0]),P2[k-1][1]+u*(P2[k][1]-P2[k-1][1])]}return P2[P2.length-1]};
  if(b.hide_line){[glow,main,tip].forEach(e=>e.style.display='none')}
  UPD.push(t=>{const L=lenAt(t);[glow,main].forEach(e=>e.setAttribute('stroke-dashoffset',TL-L));const p=ptAt(L);
    tip.setAttribute('cx',p[0]);tip.setAttribute('cy',p[1]);tip.setAttribute('r',14+3*Math.sin(t*10));tip.setAttribute('opacity',L>1?1:0)});
  // бейджи на вершинах
  (b.badges||[]).forEach((bd,k)=>{const p=P2[bd.i],up=bd.dir!=='down';const gg=mk('g',{},cam);const yy=p[1]+(up?-78:78);
    mk('line',{x1:p[0],y1:p[1],x2:p[0],y2:yy,stroke:C(bd.color||'ink'),'stroke-width':4,'stroke-dasharray':'6 6'},gg);
    mk('circle',{cx:p[0],cy:yy,r:46,fill:C(bd.color||'ink'),stroke:'#fff','stroke-width':7},gg);
    const tx=mk('text',{x:p[0],y:yy+17,'text-anchor':'middle','font-family':'Inter','font-weight':900,'font-size':48,fill:'#fff'},gg);tx.textContent=bd.text;
    sfx(bd.t,'pop');UPD.push(t=>{let q=elas((t-bd.t)/.7);let op=cl((t-bd.t)*6);
      for(const r of (b.relabel||[])){const d=t-r-k*.05;if(d>0&&d<.35){q=1-eio(d/.35);}else if(d>=.35){const e2=d-.6;q=e2<0?0:elas(e2/.6)}}
      gg.setAttribute('opacity',op);
      gg.setAttribute('transform',`translate(${p[0]} ${yy}) scale(${q}) translate(${-p[0]} ${-yy}) translate(0 ${Math.sin(t*2.5+k)*5})`)});});
  // крест «нельзя» на отрезке
  (b.strikes||[]).forEach(s=>{const p=P2[s.i];const a=mk('path',{d:`M${p[0]-60},${p[1]-60} L${p[0]+60},${p[1]+60} M${p[0]+60},${p[1]-60} L${p[0]-60},${p[1]+60}`,stroke:C('red'),'stroke-width':18,'stroke-linecap':'round',fill:'none','stroke-dasharray':'400 400'},cam);
    sfx(s.t,'stamp');SH.push(s.t);UPD.push(t=>a.setAttribute('stroke-dashoffset',400-400*eo((t-s.t)/.35)))});

  // призрачный НЕВЕРНЫЙ путь (пунктир) + крест в конце
  (b.ghosts||[]).forEach(gh=>{const G=gh.pts.map(p=>[X(p[0]),Y(p[1])]);const d='M'+G.map(p=>p.join(',')).join(' L');
    let L=0;for(let k=1;k<G.length;k++)L+=Math.hypot(G[k][0]-G[k-1][0],G[k][1]-G[k-1][1]);
    const gp=mk('path',{d,fill:'none',stroke:C(gh.color||'red'),'stroke-width':9,'stroke-linecap':'round','stroke-dasharray':'2 22',opacity:.9},cam);
    const e=G[G.length-1];const x=mk('path',{d:`M${e[0]-38},${e[1]-38} L${e[0]+38},${e[1]+38} M${e[0]+38},${e[1]-38} L${e[0]-38},${e[1]+38}`,stroke:C('red'),'stroke-width':14,'stroke-linecap':'round',fill:'none','stroke-dasharray':'220 220'},cam);
    const cx=mk('circle',{cx:e[0],cy:e[1],r:60,fill:'none',stroke:C('red'),'stroke-width':8},cam);
    sfx(gh.t,'whoosh');sfx(gh.t+.9,'stamp');SH.push(gh.t+.9);
    UPD.push(t=>{const p=eio((t-gh.t)/.8);const vis=gh.until==null||t<gh.until;const o=vis?1:cl(1-(t-gh.until)/.3);
      gp.style.clipPath='';gp.setAttribute('stroke-dasharray',`2 22`);gp.setAttribute('opacity',(p>0?.9:0)*o);
      // прорисовка пунктира: маска через длину
      gp.setAttribute('stroke-dashoffset',0);gp.style.strokeDasharray=`2 22`;gp.setAttribute('d',p>=1?d:'M'+partial(G,p*L).map(q=>q.join(',')).join(' L'));
      const q=eo((t-gh.t-.85)/.3);x.setAttribute('stroke-dashoffset',220-220*q);x.setAttribute('opacity',q>0?o:0);
      cx.setAttribute('opacity',q*o);cx.setAttribute('r',60+10*Math.sin(t*8))});});
  // вертикальные замеры длины волн (двусторонняя стрелка справа от отрезка)
  (b.measures||[]).forEach(m=>{const a=P2[m.i0],z=P2[m.i1];const x=Math.max(a[0],z[0])+(m.dx||34);const g2=mk('g',{},cam);const c=C(m.color||'violet');
    const ln=mk('line',{x1:x,x2:x,y1:a[1],y2:a[1],stroke:c,'stroke-width':10,'stroke-linecap':'round'},g2);
    const h1=mk('path',{d:'',fill:c},g2),h2=mk('path',{d:'',fill:c},g2);
    const bar=mk('rect',{x:x-12,y:Math.min(a[1],z[1]),width:24,height:Math.abs(z[1]-a[1]),rx:12,fill:c,opacity:0},g2);
    sfx(m.t,'tick');if(m.glow_t)sfx(m.glow_t,'ding');
    UPD.push(t=>{const p=eio((t-m.t)/.7);const yy=a[1]+(z[1]-a[1])*p;ln.setAttribute('y2',yy);g2.setAttribute('opacity',p>0?UNT(m,t):0);
      const s=Math.sign(z[1]-a[1])||1;h1.setAttribute('d',`M${x-20},${a[1]+s*24} L${x},${a[1]} L${x+20},${a[1]+s*24} Z`);
      h2.setAttribute('d',`M${x-20},${yy-s*24} L${x},${yy} L${x+20},${yy-s*24} Z`);
      const gl=m.glow_t?cl((t-m.glow_t)/.3):0;bar.setAttribute('opacity',gl*(.25+.2*Math.sin(t*9)));ln.setAttribute('stroke-width',10+gl*6*(1+Math.sin(t*9))/2)});});
  // большие стрелки-указатели на вершину (качаются)
  (b.pointers||[]).forEach(pt=>{const p=P2[pt.i];const g3=mk('g',{},cam);const c=C(pt.color||'ink');const up=pt.dir==='up';
    mk('path',{d:'M0,0 L-34,-50 L-12,-50 L-12,-120 L12,-120 L12,-50 L34,-50 Z',fill:c,stroke:OUT,'stroke-width':TH.outline?8:6,'stroke-linejoin':'round'},g3);
    sfx(pt.t,'pop');
    UPD.push(t=>{const q=back((t-pt.t)/.45);const vis=pt.until==null||t<pt.until;const o=vis?cl((t-pt.t)*5):cl(1-(t-pt.until)/.25);
      const bob=Math.sin(t*7)*12;const off=(pt.gap||70)+bob;const ang=up?180:0;
      g3.setAttribute('opacity',o);g3.setAttribute('transform',`translate(${p[0]} ${p[1]+(up?off:-off)}) rotate(${ang+(pt.rot||0)}) scale(${q})`)});});
  // иконки-эмодзи у вершин
  (b.icons||[]).forEach(ic=>{const p=P2[ic.i];const tx=mk('text',{x:0,y:0,'font-size':ic.size||90,'text-anchor':'middle','dominant-baseline':'middle'},cam);tx.textContent=ic.e;
    sfx(ic.t,'pop');UPD.push(t=>{const q=elas((t-ic.t)/.6);const vis=ic.until==null||t<ic.until;
      tx.setAttribute('opacity',vis?cl((t-ic.t)*5):cl(1-(t-ic.until)/.25));
      tx.setAttribute('transform',`translate(${p[0]+(ic.dx||0)} ${p[1]+(ic.dy||-110)+Math.sin(t*3)*6}) scale(${q}) rotate(${Math.sin(t*4)*8})`)});});
  (b.tags||[]).forEach((tg,k)=>{const p=P2[tg.i]||[X(tg.i),Y(tg.y)];const gg=mk('g',{},cam);const txt=tg.text,fs=tg.size||40,w=txt.length*fs*.6+40,h=fs+26;
    const yy=tg.y!=null?Y(tg.y):p[1]+(tg.dy||90);
    mk('rect',{x:-w/2,y:-h/2,width:w,height:h,rx:8,fill:C(tg.color||'yellow'),stroke:TH.outline||'#17123a','stroke-width':5},gg);
    const tx=mk('text',{x:0,y:fs*.36,'text-anchor':'middle','font-family':'Inter','font-weight':900,'font-size':fs,fill:C(tg.c||'ink')},gg);tx.textContent=txt;
    sfx(tg.t,'pop');UPD.push(t=>{const q=back((t-tg.t)/.4);gg.setAttribute('opacity',cl((t-tg.t)*5)*UNT(tg,t));
      gg.setAttribute('transform',`translate(${p[0]+(tg.dx||0)} ${yy}) rotate(${tg.rot!=null?tg.rot:(k%2?4:-4)}) scale(${q})`)});});
  // камера
  const cams=b.cam||[];
  UPD.push(t=>{let z=1,cx=540,cy=600,pz=1,pcx=540,pcy=600;for(const c of cams){const p=eio((t-c.t)/(c.dur||.9));if(p<=0)break;
      const tz=c.zoom||1,tcx=c.i!=null?P2[c.i][0]:(c.cx||540),tcy=c.i!=null?P2[c.i][1]:(c.cy||600);
      z=pz+(tz-pz)*p;cx=pcx+(tcx-pcx)*p;cy=pcy+(tcy-pcy)*p;pz=z;pcx=cx;pcy=cy}
    const drift=Math.sin(t*.7)*6;
    cam.setAttribute('transform',`translate(540 ${600+drift}) scale(${z}) translate(${-cx} ${-cy})`)});
}

// ---------- столбики ----------
function bars(i,b,root){const n=b.items.length,bw=170,gap=(1080-n*bw)/(n+1),base=b.base||960,maxv=Math.max(...b.items.map(x=>x.v)),hmax=b.hmax||560;
  b.items.forEach((it,k)=>{const x=gap+k*(bw+gap);
    const bar=div('',`position:absolute;left:${x}px;width:${bw}px;bottom:${1190-base}px;height:${it.v/maxv*hmax}px;border-radius:26px 26px 10px 10px;background:linear-gradient(180deg,${C(it.color||'violet')},${C(it.color2||it.color||'violet')}cc);transform-origin:bottom`,root);
    const num=div('',`position:absolute;left:${x}px;width:${bw}px;top:${base-it.v/maxv*hmax-80}px;text-align:center;font:900 60px Inter;color:${C(it.color||'violet')}`,root);
    const lab=div(it.label,`position:absolute;left:${x-30}px;width:${bw+60}px;top:${base+14}px;text-align:center;font:900 44px Inter;color:#17123a`,root);
    sfx(it.t,'tick');UPD.push(t=>{const p=elas((t-it.t)/.9);bar.style.transform=`scaleY(${Math.max(0,p)})`;bar.style.opacity=cl((t-it.t)*8);
      num.textContent=(it.prefix||'')+Math.round(it.v*cl((t-it.t)/.7))+(it.suffix||'');num.style.opacity=cl((t-it.t)*5);lab.style.opacity=cl((t-it.t)*5)});});
  if(b.crown){const c=b.crown,k=c.i,x=gap+k*(bw+gap)+bw/2,top=base-b.items[k].v/maxv*hmax-80;
    const el=div(c.e||'🔥',`position:absolute;left:${x-70}px;top:${top-150}px;font-size:140px;transform-origin:50% 100%`,root);sfx(c.t,'ding');
    const glow=div('',`position:absolute;left:${gap+k*(bw+gap)-20}px;width:${bw+40}px;bottom:${1190-base-20}px;height:${b.items[k].v/maxv*hmax+40}px;border-radius:34px;box-shadow:0 0 0 8px ${C('orange')},0 0 60px ${C('orange')}`,root);
    UPD.push(t=>{const p=elas((t-c.t)/.7);el.style.opacity=cl((t-c.t)*5);el.style.transform=`scale(${p}) rotate(${Math.sin(t*5)*8}deg)`;glow.style.opacity=cl((t-c.t)*4)*(.6+.4*Math.sin(t*8))});}
}

// ---------- две мини-схемы (чередование) ----------
function versus(i,b,root){
  const sides=[b.left,b.right];const els=[];
  sides.forEach((s,k)=>{const x=k?560:60;const box=div('',`position:absolute;left:${x}px;top:${s.top||330}px;width:460px;height:${s.h||520}px;background:#fff;border-radius:36px;box-shadow:0 22px 50px rgba(40,20,110,.16);overflow:hidden`,root);
    const tt=div(s.title,`position:absolute;left:0;right:0;top:26px;text-align:center;font:900 54px Inter;color:${C(s.color)}`,box);
    const sv=mk('svg',{width:460,height:(s.h||520)},null);box.appendChild(sv);
    const xs=s.pts.map(p=>p[0]),ys=s.pts.map(p=>p[1]),mx=Math.max(...xs),mn=Math.min(...ys),Mx=Math.max(...ys);
    const P=s.pts.map(p=>[40+p[0]/mx*380,(s.h||520)-50-(p[1]-mn)/(Mx-mn)*((s.h||520)-170)]);
    const d='M'+P.map(p=>p.join(',')).join(' L');
    const path=mk('path',{d,fill:'none',stroke:C(s.color),'stroke-width':12,'stroke-linejoin':'round','stroke-linecap':'round'},sv);
    let L=0;for(let j=1;j<P.length;j++)L+=Math.hypot(P[j][0]-P[j-1][0],P[j][1]-P[j-1][1]);path.setAttribute('stroke-dasharray',L+' '+L);
    (s.marks||[]).forEach(m=>{const p=P[m.i];const c=mk('circle',{cx:p[0],cy:p[1]+(m.dy||-50),r:34,fill:C(m.color||s.color)},sv);const tx=mk('text',{x:p[0],y:p[1]+(m.dy||-50)+13,'text-anchor':'middle','font-family':'Inter','font-weight':900,'font-size':38,fill:'#fff'},sv);tx.textContent=m.text;
      UPD.push(t=>{const q=elas((t-s.t-.6)/.6);[c,tx].forEach(e=>{e.setAttribute('opacity',cl((t-s.t-.6)*5));e.setAttribute('transform',`translate(${p[0]} ${p[1]+(m.dy||-50)}) scale(${q}) translate(${-p[0]} ${-p[1]-(m.dy||-50)})`)})})});
    sfx(s.t,'whoosh');els.push(box);
    UPD.push(t=>{const p=back((t-s.t)/.6);box.style.opacity=cl((t-s.t)*4);path.setAttribute('stroke-dashoffset',L-L*eio((t-s.t-.2)/1.1));
      let sw=0;if(b.swap_t!=null){sw=eio((t-b.swap_t)/.9)-eio((t-b.swap_t-1.6)/.9)} // поменялись местами и вернулись
      const dx=(k?-500:500)*sw;box.style.transform=`translate(${dx}px,${(1-p)*300+Math.sin(sw*Math.PI)*(k?60:-60)}px) rotate(${(k?3:-3)*(1-p)+Math.sin(t*1.3+k)*1}deg)`});
  });
  if(b.swap_t!=null){const el=div('🔄',`position:absolute;left:470px;top:${(b.left.top||330)+190}px;font-size:140px`,root);sfx(b.swap_t,'whoosh');
    UPD.push(t=>{el.style.opacity=cl((t-b.swap_t)*4);el.style.transform=`rotate(${eio((t-b.swap_t)/1.2)*360}deg) scale(${elas((t-b.swap_t)/.6)})`})}
}


function gala(i,b,root){
  const W0=b.w||880,H0=b.h||720,L0=(1080-W0)/2,T0=b.top||200;
  const wrap=div('',`position:absolute;left:0;top:0;width:1080px;height:1190px;perspective:1600px`,root);
  const cards=b.slides||[];
  cards.forEach((c,k)=>{const tin=c.t,tout=k+1<cards.length?cards[k+1].t:null;
    let inner='';
    if(c.source)inner+=`<div style="display:flex;gap:14px;align-items:center;margin-bottom:22px"><span style="background:#17123a;color:#fff;border-radius:30px;padding:8px 20px;font:800 30px Inter">${c.source}</span><span style="font:700 30px Inter;color:#5d5785">${c.date||''}</span></div>`;
    if(c.title)inner+=`<div style="font:900 ${c.tsize||58}px Inter;line-height:1.08;letter-spacing:-1px;color:#17123a">${c.title}</div>`;
    if(c.big)inner+=`<div style="margin-top:26px;font:900 ${c.bsize||150}px Inter;letter-spacing:-4px;line-height:1;background:linear-gradient(90deg,${C(c.bc0||'pink')},${C(c.bc1||'violet')});-webkit-background-clip:text;color:transparent">${c.big}</div>`;
    if(c.text)inner+=`<div style="margin-top:22px;font:700 38px Inter;line-height:1.25;color:#3b3563">${c.text}</div>`;
    const el=div(`<div class="gglass" style="position:absolute;inset:0;border-radius:48px;background:linear-gradient(150deg,rgba(255,255,255,.78),rgba(255,255,255,.42));backdrop-filter:blur(22px);-webkit-backdrop-filter:blur(22px);border:3px solid rgba(255,255,255,.95);box-shadow:0 30px 70px rgba(50,30,140,.22),inset 0 2px 0 rgba(255,255,255,.9)"></div>
      <div class="ghi" style="position:absolute;left:0;right:0;top:0;height:46%;border-radius:48px 48px 0 0;background:linear-gradient(180deg,rgba(255,255,255,.55),rgba(255,255,255,0))"></div>
      <div style="position:relative;padding:52px 56px">${inner}</div>`,
      `position:absolute;left:${L0}px;top:${T0}px;width:${W0}px;height:${H0}px;transform-style:preserve-3d`,wrap);
    let sv=null;
    if(c.spark){sv=mk('svg',{width:W0-112,height:180,style:`position:absolute;left:56px;bottom:46px`},null);el.appendChild(sv);
      const s=c.spark,mn=Math.min(...s),mx=Math.max(...s),Q=s.map((v,q)=>[q/(s.length-1)*(W0-112),170-(v-mn)/(mx-mn||1)*160]);
      const up=s[s.length-1]>=s[0];const d='M'+Q.map(p=>p.join(',')).join(' L');
      const pa=mk('path',{d,fill:'none',stroke:up?'#13b894':'#ff2d55','stroke-width':8,'stroke-linejoin':'round','stroke-linecap':'round'},sv);
      let L=0;for(let q=1;q<Q.length;q++)L+=Math.hypot(Q[q][0]-Q[q-1][0],Q[q][1]-Q[q-1][1]);pa.setAttribute('stroke-dasharray',L+' '+L);
      UPD.push(t=>pa.setAttribute('stroke-dashoffset',L-L*eio((t-tin-.3)/1.2)))}
    if(c.img){const ph=div(`<img src="${c.img}">${c.icap?`<div class="cap">${c.icap}</div>`:''}`,`width:${c.isize||330}px;right:${c.iright!=null?c.iright:-40}px;${c.ibottom!=null?'bottom:'+c.ibottom+'px':'top:'+(c.itop!=null?c.itop:-60)+'px'};z-index:6;transform:rotate(${c.irot!=null?c.irot:6}deg)`,el);ph.className='photo';
      UPD.push(t=>{const q=back((t-tin-.2)/.5);ph.style.opacity=cl((t-tin-.15)*5);ph.style.transform=`rotate(${(c.irot!=null?c.irot:6)+Math.sin(t*1.4+k)*2}deg) scale(${.4+.6*q})`})}
    let em=null;
    if(c.emo){em=div(c.emo,`position:absolute;right:-30px;top:-70px;font-size:${c.esize||190}px;filter:drop-shadow(0 16px 20px rgba(0,0,0,.25));z-index:5`,el);}
    sfx(tin,'whoosh');
    UPD.push(t=>{if(em){em.style.transform=`scale(${elas((t-tin-.25)/.6)}) rotate(${Math.sin(t*3+k)*10}deg) translateY(${Math.sin(t*2.2+k)*10}px)`;em.style.opacity=cl((t-tin-.2)*5)}});
    UPD.push(t=>{const pin=eio((t-tin)/.55),pout=tout==null?0:eio((t-tout+.05)/.5);
      const peek=tout!=null&&t<tin?0:0;
      const x=(1-pin)*780-pout*900, ry=(1-pin)*-28+pout*30, sc=.9+.1*pin-.08*pout;
      const float=Math.sin(t*1.3+k)*8, tilt=Math.sin(t*.9+k)*3;
      el.style.opacity=t<tin-.02?0:cl(pin*2)*(1-cl(pout*1.3));
      el.style.transform=`translateX(${x}px) translateY(${float}px) rotateY(${ry+tilt}deg) rotateX(${Math.cos(t*.8)*2}deg) scale(${sc})`;
      el.style.filter=`blur(${pout*8}px)`;});
    // «невидимая рука»: светящаяся точка-палец свайпает справа налево перед сменой окна + кольцо
    if(tout!=null&&!TH.nohand){const ts=tout-.45;const dot=div('',`position:absolute;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:50%;background:radial-gradient(circle,rgba(255,255,255,.95),rgba(255,255,255,.35) 55%,rgba(255,255,255,0) 72%);box-shadow:0 0 30px rgba(122,75,255,.45)`,wrap);
      const trail=div('',`position:absolute;height:14px;border-radius:7px;background:linear-gradient(90deg,rgba(122,75,255,0),rgba(122,75,255,.45))`,wrap);
      const ring=div('',`position:absolute;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:50%;border:5px solid rgba(255,255,255,.95)`,wrap);
      const y=T0+H0*.62,xa=L0+W0*.86,xb=L0+W0*.2;
      UPD.push(t=>{const p=eio((t-ts)/.5);const vis=t>=ts-.15&&t<ts+.75;const x=xa+(xb-xa)*p;
        dot.style.opacity=vis?(t<ts?cl((t-ts+.15)/.15):cl(1-(t-ts-.5)/.25)):0;dot.style.left=x+'px';dot.style.top=y+'px';
        trail.style.opacity=vis&&p>0&&p<1?.9:0;trail.style.left=x+'px';trail.style.top=(y-7)+'px';trail.style.width=Math.max(0,(xa-x))+'px';
        const r=cl((t-ts+.12)/.35);ring.style.opacity=vis&&r>0&&r<1?1-r:0;ring.style.left=xa+'px';ring.style.top=y+'px';ring.style.transform=`scale(${1+r*2.4})`;})}
  });
}

// ---------- сборка ----------
const TR=['slide','zoom','up','spin'];
D.B.forEach((b,i)=>{const sc=$('sc'+i);const root=sc;
  if(b.type==='chart')chart(i,b,root);if(b.type==='bars')bars(i,b,root);if(b.type==='versus')versus(i,b,root);if(b.type==='gala')gala(i,b,root);
  layers(i,b,root); if(i>0)sfx(b.at-.1,'trans');
  const kind=b.tr||TR[i%TR.length];
  UPD.push(t=>{const a=b.at,e=b.end;if(t<a-.02||t>e+.4){sc.style.opacity=0;return}
    const pin=eo((t-a)/.45),pout=eio((t-e)/.4);let tf='';
    if(kind==='slide')tf=`translateX(${(1-pin)*1080-pout*1080}px) rotate(${(1-pin)*6}deg)`;
    if(kind==='zoom')tf=`scale(${.5+.5*back((t-a)/.5)+pout*.6})`;
    if(kind==='up')tf=`translateY(${(1-pin)*900-pout*900}px)`;
    if(kind==='spin')tf=`rotate(${(1-pin)*-25}deg) scale(${.6+.4*pin+pout*.5})`;
    sc.style.opacity=i==0?1:cl((t-a)/.12)*(1-pout);sc.style.transform=tf});
});
// караоке-субтитры: группы по 3 слова, разрыв на знаках препинания
const G=[];let cur=[];D.subs.forEach((w,k)=>{cur.push(w);if(cur.length>=3||/[.,?!]$/.test(w.w)){G.push(cur);cur=[]}});if(cur.length)G.push(cur);
function subs(t){const S=$('subs');let g=null;for(const x of G)if(t>=x[0].s-.05&&t<x[x.length-1].e+.25)g=x;
  if(!g||t<D.cover_end){S.innerHTML='';return}
  S.innerHTML=g.map(w=>`<span class="${t>=w.s&&t<w.e+.08?'on':''}">${w.w.replace(/[.,]$/,'')}</span>`).join('')}
// обложка-хук
(function(){const c=D.cover,root=$('cover');
  const CH=c.face?1190:1920;
  root.innerHTML=`<div class="cbg" style="position:absolute;left:0;top:0;width:1080px;height:${CH}px;background:linear-gradient(160deg,${c.bg0||'#fff1a8'},${c.bg1||'#ffb3d1'} 55%,${c.bg2||'#b9c8ff'});overflow:hidden">
   <div id="rays" style="position:absolute;left:-1060px;top:-640px;width:3200px;height:3200px;background:repeating-conic-gradient(rgba(255,255,255,.55) 0 7deg,transparent 7deg 18deg)"></div>
   <div class="ctag" style="position:absolute;left:40px;top:60px;padding:14px 30px;border-radius:40px;background:#17123a;color:#fff;font:900 40px Inter;transform:rotate(-3deg)">${c.tag||''}</div>
   ${(c.lines||[]).map(l=>`<div style="position:absolute;left:0;right:0;top:${l.y}px;text-align:center;font:900 ${l.size||150}px Inter;letter-spacing:-5px;line-height:1;white-space:nowrap;color:${C(l.c||'ink')};-webkit-text-stroke:${l.stroke===true?'10px #fff':(l.stroke||'0')};paint-order:stroke fill;text-shadow:0 10px 0 rgba(23,18,58,.15)"><span style="${l.box?`background:${C(l.box)};color:#fff;padding:0 26px;border-radius:26px;display:inline-block;transform:rotate(${l.rot||-2}deg)`:''}">${l.x}</span></div>`).join('')}
   ${(c.emoji||[]).map((e,k)=>`<div class="cemo" style="position:absolute;left:${e.x}px;top:${e.y}px;font-size:${e.size||170}px;filter:drop-shadow(0 14px 18px rgba(0,0,0,.25))">${e.e}</div>`).join('')}
  </div>
  ${c.chart?`<svg id="cchart" width="1080" height="${CH}" style="position:absolute;left:0;top:0"></svg>`:''}
  ${c.face?`<div style="position:absolute;left:0;top:1190px;width:1080px;height:730px;background:#17123a;overflow:hidden">`:''}${c.face?`<img src="${c.face}" style="width:1080px;height:730px;object-fit:cover;object-position:50% ${c.face_y||20}%"></div><div style="position:absolute;left:0;top:1176px;width:1080px;height:28px;background:linear-gradient(90deg,#ff3d8b,#7a4bff,#21c7a8)"></div>`:''}`;
  layers(-2,{photos:c.photos,bursts:c.bursts,bubbles:c.bubbles},root);
  if(c.chart){const sv=$('cchart'),ch=c.chart,R=ch.box||[90,1000,990,1700];const xs=ch.pts.map(p=>p[0]),ys=ch.pts.map(p=>p[1]);const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
    const Q=ch.pts.map(p=>[R[0]+(p[0]-x0)/(x1-x0)*(R[2]-R[0]),R[3]-(p[1]-y0)/(y1-y0)*(R[3]-R[1])]);const d='M'+Q.map(p=>p.join(',')).join(' L');
    const defs=mk('defs',{},sv);const g=mk('linearGradient',{id:'cg',x1:0,x2:1},defs);mk('stop',{offset:0,'stop-color':C('pink')},g);mk('stop',{offset:1,'stop-color':C('violet')},g);
    const f=mk('filter',{id:'cgl'},defs);mk('feGaussianBlur',{stdDeviation:16},f);
    mk('path',{d,fill:'none',stroke:'url(#cg)','stroke-width':40,opacity:.45,filter:'url(#cgl)','stroke-linejoin':'round'},sv);
    mk('path',{d,fill:'none',stroke:'url(#cg)','stroke-width':16,'stroke-linejoin':'round','stroke-linecap':'round'},sv);
    (ch.marks||[]).forEach(m=>{const p=Q[m.i];const yy=p[1]+(m.dir==='down'?80:-80);mk('circle',{cx:p[0],cy:yy,r:50,fill:C(m.color||'ink'),stroke:'#fff','stroke-width':8},sv);
      const tx=mk('text',{x:p[0],y:yy+19,'text-anchor':'middle','font-family':'Inter','font-weight':900,'font-size':54,fill:'#fff'},sv);tx.textContent=m.text});}
})();

(function(){const root=$('deco');(D.deco||[]).forEach((d,j)=>{const el=div(d.html||d.e||'',`position:absolute;left:${d.x}px;top:${d.y}px;${d.size?'font-size:'+d.size+'px;':''}${d.css||''}`,root);if(d.cls)el.className=d.cls;
  UPD.push(t=>{const a=D.cover_end+.2+j*.15,e=D.final?D.final.t:D.total+1;const p=(t-a)/.5;el.style.opacity=t>e?cl(1-(t-e)/.3):cl(p*4);
    el.style.transform=`rotate(${(d.rot||0)+Math.sin(t*(d.wob||1.6)+j)*(d.amp!=null?d.amp:3)}deg) scale(${elas(p)}) translateY(${Math.sin(t*2+j)*(d.bob!=null?d.bob:6)}px)`})})})();
function setT(t){
  $('b1').style.transform=`translate(${-120+160*Math.sin(t*.35)}px,${-150+120*Math.cos(t*.27)}px)`;
  $('b2').style.transform=`translate(${600+140*Math.cos(t*.3)}px,${250+150*Math.sin(t*.22)}px)`;
  $('b3').style.transform=`translate(${120+200*Math.sin(t*.2+1)}px,${720+90*Math.cos(t*.31)}px)`;
  $('grid').style.transform=`translateY(${(t*14)%44}px)`;
  SH.length=0; // перестраиваем тряски из данных (SH заполняется при сборке — сохраняем копию)
  for(const k of SHK)SH.push(k);
  for(const f of UPD)f(t);
  const s=shake(t);$('world').style.transform=`translate(${Math.sin(t*90)*s}px,${Math.cos(t*77)*s}px)`;
  $('prog').style.width=(t/D.total*1080)+'px';
  subs(t);
  let fl=0;for(const b of D.B.slice(1)){const d=t-b.at;if(d>-.05&&d<.25)fl=Math.max(fl,.55*(1-Math.abs(d-.03)/.25))}$('flash').style.opacity=fl;
  // обложка: держится до первого beat, потом улетает вверх
  const cv=$('cover'),ce=D.cover_end,p=eio((t-ce+.3)/.35);cv.style.opacity=p>=1?0:1;cv.style.transform=`translateY(${-p*1920}px)`;
  const r=document.getElementById('rays');if(r)r.style.transform=`rotate(${t*25}deg)`;
  document.querySelectorAll('.cemo').forEach((e,k)=>e.style.transform=`rotate(${Math.sin(t*4+k)*10}deg) scale(${1+.06*Math.sin(t*6+k)})`);
}
const SHK=SH.slice();
if(D.final){const f=D.final,root=$('final');sfx(f.t,'trans');
  root.innerHTML=`<div class="fbg" style="position:absolute;inset:0;background:${TH.final_bg||'linear-gradient(170deg,rgba(255,241,168,.80),rgba(255,179,209,.78) 50%,rgba(185,200,255,.80))'}"></div>`;
  (f.lines||[]).forEach(ln=>{const row0=div('',`position:absolute;left:0;right:0;top:${ln.y}px;text-align:center;font:900 ${ln.size||120}px Inter;letter-spacing:-3px;white-space:nowrap;color:${C(ln.c||'ink')}`,root);
    const row=document.createElement('span');row.style.display='inline-block';row0.appendChild(row);FIT.push([row0,row,1000]);
    ln.words.forEach((w,wi)=>{const s=document.createElement('span');s.className='w';s.style.color=C(w.c||ln.c||'ink');
      if(w.grad){s.style.background=`linear-gradient(90deg,${C('pink')},${C('violet')})`;s.style.webkitBackgroundClip='text';s.style.color='transparent'}
      s.textContent=w.x;row.appendChild(s);sfx(w.t,'pop');const rot=(wi%2?1:-1)*10;
      UPD.push(t=>{const p=(t-w.t)/.45;s.style.opacity=cl(p*3);s.style.transform=`translateY(${(1-eo(p))*80}px) scale(${.2+.8*back(p)}) rotate(${rot*(1-eo(p))}deg)`})})});
  (f.emoji||[]).forEach((e,k)=>{const el=div(e.e,`position:absolute;left:${e.x}px;top:${e.y}px;font-size:${e.size||150}px;filter:drop-shadow(0 14px 18px rgba(0,0,0,.2))`,root);
    UPD.push(t=>{const p=(t-(e.t||f.t+.5))/.6;el.style.opacity=cl(p*4);el.style.transform=`scale(${elas(p)}) rotate(${Math.sin(t*3+k)*10}deg) translateY(${Math.sin(t*4+k)*14}px)`})});
  if(f.card){const c=f.card;const el=div(c.text,`position:absolute;left:70px;right:70px;top:${c.y}px;text-align:center;background:#fff;border-radius:40px;box-shadow:0 22px 50px rgba(40,20,110,.2);padding:30px 30px;font:800 ${c.size||52}px Inter;color:#17123a;border-bottom:12px solid ${C(c.color||'pink')}`,root);
    const ct=c.t||f.t+1;sfx(ct,'whoosh');UPD.push(t=>{const p=(t-ct)/.55;el.style.opacity=cl(p*3);el.style.transform=`translateY(${(1-back(p))*300}px)`})}
  if(f.confetti!=null){const t0=f.t+(f.confetti||1.5);for(let k=0;k<80;k++){const x=rnd()*1080,vx=(rnd()-.5)*300,vy=-900-rnd()*900,col=Object.values(COL)[k%8],r=rnd()*360,sz=16+rnd()*18;
      const el=div('',`position:absolute;left:0;top:0;width:${sz}px;height:${sz*.6}px;background:${col};border-radius:3px`,root);
      UPD.push(t=>{const d=t-t0;if(d<0){el.style.opacity=0;return}el.style.opacity=d>3.5?0:1;el.style.transform=`translate(${x+vx*d}px,${1900+vy*d+650*d*d}px) rotate(${r+d*500}deg)`})}}
  layers(-1,{photos:f.photos,bubbles:f.bubbles,bursts:f.bursts},root);
  UPD.push(t=>{const o=cl((t-f.t)/.4);root.style.opacity=o;$('world').style.opacity=1-o;$('deco').style.opacity=1-o});
}
document.querySelectorAll('#cover div > span').forEach(s=>FIT.push([s.parentElement,s,1010]));
for(const [box,inner,max] of FIT){let fs=parseFloat(getComputedStyle(box).fontSize);let g=0;
  while(inner.getBoundingClientRect().width>max&&fs>30&&g<80){fs-=4;box.style.fontSize=fs+'px';g++}}
window.setT=setT; setT(0);
