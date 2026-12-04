(function () {
  'use strict';
  const scenes = window.PRESENTATION.scenes;
  const narrator = new FrenchNarrator(); narrator.bindControls();
  const stage = document.querySelector('#stage');
  const caption = document.querySelector('#caption');
  const previous = document.querySelector('#previous');
  const next = document.querySelector('#next');
  const play = document.querySelector('#play');
  const stop = document.querySelector('#stop');
  const replay = document.querySelector('#replay');
  const auto = document.querySelector('#auto');
  let index=0, playing=false, paused=false, epoch=0, timer=null, diagramGroup=null;
  function controls() {
    play.textContent = paused ? 'Reprendre' : playing ? 'Pause' : 'Écouter';
    play.setAttribute('aria-label', paused ? 'Reprendre la narration' : playing ? 'Mettre la narration en pause' : 'Écouter la narration');
    previous.disabled=index===0; next.disabled=index===scenes.length-1;
    stop.disabled=!playing && !paused;
    document.querySelector('#counter').textContent=`${String(index+1).padStart(2,'0')} / ${scenes.length}`;
    document.querySelector('#progress').style.width=`${100*(index+1)/scenes.length}%`;
  }
  function render() {
    const scene=scenes[index];
    if (!scene.group || scene.group!==diagramGroup) stage.innerHTML=scene.svg;
    diagramGroup=scene.group || null;
    stage.setAttribute('aria-label',scene.title);
    stage.dataset.scene=String(index);
    stage.querySelectorAll('[data-stage]').forEach(node=>{
      const value=Number(node.dataset.stage), visible=value<=(scene.step ?? 100);
      const wasHidden=node.style.opacity==='0';
      node.style.opacity=visible?'1':'0';
      node.style.visibility=visible?'visible':'hidden';
      node.classList.toggle('step-enter',visible && wasHidden);
    });
    caption.textContent=scene.speech;
    document.title=`${scene.title} — ${window.PRESENTATION.title}`;
    controls();
  }
  function halt() {
    epoch++; clearTimeout(timer); narrator.stop(); playing=false; paused=false; controls();
  }
  async function read() {
    clearTimeout(timer);
    const run=++epoch;
    playing=true; paused=false; controls();
    const result=await narrator.speak(scenes[index].speech);
    if (run!==epoch) return;
    if (result.status==='ended' && auto.checked && index<scenes.length-1) {
      timer=setTimeout(()=>{
        if(run!==epoch || paused) return;
        if(!auto.checked) { playing=false; controls(); return; }
        index++; render(); read();
      },600);
    } else { playing=false; paused=false; controls(); }
  }
  function go(offset) {
    const target=Math.max(0,Math.min(scenes.length-1,index+offset));
    if(target===index) return;
    const continueReading=playing && !paused;
    halt(); index=target; render();
    if(continueReading) read();
  }
  play.addEventListener('click',()=>{
    if(!playing) { read(); return; }
    if(paused) {
      paused=false;
      if(narrator.state==='paused') narrator.resume(); else read();
    } else { paused=true; narrator.pause(); clearTimeout(timer); }
    controls();
  });
  stop.addEventListener('click',halt);
  replay.addEventListener('click',()=>{halt();read();});
  previous.addEventListener('click',()=>go(-1)); next.addEventListener('click',()=>go(1));
  document.querySelector('#fullscreen').addEventListener('click',async()=>{
    try { if(document.fullscreenElement) await document.exitFullscreen(); else await document.documentElement.requestFullscreen(); }
    catch(_){ document.querySelector('[data-voice-status]').textContent='Le plein écran n’est pas disponible dans ce navigateur.'; }
  });
  narrator.addEventListener('caption',event=>{caption.textContent=event.detail.text;});
  document.addEventListener('keydown',event=>{
    if(/INPUT|SELECT|TEXTAREA|BUTTON/.test(event.target.tagName)) return;
    if(event.key==='ArrowRight') {event.preventDefault();go(1);}
    if(event.key==='ArrowLeft') {event.preventDefault();go(-1);}
    if(event.key===' ') {event.preventDefault();play.click();}
    if(event.key==='Escape') halt();
  });
  render();
})();
