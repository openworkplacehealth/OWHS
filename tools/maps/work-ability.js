// any error while starting is shown on the page, by the fallback script in work-ability.html
try{(function(){
var D=JSON.parse(document.getElementById('data').textContent),N=D.nodes,L=D.lanes,by={},svg=document.getElementById('svg'),box=document.getElementById('box'),side=document.getElementById('side'),NS='http://www.w3.org/2000/svg';
N.forEach(function(n){by[n.id]=n;n.up=[];n.dn=[]});D.links.forEach(function(e){by[e[0]].up.push(by[e[1]]);by[e[1]].dn.push(by[e[0]])});
N.forEach(function(n){[n.up,n.dn].forEach(function(a){a.sort(function(p,q){return p.y-q.y})})});
var search=function(n){return n.src=='search'};
function media(q,w){return window.matchMedia?window.matchMedia(q):{matches:!!w&&window.innerWidth<=w}}
var Y0=1990,Y1=2026,row=null,origin=null,traced=null,restoring=false,phone=media('(max-width:640px)',640),mid=media('(max-width:940px)',940),k=1,tx=0,sel=null,focus=null,route=null,step=-1,moved=false,PL=26,PR=40,calm=media('(prefers-reduced-motion: reduce)').matches;
function $(i){return document.getElementById(i)}
var mapview=$('mapview'),stepbar=$('stepbar'),rowsel=$('rowsel'),qbar=$('qbar');
function W(){return box.clientWidth}function Hh(){return box.clientHeight}
function X(y){return PL+(y-Y0)/(Y1-Y0)*(W()-PL-PR)*k+tx}
function clamp(){if(!W())return;var w=(W()-PL-PR)*k;tx=Math.min(0,Math.max(W()-PL-PR-w,tx))}
function r(n){return 9}
function el(t,a,p,s){var e=document.createElementNS(NS,t);for(var q in a)e.setAttribute(q,a[q]);if(s!=null)e.textContent=s;if(p)p.appendChild(e);return e}
function esc(s){var d=document.createElement('i');d.textContent=s;return d.innerHTML.replace(/"/g,'&quot;')}
// the 1991 paper that describes the index
var origin_='https://openalex.org/W207821580';
// where a browser gives no canvas, label widths are estimated
var meas=document.createElement('canvas').getContext('2d')||{measureText:function(s){return{width:s.length*7.5}}},fam='sans-serif';
function font(bold){meas.font=(bold?'700':'400')+' 14.5px '+fam}
function wrap(s,max){var out=[''];s.split(' ').forEach(function(word){var i=out.length-1,next=out[i]?out[i]+' '+word:word;if(out[i]&&meas.measureText(next).width*1.16+18>max)out.push(word);else out[i]=next});return out}
// one question at a time: the chosen row, unless the walk-through or a traced route is running
function active(){return step>=0||route?null:row}
function home(){return !row&&W()<600?2.4:1}
function fitting(){return step>=0&&mid.matches}
// rows drawn: on phones only the chosen one; in the walk-through on small screens only those the step lights
function shown(){if(fitting())return L.filter(function(l){return N.some(function(n){return n.lane==l[0]&&focus.indexOf(n.id)>-1})});var a=active();return a&&phone.matches?L.filter(function(l){return l[0]==a}):L}
function range(){var a=active(),ys=fitting()?focus.map(function(i){return by[i].y}):a?N.filter(function(n){return n.lane==a}).map(function(n){return n.y}):null;Y0=1990;Y1=2026;if(!ys||!ys.length)return;
 var lo=Math.min.apply(null,ys)-1,hi=Math.min(2026,Math.max.apply(null,ys)+1);while(hi-lo<8){lo--;if(hi<2026)hi++}Y0=lo;Y1=hi}
function width(s,bold){font(bold);var v=meas.measureText(s).width;font();return v}
function status(n){return n.lib?'in our library':search(n)?'not in our library, found by the wider search':'not in our library, cited by studies in our library'}
// Once a map has been drawn it stays on the page: the fallback is only for a map that never started.
// The class lets phones put the longer text under the map while the map is showing.
function draw(){var kept=[].slice.call(svg.childNodes);try{paint();if(!window.mapStarted&&W()){window.mapStarted=true;mapview.parentNode.classList.add('mapmode')}}catch(e){if(window.mapStarted&&kept.length){svg.textContent='';kept.forEach(function(c){svg.appendChild(c)})}if(window.mapStarted||!window.mapFailed)throw e;window.mapFailed(e)}}
function paint(){
 var held=document.activeElement,keepN=held&&held.getAttribute&&held.getAttribute('data-n'),keepL=held&&held.getAttribute&&held.getAttribute('data-l');
 if(!W())return;
 svg.textContent='';var w=W(),top=10,one=active(),tight=fitting();
 var probe=el('text',{},el('g',{class:'nd'},svg));fam=getComputedStyle(probe).fontFamily;font();svg.textContent='';
 range();var vis=shown(),alone=one&&phone.matches,whole=tight&&focus.length>40;
 // spread rows are laid out one dot to a line: the chosen question, or the rows of a small-screen walk-through step when they are short
 var short=tight&&N.filter(function(n){return vis.some(function(l){return l[0]==n.lane})}).length<=12,spread=function(id){return one==id||short&&vis.some(function(l){return l[0]==id})};
 qbar.hidden=tight;rowsel.value=row||'';$('allq').hidden=!row;
 // place dots. In the full map, dots close in time take the next line. The chosen question gets more lines, so more labels fit.
 var rows=[0,1,-1,2,-2,3,-3,4,-4,5,-5,6,-6,7,-7];
 var laneNames=vis.map(function(l){return l[0]});
 N.forEach(function(n){n.on=laneNames.indexOf(n.lane)>-1;n.lab=null});
 vis.forEach(function(l){var mine=N.filter(function(n){return n.lane==l[0]}).sort(function(a,b){return a.y-b.y||(b.n||0)-(a.n||0)}),used=[];l.words=wrap(l[1],tight?(w-28)*1.15:w-52);
  // one question alone: each dot takes the first line where its label fits to one side, adding lines as needed, so every label shows
  // one question alone: each dot takes the first line where its label fits to one side (or else on the lines under it), adding lines as needed
  if(spread(l[0])){var taken=[],free=function(q,a,z){return!(taken[q]||[]).some(function(u){return a<u[1]&&z>u[0]})},take=function(q,a,z){(taken[q]=taken[q]||[]).push([a,z])};
   mine.forEach(function(n){var x=X(n.y),text=width(n.t)+8>w-16?wrap(n.t,w-16):[n.t],lw=Math.max.apply(null,text.map(function(s){return width(s)}))+8,sides=text.length>1?[]:[['start',x-12,x+lw+16],['end',x-lw-16,x+12]].filter(function(s){return s[0]=='start'?s[2]<=w:s[1]>=0}),cx=Math.max(8,Math.min(x-lw/2,w-8-lw)),q=0,got=null;
   for(;!got;q++){if(sides.length){sides.some(function(s){if(!free(q,s[1],s[2]))return false;take(q,s[1],s[2]);got=s[0];return true})}
    else if(free(q,x-12,x+12)&&text.every(function(s,j){return free(q+j+1,cx-4,cx+lw)})){take(q,x-12,x+12);text.forEach(function(s,j){take(q+j+1,cx-4,cx+lw)});got='under'}}
   n.px=x;n.q=q-1;n.way=got;n.text=text;n.cx=cx;used.push({q:q-1,n:n});if(got=='under')used.push({q:q-1+text.length,n:n})});used.sort(function(a,b){return a.n.y-b.n.y})}
  else mine.forEach(function(n){var x=X(n.y),q=0;for(;q<rows.length;q++){if(!used.some(function(u){return u.q==rows[q]&&Math.abs(u.x-x)<(whole?9:r(u.n)+r(n)+4)}))break}if(q==rows.length)q=0;used.push({x:x,q:rows[q],n:n});n.px=x;n.q=rows[q]});
  // among the dots of its year, the paper that describes the index takes the lowest line, where there is room for its name
  var o=by[origin_];if(o.lane==l[0]&&!spread(l[0])){var low=used.filter(function(u){return u.n.y==o.y&&Math.abs(u.n.px-o.px)<1}).sort(function(a,b){return b.q-a.q})[0],mine_=used.filter(function(u){return u.n==o})[0];if(low&&mine_){var q_=low.q;low.q=low.n.q=mine_.q;mine_.q=o.q=q_}}
  var qs=used.map(function(u){return u.q});l.lo=Math.min.apply(null,qs);l.hi=Math.max.apply(null,qs);l.a=used[0].n;l.z=used[used.length-1].n;
  l.lh=tight?16:19;l.head=(tight?8:22)+l.words.length*l.lh;l.pad=tight?22:32;l.gap=spread(l[0])?(phone.matches?27:30):23});
 var fixed=top+34+vis.reduce(function(s,l){return s+l.head+l.pad},0),avail=0,base=alone?0:innerWidth<=940?540:640;
 if(tight){avail=Math.max(170,innerHeight-$('stepbar').offsetHeight-102);
  var spans=vis.reduce(function(s,l){return s+l.hi-l.lo},0),g2=spans?Math.max(7,Math.min(34,(avail-fixed)/spans)):23;vis.forEach(function(l){if(!spread(l[0]))l.gap=g2});base=Math.min(avail,420)}
 vis.forEach(function(l){l.h=l.head+(l.hi-l.lo)*l.gap+l.pad});
 var need=top+34+vis.reduce(function(s,l){return s+l.h},0),h=Math.max(base,need),spare=(h-need)/vis.length;
 // a walk-through step too tall for the window is scaled down to fit, so its text and dots stay together
 box.style.height=(tight?Math.min(h,avail):step>=0?Math.min(h,Math.max(600,innerHeight-96)):h)+5+'px';side.style.maxHeight=innerWidth<=940||step>=0?'':h+5+'px';svg.setAttribute('viewBox','0 0 '+w+' '+h);
 var pxy=X(2001)-X(2000),st=pxy>44?1:pxy>18?2:pxy>8?5:10;
 for(var y=Math.ceil(Y0);y<=Y1;y++)if(y%st==0){var x=X(y);if(x<-30||x>w+30)continue;el('line',{x1:x,x2:x,y1:top,y2:h-30,class:'gl'},svg);el('text',{x:x,y:h-11,class:'yr','text-anchor':'middle'},svg,y)}
 var at=top;vis.forEach(function(l){l.top=at;var first=at+l.head+11+spare/2;N.forEach(function(n){if(n.lane==l[0])n.py=first+(n.q-l.lo)*l.gap});l.cy=first-l.lo*l.gap;at+=l.h+spare});
 // the pale branches. A lane that starts before the guide still branches off to the right of it.
// (the question shown alone has its dots spread over many lines, so it gets no branch)
 vis.forEach(function(l){if(spread(l[0]))return;var x1=X(l.a.y),x2=X(l.z.y);if(vis.length<L.length||l==L[0]){el('path',{d:'M'+x1+' '+l.cy+'L'+x2+' '+l.cy,class:'br'},svg);return}var gx=by.guide.px,gy=L[0].cy,xj=Math.max(x1,X(2002));el('path',{d:'M'+gx+' '+gy+'C'+(gx+(xj-gx)*.15)+' '+l.cy+' '+(gx+(xj-gx)*.35)+' '+l.cy+' '+xj+' '+l.cy+'L'+x2+' '+l.cy,class:'br'},svg);if(x1<xj)el('path',{d:'M'+x1+' '+l.cy+'L'+xj+' '+l.cy,class:'br'},svg)});
 var lit=null;if(focus){lit={};focus.forEach(function(i){lit[i]=1})}else if(sel){lit={};lit[sel.id]=1;sel.up.concat(sel.dn).forEach(function(n){lit[n.id]=1})}
 if(sel){sel.up.forEach(function(n){edge(n,sel,'up')});sel.dn.forEach(function(n){edge(sel,n,'dn')})}
 if(route)for(var q=0;q<route.length-1;q++)edge(route[q+1],route[q],'up');
 function edge(a,b,c){if(!a.on||!b.on)return;var m=(a.px+b.px)/2;el('path',{d:'M'+a.px+' '+a.py+'C'+m+' '+a.py+' '+m+' '+b.py+' '+b.px+' '+b.py,class:'ed '+c},svg)}
 var off=function(n){return !!one&&n.lane!=one&&!(sel&&lit&&lit[n.id])},faint=function(n){return lit?!lit[n.id]:off(n)};
 var placed=[];vis.forEach(function(l){l.tw=Math.max.apply(null,l.words.map(function(s){return width(s,true)}))*(tight?1:1.2)+18;placed.push([0,l.top+2,l.tw+12,l.top+l.head-4])});
 var drawn=N.filter(function(n){return n.on});
 drawn.forEach(function(n){var R=r(n)+(sel==n?7:n.full?5:0);if(!faint(n))placed.push([n.px-R,n.py-R,n.px+R,n.py+R,n.id])});
 var roomy=function(n){return n.id==origin_||step>=0&&lit[n.id]};
 var pr=function(n){return(sel==n?1e4:0)+(n.id==origin_?500:0)+(lit&&lit[n.id]?1e3:0)+(n.full?20:0)+(n.n||0)};
 // the chosen dot's label is placed first and takes its space, so no other label can sit over it
 drawn.slice().sort(function(a,b){return pr(b)-pr(a)}).forEach(function(n){if(faint(n)||whole)return;var chosen=sel==n,lines=chosen&&width(n.t,true)+12>w-20?wrap(n.t,w-24):spread(n.lane)?n.text:[n.t],tw=Math.max.apply(null,lines.map(function(s){return width(s,chosen)}))+(chosen?10:4),down=(lines.length-1)*17,R=r(n)+(chosen?10:n.full?10:5);
  var tries=[[n.px+R,n.py+5-down/2,'start'],[n.px-R,n.py+5-down/2,'end'],[n.px,n.py-R-2-down,'middle'],[n.px,n.py+R+11,'middle']],cx=Math.max(8,Math.min(n.px-tw/2,w-8-tw));
  // the chosen dot, and dots of a question shown alone, can also use places that are kept inside the map
  if(chosen||spread(n.lane)||roomy(n))[-R-2-down,R+11,34,-28-down,54,-48-down].slice(0,chosen||roomy(n)?6:2).forEach(function(dy){tries.push([cx,n.py+dy,'start'])});
  if(spread(n.lane)&&n.way=='end')tries.unshift(tries.splice(1,1)[0]);
  if(spread(n.lane)&&n.way=='under')tries.unshift([n.cx,n.py+(phone.matches?27:30)+5,'start']);
  var boxOf=function(o){var x0=o[2]=='start'?o[0]:o[2]=='end'?o[0]-tw:o[0]-tw/2;return[x0,o[1]-14,x0+tw,o[1]+5+down]};
  tries.some(function(o){var b=boxOf(o);if(b[0]<4||b[2]>w-4||b[1]<2||b[3]>h-30)return false;if(placed.some(function(p){return p[4]!=n.id&&b[0]<p[2]+3&&b[2]>p[0]-3&&b[1]<p[3]&&b[3]>p[1]}))return false;placed.push(b);n.lab=o;n.lines=lines;return true});
  if(!n.lab&&chosen){n.lab=[cx,n.py+R+14,'start'];n.lines=lines;placed.push(boxOf(n.lab))}});
 function label(n,parent,cls){var t=el('text',{x:n.lab[0],y:n.lab[1],'text-anchor':n.lab[2]},parent);if(cls)t.setAttribute('class',cls);n.lines.forEach(function(s,j){el('tspan',{x:n.lab[0],dy:j?17:0},t,s)})}
 // drawn row by row, heading first, so the Tab key follows the rows
 vis.forEach(function(l){var on=one==l[0],g=el('g',{class:'lh'+(on?' on':''),tabindex:0,role:'button','data-l':l[0],'aria-pressed':on,'aria-label':'Show only this question: '+l[1]},svg);el('title',{},g,'Show only this question');
  var frame=el('rect',{x:6,y:l.top+4,height:l.words.length*l.lh+(tight?5:10),rx:8},g),long=Math.max.apply(null,l.words.map(function(s,j){return el('text',{x:14,y:l.top+(tight?17:22)+j*l.lh,class:'ln'+(tight?' sm':'')},g,s).getComputedTextLength()}));frame.setAttribute('width',long+17);
  drawn.filter(function(n){return n.lane==l[0]}).sort(function(a,b){return a.y-b.y}).forEach(function(n){var f=faint(n),c='nd'+(n.lib?'':search(n)?' new':' out')+(sel==n?' sel':'')+(lit&&f?' dim':!lit&&f?' off':''),e=el('g',{class:c,tabindex:off(n)&&!(lit&&lit[n.id])?-1:0,role:'button','data-n':n.id,'aria-label':n.t+', '+n.y+', '+l[1]+', '+status(n)},svg),R=r(n)+(n.full?4.5:0);
   el('title',{},e,n.t+' ('+n.y+')');el('circle',{cx:n.px,cy:n.py,r:17,fill:'transparent'},e);el('circle',{cx:n.px,cy:n.py,r:r(n),class:'c'},e);if(n.full)el('circle',{cx:n.px,cy:n.py,r:R,class:'rd'},e);
   if(sel==n)el('circle',{cx:n.px,cy:n.py,r:R+5,class:'so'},e);el('circle',{cx:n.px,cy:n.py,r:R+(sel==n?9:6),class:'fr'},e);if(n.lab&&sel!=n)label(n,e)})});
 if(sel&&sel.on&&sel.lab)label(sel,svg,'sl');
 $('zo').disabled=k<=1;$('zi').disabled=k>=8;
 var back=keepN?dot(keepN):keepL?svg.querySelector('[data-l="'+keepL+'"]'):null;if(back){restoring=true;back.focus({preventScroll:true});restoring=false}
}
function attr(i){return window.CSS&&CSS.escape?CSS.escape(i):i.replace(/["\\]/g,'\\$&')}
function dot(i){return svg.querySelector('[data-n="'+attr(i)+'"]')}
var raf;function anim(k2,tx2){cancelAnimationFrame(raf);if(calm||!window.requestAnimationFrame){k=k2;tx=tx2;clamp();draw();return}var k0=k,t0=tx,s=performance.now();(function go(t){var p=Math.min(1,Math.max(0,(t-s)/260)),e=p*(2-p);k=k0+(k2-k0)*e;tx=t0+(tx2-t0)*e;clamp();draw();if(p<1)raf=requestAnimationFrame(go)})(s)}
function zoom(f,cx,now){var k2=Math.min(8,Math.max(1,k*f)),t2=(cx-PL)-((cx-PL-tx)/k)*k2;if(now){k=k2;tx=t2;clamp();draw()}else anim(k2,t2)}
// on phones and tablets the panel sits below the map, so bring it on screen. The short wait lets a tap finish first; focus is left where it is.
function reveal(){if(innerWidth>940)return;setTimeout(function(){var b=side.getBoundingClientRect();if(b.top>=70&&b.bottom<=innerHeight)return;side.scrollIntoView({block:b.height>innerHeight-90?'start':'nearest',behavior:calm?'instant':'smooth'})},60)}
function list(a,cap){var more=cap&&a.length>6;return '<ul>'+a.map(function(n,i){return '<li'+(more&&i>5?' hidden':'')+'><button type="button" class="lk" data-id="'+esc(n.id)+'">'+n.y+': '+esc(n.t)+'</button></li>'}).join('')+'</ul>'+(more?'<button type="button" class="b all">Show all '+a.length+'</button>':'')}
function top_(meta,title){return '<div class="ph"><div>'+(meta?'<p class="m">'+meta+'</p>':'')+'<h2>'+title+'</h2></div><button type="button" class="b" id="clr">Clear</button></div>'}
function panel(){var n=sel;if(!n){side.innerHTML='<h2>Start anywhere</h2><p>Time runs left to right. The oldest work is on the left.</p><p>Drag to move. Use + and &minus; to zoom. To zoom with your mouse wheel, click the map first.</p><p>Or press <b>Walk me through it</b> for the story in eleven short steps.</p>';return}
 var h=top_(n.y+' · '+esc(n.au),esc(n.t));
  var because=function(){var w=n.why.map(function(c){return D.reasons[c]});return esc(w.length>1?w.slice(0,-1).join(', ')+' and '+w[w.length-1]:w[0])},note=n.note?'<p>'+esc(n.note)+'</p>':'';
 if(n.lib)h+='<span class="tag">'+n.m.map(esc).join(' and ')+'</span><p>'+esc(n.f)+'</p><p class="m">'+esc(n.who)+'</p>'+(n.full?'<p><a href="/maps/'+n.full+'.html">Read our full summary</a></p>':'');
 else if(search(n))h+='<p>It isn\u2019t in our library, so we don\u2019t say what it found. A wider search in December 2026 found it. It\u2019s here because '+because()+'.</p>'+note;
 else h+='<p>It isn\u2019t in our library, so we don\u2019t say what it found. It\u2019s here because '+because()+'. '+n.n+(n.n==1?' of the studies in our library cites it':' of the studies in our library cite it')+'.</p>'+note;
 if(n.corrected)h+='<p>A <a href="'+esc(n.corrected)+'">correction</a> to this paper has been published.</p>';
 h+='<p class="m">'+(n.url?'<a href="'+esc(n.url)+'">'+esc(n.title)+'</a>':esc(n.title))+'</p>';
 if(n.up.length)h+='<h3><i class="ln-up"></i>Earlier work it cites</h3>'+list(n.up,true);
 if(n.dn.length)h+='<h3><i class="ln-dn"></i>Later studies that cite it</h3>'+list(n.dn,true);
 if(n.up.some(function(u){return u.y<n.y}))h+='<div class="acts"><button type="button" class="b" id="trace">Trace it back</button></div>';side.innerHTML=h;side.scrollTop=0}
function unwalk(){step=-1;focus=null;stepbar.hidden=true;stepbar.innerHTML='';side.hidden=false;mapview.classList.remove('walk')}
// leave the walk-through or a traced route, so the chosen question (if any) applies again
function settle(){if(step>=0||route){unwalk();route=null;traced=null;k=home();tx=0}focus=null}
function pick(n,center){settle();if(n&&row&&n.lane!=row){row=n.lane;k=home();tx=0}sel=n;panel();draw();if(n){reveal();if(center&&(n.px<60||n.px>W()-60))anim(k,tx+W()/2-n.px)}}
function setRow(id){settle();row=id;if(sel&&id&&sel.lane!=id)sel=null;panel();k=home();tx=0;draw()}
// closing the panel returns you to where you were: the dot, or the List entry you opened it from
function seen(e){var b=e.getBoundingClientRect();if(b.top<80||b.bottom>innerHeight-8)e.scrollIntoView({block:'center',behavior:'instant'})}
function clear(){var was=sel||traced,from=origin,walked=step>=0,back=null;origin=null;settle();sel=null;if(!walked&&was&&row)row=was.lane;panel();
 if(walked){draw();back=$('story')}
 else if(from&&from.list){view(false);back=$('listview').querySelector('[data-id="'+attr(from.id)+'"]')}
 else{draw();if(was){if(was.px<12||was.px>W()-12){tx+=W()/2-was.px;clamp();draw()}back=dot(was.id)}}
 if(back){back.focus({preventScroll:true});seen(back)}}
function trace(){var n=sel,path=[n],c=n,met={};while(c.up.length){var o=c.up.filter(function(u){return u.y<c.y&&!met[u.id]});if(!o.length)break;var lib=o.filter(function(u){return u.lib&&u.up.length});c=lib.length?lib.sort(function(a,b){return b.n-a.n})[0]:o[0];met[c.id]=1;path.push(c)}
 focus=path.map(function(p){return p.id});sel=null;traced=n;route=path;k=1;tx=0;draw();
 side.innerHTML=top_('',path.some(function(p){return p.lane=='root'})?'Back to the start':'As far back as the citations go')+'<p>One route from \u201c'+esc(n.t)+'\u201d to early work. Each paper lists the next one in its references.</p>'+list(path)+'<p class="m">There are other routes too.</p>';reveal()}
function ids(q){return N.filter(q).map(function(n){return n.id})}
var S=[['It starts in Finland','From 1981 a Finnish project followed council workers as they got older. It asked what helps people stay able to work.',ids(function(n){return n.lane=='root'&&n.y<1998})],
['It becomes a questionnaire','The Work Ability Index has seven parts and gives a score from 7 to 49. This guide, from 1998, is the version many later studies cite.',['guide']],
['What is work ability?','Researchers have also argued about what work ability means, and built other ways to measure it. These works aren\u2019t in our library, so we don\u2019t say what they found.',ids(function(n){return n.lane=='idea'||n.lane=='rival'})],
['Can it spot trouble ahead?','Study after study linked lower scores with more sick leave or a disability pension later. This is the strongest evidence for the index.',ids(function(n){return n.lane=='predict'&&n.lib})],
['But it misses people','In one Dutch study, the cut-off for poor work ability found only 7.5% of the office workers who had 15 or more sick days.',['10.1371/journal.pone.0126969']],
['The argument goes on','A wider search found more studies that followed people over time, and a letter and a reply arguing over what the index really predicts. They aren\u2019t in our library, so we don\u2019t say what they found.',ids(function(n){return n.lane=='predict'&&search(n)})],
['Can one question do the job?','The first question is often used alone, as the Work Ability Score. It predicts the same things, though mostly not as well as the full index.',ids(function(n){return n.lane=='one'&&!search(n)})],
['One score or two?','As the index was translated, several studies found two or three groups of questions, not one. Researchers still disagree about this.',ids(function(n){return n.lane=='fit'&&n.lib})],
['Does it hold steady?','When people were asked again a few weeks later, scores held fairly steady. In rehabilitation, the single question picked up change.',ids(function(n){return n.lane=='steady'&&n.lib})],
['Can it be improved?','The wider search found trials and reviews of programmes meant to improve work ability. They aren\u2019t in our library, so we don\u2019t say what they found.',ids(function(n){return n.lane=='change'})],
['What is still missing','We found no study of whether the full index means the same thing to different groups, such as men and women. We also found no work on how big a change in the full score people find important. One study reports how much the score moves when nothing has changed.',ids(function(){return true})]];
// On small screens the step sits directly above the map, which is fitted to what the step lights. On wide screens it uses the side panel.
function story(i){unwalk();step=i;sel=null;origin=null;traced=null;route=null;focus=S[i][2];k=1;tx=0;mapview.classList.add('walk');
 var h='<p class="m">Step '+(i+1)+' of '+S.length+'</p><h2>'+S[i][0]+'</h2><p>'+S[i][1]+'</p><div class="acts">'+(i?'<button type="button" class="b" id="bk">Back</button>':'')+(i<S.length-1?'<button type="button" class="b go" id="nx">Next</button>':'')+'<button type="button" class="b" id="clr">'+(i<S.length-1?'Stop':'Explore the map')+'</button></div>';
 if(mid.matches){side.innerHTML='';side.hidden=true;stepbar.innerHTML=h;stepbar.hidden=false;draw();stepbar.scrollIntoView({block:'start',behavior:'instant'})}
 else{side.innerHTML=h;draw();var ys=focus.map(function(i){return by[i].py}),m=box.getBoundingClientRect(),a=m.top+Math.min.apply(null,ys)-70,b=m.top+Math.max.apply(null,ys)+40;
  if(a<80||b>innerHeight)window.scrollBy({top:b-a<innerHeight-80&&b>innerHeight?b-innerHeight:a-80,behavior:'instant'})}}
function view(m){if(!m)settle();mapview.hidden=!m;mapview.parentNode.classList.toggle('mapmode',!!(m&&window.mapStarted));['intro','key'].forEach(function(i){$(i).style.display=m?'':'none'});$('zooms').style.display=m?'':'none';qbar.style.display=m?'':'none';$('listview').hidden=m;[['vmap',m],['vlist',!m]].forEach(function(v){var b=$(v[0]);b.classList.toggle('on',v[1]);b.setAttribute('aria-pressed',v[1])});if(m)draw()}
document.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var i=b.id;
 if(b.dataset.id){var listed=!!b.closest('.ml');if(listed)origin={list:true,id:b.dataset.id};else if(!origin||!origin.list)origin={id:b.dataset.id};view(true);pick(by[b.dataset.id],true);side.focus({preventScroll:true});if(listed&&innerWidth>940)mapview.scrollIntoView({block:'start'})}
 else if(b.classList.contains('all')){var hid=b.previousElementSibling.querySelectorAll('li[hidden]');hid.forEach(function(li){li.hidden=false});hid[0].firstChild.focus();b.remove()}
 else if(i=='story'){view(true);story(0)}else if(i=='nx'||i=='bk'){story(step+(i=='nx'?1:-1));($(i)||$('clr')).focus({preventScroll:true})}
 else if(i=='clr')clear();else if(i=='trace')trace();else if(i=='allq')setRow(null),rowsel.focus();else if(i=='vmap')view(true);else if(i=='vlist')view(false);else if(i=='zi')zoom(1.7,W()/2);else if(i=='zo')zoom(1/1.7,W()/2);else if(i=='reset'){settle();row=null;sel=null;origin=null;panel();anim(1,0)}});
L.forEach(function(l){var o=document.createElement('option');o.value=l[0];o.textContent=l[1];rowsel.appendChild(o)});
rowsel.addEventListener('change',function(){setRow(rowsel.value||null)});
function toggle(t){var id=t.getAttribute('data-l');setRow(row==id&&active()?null:id)}
function choose(t){var i=t.getAttribute('data-n');origin={id:i};pick(by[i])}
svg.addEventListener('keydown',function(e){var t=e.target.closest('[data-n],[data-l]');if(t&&(e.key=='Enter'||e.key==' ')){e.preventDefault();if(t.hasAttribute('data-l'))toggle(t);else choose(t)}});
// a dot reached with the keyboard is brought into view, sideways in the map and down the page
svg.addEventListener('focusin',function(e){var t=e.target.closest('[data-n]');if(restoring||!t||!t.matches(':focus-visible'))return;var n=by[t.getAttribute('data-n')];if(n.px<12||n.px>W()-12){tx+=W()/2-n.px;clamp();draw()}var d=dot(n.id);if(d)seen(d)});
var P={},live=false,lastD=0,down=null;
svg.addEventListener('pointerdown',function(e){P[e.pointerId]=e.clientX;moved=false;lastD=0;down=e.target.closest('[data-n],[data-l]');live=true});
window.addEventListener('pointermove',function(e){if(!(e.pointerId in P))return;var q=Object.keys(P);if(q.length==2){P[e.pointerId]=e.clientX;var a=P[q[0]],b=P[q[1]],d=Math.max(20,Math.abs(a-b));if(lastD)zoom(d/lastD,(a+b)/2-svg.getBoundingClientRect().left,true);lastD=d;moved=true;return}var dx=e.clientX-P[e.pointerId];if(!moved&&Math.abs(dx)<5)return;moved=true;svg.classList.add('drag');P[e.pointerId]=e.clientX;tx+=dx;clamp();draw()});
function up(e){if(!(e.pointerId in P))return;delete P[e.pointerId];svg.classList.remove('drag');if(e.type=='pointerup'&&!moved&&down){if(down.hasAttribute('data-l'))toggle(down);else choose(down);down=null}}
window.addEventListener('pointerup',up);window.addEventListener('pointercancel',up);
document.addEventListener('pointerdown',function(e){if(!box.contains(e.target))live=false});document.addEventListener('keydown',function(e){if(e.key=='Escape'&&e.target!=rowsel){live=false;if(sel||step>=0||route)clear()}});
box.addEventListener('wheel',function(e){if(!live&&!e.ctrlKey)return;e.preventDefault();var x=e.clientX-svg.getBoundingClientRect().left;if(Math.abs(e.deltaX)>Math.abs(e.deltaY)){tx-=e.deltaX;clamp();draw()}else zoom(Math.exp(-e.deltaY*.0015),x,true)},{passive:false});
var seenW=0;function sized(){if(W()==seenW)return;seenW=W();clamp();draw()}if(window.ResizeObserver)new ResizeObserver(sized).observe(box);else window.addEventListener('resize',sized);if(document.fonts)document.fonts.ready.then(draw);
// Safari 13 and older have only addListener here; calling the newer name stopped the script, so the map never opened on its first row
function midChange(){if(step>=0)story(step)}if(mid.addEventListener)mid.addEventListener('change',midChange);else if(mid.addListener)mid.addListener(midChange);
if(phone.matches)row=L[0][0];panel();k=home();draw();
var h=location.hash.slice(1);if(h=='story')story(3);else if(h=='list')view(false);else if(h=='trace'){pick(by['10.1007/s00420-021-01740-9']);trace()}else if(by[decodeURIComponent(h)]){origin={id:decodeURIComponent(h)};pick(by[origin.id],true)}
})();
window.mapRan=true}catch(e){if(window.mapStarted||!window.mapFailed)throw e;window.mapFailed(e)}
