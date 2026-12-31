(function(){
var D=JSON.parse(document.getElementById('data').textContent),N=D.nodes,L=D.lanes,by={},svg=document.getElementById('svg'),box=document.getElementById('box'),side=document.getElementById('side'),NS='http://www.w3.org/2000/svg';
N.forEach(function(n){by[n.id]=n;n.up=[];n.dn=[]});D.links.forEach(function(e){by[e[0]].up.push(by[e[1]]);by[e[1]].dn.push(by[e[0]])});
N.forEach(function(n){[n.up,n.dn].forEach(function(a){a.sort(function(p,q){return p.y-q.y})})});
var search=function(n){return n.src=='search'};
var Y0=1990,Y1=2026,k=1,tx=0,sel=null,focus=null,route=null,step=-1,moved=false,PL=26,PR=40,calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
function W(){return box.clientWidth}function Hh(){return box.clientHeight}
function X(y){return PL+(y-Y0)/(Y1-Y0)*(W()-PL-PR)*k+tx}
function clamp(){if(!W())return;var w=(W()-PL-PR)*k;tx=Math.min(0,Math.max(W()-PL-PR-w,tx))}
function r(n){return 9}
function el(t,a,p,s){var e=document.createElementNS(NS,t);for(var q in a)e.setAttribute(q,a[q]);if(s!=null)e.textContent=s;if(p)p.appendChild(e);return e}
function esc(s){var d=document.createElement('i');d.textContent=s;return d.innerHTML.replace(/"/g,'&quot;')}
var meas=document.createElement('canvas').getContext('2d');meas.font='14.5px "Atkinson Hyperlegible Next",sans-serif';
function wrap(s,max){var out=[''];s.split(' ').forEach(function(word){var i=out.length-1,next=out[i]?out[i]+' '+word:word;if(out[i]&&meas.measureText(next).width*1.16+18>max)out.push(word);else out[i]=next});return out}
function draw(){
 var keep=document.activeElement&&document.activeElement.getAttribute&&document.activeElement.getAttribute('data-n');
 svg.textContent='';var w=W(),top=10;
 // place dots: same lane, close in time, take the next row. A lane is as tall as its rows need, below its name.
 var GAP=23,rows=[0,1,-1,2,-2,3,-3,4,-4,5,-5,6,-6,7,-7];
 L.forEach(function(l){l.words=wrap(l[1],w-28);var used=[];N.filter(function(n){return n.lane==l[0]}).sort(function(a,b){return a.y-b.y||(b.n||0)-(a.n||0)}).forEach(function(n){var x=X(n.y),q=0;for(;q<rows.length;q++){if(!used.some(function(u){return u.q==rows[q]&&Math.abs(u.x-x)<r(u.n)+r(n)+4}))break}if(q==rows.length)q=0;used.push({x:x,q:rows[q],n:n});n.px=x;n.q=rows[q]});
  var qs=used.map(function(u){return u.q});l.lo=Math.min.apply(null,qs);l.hi=Math.max.apply(null,qs);l.a=used[0].n;l.z=used[used.length-1].n;l.head=14+l.words.length*19;l.h=l.head+(l.hi-l.lo)*GAP+32});
 var need=top+34+L.reduce(function(s,l){return s+l.h},0),base=innerWidth<=940?540:640,h=Math.max(base,need),spare=(h-need)/L.length;
 box.style.height=h+5+'px';side.style.maxHeight=innerWidth<=940?'none':h+5+'px';svg.setAttribute('viewBox','0 0 '+w+' '+h);
 var pxy=X(2001)-X(2000),st=pxy>44?1:pxy>18?2:pxy>8?5:10;
 for(var y=Y0;y<=Y1;y++)if(y%st==0){var x=X(y);if(x<-30||x>w+30)continue;el('line',{x1:x,x2:x,y1:top,y2:h-30,class:'gl'},svg);el('text',{x:x,y:h-11,class:'yr','text-anchor':'middle'},svg,y)}
 var at=top;L.forEach(function(l){l.top=at;var first=at+l.head+11+spare/2;N.forEach(function(n){if(n.lane==l[0])n.py=first+(n.q-l.lo)*GAP});l.cy=first-l.lo*GAP;at+=l.h+spare});
 var g=by.guide,gx=g.px,gy=L[0].cy;
 // a lane that starts before the guide still branches off to the right of it
 L.forEach(function(l,i){var x1=X(l.a.y),x2=X(l.z.y),xj=Math.max(x1,X(2002));if(i==0){el('path',{d:'M'+x1+' '+l.cy+'L'+x2+' '+l.cy,class:'br'},svg);return}el('path',{d:'M'+gx+' '+gy+'C'+(gx+(xj-gx)*.15)+' '+l.cy+' '+(gx+(xj-gx)*.35)+' '+l.cy+' '+xj+' '+l.cy+'L'+x2+' '+l.cy,class:'br'},svg);if(x1<xj)el('path',{d:'M'+x1+' '+l.cy+'L'+xj+' '+l.cy,class:'br'},svg)});
 var lit=null;if(focus){lit={};focus.forEach(function(i){lit[i]=1})}else if(sel){lit={};lit[sel.id]=1;sel.up.concat(sel.dn).forEach(function(n){lit[n.id]=1})}
 if(sel){sel.up.forEach(function(n){edge(n,sel,'up')});sel.dn.forEach(function(n){edge(sel,n,'dn')})}
 if(route)for(var q=0;q<route.length-1;q++)edge(route[q+1],route[q],'up');
 function edge(a,b,c){var m=(a.px+b.px)/2;el('path',{d:'M'+a.px+' '+a.py+'C'+m+' '+a.py+' '+m+' '+b.py+' '+b.px+' '+b.py,class:'ed '+c},svg)}
 var placed=[];L.forEach(function(l){placed.push([0,l.top+2,Math.max.apply(null,l.words.map(function(s){return meas.measureText(s).width}))*1.16+34,l.top+l.head-4])});
 N.forEach(function(n){if(!lit||lit[n.id])placed.push([n.px-r(n),n.py-r(n),n.px+r(n),n.py+r(n),n.id])});
 var pr=function(n){return(sel==n?1e4:0)+(lit&&lit[n.id]?1e3:0)+(n.full?20:0)+(n.n||0)};
 N.slice().sort(function(a,b){return pr(b)-pr(a)}).forEach(function(n){n.lab=null;if(lit&&!lit[n.id])return;var tw=sel==n?meas.measureText(n.t).width*1.1+12:meas.measureText(n.t).width+4,R=r(n)+(n.full?5:0)+5;
  var tries=[[n.px+R,n.py+5,'start'],[n.px-R,n.py+5,'end'],[n.px,n.py-R-2,'middle'],[n.px,n.py+R+11,'middle']];
  // the chosen dot's label is always shown, so also try places that are kept inside the map
  if(sel==n){var cx=Math.max(8,Math.min(n.px-tw/2,w-8-tw));[-R-2,R+11,34,-28,54,-48].forEach(function(dy){tries.push([cx,n.py+dy,'start'])})}
  tries.some(function(o){var x0=o[2]=='start'?o[0]:o[2]=='end'?o[0]-tw:o[0]-tw/2,b=[x0,o[1]-14,x0+tw,o[1]+5];if(b[0]<4||b[2]>w-4||b[3]>h-30)return false;if(placed.some(function(p){return p[4]!=n.id&&b[0]<p[2]+3&&b[2]>p[0]-3&&b[1]<p[3]&&b[3]>p[1]}))return false;placed.push(b);n.lab=o;return true});if(!n.lab&&sel==n)n.lab=[Math.max(8,Math.min(n.px-tw/2,w-8-tw)),n.py+25,'start']});
 N.slice().sort(function(a,b){return a.y-b.y}).forEach(function(n){if(n.px<-20||n.px>w+20)return;var c='nd'+(n.lib?'':search(n)?' new':' out')+(sel==n?' sel':'')+(lit&&!lit[n.id]?' dim':''),e=el('g',{class:c,tabindex:0,role:'button','data-n':n.id,'aria-label':n.t+', '+n.y+(n.lib?'':search(n)?', not in our library, found by the wider search':', not in our library')},svg);
  el('title',{},e,n.t+' ('+n.y+')');el('circle',{cx:n.px,cy:n.py,r:17,fill:'transparent'},e);el('circle',{cx:n.px,cy:n.py,r:r(n),class:'c'},e);if(n.full)el('circle',{cx:n.px,cy:n.py,r:r(n)+4.5,class:'rd'},e);if(n.lab){var tx_=el('text',{x:n.lab[0],y:n.lab[1],'text-anchor':n.lab[2]},e),ws=sel==n&&meas.measureText(n.t).width*1.1>w-20?wrap(n.t,w-20):[n.t];ws.forEach(function(s,j){el('tspan',{x:n.lab[0],dy:j?17:0},tx_,s)})}});
 L.forEach(function(l){var y=l.top+20;l.words.forEach(function(s,j){el('rect',{x:6,y:y-17+j*19,width:meas.measureText(s).width*1.16+18,height:j?20:24,rx:6,class:'lnbg'},svg)});l.words.forEach(function(s,j){el('text',{x:14,y:y+j*19,class:'ln'},svg,s)})});
 document.getElementById('zo').disabled=k<=1;document.getElementById('zi').disabled=k>=8;
 if(keep){var f=svg.querySelector('[data-n="'+CSS.escape(keep)+'"]');if(f)f.focus({preventScroll:true})}
}
var raf;function anim(k2,tx2){cancelAnimationFrame(raf);if(calm){k=k2;tx=tx2;clamp();draw();return}var k0=k,t0=tx,s=performance.now();(function go(t){var p=Math.min(1,Math.max(0,(t-s)/260)),e=p*(2-p);k=k0+(k2-k0)*e;tx=t0+(tx2-t0)*e;clamp();draw();if(p<1)raf=requestAnimationFrame(go)})(s)}
function zoom(f,cx,now){var k2=Math.min(8,Math.max(1,k*f)),t2=(cx-PL)-((cx-PL-tx)/k)*k2;if(now){k=k2;tx=t2;clamp();draw()}else anim(k2,t2)}
// on phones and tablets the panel sits below the map, so bring it on screen. The short wait lets a tap finish first; focus is left where it is.
function reveal(){if(innerWidth>940)return;setTimeout(function(){var b=side.getBoundingClientRect();if(b.top>=70&&b.bottom<=innerHeight)return;side.scrollIntoView({block:b.height>innerHeight-90?'start':'nearest',behavior:calm?'instant':'smooth'})},60)}
function list(a){return '<ul>'+a.map(function(n){return '<li><button type="button" class="lk" data-id="'+esc(n.id)+'">'+n.y+': '+esc(n.t)+'</button></li>'}).join('')+'</ul>'}
function panel(){var n=sel;if(!n){side.innerHTML='<h2>Start anywhere</h2><p>Time runs left to right. The oldest work is on the left.</p><p>Drag to move. Use + and &minus; to zoom. To zoom with your mouse wheel, click the map first.</p><p>Or press <b>Walk me through it</b> for the story in seven short steps.</p>';return}
 var h='<p class="m">'+n.y+' · '+esc(n.au)+'</p><h2>'+esc(n.t)+'</h2>';
 if(n.lib)h+='<span class="tag">'+n.m.map(esc).join(' and ')+'</span><p>'+esc(n.f)+'</p><p class="m">'+esc(n.who)+'</p>'+(n.full?'<p><a href="/maps/'+n.full+'.html">Read our full summary</a></p>':'');
 else if(search(n)){var w=n.why.map(function(c){return D.reasons[c]});h+='<p>It isn\u2019t in our library, so we don\u2019t say what it found. A wider search in December 2026 found it. It\u2019s here because '+esc(w.length>1?w.slice(0,-1).join(', ')+' and '+w[w.length-1]:w[0])+'.</p>'+(n.note?'<p>'+esc(n.note)+'</p>':'')}
 else h+='<p>We don\u2019t have this in our library, so we don\u2019t say what it found. It\u2019s here because '+n.n+(n.n==1?' of the studies in our library cites it':' of the studies in our library cite it')+'.</p>';
 h+='<p class="m">'+(n.url?'<a href="'+esc(n.url)+'">'+esc(n.title)+'</a>':esc(n.title))+'</p>';
 if(n.up.length)h+='<h3><i class="ln-up"></i>Earlier work it cites</h3>'+list(n.up);
 if(n.dn.length)h+='<h3><i class="ln-dn"></i>Later studies that cite it</h3>'+list(n.dn);
 h+='<div class="acts">'+(n.up.length?'<button type="button" class="b" id="trace">Trace it back</button>':'')+'<button type="button" class="b" id="clr">Clear</button></div>';side.innerHTML=h;side.scrollTop=0}
function pick(n,center){sel=n;focus=null;route=null;step=-1;panel();if(n)reveal();if(center&&n){var x=X(n.y);if(x<60||x>W()-60){anim(k,tx+W()/2-x);return}}draw()}
function trace(){var n=sel,path=[n],c=n,seen={};while(c.up.length){var o=c.up.filter(function(u){return u.y<c.y&&!seen[u.id]});if(!o.length)break;var lib=o.filter(function(u){return u.lib&&u.up.length});c=lib.length?lib.sort(function(a,b){return b.n-a.n})[0]:o[0];seen[c.id]=1;path.push(c)}
 var last=sel;focus=path.map(function(p){return p.id});sel=null;route=path;k=1;tx=0;draw();
 side.innerHTML='<h2>'+(path.some(function(p){return p.lane=='root'})?'Back to the start':'As far back as the citations go')+'</h2><p>One route from \u201c'+esc(last.t)+'\u201d to early work. Each paper lists the next one in its references.</p>'+list(path)+'<p class="m">There are other routes too.</p><div class="acts"><button type="button" class="b" id="clr">Clear</button></div>';reveal()}
function ids(q){return N.filter(q).map(function(n){return n.id})}
var S=[['It starts in Finland','From 1981 a Finnish project followed council workers as they got older. It asked what helps people stay able to work.',ids(function(n){return n.lane=='root'&&n.y<1998})],
['It becomes a questionnaire','The Work Ability Index has seven parts and gives a score from 7 to 49. This guide, from 1998, is the version many later studies cite.',['guide']],
['Can it spot trouble ahead?','Study after study linked lower scores with more sick leave or a disability pension later. This is the strongest evidence for the index.',ids(function(n){return n.lane=='predict'&&n.lib})],
['But it misses people','In one Dutch study, the cut-off for poor work ability found only 7.5% of the office workers who had 15 or more sick days.',['10.1371/journal.pone.0126969']],
['Can one question do the job?','The first question is often used alone, as the Work Ability Score. It predicts the same things, though mostly not as well as the full index.',ids(function(n){return n.lane=='one'&&!search(n)})],
['One score or two?','As the index was translated, several studies found two or three groups of questions, not one. Researchers still disagree about this.',ids(function(n){return n.lane=='fit'&&!search(n)})],
['What is still missing','We found no study of whether the full index means the same thing to different groups, such as men and women. We also found no work on how big a change in the full score matters.',[]]];
function story(i){step=i;sel=null;route=null;focus=S[i][2];k=1;tx=0;draw();side.innerHTML='<p class="m">Step '+(i+1)+' of '+S.length+'</p><h2>'+S[i][0]+'</h2><p>'+S[i][1]+'</p><div class="acts">'+(i?'<button type="button" class="b" id="bk">Back</button>':'')+(i<S.length-1?'<button type="button" class="b go" id="nx">Next</button>':'')+'<button type="button" class="b" id="clr">'+(i<S.length-1?'Stop':'Explore the map')+'</button></div>';reveal()}
function view(m){document.getElementById('mapview').hidden=!m;document.getElementById('key').hidden=!m;document.getElementById('key').style.display=m?'':'none';document.getElementById('zooms').style.display=m?'':'none';document.getElementById('listview').hidden=m;[['vmap',m],['vlist',!m]].forEach(function(v){var b=document.getElementById(v[0]);b.classList.toggle('on',v[1]);b.setAttribute('aria-pressed',v[1])});if(m)draw()}
document.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var i=b.id;if(b.dataset.id){view(true);pick(by[b.dataset.id],true);side.focus({preventScroll:true});if(b.closest('.ml')&&innerWidth>940)document.getElementById('mapview').scrollIntoView({block:'start'})}
 else if(i=='story'){view(true);story(0)}else if(i=='nx'||i=='bk'){story(step+(i=='nx'?1:-1));var q=document.getElementById(i)||document.getElementById('clr');q.focus({preventScroll:true})}
 else if(i=='clr')pick(null);else if(i=='trace')trace();else if(i=='vmap')view(true);else if(i=='vlist')view(false);else if(i=='zi')zoom(1.7,W()/2);else if(i=='zo')zoom(1/1.7,W()/2);else if(i=='reset'){sel=null;focus=null;route=null;step=-1;panel();anim(1,0)}});
svg.addEventListener('keydown',function(e){var t=e.target.closest('[data-n]');if(t&&(e.key=='Enter'||e.key==' ')){e.preventDefault();pick(by[t.getAttribute('data-n')])}});
var P={},live=false,lastD=0,down=null;
svg.addEventListener('pointerdown',function(e){P[e.pointerId]=e.clientX;moved=false;lastD=0;down=e.target.closest('[data-n]');live=true});
window.addEventListener('pointermove',function(e){if(!(e.pointerId in P))return;var q=Object.keys(P);if(q.length==2){P[e.pointerId]=e.clientX;var a=P[q[0]],b=P[q[1]],d=Math.max(20,Math.abs(a-b));if(lastD)zoom(d/lastD,(a+b)/2-svg.getBoundingClientRect().left,true);lastD=d;moved=true;return}var dx=e.clientX-P[e.pointerId];if(!moved&&Math.abs(dx)<5)return;moved=true;svg.classList.add('drag');P[e.pointerId]=e.clientX;tx+=dx;clamp();draw()});
function up(e){if(!(e.pointerId in P))return;delete P[e.pointerId];svg.classList.remove('drag');if(e.type=='pointerup'&&!moved&&down){pick(by[down.getAttribute('data-n')]);down=null}}
window.addEventListener('pointerup',up);window.addEventListener('pointercancel',up);
document.addEventListener('pointerdown',function(e){if(!box.contains(e.target))live=false});document.addEventListener('keydown',function(e){if(e.key=='Escape'){live=false;pick(null)}});
box.addEventListener('wheel',function(e){if(!live&&!e.ctrlKey)return;e.preventDefault();var x=e.clientX-svg.getBoundingClientRect().left;if(Math.abs(e.deltaX)>Math.abs(e.deltaY)){tx-=e.deltaX;clamp();draw()}else zoom(Math.exp(-e.deltaY*.0015),x,true)},{passive:false});
new ResizeObserver(function(){clamp();draw()}).observe(box);if(document.fonts)document.fonts.ready.then(draw);
panel();if(W()<600){k=2.4;tx=0}draw();
var h=location.hash.slice(1);if(h=='story')story(2);else if(h=='list')view(false);else if(h=='trace'){pick(by['10.1007/s00420-021-01740-9']);trace()}else if(by[decodeURIComponent(h)])pick(by[decodeURIComponent(h)],true);
})();
