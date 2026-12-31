// the page shows a plain list until this script is running (class om-on), and goes back to it if starting fails
try{(function(){
document.documentElement.classList.add('om-on');
var D=JSON.parse(document.getElementById('data').textContent),NS='http://www.w3.org/2000/svg';
var view='before',sel={t:'out',id:'abs'},hv=null,fc=null,mode='map',lastW=0,rows=[],nodes={},lines=[],last=null;
var stage=document.getElementById('stage'),box=document.getElementById('box'),side=document.getElementById('side'),keyEl=document.getElementById('key'),listEl=document.getElementById('listview'),mq=matchMedia('(max-width:819px)');
var OUT={};D.out.forEach(function(o){OUT[o.id]=o});
var ORDER={before:['shown','suggested','mixed','assumed'],tried:['better','partial','none','untested']};
var STY={before:{shown:[4,'#3b1a4a',''],suggested:[2.5,'#8a679c',''],mixed:[2.5,'#8a679c','8 5'],assumed:[3,'#3b1a4a','2.5 5']},
 tried:{better:[4,'#3b1a4a',''],partial:[2.5,'#8a679c','8 5'],none:[1.5,'#bba6c8',''],untested:[3,'#3b1a4a','2.5 5']}};
function el(t,a,p){var e=document.createElementNS(NS,t);for(var q in a)e.setAttribute(q,a[q]);if(p)p.appendChild(e);return e}
function esc(s){var d=document.createElement('i');d.textContent=s;return d.innerHTML.replace(/"/g,'&quot;')}
function items(){return view=='before'?D.signs:D.tried}
function igroups(){return view=='before'?D.sgroups:D.tgroups}
function rws(){return view=='before'?D.before:D.tests}
function marks(){return view=='before'?D.marks:D.results}
function itemById(id){var a=items();for(var i=0;i<a.length;i++)if(a[i].id==id)return a[i]}
function linksFor(t,id){var o=ORDER[view],r=rws().map(function(x,i){x.i=i;return x}).filter(function(x){return t=='out'?x.o==id:x.it==id});
 r.sort(function(a,b){return o.indexOf(a.m)-o.indexOf(b.m)||a.i-b.i});return r}
function strokeFor(m,e){var s=STY[view][m];e.setAttribute('stroke',s[1]);e.setAttribute('stroke-width',s[0]);if(s[2])e.setAttribute('stroke-dasharray',s[2]);}

/* ---------- panel / list content ---------- */
function papersHTML(ps){return '<ul class="pl">'+ps.map(function(k){var p=D.P[k];return '<li><a href="https://doi.org/'+esc(p.doi)+'" target="_blank" rel="noopener">'+esc(p.l)+'</a><small>'+esc(p.w)+'</small><small>'+(p.r=='full'?'We read the full paper':'We read the summary only')+'</small></li>'}).join('')+'</ul>'}
function rowsHTML(t,id,live){var h='<ul>';linksFor(t,id).forEach(function(r){var other=t=='out'?itemById(r.it):OUT[r.o],oid=other.id,ot=t=='out'?'item':'out';
 h+='<li>'+(live?'<button type="button" class="lk" data-t="'+ot+'" data-id="'+esc(oid)+'">'+esc(other.name)+'</button>':'<strong>'+esc(other.name)+'</strong>')+'<p class="tl"><span class="tag">'+esc(marks()[r.m][0])+'</span>'+(r.t?' <span class="t">'+esc(r.t)+'</span>':'')+'</p><p>'+esc(r.f)+'</p>'+papersHTML(r.p)+'</li>'});return h+'</ul>'}
function detail(t,id,live,lvl){var h='',nm='<h'+lvl+(lvl==3?' class="nm"':'')+'>';
 if(t=='out'){var o=OUT[id];h=(live?nm+esc(o.name)+'</h'+lvl+'>':'')+'<p>'+esc(o.text)+'</p>'+rowsHTML('out',id,live)+'<div class="acts"><button type="button" class="b go" data-go="'+(view=='before'?'tried':'before')+'" data-id="'+esc(id)+'">'+(view=='before'?"See what's been tried":'See what comes before')+'</button>'+(live?'<button type="button" class="b" data-clear="1">Clear</button>':'')+'</div>'}
 else{var s=itemById(id);h=(live?nm+esc(s.name)+'</h'+lvl+'>':'')+(s.text?'<p>'+esc(s.text)+'</p>':'')+(s.map?'<p><a class="b maplink" href="/maps/'+esc(s.map[0])+'">'+esc(s.map[1])+'</a></p>':'')+'<h4>'+(view=='before'?'Where it leads':'What happened')+'</h4>'+rowsHTML('item',id,live);
  if(s.lib&&s.lib.length)h+='<h4>Measures in the evidence library</h4><ul class="pl">'+s.lib.map(function(l){return '<li><a href="/instrument-registry/'+esc(l[0])+'.html">'+esc(l[1])+'</a></li>'}).join('')+'</ul>';
  h+=live?'<div class="acts"><button type="button" class="b" data-clear="1">Clear</button></div>':''}
 return h}
function renderSide(){var h='<div class="det">';
 if(!sel)h+='<h2>'+esc(D.intro[0])+'</h2><p>'+esc(D.intro[1])+'</p>';
 else{var t=sel.t,id=sel.id;h+=detail(t,id,true,2)}
 side.innerHTML='<div class="sin" tabindex="0">'+h+'</div></div>';side.firstChild.scrollTop=0;sync()}

/* ---------- the address: #outcome or #outcome/tried ---------- */
var wired=false;
function hash(){var a=location.hash.slice(1).split('/');return Object.prototype.hasOwnProperty.call(OUT,a[0])?{id:a[0],v:a[1]=='tried'?'tried':'before'}:null}
function address(id){return '#'+id+(view=='tried'?'/tried':'')}
function sync(){if(!wired||listEl.parentNode.classList.contains('ph')||!hash())return;history.replaceState(history.state,'',sel&&sel.t=='out'?address(sel.id):location.pathname+location.search)}
function wide(){var q=hash();if(!q||listEl.parentNode.classList.contains('ph'))return;var on=wired;wired=false;setView(q.v);sel={t:'out',id:q.id};wired=on;renderSide();paint()}

/* ---------- map ---------- */
function bary(a){var o=rws().filter(function(r){return r.it==a.id});if(!o.length)return 99;var s=0;o.forEach(function(r){s+=D.out.findIndex(function(x){return x.id==r.o})});return s/o.length}
function layout(){
 stage.textContent='';nodes={};lines=[];
 var R=rws(),LG=view=='before'?['work']:['rules','support'];
 function isL(r){var it=itemById(r.it);return LG.indexOf(it.g)>=0}
 function col(c){var d=document.createElement('div');d.className='col '+c;stage.appendChild(d);return d}
 var lc=col('lcol'),mc=col('mcol'),rc=col('rcol');
 var deg={};R.forEach(function(r){deg['o'+r.o]=(deg['o'+r.o]||0)+1});
 function mk(t,o,p){var b=document.createElement('button');b.type='button';b.className='nd'+(t=='out'?' oc':'');b.textContent=o.name;b.setAttribute('aria-pressed','false');b.dataset.t=t;b.dataset.id=o.id;p.appendChild(b);nodes[t+o.id]=b;return b}
 function fill(c,gs){gs.forEach(function(g){var h=document.createElement('h3');h.className='gh';h.textContent=g[1];c.appendChild(h);
  items().filter(function(i){return i.g==g[0]}).map(function(i,k){return [bary(i),k,i]}).sort(function(a,b){return a[0]-b[0]||a[1]-b[1]}).forEach(function(a){mk('item',a[2],c)})})}
 var G=igroups();fill(lc,G.filter(function(g){return LG.indexOf(g[0])>=0}));fill(rc,G.filter(function(g){return LG.indexOf(g[0])<0}));
 var ghs=[],flat=[];D.groups.forEach(function(g,k){var h=document.createElement('h3');h.className='gh';h.textContent=g[1];mc.appendChild(h);ghs.push(h);D.out.filter(function(o){return o.g==g[0]}).forEach(function(o,j){flat.push({k:k,first:j==0,b:mk('out',o,mc)})})});
 var W=stage.clientWidth,CW=Math.min(220,Math.floor(W*.28)),HH=26,OH=50;
 [lc,mc,rc].forEach(function(c){c.style.width=CW+'px'});lc.style.left='0';rc.style.left=(W-CW)+'px';mc.style.left=((W-CW)/2)+'px';
 flat.forEach(function(f){f.b.style.height=OH+'px'});
 var nG=D.groups.length,mid0=nG*HH+flat.length*OH+8*4,H=Math.max(lc.offsetHeight,rc.offsetHeight,mid0);
 var sp=Math.max(4,Math.min(18,(H-nG*HH-flat.length*OH)/8)),blk=nG*HH+flat.length*OH+8*sp,y=(H-blk)/2;
 flat.forEach(function(f,i){if(f.first){if(i)y+=sp;ghs[f.k].style.top=y+'px';y+=HH}f.b.style.top=y+'px';y+=OH+sp});
 lc.style.top=(H-lc.offsetHeight)/2+'px';rc.style.top=(H-rc.offsetHeight)/2+'px';stage.style.height=H+'px';
 function ctr(b,c){return c.offsetTop+b.offsetTop+b.offsetHeight/2}
 var svg=el('svg',{width:W,height:H,viewBox:'0 0 '+W+' '+H,'class':'ln','aria-hidden':'true'});stage.insertBefore(svg,stage.firstChild);
 var mL=mc.offsetLeft,mR=mL+CW,ends={};
 R.forEach(function(r,i){var L=isL(r),a=nodes['out'+r.o],b=nodes['item'+r.it],yo=ctr(a,mc),yi=ctr(b,L?lc:rc);r.L=L;
  (ends['o'+r.o+(L?'l':'r')]=ends['o'+r.o+(L?'l':'r')]||[]).push([i,yi]);(ends['i'+r.it]=ends['i'+r.it]||[]).push([i,yo])});
 var off={};Object.keys(ends).forEach(function(k){var a=ends[k].sort(function(p,q){return p[1]-q[1]||p[0]-q[0]}),nk=k[0]=='o'?'out'+k.slice(1,-1):'item'+k.slice(1),node=nodes[nk],step=Math.min(5,(node.offsetHeight-14)/Math.max(1,a.length-1));a.forEach(function(e,j){off[k[0]+e[0]+(k[0]=='o'?k.slice(-1):'')]=(j-(a.length-1)/2)*step})});
 R.forEach(function(r,i){var L=r.L,yo=ctr(nodes['out'+r.o],mc)+off['o'+i+(L?'l':'r')],yi=ctr(nodes['item'+r.it],L?lc:rc)+off['i'+i],xi=L?CW:W-CW,xo=L?mL:mR,xa=L?xi:xo,ya=L?yi:yo,xb=L?xo:xi,yb=L?yo:yi,d=(xb-xa)*.5,
  p=el('path',{d:'M'+xa+' '+ya+'C'+(xa+d)+' '+ya+' '+(xb-d)+' '+yb+' '+xb+' '+yb,'class':'l'},svg);strokeFor(r.m,p);var xm=null;
  if(view=='tried'&&r.m=='none'){var mx=(xa+xb)/2,my=(ya+yb)/2;xm=el('path',{d:'M'+(mx-5)+' '+(my-5)+'L'+(mx+5)+' '+(my+5)+'M'+(mx+5)+' '+(my-5)+'L'+(mx-5)+' '+(my+5),'class':'x'},svg)}
  lines.push({r:r,p:p,x:xm})});
 paint()}
function paint(){var f=hv||fc||sel,svg=stage.querySelector('svg'),nb={};
 if(svg)svg.setAttribute('class','ln'+(f?' act':''));
 lines.forEach(function(l){var on=f&&(f.t=='out'?l.r.o==f.id:l.r.it==f.id);if(on){nb[(f.t=='out'?'item':'out')+(f.t=='out'?l.r.it:l.r.o)]=1}
  var c='l'+(f?(on?' hl':' fd'):'')+(l.r.m=='assumed'||l.r.m=='untested'?' dot':'');l.p.setAttribute('class',c);if(l.x)l.x.setAttribute('class','x'+(f&&!on?' fd':''));if(f&&on)l.p.setAttribute('stroke-width',STY[view][l.r.m][0]+1);else l.p.setAttribute('stroke-width',STY[view][l.r.m][0])});
 Object.keys(nodes).forEach(function(k){var b=nodes[k],s=sel&&k==sel.t+sel.id,c='nd'+(k.slice(0,3)=='out'?' oc':'');if(s)c+=' sel';else if(f){if(k==f.t+f.id||nb[k])c+=' nb';else c+=' fd'}b.className=c;b.setAttribute('aria-pressed',s?'true':'false')})}

/* ---------- key ---------- */
function renderKey(){document.querySelectorAll('.note').forEach(function(n){n.hidden=n.getAttribute('data-v')!=view});var m=marks(),h='';ORDER[view].filter(function(k){return rws().some(function(r){return r.m==k})}).forEach(function(k){var s=STY[view][k],mid=view=='tried'&&k=='none';
 h+='<div><svg width="50" height="14" viewBox="0 0 50 14" aria-hidden="true"><path d="M2 7H48" fill="none" stroke="'+s[1]+'" stroke-width="'+s[0]+'"'+(s[2]?' stroke-dasharray="'+s[2]+'"':'')+'/>'+(mid?'<path d="M20 2L30 12M30 2L20 12" stroke="#8a679c" stroke-width="1.8" fill="none"/>':'')+'</svg><p style="margin:0"><b>'+esc(m[k][0])+'</b><span>'+esc(m[k][1])+'</span></p></div>'});keyEl.innerHTML=h}

/* ---------- list ---------- */
function renderList(){var mob=mq.matches,h='',first=true;
 D.out.forEach(function(o){var body=detail('out',o.id,false,3);
  if(mob){h+='<details'+(first?' open':'')+'><summary>'+esc(o.name)+'</summary>'+body+'</details>';first=false}
  else h+='<section><h3 class="nm">'+esc(o.name)+'</h3>'+body+'</section>'});
 igroups().forEach(function(g){h+='<h2 class="gl">'+esc(g[1])+'</h2>';items().filter(function(i){return i.g==g[0]}).forEach(function(i){var body=detail('item',i.id,false,3);
  h+=mob?'<details><summary>'+esc(i.name)+'</summary>'+body+'</details>':'<section><h3 class="nm">'+esc(i.name)+'</h3>'+body+'</section>'})});
 listEl.innerHTML='<div class="det">'+h+'</div>'}

/* ---------- state ---------- */
function setMode(m){mode=m;document.getElementById('mapview').hidden=m=='list';keyEl.hidden=m=='list';listEl.hidden=m!='list';
 document.getElementById('vmap').setAttribute('aria-pressed',m=='map');document.getElementById('vmap').className='b'+(m=='map'?' on':'');document.getElementById('vlist').setAttribute('aria-pressed',m=='list');document.getElementById('vlist').className='b'+(m=='list'?' on':'');
 if(m=='map')layout()}
function setView(v){if(v==view)return;view=v;if(sel&&sel.t=='item')sel=null;hv=fc=null;
 ['before','tried'].forEach(function(k){var b=document.getElementById('v'+k);b.setAttribute('aria-pressed',k==v);b.className='b'+(k==v?' on':'')});
 renderKey();renderList();renderSide();if(mode=='map')layout()}
function select(t,id,fromPanel){if(sel&&sel.t==t&&sel.id==id&&!fromPanel)sel=null;else sel={t:t,id:id};renderSide();paint();if(fromPanel)side.focus({preventScroll:true})}
function clear(){sel=null;renderSide();paint()}
document.getElementById('vbefore').onclick=function(){setView('before')};document.getElementById('vtried').onclick=function(){setView('tried')};
document.getElementById('vmap').onclick=function(){if(!mq.matches)setMode('map')};document.getElementById('vlist').onclick=function(){setMode('list')};
document.getElementById('reset').onclick=clear;
stage.addEventListener('click',function(e){var b=e.target.closest('.nd');if(b)select(b.dataset.t,b.dataset.id,false)});
stage.addEventListener('mouseover',function(e){var b=e.target.closest('.nd');var n=b?{t:b.dataset.t,id:b.dataset.id}:null;if((n&&hv&&hv.t==n.t&&hv.id==n.id)||(!n&&!hv))return;hv=n;paint()});
stage.addEventListener('mouseleave',function(){if(hv){hv=null;paint()}});
stage.addEventListener('focusin',function(e){var b=e.target.closest('.nd');if(b){fc={t:b.dataset.t,id:b.dataset.id};paint()}});
stage.addEventListener('focusout',function(){fc=null;paint()});
side.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 if(b.dataset.clear)clear();else if(b.dataset.go){var id=b.dataset.id;setView(b.dataset.go);sel={t:'out',id:id};renderSide();paint()}else if(b.dataset.t)select(b.dataset.t,b.dataset.id,true)});
listEl.addEventListener('click',function(e){var b=e.target.closest('button[data-go]');if(!b)return;var id=b.dataset.id;setView(b.dataset.go);sel={t:'out',id:id};renderSide();paint()});
document.addEventListener('keydown',function(e){if(e.key=='Escape'&&sel&&!listEl.parentNode.classList.contains('ph'))clear()});
function fit(){if(mq.matches&&mode=='map')setMode('list');renderList()}
if(mq.addEventListener)mq.addEventListener('change',function(){fit();if(!mq.matches)setMode('map')});
if(window.ResizeObserver)new ResizeObserver(function(){var w=box.clientWidth;if(mode=='map'&&w&&w!=lastW){lastW=w;layout()}}).observe(box);
renderKey();renderList();renderSide();setMode(mq.matches?'list':'map');

/* ---------- phones: pick an outcome, then a small map of that outcome ---------- */
var ph=document.getElementById('phone'),more=document.getElementById('phonemore'),root=listEl.parentNode,first=root.querySelector('.first'),about=root.querySelector('.about'),home=first.nextSibling,open=null,picked=null;
function stroke(m){var s=STY[view][m],x=view=='tried'&&m=='none';
 return '<svg width="44" height="24" viewBox="0 0 44 24" aria-hidden="true"><path d="M0 11H36" fill="none" stroke="'+s[1]+'" stroke-width="'+s[0]+'"'+(s[2]?' stroke-dasharray="'+s[2]+'"':'')+'/>'+(x?'<path d="M11 6L21 16M21 6L11 16" fill="none" stroke="#8a679c" stroke-width="1.8"/>':'')+'<circle cx="36" cy="11" r="7" fill="'+s[1]+'"/></svg>'}
function classes(n){root.classList.toggle('ph1',n==1);root.classList.toggle('ph2',n==2)}
function step1(){
 var h='<h2 class="ph-h">Pick an outcome</h2>';
 D.groups.forEach(function(g){var os=D.out.filter(function(o){return o.g==g[0]}),long=os.slice().sort(function(a,b){return b.name.length-a.name.length})[0];
  h+='<h3 class="ph-g">'+esc(g[1])+'</h3><div class="ph-picks">'+os.map(function(o){return '<button type="button" class="b'+(os.length%2&&o==(long==os[0]?long:os[os.length-1])?' wide':'')+'" data-pick="'+esc(o.id)+'">'+esc(o.name)+'</button>'}).join('')+'</div>'});
 ph.innerHTML=h+'<p class="ph-link"><a href="/maps/work-ability.html">See how research on work ability grew</a></p>';
 var kept=view;
 var e='<details class="ph-else"><summary>Start from something else</summary><p>These are the same links, seen from the other end.</p>';
 ['before','tried'].forEach(function(v){view=v;e+='<h2 class="ph-h">'+(v=='before'?'What comes before':'What&#x27;s been tried')+'</h2>';
  igroups().forEach(function(g){e+='<h3 class="ph-g">'+esc(g[1])+'</h3>';items().filter(function(i){return i.g==g[0]}).forEach(function(i){e+='<details><summary>'+esc(i.name)+'</summary><div class="det">'+detail('item',i.id,false,3)+'</div></details>'})})});
 view=kept;more.innerHTML=e+'</details>';classes(1)}
function step2(id){
 var o=OUT[id],h='<button type="button" class="b ph-back">Choose another outcome</button><div class="ph-sw" role="group" aria-label="View">';
 ['before','tried'].forEach(function(v){h+='<button type="button" class="b'+(v==view?' on':'')+'" data-v="'+v+'" aria-pressed="'+(v==view)+'">'+(v=='before'?'What comes before':'What&#x27;s been tried')+'</button>'});
 h+='</div><details class="ph-marks"><summary>'+(view=='before'?'What do Suggested and Mixed mean?':'What do the results mean?')+'</summary><div class="key ph-key">'+keyEl.innerHTML+'</div></details>';
 h+='<h2 class="nd sel ph-root" tabindex="-1">'+esc(o.name)+'</h2><div class="ph-about"><p>'+esc(o.text)+'</p><p class="ph-hint">Tap any line to see the studies behind it.</p></div><ul class="ph-list">';
 linksFor('out',id).forEach(function(r,n){var s=itemById(r.it);
  h+='<li><button type="button" class="ph-row" data-n="'+n+'" aria-expanded="false" aria-controls="phc'+n+'">'+stroke(r.m)+'<span><span class="ph-n">'+esc(s.name)+'</span><span class="ph-m"><b>'+esc(marks()[r.m][0])+'</b>'+(r.t?esc(r.t):'')+'</span></span></button><div class="det ph-card" id="phc'+n+'" hidden></div></li>'});
 ph.innerHTML=h+'</ul>';open=null;more.innerHTML='';classes(2)}
function card(id,n){var r=linksFor('out',id)[n],s=itemById(r.it),h='<p>'+esc(r.f)+'</p>'+papersHTML(r.p);
 if(s.text)h+='<p>'+esc(s.text)+'</p>';
 if(s.map)h+='<p><a class="b maplink" href="/maps/'+esc(s.map[0])+'">'+esc(s.map[1])+'</a></p>';
 if(s.lib&&s.lib.length)h+='<h4>Measures in the evidence library</h4><ul class="pl">'+s.lib.map(function(l){return '<li><a href="/instrument-registry/'+esc(l[0])+'.html">'+esc(l[1])+'</a></li>'}).join('')+'</ul>';
 return h+'<button type="button" class="b ph-close">Close</button>'}
function toggle(btn,on){var c=document.getElementById(btn.getAttribute('aria-controls'));btn.setAttribute('aria-expanded',on?'true':'false');c.hidden=!on;if(on)c.innerHTML=card(picked,+btn.dataset.n);open=on?btn:null}
function close(){var b=open;if(!b)return;toggle(b,false);b.focus({preventScroll:true});if(b.getBoundingClientRect().top<80)b.scrollIntoView({block:'center'})}
function at(el){window.scrollTo(0,Math.max(0,el.getBoundingClientRect().top+window.pageYOffset-84))}
function route(moved){if(!root.classList.contains('ph'))return;var q=hash(),was=picked;
 // another anchor, such as the skip link's #main, leaves the view alone; so does coming back to what is already drawn
 if(ph.firstChild&&(!q&&location.hash.length>1||q&&q.id==picked&&q.v==view))return;
 if(q){picked=q.id;setView(q.v);step2(q.id);if(moved){at(ph);ph.querySelector('.ph-root').focus({preventScroll:true})}}
 else{picked=null;if(moved)setView('before');step1();if(moved&&was){var b=ph.querySelector('[data-pick="'+was+'"]');if(b){at(b.closest('.ph-picks'));b.focus({preventScroll:true})}}}}
function phone(on){
 if(on){root.classList.add('ph');ph.hidden=more.hidden=false;root.insertBefore(first,about);if('scrollRestoration' in history)history.scrollRestoration='manual';route(false)}
 else{var carry=picked;root.classList.remove('ph','ph1','ph2');ph.hidden=more.hidden=true;ph.innerHTML=more.innerHTML='';root.insertBefore(first,home);picked=null;if(!mq.matches){if(carry){sel={t:'out',id:carry};renderSide()}setMode('map');lastW=box.clientWidth}if('scrollRestoration' in history)history.scrollRestoration='auto'}}
ph.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 if(b.dataset.pick){history.pushState({ph:1},'','#'+b.dataset.pick);route(true)}
 else if(b.classList.contains('ph-back')){if(history.state&&history.state.ph)history.back();else{history.replaceState(null,'',location.pathname+location.search);route(true)}}
 else if(b.dataset.v){setView(b.dataset.v);history.replaceState(history.state,'',address(picked));step2(picked);ph.querySelector('[data-v="'+view+'"]').focus({preventScroll:true})}
 else if(b.classList.contains('ph-close'))close();
 else if(b.classList.contains('ph-row')){var was=b.getAttribute('aria-expanded')=='true';if(open&&open!=b)toggle(open,false);toggle(b,!was);b.focus({preventScroll:true})}});
document.addEventListener('keydown',function(e){if(e.key=='Escape'&&open&&open.parentNode.contains(document.activeElement))close()});
window.addEventListener('popstate',function(){route(true);wide()});
function start(){try{phone(mq.matches)}catch(e){phone(false);if(mq.matches)setMode('list');throw e}}
if(mq.addEventListener)mq.addEventListener('change',start);else if(mq.addListener)mq.addListener(start);
if(mq.matches)start();else wide();
wired=true;
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(function(){if(mode=='map')layout()});
})();}catch(e){document.documentElement.classList.remove('om-on','om-wait');var p_=document.getElementById('phone');if(p_){p_.hidden=true;p_.parentNode.classList.remove('ph','ph1','ph2')}throw e}
