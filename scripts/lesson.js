{
const DUR=__DUR__, secs=[...document.querySelectorAll('section')], marks=secs.map(s=>+s.dataset.t);
const names=__NAMES__;
const tabs=document.getElementById('tabs'), aud=document.getElementById('aud'), play=document.getElementById('play'), fill=document.getElementById('fill'), time=document.getElementById('time'), st=document.getElementById('st');
tabs.innerHTML=names.map((n,i)=>`<button data-i="${i}">${n}</button>`).join('');
// Notion solo deja reproducir audio "data:" (media-src data:) pero sí deja hacer fetch a cdn.jsdelivr.net.
// Por eso: se descarga el MP3 del repo vía jsDelivr y se convierte en data: URL.
// Si falla, los esquemas avanzan con un reloj.
const AUDIO_URL='__AUDIO__';
let hasAudio=true;
fetch(AUDIO_URL).then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.blob()})
 .then(b=>new Promise((ok,ko)=>{const fr=new FileReader();fr.onload=()=>ok(fr.result);fr.onerror=ko;fr.readAsDataURL(b)}))
 .then(d=>{aud.src=d})
 .catch(e=>{hasAudio=false;st.textContent='audio: no carga ('+e.message+'), modo reloj'});
aud.addEventListener('canplay',()=>{st.textContent='audio: listo'});
aud.addEventListener('playing',()=>{st.textContent='audio: sonando'});
aud.addEventListener('error',()=>{hasAudio=false;st.textContent='audio: no carga (modo reloj)'});
let t=0,run=false,last=0,cur=-1;
const fmt=s=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
function show(){
  let i=0;marks.forEach((m,k)=>{if(t>=m)i=k});
  fill.style.width=(t/DUR*100)+'%';time.textContent=fmt(t)+' / '+fmt(DUR);
  if(i!==cur){cur=i;secs.forEach((s,k)=>s.classList.toggle('on',k===i));[...tabs.children].forEach((b,k)=>b.setAttribute('aria-current',k===i));
    if(run)secs[i].scrollIntoView({behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth',block:'center'})}
}
function tick(now){if(!run)return;if(hasAudio)t=aud.currentTime;else{t+=(now-last)/1000;last=now}if(t>=DUR){t=DUR;stop()}show();requestAnimationFrame(tick)}
function start(){run=true;play.textContent='❚❚ Pausa';last=performance.now();if(hasAudio){aud.currentTime=t;aud.play().catch(e=>{hasAudio=false;st.textContent='audio: bloqueado ('+e.name+'), modo reloj';last=performance.now()})}requestAnimationFrame(tick)}
function stop(){run=false;play.textContent='▶ Play';if(hasAudio)aud.pause()}
function seek(s){t=Math.max(0,Math.min(DUR,s));if(hasAudio)aud.currentTime=t;cur=-1;show();secs[cur].scrollIntoView({block:'center'})}
play.addEventListener('click',()=>run?stop():start());
tabs.addEventListener('click',e=>{const b=e.target.closest('button');if(b)seek(marks[+b.dataset.i])});
document.getElementById('prog').addEventListener('click',e=>{const r=e.currentTarget.getBoundingClientRect();seek((e.clientX-r.left)/r.width*DUR)});
aud.addEventListener('ended',stop);
show();
}
