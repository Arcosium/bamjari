const canvas = document.querySelector("canvas");
const ctx = canvas.getContext("2d");
const {mode, scene} = document.body.dataset;

function paint(){
  const w = canvas.clientWidth, h = canvas.clientHeight, d = Math.min(devicePixelRatio,2);
  canvas.width=w*d; canvas.height=h*d;
  ctx.scale(d,d);
  // Same skyline on each visit, with a narrower foreground on phones.
  let seed = 87;
  const rand=()=> (seed=seed*16807%2147483647)/2147483647;
  const small=w<=760, stars=mode==="stars", festival=mode==="fire";
  const x=w*(w<381 ? .87 : small ? .82 : .73), y=h*.79, s=Math.min(w/560,h/370);
  const bridge=["beach","bridge","busan"].includes(scene);
  const rect=(a,b,c,e,color)=>{ctx.fillStyle=color;ctx.fillRect(a,b,c,e)};
  function line(points,width,color){
    ctx.beginPath(); ctx.strokeStyle=color;ctx.lineWidth=width;
    for(const [a,b] of points)ctx.lineTo(a,b);
    ctx.stroke();
  }
  const sky=ctx.createLinearGradient(0,0,0,h);
  sky.addColorStop(0,"#101b2c");sky.addColorStop(.32,"#284861");
  sky.addColorStop(.56,stars?"#38637a":"#ab6971");
  sky.addColorStop(.73,stars?"#45a29b":"#ffa165");sky.addColorStop(1,"#112832");
  rect(0,0,w,h,sky);
  for(let i=0;i<(stars?1550:210);i++){
    const a=rand()*w,b=rand()*y,r=rand();
    rect(a,b,r*1.6,r*1.6,"rgba(255,250,223,"+r*.88+")");
    if(stars && i<1100)rect(x-h*.55+rand()*h*.28+rand()*h*.25+b*.75, b,1,1,"rgba(246,245,222,0.502)");
  }
  if(!festival){
    ctx.fillStyle="#ffe6bc";
    ctx.beginPath();ctx.arc(x-w*(small ? .105 : .095),h*.33,Math.max(9,s*32),0,Math.PI*2);ctx.fill();
    for(let i=0;i<4;i++){
      const a=w*(.47+.12*i),b=h*(.04+rand()*.12);
      line([[a-3,b],[a+3,b]],1,"#ffe3c7");
      line([[a,b-4],[a,b+4]],1,"#ffe3c7");
    }
  }
  function ridge(height,baseline,color,freq){
    ctx.beginPath();ctx.moveTo(0,h);
    let jitter=0;
    for(let a=0;a<=w+2;a+=2){
      jitter=jitter*.93+(rand()-.5)*3;
      ctx.lineTo(a,baseline-height*(1+Math.cos(a/freq)+Math.sin(a/39)*.29)+jitter);
    }
    ctx.lineTo(w,h);ctx.closePath();ctx.fillStyle=color;ctx.fill();
  }
  ridge(h*.048,y,"#374350",86);
  if(stars){
    ridge(h*.072,y+18,"#14323a",105);
    ridge(h*.119,h*.98,"#0b1d22",71);
  }else{
    for(let i=0;i<2;i++){
      for(let a=0;a<w;){
        const wide=(9+rand()*28)*s, high=(12+rand()*62)*s;
        const b=y-high+i*28;
        rect(a,b,wide,high,i?"#172735":"#394052");
        rect(a+wide*.69,b,wide*.31,high,"rgba(21,37,53,0.502)");
        for(let u=a+2;u<a+wide-1;u+=4)for(let v=b+4;v<y;v+=5)
          if(rand()<.43)rect(u,v,2,1.3,rand()<.54?"#fbd294":"#aacfdc");
        a+=wide+2;
      }
    }
  }
  if(!stars && !festival && !bridge){
    const top=y-92*s;
    for(let a=0;a<w;a++){
      const dist=(a-x)/(138*s);
      rect(a,y-92*s*Math.exp(-dist*dist)+rand()*3,1,100*s,"#142632");
    }
    if(scene==="ddp"){
      ctx.save();ctx.translate(x,y);ctx.scale(s,s);
      rect(-114,-32,199,32,"#253449");
      for(let i=-112;i<81;i+=6)rect(i,-27,4,23,"#ffd09d");
      const metal=ctx.createLinearGradient(-18,-105,0,-16);
      metal.addColorStop(0,"#e0e9e6");metal.addColorStop(.42,"#94b3c4");metal.addColorStop(1,"#435772");
      ctx.beginPath();ctx.moveTo(-168,-2);
      ctx.bezierCurveTo(-121,-34,-106,-98,46,-105);
      ctx.bezierCurveTo(155,-109,163,-25,92,-19);
      ctx.bezierCurveTo(-28,-15,-41,-52,-168,-2);
      ctx.fillStyle=metal;ctx.fill();ctx.strokeStyle="#ffdfb7";ctx.stroke();
      ctx.clip();
      for(let i=-165;i<160;i+=9)line([[i+38,-110],[i,-53],[i-12,0]],.7,"#526880");
      for(let i=-110;i<0;i+=7){
        ctx.beginPath();ctx.moveTo(-175,i+42);ctx.quadraticCurveTo(-50,i-18,141,i);
        ctx.strokeStyle="#a5c2ce";ctx.stroke();
      }
      ctx.restore();
    }else{
      ctx.save();ctx.translate(x,top);ctx.scale(s,s);
      rect(-5,-94,10,100,"#ffcb9d");rect(0,-94,5,100,"#bc7461");
      rect(-1.5,-157,3,65,"#ffc79c");rect(-3,-134,6,22,"#ff9065");
      for(let j=0;j<4;j++)rect(-4,-147+j*8,8,2,"#ffc3ab");
      rect(-14,-109,28,21,"#122735");
      for(let j=0;j<4;j++)rect(-16+j,-109+j*6,32-2*j,2.7,"#ffe6ac");
      rect(-2,-160,4,4,"#ff6946");rect(-16,-8,32,11,"#cc7e63");ctx.restore();
    }
  }
  const water=ctx.createLinearGradient(0,y,0,h);
  water.addColorStop(0,"#234052");water.addColorStop(1,"#091519");rect(0,y,w,h-y,water);
  if(bridge || festival){
    const span=Math.min(w*.4,360), left=x-span*.69, right=x+span*.31;
    const deck=y+9*s, rise=(bridge?88:26)*s;
    for(const p of [left,right]){
      rect(p-3,deck-rise,6,rise+15,"#ffb578");
      for(let a=0;a<span*.5;a+=3)for(const sign of [-1,1]){
        const z=deck-rise*(.16+.84*(1-2*a/span)**2);
        rect(p+sign*a,z,3,2,"#ffe5b6");
        if(a%12===0)rect(p+sign*a,z,1,deck-z,"rgba(255,207,146,0.494)");
      }
    }
    rect(0,deck,w,3,"#ffe9b8");rect(0,deck+3,w,4,"#141b27");
  }
  for(let i=0;i<1700;i++){
    const a=rand()*w,b=rand()*(h-y);
    rect(a,y+b,rand()*16,rand()*1.7,rand()<.45?"rgba(144,219,253,0.200)":Math.cos(a/35)>.1?"rgba(255,179,109,0.400)":"rgba(255,236,216,0.184)");
  }
  if(document.body.dataset.spot==="eung"){
    ctx.save();
    ctx.translate(w*(small ? .94 : .88),h*.93);ctx.scale(s,s);
    // 강 너머의 타워와 가까운 팔각정의 처마
    for(const a of [-69,-32,27,64]){
      rect(a,-76,7,85,"#112030");rect(a,-76,1.5,85,"#ffa965");
    }
    rect(-83,-19,166,4,"#eeab6a");
    for(let a=-81;a<82;a+=6)rect(a,-16,3,17,"#151d2b");
    rect(-96,0,192,44,"#0d1826");
    for(let j=0;j<2;j++){
      ctx.beginPath();ctx.moveTo(-107,-88+j*7);
      ctx.quadraticCurveTo(-53,-80,0,-131);
      ctx.quadraticCurveTo(53,-80,107,-88+j*7);
      ctx.quadraticCurveTo(0,-57+j*5,-107,-88+j*7);
      ctx.fillStyle=j?"#162432":"#f4b675";ctx.fill();
    }
    rect(-2,-142,4,18,"#172734");rect(-2,-142,4,3,"#f0a964");
    ctx.restore();
  }
  if(document.body.dataset.spot==="wall"){
    // 성곽을 따라 멀어지는 돌과 등불
    const edge=t=>[w*(.46+.54*t),h*(.96-.19*t+.034*Math.sin(t*6))];
    for(let t=0;t<1;){
      const [a,b]=edge(t), step=(5+26*t)*s/(w*.54);
      const [u,v]=edge(t+step), rise=(4+19*t)*s;
      ctx.beginPath();
      for(const [i,j] of [[a,h],[a,b],[a,b-rise],[a+(u-a)*.6,b-rise],[a+(u-a)*.6,b],[u+1,v],[u+1,h]])ctx.lineTo(i,j);
      ctx.fillStyle="#172637";ctx.fill();
      line([[a,b-rise],[a+(u-a)*.6,b-rise]],1.6,"#ffc280");
      line([[a,b+3],[u+1,v+3]],2,"#bc774f");
      for(let j=0;j<5;j++)rect(a+1,b+6+j*rise*.42,(u-a)*.9,rise*.34,rand()>.5?"#334050":"#3b4550");
      t+=step;
    }
  }
  if(festival){
    for(const [a,b,r,c] of [[x,h*.31,100,"#ffb081"],[x-w*(small ? .06 : .14),h*.41,61,"#fff1b8"],[x+w*.13,h*.24,48,"#a6e5e5"]]){
      for(let j=0;j<106;j++){
        const angle=rand()*Math.PI*2, radius=rand()**.4*r*s*(small ? .68 : 1);
        const u=Math.cos(angle)*radius,v=Math.sin(angle)*radius;
        ctx.globalAlpha=.6;line([[a+u*.38,b+v*.38],[a+u*.82,b+v*.82+2],[a+u,b+v+7]],1,c);ctx.globalAlpha=1;
        rect(a+u,b+v+7,2,2,c);
      }
    }
  }
  if(small){
    const lower=ctx.createLinearGradient(0,h*.38,0,h);
    lower.addColorStop(0,"rgba(9,18,30,0)");lower.addColorStop(.35,"rgba(9,18,30,.39)");lower.addColorStop(1,"rgba(9,18,30,.69)");
    rect(0,0,w,h,lower);
  }
  const shade=ctx.createLinearGradient(0,0,w,0);
  shade.addColorStop(0,"rgba(7,17,23,0.980)");shade.addColorStop(small ? .48 : .32,"rgba(10,20,26,0.788)");shade.addColorStop(small ? .73 : .6,"rgba(10,20,26,0.000)");
  rect(0,0,w,h,shade);
}
if(window.ResizeObserver)new ResizeObserver(paint).observe(canvas);else {paint();window.addEventListener("resize",paint)}
const share=document.querySelector("#share");
share.onclick=()=>{
  if(slot && !pair.hidden){
    if(send.disabled)return pair.scrollIntoView({block:"center"});
    return send.click();
  }
  const link=new URL(share.dataset.url || location.href, location.origin);
  const query=new URLSearchParams(link.search);
  if(slot){
    if(!validTime()){change.scrollIntoView({block:"center"});return}
    query.set("at",slot.value);
  }
  if(mode==="stars")query.set("night",document.querySelector("[data-night]").dataset.night);
  link.search=query.toString();
  sendLink(link);
};
async function sendLink(link){
  try{
    if(navigator.share) return await navigator.share({title:document.title,url:link.href});
    await navigator.clipboard.writeText(link.href);
    const message=document.querySelector("#notice");
    message.textContent="현재 선택 링크를 복사했습니다.";
    setTimeout(()=>message.textContent="",2400);
  }catch(error){
    if(error.name==="AbortError")return;
    const dialog=document.querySelector("dialog"),input=dialog.querySelector("input");
    input.value=link.href;
    dialog.showModal();input.select();
  }
}

const saved=document.querySelector("#saved"), book=document.querySelector("#book");
const slot=document.querySelector("#slot"), save=document.querySelector("#save");
const change=document.querySelector("#change"), better=document.querySelector("#better");
const links=[...document.querySelector("#destinations").content.querySelectorAll("a")];
const storageKey="bamjari.plan";
const pair=document.querySelector("#pair"), send=document.querySelector("#send");
const best=slot && [...slot.options].find(o=>o.defaultSelected);
function readPlans(){
  try{
    const value=JSON.parse(localStorage.getItem(storageKey));
    // Older versions stored a single plan.
    return (Array.isArray(value)?value:[value]).filter(p=>links.some(a=>a.dataset.plan===(p && p.id)) &&
      /^\d{4}-\d\d-\d\dT(19|2[0-3])$/.test(p.time) && Number.isInteger(p.cloud) && p.cloud>=0 && p.cloud<=100);
  }catch(e){return []}
}
function renderBook(){
  const plans=readPlans(), list=document.querySelector("#plans");
  saved.classList.toggle("marked",!!plans.length);
  list.textContent=plans.length?"":"저장한 촬영 계획이 없어요.";
  for(const plan of plans){
    const row=document.createElement("section"), info=document.createElement("p"), remove=document.createElement("button");
    const link=links.find(a=>a.dataset.plan===plan.id).cloneNode(true);
    link.href=link.getAttribute("href").split("#")[0]+"&at="+plan.time+"#time";
    link.onclick=()=>{
      book.close();
      if(slot && slot.dataset.plan===plan.id && [...slot.options].some(o=>o.value===plan.time)){
        if(!pair.hidden)document.querySelector("#together").click();
        slot.value=plan.time;
        compareTime();
      }
    };
    info.textContent=plan.time.replace("T"," ")+"시 · 저장 당시 구름 "+plan.cloud+"%";
    remove.textContent="약속 삭제";
    remove.setAttribute("aria-label",info.textContent+" "+link.textContent+" 삭제");
    remove.onclick=()=>writePlan(plan,true);
    row.append(link,info,remove);
    list.append(row);
  }
}
// Keep the server clock as a lower bound on phones set to a past date.
const clockOffset=slot && Math.max(0,Number(slot.dataset.now)-Date.now());
function future(time){
  return Date.parse(time+":00:00+09:00")>Date.now()+clockOffset;
}
function validTime(){
  if(future(slot.value))return true;
  change.textContent="지난 시각이에요. 새로고침해서 예보를 확인하세요.";
  return false;
}
let missingTime=false;
function compareTime(){
  const option=slot.selectedOptions[0];
  const plans=readPlans().filter(p=>p.id===slot.dataset.plan);
  const plan=plans.find(p=>p.time===slot.value);
  for(const button of document.querySelectorAll(".weather button")){
    button.setAttribute("aria-pressed",String(button.value===slot.value));
  }
  const shared=new URLSearchParams(location.search).get("at");
  const current=Number(option.dataset.cloud);
  change.textContent=plan?"저장한 "+option.textContent.split(" · ")[0]+" · 구름 "+plan.cloud+"% → 현재 예보 "+current+"%":
    shared===slot.value?"링크에서 연 약속 · "+shared.replace("T"," ")+"시 (한국 시간)":"";
  if(missingTime && !plan && option===best && (shared!==null || plans.length))change.textContent="약속 시각이 지났거나 예보가 없어요. 다른 시간을 골라 주세요.";
  save.textContent=plan?"예보 갱신":"시간 저장";
  better.hidden=Number(best.dataset.cloud)>=current || !future(best.value);
  better.textContent=best.textContent+"로 변경";
}
function writePlan(plan,remove){
  const plans=readPlans().filter(p=>p.id!==plan.id || p.time!==plan.time);
  if(!remove)plans.unshift(plan);
  try{
    if(plans.length)localStorage.setItem(storageKey,JSON.stringify(plans));
    else localStorage.removeItem(storageKey);
  }catch(e){
    book.close();
    document.querySelector("#notice").textContent="브라우저 저장 공간을 사용할 수 없어요.";
    return;
  }
  if(!remove)missingTime=false;
  refreshPlans();
  if(!remove)book.showModal();
}
saved.hidden=false;
saved.onclick=()=>{renderBook();book.showModal()};
function prioritizePlanner(){
  const planner=document.querySelector(".finding + .planner");
  if(planner)planner.parentNode.insertBefore(planner,planner.previousElementSibling);
}
function watchOffer(show){
  let offer="";
  function read(event){
    if(!location.hash.startsWith("#free=") || location.hash===offer)return;
    offer=location.hash;
    prioritizePlanner();
    show(offer);
    if(event){
      const time=document.querySelector("#time");
      const box=time.getBoundingClientRect();
      if(box.top<0 || box.bottom>innerHeight)time.scrollIntoView(false);
    }
  }
  read();
  window.addEventListener("hashchange",read);
}
if(new URLSearchParams(location.search).has("at"))prioritizePlanner();
const retry=document.querySelector("#retry");
if(retry)watchOffer(offer=>{
  document.querySelector("#retry-hint").textContent="친구가 보낸 시간은 예보를 다시 받으면 확인할 수 있어요.";
  retry.onclick=e=>{
    e.preventDefault();
    if(location.hash!==offer)history.replaceState(history.state,"",offer);
    location.reload();
  };
});
if(slot){
  slot.parentElement.hidden=false;
  const together=document.querySelector("#together"), single=document.querySelector("#single");
  const keep=document.querySelector("#keep"), match=document.querySelector("#match");
  const hours=[...pair.querySelectorAll(".hours button")];
  let incoming=false;
  function picking(open){
    together.setAttribute("aria-expanded",String(open));
    together.textContent=open?"한 시간만 고르기":"둘이 시간 맞추기";
    pair.hidden=!open;
    single.hidden=open;
    if(open)updateMatch();
  }
  function updateMatch(){
    const mine=[], common=[];
    for(const button of hours){
      button.disabled=!future(button.value);
      if(button.disabled)button.setAttribute("aria-pressed","false");
      if(button.getAttribute("aria-pressed")!=="true")continue;
      mine.push(button.value);
      if(button.classList.contains("friend"))common.push(button);
    }
    // The table is chronological, so the earlier hour wins a tie.
    const choice=common.reduce((a,b)=>!a || Number(b.dataset.cloud)<Number(a.dataset.cloud)?b:a,null);
    keep.hidden=!choice;
    keep.value=choice?choice.value:"";
    send.disabled=!mine.length;
    send.textContent=choice?"이 시간으로 답장":incoming?"내 시간 제안하기":"가능한 시간 보내기";
    const active=hours.some(b=>!b.disabled && b.classList.contains("friend"));
    match.textContent=choice?common.length+"개 중 추천 · "+choice.parentElement.firstElementChild.textContent+" "+choice.value.slice(-2)+"시 · 구름 "+choice.dataset.cloud+"%":
      incoming && !active && !mine.length?"제안받은 시간이 지났거나 예보가 없어요.":
      !mine.length?"가능한 시간을 모두 골라 주세요.":
      incoming?"겹치는 시간이 없어요. 내 시간을 제안해 보세요.":mine.length+"개 선택 · 링크를 친구에게 보내세요.";
    return {mine,choice};
  }
  function openOffer(hash){
    incoming=!!hash;
    if(incoming){
      for(const dialog of document.querySelectorAll("dialog[open]"))dialog.close();
    }
    const offered=incoming && hash.length<=145?hash.slice(6).split(","):[];
    for(const button of hours){
      const friend=offered.includes(button.value);
      button.classList.toggle("friend",friend);
      button.setAttribute("aria-pressed","false");
      button.setAttribute("aria-label",button.value.replace("T"," ")+"시 구름 "+button.dataset.cloud+"%"+(friend?" 친구 가능":""));
    }
    document.querySelector("#pair-help").textContent=incoming?"밑줄은 친구가 고른 시간이에요.":"오늘과 내일 저녁 · 한국 시간 · 구름 예보";
    picking(incoming);
  }
  together.hidden=false;
  together.onclick=()=>picking(pair.hidden);
  for(const button of hours)button.onclick=()=>{
    button.setAttribute("aria-pressed",String(button.getAttribute("aria-pressed")!=="true"));
    updateMatch();
  };
  send.onclick=()=>{
    const previous=keep.value;
    const result=updateMatch();
    if(!result.mine.length || previous!==keep.value)return;
    const link=new URL(share.dataset.url,location.origin);
    if(result.choice)link.search+="&at="+result.choice.value;
    else link.hash="free="+result.mine.join(",");
    sendLink(link);
  };
  keep.onclick=()=>{
    const previous=keep.value;
    const choice=updateMatch().choice;
    if(!choice || previous!==keep.value)return;
    picking(false);
    slot.value=choice.value;
    slot.onchange();
    save.click();
  };
  openOffer();
  watchOffer(openOffer);
  document.querySelector("#invite").onclick=()=>share.click();
  slot.onchange=()=>{missingTime=false;compareTime()};
  better.onclick=()=>{slot.value=best.value;compareTime()};
  save.onclick=()=>{
    if(validTime())writePlan({id:slot.dataset.plan,time:slot.value,cloud:Number(slot.selectedOptions[0].dataset.cloud)});
  };
  const times=new Set([...slot.options].map(o=>o.value));
  for(const row of document.querySelectorAll(".weather tbody tr")){
    for(let i=1;i<row.cells.length;i++){
      const cell=row.cells[i], time=row.dataset.day+"T"+(18+i);
      if(!times.has(time))continue;
      const button=document.createElement("button");
      button.value=time;
      button.setAttribute("aria-label",row.cells[0].textContent+" "+(18+i)+"시 구름 "+cell.textContent);
      button.textContent=cell.textContent;
      button.onclick=()=>{
        picking(false);
        slot.value=time;
        slot.onchange();
        if(document.querySelector("#time").getBoundingClientRect().top<0)slot.focus();
      };
      cell.textContent="";
      cell.append(button);
    }
  }
  document.querySelector("#weather-hint").hidden=false;
  const plans=readPlans().filter(p=>p.id===slot.dataset.plan);
  const fromLink=new URLSearchParams(location.search).get("at");
  const next=plans.find(p=>times.has(p.time));
  const at=fromLink===null ? next && next.time : fromLink;
  if(times.has(at))slot.value=at;
  else missingTime=at!==undefined || plans.length>0;
}
function refreshPlans(){
  renderBook();
  if(slot)compareTime();
}
window.addEventListener("pageshow",refreshPlans);
window.addEventListener("storage",e=>{
  if(!e.key || e.key===storageKey)refreshPlans();
});
