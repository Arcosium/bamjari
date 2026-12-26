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
  const x=w*(small ? .8 : .74), y=h*.77, s=Math.min(w/510,h/385);
  const bridge=["beach","bridge","busan"].includes(scene);
  const rect=(a,b,c,e,color)=>{ctx.fillStyle=color;ctx.fillRect(a,b,c,e)};
  function line(points,width,color){
    ctx.beginPath(); ctx.strokeStyle=color;ctx.lineWidth=width;
    for(const [a,b] of points)ctx.lineTo(a,b);
    ctx.stroke();
  }
  const sky=ctx.createLinearGradient(0,0,0,h);
  sky.addColorStop(0,"#0a1722");sky.addColorStop(.32,"#184056");
  sky.addColorStop(.56,stars?"#38637a":"#885463");
  sky.addColorStop(.73,stars?"#45a29b":"#ff9365");sky.addColorStop(1,"#112832");
  rect(0,0,w,h,sky);
  for(let i=0;i<(stars?1550:210);i++){
    const a=rand()*w,b=rand()*y,r=rand();
    rect(a,b,r*1.6,r*1.6,"rgba(255,250,223,"+r*.88+")");
    if(stars && i<1100)rect(x-h*.55+rand()*h*.28+rand()*h*.25+b*.75, b,1,1,"#f6f5de80");
  }
  if(!festival){
    ctx.fillStyle="#ffe6bc";
    ctx.beginPath();ctx.arc(x-w*.125,h*.26,Math.max(7,s*17),0,Math.PI*2);ctx.fill();
    for(let i=0;i<4;i++){
      const a=w*(.45+.12*i),b=h*(.06+rand()*.29);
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
        rect(a+wide*.69,b,wide*.31,high,"#15253580");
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
      ctx.fillStyle="#8fb4c2";ctx.beginPath();ctx.ellipse(x,top+45*s,123*s,40*s,-.17,0,Math.PI*2);ctx.fill();
      for(let j=0;j<4;j++)line([[x-93*s,top+(48+j*5)*s],[x+96*s,top+(23+j*5)*s]],1,"#425764");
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
  if(bridge || (!stars && scene!=="ddp")){
    const span=Math.min(w*.4,360), left=x-span*.69, right=x+span*.31;
    const deck=y+9*s, rise=(bridge?88:26)*s;
    for(const p of [left,right]){
      rect(p-3,deck-rise,6,rise+15,"#ffb578");
      for(let a=0;a<span*.5;a+=3)for(const sign of [-1,1]){
        const z=deck-rise*(.16+.84*(1-2*a/span)**2);
        rect(p+sign*a,z,3,2,"#ffe5b6");
        if(a%12===0)rect(p+sign*a,z,1,deck-z,"#ffcf927e");
      }
    }
    rect(0,deck,w,3,"#ffe9b8");rect(0,deck+3,w,4,"#141b27");
  }
  for(let i=0;i<1700;i++){
    const a=rand()*w,b=rand()*(h-y);
    rect(a,y+b,rand()*16,rand()*1.7,rand()<.45?"#90dbfd33":Math.cos(a/35)>.1?"#ffb36d66":"#ffecd82f");
  }
  if(festival){
    for(const [a,b,r,c] of [[x,h*.31,100,"#ffb081"],[x-w*(small ? .06 : .14),h*.41,61,"#fff1b8"],[x+w*.13,h*.24,48,"#a6e5e5"]]){
      for(let j=0;j<106;j++){
        const angle=rand()*Math.PI*2, radius=rand()**.4*r*s*(small ? .68 : 1);
        const u=Math.cos(angle)*radius,v=Math.sin(angle)*radius;
        line([[a+u*.38,b+v*.38],[a+u*.82,b+v*.82+2],[a+u,b+v+7]],1,c+"90");
        rect(a+u,b+v+7,2,2,c);
      }
    }
  }
  const shade=ctx.createLinearGradient(0,0,w,0);
  shade.addColorStop(0,"#071117fa");shade.addColorStop(small ? .40 : .32,"#0a141ac9");shade.addColorStop(small ? .69 : .6,"#0a141a00");
  rect(0,0,w,h,shade);
}
new ResizeObserver(paint).observe(canvas);
const share=document.querySelector("#share");
share.onclick=async()=>{
  const link=new URL(share.dataset.url || location.href, location.origin);
  if(slot){
    if(!validTime()){change.scrollIntoView({block:"center"});return}
    link.searchParams.set("at",slot.value);
  }
  if(mode==="stars")link.searchParams.set("night",document.querySelector("[data-night]").dataset.night);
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
};

const saved=document.querySelector("#saved"), book=document.querySelector("#book");
const slot=document.querySelector("#slot"), save=document.querySelector("#save");
const change=document.querySelector("#change"), better=document.querySelector("#better");
const links=[...document.querySelector("#destinations").content.querySelectorAll("a")];
const storageKey="bamjari.plan";
const best=slot && [...slot.options].find(o=>o.defaultSelected);
function readPlans(){
  try{
    const value=JSON.parse(localStorage.getItem(storageKey));
    // Older versions stored a single plan.
    return (Array.isArray(value)?value:[value]).filter(p=>links.some(a=>a.dataset.plan===p?.id) &&
      /^\d{4}-\d\d-\d\dT(19|2[0-3])$/.test(p.time) && Number.isInteger(p.cloud) && p.cloud>=0 && p.cloud<=100);
  }catch{return []}
}
function renderBook(){
  const plans=readPlans(), list=document.querySelector("#plans");
  saved.classList.toggle("marked",!!plans.length);
  list.textContent=plans.length?"":"저장한 촬영 계획이 없어요.";
  for(const plan of plans){
    const row=document.createElement("section"), info=document.createElement("p"), remove=document.createElement("button");
    const link=links.find(a=>a.dataset.plan===plan.id).cloneNode(true);
    link.href=link.href.split("#")[0]+"&at="+plan.time+"#time";
    link.onclick=()=>{
      book.close();
      if(slot && slot.dataset.plan===plan.id && [...slot.options].some(o=>o.value===plan.time)){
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
function validTime(){
  if(Date.parse(slot.value+":00:00+09:00")>Date.now())return true;
  change.textContent="지난 시각이에요. 새로고침해서 예보를 확인하세요.";
  return false;
}
let missingTime=false;
function compareTime(){
  const option=slot.selectedOptions[0];
  const plan=readPlans().find(p=>p.id===slot.dataset.plan && p.time===slot.value);
  const shared=new URL(location.href).searchParams.get("at");
  const current=Number(option.dataset.cloud);
  change.textContent=plan?"저장한 "+option.textContent.split(" · ")[0]+" · 구름 "+plan.cloud+"% → 현재 예보 "+current+"%":
    shared===slot.value?"링크에서 연 약속 · "+shared.replace("T"," ")+"시 (한국 시간)":"";
  if(missingTime && option===best)change.textContent="약속 시각이 지났거나 예보가 없어요. 다른 시간을 골라 주세요.";
  save.textContent=plan?"예보 갱신":"시간 저장";
  better.hidden=Number(best.dataset.cloud)>=current || Date.parse(best.value+":00:00+09:00")<=Date.now();
  better.textContent=best.textContent+"로 변경";
}
function writePlan(plan,remove){
  const plans=readPlans().filter(p=>p.id!==plan.id || p.time!==plan.time);
  if(!remove)plans.unshift(plan);
  try{
    if(plans.length)localStorage.setItem(storageKey,JSON.stringify(plans));
    else localStorage.removeItem(storageKey);
  }catch{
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
if(slot){
  slot.parentElement.hidden=false;
  document.querySelector("#invite").onclick=()=>share.click();
  slot.onchange=()=>{missingTime=false;compareTime()};
  better.onclick=()=>{slot.value=best.value;compareTime()};
  save.onclick=()=>{
    if(validTime())writePlan({id:slot.dataset.plan,time:slot.value,cloud:Number(slot.selectedOptions[0].dataset.cloud)});
  };
  const times=new Set([...slot.options].map(o=>o.value));
  const plans=readPlans().filter(p=>p.id===slot.dataset.plan);
  const at=new URL(location.href).searchParams.get("at") ?? plans.find(p=>times.has(p.time))?.time;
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
