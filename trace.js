'use strict';
const $=q=>document.querySelector(q), ar=document.documentElement.lang==='ar', L=(en,arabic)=>ar?arabic:en;
const svg=$('#diagram'), button=$('#rename'), narrow=matchMedia('(max-width:600px)'), reduced=matchMedia('(prefers-reduced-motion:reduce)');
const op='/orders/{id}',schema=doc=>{
  const ref=doc.paths[op].get.responses['200'].content['application/json'].schema.$ref;
  return ref.slice(2).split('/').reduce((obj,key)=>obj[key],doc);
};
const [base,revision]=sample.specs.map(schema);
const fields=Object.keys(base.properties), normalize=s=>s.toLowerCase().replace(/[_-]/g,'');
// The demo isolates the same-parent, same-type, normalized-name branch of SS-09.
function compare(a,b){
  const added=Object.keys(b).filter(k=>!(k in a));
  return Object.keys(a).filter(k=>!(k in b)).map(from=>({
    from,to:added.find(k=>a[from].type===b[k].type && normalize(k)===normalize(from))
  })).filter(change=>change.to);
}
const edit=compare(base.properties,revision.properties)[0];
const ownerName=s=>s.toLowerCase().replace(/(model|response|request|dto|entity)+$/,'');
function trace({name,source}){
  let owner='';
  return source.split('\n').flatMap((raw,i)=>{
    const line=raw.replace(/\/\/.*/,'').trim(),found=line.match(/\b(?:class|interface|type|enum|mixin)\s+(\w+)/);
    if(found)owner=ownerName(found[1]);
    const keys=fields.filter(key=>{
      const k='(?:'+key+'|'+key.replace(/_([a-z])/g,(_,c)=>c.toUpperCase())+')';
      return new RegExp(`(['"])${k}\\1|\\b${k}\\s*\\??\\s*:|\\b\\w+\\s+${k}\\s*[;=]`).test(line)
        ||(owner==='order' && new RegExp(`\\.${k}\\b`).test(line));
    });
    return keys.length?[{name,line,n:i+1,keys}]:[];
  });
}
const sources=sample.files.map(trace),hits=sources.flat().filter(row=>row.keys.includes(edit.from));
const message=document.createElement('pre');
message.textContent="ERROR SS-09 GET "+op+"\nField '"+edit.from+"' removed; '"+edit.to+"' added (likely rename); clients break either way.";
$('#matches').append(message);
for(const file of sources){
  const title=document.createElement('strong'),pre=document.createElement('pre');
  title.textContent=file[0].name;
  pre.textContent=file.filter(row=>hits.includes(row)).map(r=>r.n+'   '+r.line).join('\n');
  $('#matches').append(title,pre);
}
let changed=false, wires=[], visible=true, frame=0, last=0, elapsed=0, pointer=null;
const ink='#141410',white='#fffdf3',sun='#ffcf12',red='#ff5321';
const rect=(x,y,w,h,fill,r=0,stroke='none',sw=1)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`;
const label=(x,y,t,s,fill=ink,cls='',anchor='start')=>`<text x="${x}" y="${y}" class="${cls}" text-anchor="${anchor}" font-size="${s}" fill="${fill}">${t}</text>`;
const path=(d,color=ink,w=1,attrs='')=>`<path d="${d}" fill="none" stroke="${color}" stroke-width="${w}" ${attrs}/>`;
const group=(x,y,t,content)=>`<g transform="matrix(1 ${t} 0 1 ${x} ${y})">${content}</g>`;
function panel(x,y,t,w,h,color,edge,body,m){
  const d=m?4:8,r=m?6:11,sw=m?1.25:2;
  let out=rect(d*1.3,d*2,w,h,'url(#hatch)',r);
  for(let i=d;i>0;i--)out+=rect(-Math.sign(t)*i*.58,i,w,h,i===d?ink:edge,r,ink,i===d?sw:.2);
  return group(x,y,t,out+rect(0,0,w,h,color,r,ink,sw)+body);
}
function port(x,y,r,hot){
  return `<circle cx="${x}" cy="${y}" r="${r}" fill="${hot?red:white}" stroke="${ink}" stroke-width="${r*.28}"/><circle cx="${x}" cy="${y}" r="${r*.4}" fill="${ink}"/>`;
}
function snippet({line},m){
  const members=line.match(/this\.\w+/g),keys=line.match(/json\['\w+'\]/g);
  if(members)return m?members.map(k=>k.slice(5)).join(' … '):members.join(', ');
  if(keys)return m?keys.map(k=>k.slice(5,-1)).join(' … '):keys[0]+' … '+keys[1].slice(4);
  return line.split('=> ').at(-1).replace(m?/^final /:/^$/,'');
}
function render(animate=false){
  const m=narrow.matches,W=m?390:900,H=m?342:680;
  const candidate=Object.fromEntries(fields.map(k=>changed&&k===edit.from?[edit.to,revision.properties[edit.to]]:[k,base.properties[k]]));
  const finding=compare(base.properties,candidate)[0], active=!!finding;
  document.body.classList.toggle('broken',active);
  button.querySelector('span').innerHTML=(active?L('Restore','استعد اسم الحقل'):L('Rename','غيّر اسم الحقل'))+' <code dir="ltr">'+edit.from+'</code>'+(active?'':L(' to ',' إلى ')+'<code dir="ltr">'+edit.to+'</code>');
  $('.status').innerHTML=active?`<b dir="ltr">SS-09</b> · <a href="#matches">${L('Likely rename · '+hits.length+' matches','تغيير محتمل للاسم · '+hits.length+' تطابقات')}</a>`:L('All three response fields match','الحقول الثلاثة متطابقة في الاستجابة');
  svg.setAttribute('viewBox',`0 0 ${W} ${H}`);
  const a=m?.155:.185, sw=m?1:1.8, size=m?11.4:19;
  const [x,y,w,h]=m?[22,115,133,145]:[62,215,286,277];
  const bx=m?10:13,by=m?46:91;
  let art=`<defs>
  <pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M-1 1 1-1M0 5 5 0M4 6 6 4" stroke="#312606" opacity=".55" stroke-width="1.3"/></pattern>
  <linearGradient id="paper" x2=".25" y2="1"><stop stop-color="#fffef7"/><stop offset="1" stop-color="#fff9e5"/></linearGradient>
  <linearGradient id="dark" x2=".35" y2="1"><stop stop-color="#302f29"/><stop offset="1" stop-color="#171713"/></linearGradient>
  <filter id="shade" x="-50%" y="-70%" width="220%" height="260%"><feGaussianBlur stdDeviation="${m?6:14}"/></filter>
  </defs>`;
  // Construction lines share the same projection as the contract and source planes.
  let guides='';
  for(const [gx,gy,gw,gh,t] of [[bx,by,w,h,a],[x,y,w,h,a],[m?229:568,m?62:124,m?150:300,m?119:224,-a],[m?229:568,m?214:412,m?150:300,m?115:222,-a]]){
    guides+=group(gx,gy,t,path(`M-28 0H${gw+31}M-28 ${gh}H${gw+31}M0 -30V${gh+38}M${gw} -30V${gh+38}`,ink,.85,'stroke-dasharray="4 5"'));
    art+=group(gx,gy,t,`<g opacity=".26" filter="url(#shade)">${rect(3,m?16:34,gw,gh,'#773b00',12)}</g>`);
  }
  art+=' <g opacity=".41">'+guides+'</g>';
  for(const [cx,cy] of (m?[[16,20],[200,63],[183,302],[371,322]]:[[15,45],[425,114],[835,23],[43,573],[478,604],[861,656]])){
    const r=m?4:7;
    art+=path(`M${cx-r} ${cy}h${r*2}M${cx} ${cy-r}v${r*2}`,ink,m?1:1.6);
  }
  const pad=m?10:20,tabW=m?24:47,tabH=m?18:32;
  const title=(v,txt)=>rect(pad,pad,tabW,tabH,ink,4)+label(pad+tabW/2,pad+tabH*.72,v,m?11:20,white,'','middle')+label(pad+tabW+(m?7:14),pad+tabH*.76,txt,m?13.5:25,ink,'label');
  const old=title('v1','OpenAPI')+path(`M0 ${m?37:72}h${w}`,ink,sw)+label(pad,m?55:102,edit.from,size)+label(w-pad,m?55:102,base.properties[edit.from].type,m?10:16,ink,'','end');
  art+=panel(bx,by,a,w,h,'#ffe683','#d5a712',old,m);
  let front=title('v2','OpenAPI')+label(pad,m?49:96,'GET /orders/{id}',m?11.3:21)+path(`M0 ${m?60:117}h${w}`,ink,sw);
  const starts={},ends=[];
  Object.entries(candidate).forEach(([key,val],i)=>{
    const row=m?28:53,cy=(m?74:143)+i*row,hot=fields[i]===edit.from;
    if(hot)front+=rect(.9,cy-row/2,w-1.8,row,active?red:sun);
    if(i)front+=path(`M0 ${cy-row/2}h${w}`,ink,sw*.72);
    front+=label(pad,cy+size*.34,key,size);
    if(hot&&active){
      const cw=m?43:81,ch=m?18:32;
      front+=rect(w-pad-cw-2,cy-ch/2,cw,ch,ink,4)+label(w-pad-cw/2-2,cy+size*.32,'SS-09',m?11:20,white,'','middle');
    }else front+=label(w-pad-4,cy+size*.32,val.type,m?10:16,ink,'','end');
    starts[fields[i]]=[x+w,y+w*a+cy];
  });
  art+=panel(x,y,a,w,h,'url(#paper)','#dedaca',front,m);
  for(const [j,file] of sources.entries()){
    const fx=m?229:568,fy=m?[62,214][j]:[124,412][j],fw=m?150:300,fh=m?[119,115][j]:[224,222][j];
    const th=m?31:58,ic=m?10:20;
    let body=path(`M0 ${th}h${fw}`,'#77776c',sw*.72);
    body+=group(ic,m?9:17,0,`<g transform="scale(${m?.62:1.12})">${path('M1 1h10l6 6v14H1zM11 1v6h6M5 12h8M5 16h6',sun,1.7)}</g>`);
    body+=label(m?28:55,m?20:38,file[0].name.split('/').pop(),m?12:21,white,'label');
    const rh=(fh-th-(m?6:12))/file.length;
    file.forEach((r,i)=>{
      const cy=th+rh*(i+.5)+(m?3:6),hot=hits.includes(r);
      const bg=hot?(active?red:'#494125'):'none';
      body+=rect(1,cy-rh/2,fw-2,rh,bg);
      const fg=hot?(active?ink:'#ffe36c'):white;
      body+=label(m?12:25,cy+(m?3.5:5.8),r.n,m?10:16,hot?fg:'#c1c1b5','','middle');
      body+=label(m?24:47,cy+(m?3.5:5.8),snippet(r,m),m?10:16,fg);
      for(const key of r.keys)ends.push({key,at:[fx,fy+cy],n:r.n,file:j});
    });
    art+=panel(fx,fy,-a,fw,fh,'url(#dark)','#58584d',body,m);
  }
  const previous=wires;
  wires=ends.sort((a,b)=>Number(a.key===edit.from)-Number(b.key===edit.from)).map(({key,at,n,file},i)=>{
    const hot=key===edit.from,cut=hot&&active,goal=cut?1:0,prev=previous[i];
    const width=m?3.6:6.5;
    const rope=`<g class="rope" data-line="${file}:${n}" data-field="${key}"><path stroke="#593c00" opacity=".27" stroke-width="${width+1}" transform="translate(0 ${m?3:6})"/><path stroke="${ink}" stroke-width="${width}"/><path stroke="${hot?red:white}" stroke-width="${width*.58}"/>${hot?`<path stroke="#ffb384" stroke-width="${width*.15}"/>`:''}</g>`;
    art+=rope;
    return {from:starts[key],at,i,hot,goal,c:animate&&prev&&!reduced.matches?prev.c:goal,v:0,bend:0,bv:0};
  });
  for(const [key,pt] of Object.entries(starts))art+=port(...pt,m?5.3:10,key===edit.from);
  for(const f of sources.keys())for(const r of sources[f]){
    const end=ends.find(e=>e.n===r.n&&e.file===f);
    art+=port(...end.at,m?3.9:7.5,hits.includes(r));
  }
  svg.innerHTML=art;
  svg.querySelectorAll('.rope').forEach((el,i)=>wires[i].el=el);
  svg.setAttribute('aria-label',L('Order response. ','استجابة الطلب. ')+$('.status').textContent+'. '+hits.map(r=>r.name+':'+r.n).join(', '));
  draw(animate&&!reduced.matches?.024:0);visibility();
}
// Each strand has a damped spring for lateral deflection and another for cut/rejoin travel.
function draw(dt){
  const unit=narrow.matches?.45:1;
  for(const r of wires){
    const [x,y]=r.from,[u,v]=r.at,gap=u-x;
    const pull=pointer?Math.exp(-(((x+u)/2-pointer.x)**2+((y+v)/2-pointer.y)**2)/(14000*unit*unit)):0;
    const drive=reduced.matches?0:Math.sin(elapsed*1.66+r.i*.42)*4*unit+pull*35*unit;
    for(let n=0;n<4;n++){
      const t=dt/4;
      r.bv+=((drive-r.bend)*110-12*r.bv)*t;r.bend+=r.bv*t;
      r.v+=((r.goal-r.c)*230-17*r.v)*t;r.c+=r.v*t;
    }
    const c=r.c,b=r.bend,fan=(r.i%5-2)*9*unit;
    const p=[x+gap*(.32+fan/(220*unit)),y+17*unit+b+fan],q=[u-gap*.36,v+24*unit+b-fan];
    // Subdivide the cubic at its midpoint so the uncut path is tangent-continuous.
    const avg=(a,b)=>a.map((n,i)=>(n+b[i])/2),s=avg([x,y],p),t=avg(p,q),z=avg(q,[u,v]),l=avg(s,t),h=avg(t,z),mid=avg(l,h);
    const left=[mid[0]-c*gap*.26,mid[1]+c*(80*unit+fan-(v-y)*.34)],right=[mid[0]+c*gap*.26,mid[1]+c*(35*unit-fan+(v-y)*.36)];
    const d=`M${x},${y}C${s} ${l[0]-c*gap*.2},${l[1]+c*28*unit} ${left}M${right}C${h[0]+c*gap*.19},${h[1]+c*10*unit} ${z} ${u},${v}`;
    for(const line of r.el.children)line.setAttribute('d',d);
  }
}
function schedule(){
  if(!frame&&visible&&!document.hidden&&!reduced.matches)frame=requestAnimationFrame(tick);
}
function tick(now){frame=0;const dt=Math.min(.04,(now-last)/1000);last=now;elapsed+=dt;draw(dt);schedule()}
function visibility(){
  cancelAnimationFrame(frame);frame=0;last=0;schedule();
}
new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;visibility()}).observe(svg);
document.addEventListener('visibilitychange',visibility);
svg.addEventListener('pointermove',e=>{pointer=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse())});
svg.addEventListener('pointerleave',()=>pointer=null);
button.onclick=()=>{
  const bounds=svg.getBoundingClientRect();
  visible=bounds.bottom>0&&bounds.top<innerHeight;
  changed=!changed;
  render(visible&&!document.hidden);
};
narrow.onchange=()=>render();
reduced.onchange=()=>{visibility();render()};
render();
$('.status').onclick=e=>{if(e.target.closest('a'))$('.source').open=true};
function setInstall(i){
  document.querySelectorAll('.choices button').forEach((b,j)=>{
    b.setAttribute('aria-pressed',i===j);$('#install-panel-'+j).hidden=i!==j;
  });
}
document.querySelectorAll('.choices button').forEach((b,i)=>b.onclick=()=>setInstall(i));
function hash(){
  const match=location.hash.match(/^#install-(?:tab|panel)-([0-7])$/);
  if(match){setInstall(+match[1]);$('#agents').scrollIntoView()}
  if(location.hash==='#matches')$('.source').open=true;
}
addEventListener('hashchange',hash);hash();
for(const b of document.querySelectorAll('.copy')){
  const label=b.querySelector('span'),reset=()=>label.textContent=L('Copy','نسخ');reset();
  b.onclick=async()=>{
    const code=b.parentNode.querySelector('code');
    try{await navigator.clipboard.writeText(code.textContent)}
    catch{
      const r=document.createRange();r.selectNodeContents(code);
      const selection=getSelection();selection.removeAllRanges();selection.addRange(r);
      if(!document.execCommand('copy')){label.textContent=L('Select & copy','حدّد وانسخ');return}
      selection.removeAllRanges();
    }
    label.textContent=L('Copied','تم النسخ');setTimeout(reset,1700);
  };
}
function menu(show){$('#menu').setAttribute('aria-expanded',show);$('#nav').classList.toggle('open',show)}
$('#menu').onclick=()=>menu(!$('#nav').classList.contains('open'));
$('#nav').onclick=()=>menu(false);
addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#nav').classList.contains('open')){menu(false);$('#menu').focus()}});
