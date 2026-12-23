'use strict';
const $=s=>document.querySelector(s),L=(e,a)=>document.documentElement.lang==='ar'?a:e;
const dialog=$('dialog'),lines=$('#lines'),veil=$('.veil'),start=$('#start'),pause=$('#pause');
const motion=matchMedia('(prefers-reduced-motion:reduce)');
// Group added blocks with their first line so every visible difference can be marked.
// These are the actual zero-based v2 rows in the five practice schemas.
const positions=[[3,10],[3,11,15],[3,8,14,21],[3,19,21],[3,8,12,15,19]];
const verdicts={BREAKING:L('Breaking','كاسر'),WARN:L('Warn','تحذير'),SAFE:L('Safe','آمن')};
let index,score,streak,limit,time,found,focusRow,choice,deadline,running=false,paused=false,shown=true,clock=0,rows=[],previous=0;
function say(text){$('#live').textContent=text}
function hud(){
  $('#seconds').max=limit;$('#seconds').value=time;
  $('#Time').textContent=Math.ceil(time)+'s';$('#Round').textContent=index+1+' / '+rounds.length;
  $('#Streak').textContent='×'+streak;$('#Score').textContent=score;
  $('#progress').textContent=found.size+' / '+rounds[index].diffs.length;
  $('#deadline').textContent=L('Time left ','الوقت المتبقي ')+Math.ceil(Math.min(time,deadline))+L('s',' ث');
}
function highlight(i,focus){
  if(i<0||i>=rows.length)return;
  rows[focusRow]?.classList.remove('lens');focusRow=i;
  rows[i].classList.add('lens');
  if(focus)rows[i].focus({preventScroll:true});
  const r=rows[i].getBoundingClientRect(),box=lines.getBoundingClientRect();
  if(focus&&(r.top<box.top||r.bottom>box.bottom))lines.scrollTop+=r.top-box.top-box.height/2;
}
function load(){
  const round=rounds[index],a=round.v1.split('\n'),b=round.v2.split('\n');
  if(index===2)a.splice(14,0,'','','');
  limit=time=30-index*2.5;found=new Set();focusRow=0;choice=null;deadline=12;
  lines.replaceChildren();lines.scrollTop=0;
  rows=b.map((line,i)=>{
    const el=document.createElement('button');el.className='pair';el.type='button';
    for(const text of [a[i]||'',line]){
      const c=document.createElement('code');c.textContent=text.trim()||'—';
      c.className='indent'+Math.min(5,text.search(/\S/)/2|0);el.append(c);
    }
    el.onpointerenter=e=>{if(e.pointerType==='mouse'&&Math.abs(e.movementX)+Math.abs(e.movementY)>0&&running&&!paused)highlight(i,false)};
    el.onpointermove=()=>{if(running&&!paused)highlight(i,false)};el.onfocus=()=>highlight(i,false);el.onclick=()=>mark(i);lines.append(el);
    return el;
  });
  if(running&&!motion.matches)rows.forEach((row,i)=>row.animate([{transform:'translateX(-18px)',opacity:.2},{transform:'none',opacity:1}],{duration:230,delay:i*17,fill:'backwards'}));
  highlight(0,false);hud();say(L('Find '+round.diffs.length+' differences.','ابحث عن '+round.diffs.length+' اختلافات.'));
}
function diffIndex(i){
  const v=positions[index],d=v.indexOf(i);
  if(d!==-1)return d;
  // Consecutive lines of the same addition share a single verdict.
  if(index===2&&[15,16].includes(i))return 2;
  if(index===3&&i===20)return 1;
  if([0,1,3,4].includes(index)&&i>v.at(-1))return v.length-1;
  return -1;
}
function mark(i){
  if(!running||paused||choice!==null)return;
  highlight(i,true);const d=diffIndex(i);
  if(d<0||found.has(d)){
    time=Math.max(0,time-2);say(L('No new change here. −2s','لا تغيير جديد هنا. خُصمت ثانيتان.'));
    if(!motion.matches)rows[i].animate([{background:'#ff622c',transform:'translateX(-5px)'},{transform:'translateX(5px)'},{transform:'none'}],260);
    hud();if(!time)end();return;
  }
  choice=d;deadline=12;
  const row=rows[positions[index][d]];
  $('dialog code').textContent=[...row.children].map((c,i)=>'v'+(i+1)+'  '+c.textContent).join('\n');
  hud();dialog.showModal();
}
function closeVerdict(){choice=null;dialog.close()}
function decide(key){
  if(choice===null||!running||paused)return;
  const actual=rounds[index].diffs[choice].severity,good=actual===key,points=10*streak;
  const msg=good?L('Correct! +'+points+' points.','صحيح! أضفت '+points+' نقطة.'):L('Answer: '+verdicts[actual]+' · −4s','الإجابة '+verdicts[actual]+' · خُصمت ٤ ثوانٍ.');
  if(good){score+=points;streak=Math.min(8,streak+1);time=Math.min(limit,time+3)}
  else{streak=1;time=Math.max(0,time-4)}
  if(!motion.matches){
    const fly=document.createElement('strong');fly.className='fly';fly.dir='ltr';
    fly.textContent=good?'+'+points:'−4s';$('.board').append(fly);
    fly.animate([{transform:'translate(-50%,0) scale(.6)',opacity:0},{transform:'translate(-50%,-25px) scale(1.2)',opacity:1,offset:.26},{transform:'translate(-50%,-92px)',opacity:0}],950).finished.then(()=>fly.remove());
  }
  found.add(choice);
  rows.forEach((row,i)=>{if(diffIndex(i)===choice)row.classList.add(good?'good':'bad')});
  closeVerdict();hud();say(msg);
  if(time<=0||found.size===rounds[index].diffs.length&&index===rounds.length-1){end();return}
  if(found.size===rounds[index].diffs.length){index++;load();highlight(0,true);say(msg+' '+$('#live').textContent)}
  if(!motion.matches)$('#Score').animate([{transform:'scale(1.6)'},{transform:'none'}],350);
}
function cover(title,msg,action){
  veil.hidden=false;$('.veil h2').textContent=title;$('.veil p').textContent=msg;start.textContent=action;
  lines.inert=true;pause.disabled=true;start.focus({preventScroll:true});
}
function end(){
  running=false;clearInterval(clock);closeVerdict();
  const pc=Math.round(100*found.size/positions[index].length);
  const grade=['S','A','B','C','D','F'][[95,85,70,50,30,0].findIndex(min=>pc>=min)];
  cover(time>0?L('All five rounds complete','أكملت الجولات الخمس'):L('Time’s up','انتهى الوقت'),L('Score '+score+' · Round '+(index+1)+' coverage '+pc+'% · Grade '+grade,'النقاط '+score+' · نسبة الاكتشاف في الجولة '+(index+1)+' هي '+pc+'% · التقدير '+grade),L('Play again','العب مجددًا'));
}
function reset(){score=index=0;streak=1;load()}
function begin(){
  if(!paused)reset();paused=false;running=true;veil.hidden=true;pause.disabled=false;lines.inert=false;
  highlight(focusRow,true);previous=performance.now();clearInterval(clock);clock=setInterval(update,100);
  if(choice!==null)dialog.showModal();
}
function freeze(){
  if(!running)return;
  if(paused){begin();return}
  paused=true;clearInterval(clock);dialog.close();
  cover(L('Paused','توقّف مؤقت'),L('Your clock is stopped.','توقّف العدّ التنازلي.'),L('Resume','متابعة'));
}
function update(){
  const now=performance.now(),dt=(now-previous)/1000;previous=now;
  if(!shown||document.hidden||paused||!running)return;
  time=Math.max(0,time-dt);
  if(!time){hud();end();return}
  if(choice!==null&&(deadline-=dt)<=0){closeVerdict();say(L('Verdict expired. Select the line again.','انتهت مهلة التصنيف. اختر السطر من جديد.'))}
  hud();
}
new IntersectionObserver(([e])=>{shown=e.isIntersecting;if(!shown&&running&&!paused)freeze()}).observe($('.board'));
document.addEventListener('visibilitychange',()=>{if(document.hidden&&running&&!paused)freeze()});
dialog.oncancel=e=>{e.preventDefault();closeVerdict()};
document.querySelectorAll('[data-verdict]').forEach(b=>b.onclick=()=>decide(b.dataset.verdict));
start.onclick=begin;pause.onclick=freeze;
addEventListener('keydown',e=>{
  const k=e.key;
  if(k.toLowerCase()==='p'&&running){e.preventDefault();freeze();return}
  if(!running||paused){if(k==='Enter'&&!e.target.closest('a')){e.preventDefault();begin()}return}
  if(choice!==null){if(['1','2','3'].includes(k))decide(Object.keys(verdicts)[+k-1]);return}
  if(k.startsWith('Arrow')){e.preventDefault();highlight(focusRow+(['ArrowUp','ArrowLeft'].includes(k)?-1:1),true)}
  if(k===' '&&!e.target.closest('a,#pause')){e.preventDefault();mark(focusRow)}
});
reset();cover(L('Spot the difference','اكتشف الفرق'),L('Find the changed lines in two API contracts. Judge each change as breaking, a warning or safe. Five rounds, starting at 30 seconds.','اعثر على الأسطر التي تغيّرت بين نسختين وصنّف كل تغيير إلى كاسر أو تحذير أو آمن. أمامك خمس جولات، تبدأ الأولى بثلاثين ثانية.'),L('Start game','ابدأ اللعب'));
