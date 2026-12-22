/* Road to 2028 — interattività sopra le pagine statiche generate da tools/build.py:
   grafici dei sondaggi, mappa e filtri dei viaggi, ricerca. Tutto il testo è già nell'HTML. */
(()=>{
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const MESI=['gennaio','febbraio','marzo','aprile','maggio','giugno','luglio','agosto','settembre','ottobre','novembre','dicembre'];
const fdate=d=>{const p=String(d||'').split('-');return p.length===3?(+p[2])+' '+MESI[+p[1]-1]+' '+p[0]:esc(d)};

/* ---------------- Sondaggi ---------------- */
const pd=$('#polls-data');
if(pd){
  const POLLS=JSON.parse(pd.textContent),secs=$$('section.race'),btns=$$('button[data-race]');
  const colorMap=r=>{const cnt={};for(const p of POLLS)if(p.race===r)for(const x of p.results||[])cnt[x.slug]=(cnt[x.slug]||0)+1;const lp=POLLS.filter(p=>p.race===r&&p.scope==='Nazionale').sort((a,b)=>String(b.fieldEnd).localeCompare(String(a.fieldEnd)))[0];const first=lp?(lp.results||[]).slice().sort((a,b)=>b.pct-a.pct).map(x=>x.slug):[];const m={};[...first,...Object.keys(cnt).filter(s=>!first.includes(s)).sort((a,b)=>cnt[b]-cnt[a]||a.localeCompare(b))].forEach((s,i)=>m[s]=i<6?'var(--s'+(i+1)+')':'var(--mute)');return m};
  const seriesFor=nat=>{const pts={};for(const p of nat)for(const x of p.results||[])(pts[x.slug]=pts[x.slug]||{slug:x.slug,name:x.name,pts:[]}).pts.push({d:p.fieldEnd,v:+x.pct,p});
    const last=s=>s.pts.slice().sort((a,b)=>String(b.d).localeCompare(String(a.d)))[0].v;
    return Object.values(pts).sort((a,b)=>last(b)-last(a)).slice(0,6).map(s=>(s.pts.sort((a,b)=>String(a.d).localeCompare(String(b.d))),s))};
  const ros={};
  function chart(race){
    const fig=$('[data-chart="'+race+'"]');if(!fig||ros[race])return;
    const svg=fig.querySelector('svg'),tip=fig.querySelector('.tip'),nat=POLLS.filter(p=>p.race===race&&p.scope==='Nazionale'),cm=colorMap(race),S=seriesFor(nat);
    const leg=$('[data-legend="'+race+'"]');if(leg)leg.innerHTML=S.map(s=>'<span><i style="background:'+cm[s.slug]+'"></i>'+esc(s.name)+'</span>').join('');
    const draw=()=>{
      const W=fig.clientWidth,H=fig.clientHeight;if(!W)return;const narrow=W<520,m={l:34,r:narrow?12:120,t:12,b:28};
      const ts=S.flatMap(s=>s.pts.map(x=>Date.parse(x.d))),t0=Math.min(...ts),t1=Math.max(...ts),span=Math.max(t1-t0,864e5*14);
      const vmax=Math.ceil(Math.max(...S.flatMap(s=>s.pts.map(x=>x.v)))/10)*10+5;
      const X=t=>m.l+(W-m.l-m.r)*((t-t0)/span),Y=v=>m.t+(H-m.t-m.b)*(1-v/vmax);
      let g='';for(let v=0;v<=vmax;v+=10)g+='<line x1="'+m.l+'" x2="'+(W-m.r)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="var(--grid)"/><text x="'+(m.l-6)+'" y="'+(Y(v)+4)+'" text-anchor="end" font-size="12" fill="var(--mute)">'+v+'</text>';
      if(!narrow)for(const mo of [...new Set(nat.map(p=>String(p.fieldEnd).slice(0,7)))].sort()){const t=Date.parse(mo+'-01');if(t>=t0-864e5*20)g+='<text x="'+Math.max(m.l,X(t))+'" y="'+(H-8)+'" font-size="12" fill="var(--mute)">'+MESI[+mo.slice(5)-1].slice(0,3)+' '+mo.slice(2,4)+'</text>'}
      let lines='',dots='',labs=[];
      for(const s of S){const c=cm[s.slug],P=s.pts.map(x=>[X(Date.parse(x.d)),Y(x.v)]);
        /* più sondaggi con la stessa data: la linea passa per la media, i punti restano tutti */
        const byD={};s.pts.forEach(x=>(byD[x.d]=byD[x.d]||[]).push(x.v));const L=Object.keys(byD).sort().map(d=>[d,byD[d].reduce((a,b)=>a+b,0)/byD[d].length]);
        if(L.length>1)lines+='<polyline fill="none" stroke="'+c+'" stroke-width="2" stroke-linejoin="round" points="'+L.map(q=>X(Date.parse(q[0]))+','+Y(q[1])).join(' ')+'"/>';
        P.forEach(q=>dots+='<circle cx="'+q[0]+'" cy="'+q[1]+'" r="4.5" fill="'+c+'" stroke="var(--bg)" stroke-width="2"/>');
        const l=L[L.length-1],n=byD[l[0]].length;labs.push({y:Y(l[1]),t:s.name.split(' ').slice(-1)[0]+' '+(n>1?'≈'+Math.round(l[1])+'%':l[1]+'%')})}
      let lt='';if(!narrow){labs.sort((a,b)=>a.y-b.y);let prev=-99;for(const l of labs){const y=Math.max(l.y,prev+15);prev=y;lt+='<text x="'+(W-m.r+8)+'" y="'+(y+4)+'" font-size="12" fill="var(--ink)">'+esc(l.t)+'</text>'}}
      svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.innerHTML=g+lines+dots+lt;
      svg.onpointermove=ev=>{const r=svg.getBoundingClientRect(),mx=ev.clientX-r.left,my=ev.clientY-r.top;let best=null,bd=324;
        for(const s of S)for(const x of s.pts){const dx=X(Date.parse(x.d))-mx,dy=Y(x.v)-my,d=dx*dx+dy*dy;if(d<bd){bd=d;best={s,x}}}
        if(!best){tip.style.opacity=0;return}
        tip.textContent='';const b=document.createElement('strong');b.textContent=best.s.name+': '+best.x.v+'%';tip.append(b,document.createElement('br'),best.x.p.pollster+', '+(best.x.p.dateApprox?(best.x.p.dateLabel||''):fdate(best.x.p.fieldEnd)));
        tip.style.left=Math.min(mx+12,W-250)+'px';tip.style.top=Math.max(my-50,0)+'px';tip.style.opacity=1};
      svg.onpointerleave=()=>tip.style.opacity=0;
    };
    ros[race]=new ResizeObserver(draw);ros[race].observe(fig);
  }
  function show(race,scroll){
    if(!secs.some(s=>s.dataset.race===race))race='D';
    secs.forEach(s=>s.hidden=s.dataset.race!==race);btns.forEach(b=>b.setAttribute('aria-pressed',b.dataset.race===race));chart(race);
    if(scroll){const el=$(location.hash);if(el)el.scrollIntoView({block:'start'})}
  }
  function fromHash(){const h=location.hash.slice(1);if(h.startsWith('corsa-'))return h.slice(6);if(h.startsWith('p-')){const el=document.getElementById(h);const s=el&&el.closest('section.race');if(s)return s.dataset.race}return 'D'}
  btns.forEach(b=>b.addEventListener('click',()=>{history.replaceState(null,'','#corsa-'+b.dataset.race);show(b.dataset.race)}));
  addEventListener('hashchange',()=>show(fromHash(),true));
  show(fromHash(),location.hash.startsWith('#p-'));
  if(location.hash.startsWith('#corsa-'))addEventListener('load',()=>scrollTo(0,0));
}

/* ---------------- Viaggi ---------------- */
const vlist=$('#vlist');
if(vlist){
  const rows=$$('tbody tr',vlist),tilesEl=$$('button.tile'),sel=$('#vcand'),note=$('#vnote'),baseNote=note.innerHTML;
  let vP='',vC=new URLSearchParams(location.search).get('c')||'',vS='';
  if(vC){const o=$('option[value="'+CSS.escape(vC)+'"]',sel);if(o){sel.value=vC}else vC=''}
  const name=r=>r.cells[1].textContent.trim();
  function apply(){
    $$('button[data-vp]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.vp===vP));
    $$('option[data-party]',sel).forEach(o=>o.hidden=!!vP&&o.dataset.party!==vP);
    const base=rows.filter(r=>(!vP||r.dataset.party===vP)&&(!vC||r.dataset.slug===vC)),done=base.filter(r=>!r.dataset.ann);
    const cnt={};done.forEach(r=>{if(r.dataset.st)cnt[r.dataset.st]=(cnt[r.dataset.st]||0)+1});
    const max=Math.max(1,...Object.values(cnt)),col=vP==='R'?'var(--r)':vP==='D'?'var(--d)':'var(--ink)';
    tilesEl.forEach(t=>{const k=cnt[t.dataset.st]||0,lab=t.title.split(':')[0];t.disabled=!k;t.classList.toggle('on',!!k);t.classList.toggle('sel',vS===t.dataset.st);
      t.style.background=k?'color-mix(in srgb,'+col+' '+Math.round(35+65*k/max)+'%,var(--bg))':'';t.innerHTML=t.dataset.st+(k?'<small>'+k+'</small>':'');
      t.title=lab+': '+k+(k===1?' viaggio':' viaggi');t.setAttribute('aria-label',t.title)});
    rows.forEach(r=>r.hidden=!(base.includes(r)&&(!vS||r.dataset.st===vS)));
    const by={};done.forEach(r=>by[name(r)]=(by[name(r)]||0)+1);const top=Object.entries(by).sort((a,b)=>b[1]-a[1])[0];
    const set=(k,v)=>{const el=$('[data-k="'+k+'"]');if(el)el.textContent=v};
    set('n',done.length);set('s',new Set(done.map(r=>r.dataset.st).filter(Boolean)).size);set('a',done.filter(r=>r.dataset.abroad).length);
    set('t',top?top[0].split(' ').slice(-1)[0]:'–');set('tl',top?'il più in movimento ('+top[1]+')':'il più in movimento');
    note.innerHTML=baseNote+(vS?' Filtro: <strong>'+esc(tilesEl.find(t=>t.dataset.st===vS).title.split(':')[0])+'</strong> · <a href="#" id="vclear">togli filtro</a>':'');
  }
  document.addEventListener('click',ev=>{
    const vp=ev.target.closest('button[data-vp]');if(vp){vP=vp.dataset.vp;vC='';sel.value='';vS='';apply();return}
    const t=ev.target.closest('button.tile');if(t){vS=vS===t.dataset.st?'':t.dataset.st;apply();return}
    if(ev.target.id==='vclear'){ev.preventDefault();vS='';apply()}
  });
  sel.addEventListener('change',()=>{vC=sel.value;vS='';apply()});
  apply();
}

/* ---------------- Ricerca ---------------- */
const qres=$('#qres');
if(qres){
  const k=(new URLSearchParams(location.search).get('q')||'').trim(),inp=$('form.q input');if(inp)inp.value=k;
  if(k.length>=2){
    $('#qtitle').textContent='Risultati per “'+k+'”';$('#qmeta').textContent='Cerco…';
    const low=k.toLowerCase(),hit=s=>String(s||'').toLowerCase().includes(low);
    const re=new RegExp('('+k.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','gi'),HL=s=>esc(s).replace(re,'<mark>$1</mark>');
    (async()=>{
      try{
        const ix=await (await fetch('/data/index.json')).json();
        const eds=(await Promise.all((ix.editions||[]).map(d=>fetch('/data/editions/'+encodeURIComponent(d)+'.json').then(r=>r.json()).catch(()=>null)))).filter(Boolean).sort((a,b)=>String(b.date).localeCompare(String(a.date)));
        const out=[],E=d=>'/edizioni/'+d+'/',tag=(d,a)=>'<a class="tag" href="'+E(d)+(a||'')+'">'+fdate(d)+'</a>';
        for(const e of eds){
          if(hit(e.headline))out.push('<div class="entry"><h3><a href="'+E(e.date)+'">'+HL(e.headline)+'</a>'+tag(e.date)+'</h3></div>');
          (e.punti||[]).forEach((p,i)=>{if(hit(p.text)||hit(p.title))out.push('<div class="entry"><h3>'+HL(p.title||'Punto della settimana')+tag(e.date,'#punto-'+(i+1))+'</h3><p>'+HL(p.text)+'</p></div>')});
          for(const x of e.candidati||[])if(hit(x.title)||hit(x.cosa)||hit(x.perche)||(x.fonti||[]).some(f=>hit(f.label))){const s=(x.slugs||[]);out.push('<div class="entry"><h3><span class="party '+esc(x.party)+'"></span>'+(s.length===1?'<a href="/candidati/'+esc(s[0])+'/" style="color:inherit">'+HL(x.title)+'</a>':HL(x.title))+tag(e.date,x.party==='D'?'#democratici':'#repubblicani')+'</h3>'+(x.cosa?'<p>'+HL(x.cosa)+'</p>':'')+'</div>')}
          for(const v of e.viaggi||[])if(hit(v.name)||hit(v.luogo)||hit(v.paese)||hit(v.nota))out.push('<div class="entry"><h3>Viaggio: '+HL(v.name)+tag(e.date,'#viaggi')+'</h3><p>'+HL([v.luogo,v.usState,v.paese!=='Stati Uniti'?v.paese:''].filter(Boolean).join(', '))+' – '+HL(v.nota)+'</p></div>');
          for(const t of ['regole','soldi','sondaggi'])for(const i of (e[t]&&e[t].items)||[])if(hit(i.title)||hit(i.text)||hit(i.cosa)||hit(i.perche)||(i.fonti||[]).some(f=>hit(f.label)))out.push('<div class="entry"><h3>'+HL(i.title)+tag(e.date,'#'+t)+'</h3><p>'+HL(i.cosa||i.text)+'</p></div>');
          for(const p of e.prossima||[])if(hit(p.text))out.push('<div class="entry"><h3>Appuntamento: '+esc(p.when)+tag(e.date,'#prossima')+'</h3><p>'+HL(p.text)+'</p></div>');
        }
        $('#qmeta').textContent=out.length+(out.length===1?' voce trovata':' voci trovate');qres.innerHTML=out.join('')||'<p class="empty">Nessun risultato.</p>';
      }catch(err){$('#qmeta').textContent='Non riesco a caricare i dati. Riprova tra poco.'}
    })();
  }
}
})();

/* Sottomenu "Tutte le edizioni": la freccia lo apre e lo chiude anche su telefono */
(function(){
  var w=document.querySelector('.hassub'),b=w&&w.querySelector('.subt');if(!b)return;
  function set(o){w.classList.toggle('open',o);b.setAttribute('aria-expanded',o?'true':'false')}
  b.addEventListener('click',function(){set(!w.classList.contains('open'))});
  document.addEventListener('click',function(e){if(!w.contains(e.target))set(false)});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')set(false)});
})();
