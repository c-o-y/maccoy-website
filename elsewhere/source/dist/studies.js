const styles = `
.graphite-study { color:#332f28; font-family:Georgia,serif; border:1px solid #c9c1b0; background:#f4efe3; position:relative; }
.graphite-study * {box-sizing:border-box}
.graphite-study canvas {width:100%; height:clamp(205px,28vw,300px); display:block; border-bottom:1px solid #c9c1b0;}
.graphite-controls {display:flex;align-items:center;flex-wrap:wrap;gap:.7rem 1.2rem; padding:12px 15px; color:#41382e; font:14px/1.35 system-ui,sans-serif}
.graphite-controls button {border:1px solid #a69a88;border-radius:2px;background:transparent;color:inherit;padding:6px 10px;font:inherit;cursor:pointer;min-height:34px}
.graphite-controls button[aria-pressed=true]{background:#424139;color:#fffaf1;border-color:#424139}
.graphite-controls button:hover{border-color:#975136}
.graphite-controls label {display:flex;align-items:center;gap:7px} .graphite-controls input{width:78px;accent-color:#915336}
.graphite-seq {display:grid;grid-template-columns:repeat(8,1fr);width:100%;gap:4px}
.graphite-seq button {padding:4px 0;min-height:28px;font:13px/1.3 monospace}
.graphite-seq button[data-current=true] {box-shadow:inset 0 -3px 0 #bb6740}
.graphite-note {margin:0;padding:0 15px 12px;color:#665b4d;font:13px/1.5 system-ui,sans-serif}
.graphite-study :focus-visible {outline:2px solid #9d5136;outline-offset:2px}
`;
const TAU = Math.PI*2;
function stroke(ctx, points, color, width = 1, closed = false) {
  if (!points.length) return;
  ctx.beginPath();
  for(let i=0;i<points.length;i++) {
    if(i) ctx.lineTo(...points[i]); else ctx.moveTo(...points[i]);
  }
  if(closed) ctx.closePath();
  ctx.strokeStyle=color; ctx.lineWidth=width;ctx.stroke();
}
function oval(ctx,x,y,rx,ry,color,width=1,from=0,to=TAU) {
  ctx.beginPath();ctx.ellipse(x,y,Math.max(.05,rx),Math.max(.05,ry),0,from,to);
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
}
function axes(ctx,w,h) {
  ctx.fillStyle='#f5f0e4';ctx.fillRect(0,0,w,h);
  ctx.strokeStyle='rgba(109,92,69,.09)';ctx.lineWidth=.65;
  ctx.beginPath();
  for(let x=12;x<w;x+=20){ctx.moveTo(x,0);ctx.lineTo(x,h)}
  for(let y=12;y<h;y+=20){ctx.moveTo(0,y);ctx.lineTo(w,y)}
  ctx.stroke();
  for(let i=0;i<Math.floor(w*h/155);i++){
    const x=(i*6619.13)%w,y=(i*4139.73)%h;
    ctx.fillStyle=i%3?'rgba(100,83,55,.08)':'rgba(109,92,69,.13)';
    ctx.fillRect(x,y,1.2,.6);
  }
}
function pencil(ctx,w,h,title) {
  ctx.fillStyle='#726654';ctx.font='11px monospace';ctx.textBaseline='top';
  ctx.fillText(title,13,12);
  ctx.strokeStyle='#938474';ctx.lineWidth=.8;
  for(const x of [10,w-10]) for(const y of [h-10]){
    ctx.beginPath();ctx.moveTo(x-4,y);ctx.lineTo(x+4,y);ctx.moveTo(x,y-4);ctx.lineTo(x,y+4);ctx.stroke()
  }
}
export function mountStudy(container,category) {
  const root=document.createElement('section');
  root.className='graphite-study';
  const style=document.createElement('style');style.textContent=styles;
  const canvas=document.createElement('canvas');
  const controls=document.createElement('div'); controls.className='graphite-controls';
  const note=document.createElement('p');note.className='graphite-note';
  root.append(style,canvas,controls,note);container.append(root);
  const ctx=canvas.getContext('2d');
  let width=320,height=220,frame=0,alive=true,refresh=()=>{},tick=null,playing=false;
  let teardown=()=>{};
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function draw(){ if(!alive)return; axes(ctx,width,height);refresh(ctx,width,height); }
  function animate(t){frame=0;if(!alive)return;if(tick)tick(t);draw();if(playing)frame=requestAnimationFrame(animate)}
  function animating(on){playing=on;if(on&&!frame)frame=requestAnimationFrame(animate);if(!on&&frame){cancelAnimationFrame(frame);frame=0;}draw()}
  function button(text,click){
    const el=document.createElement('button');el.type='button';el.textContent=text;el.addEventListener('click',click);controls.append(el);return el;
  }
  function slider(label,value,min,max,step,onChange){
    const el=document.createElement('label');const input=document.createElement('input');input.type='range';input.min=min;input.max=max;input.step=step;input.value=value;
    el.append(document.createTextNode(label),input);controls.append(el);input.addEventListener('input',()=>{onChange(+input.value);draw()});return input;
  }
  if(category==='pottery'){
    canvas.setAttribute('aria-label','A rotating pencil study of a ceramic vessel and its profile');
    let belly=.62,neck=.37,rotation=0,previous=0;
    tick=t=>{if(previous)rotation+=(Math.min(70,t-previous))*.00037;previous=t};
    let turning=!reduced;
    const turn=button(turning?'Pause wheel':'Turn wheel',()=>{turning=!turning;previous=0;turn.textContent=turning?'Pause wheel':'Turn wheel';turn.setAttribute('aria-pressed',turning);animating(turning)});
    turn.setAttribute('aria-pressed',turning);
    slider('Belly',62,20,95,1,v=>belly=v/100);slider('Neck',37,12,80,1,v=>neck=v/100);
    note.textContent='Change the belly and neck to throw a new silhouette.';
    refresh=(c,w,h)=>{
      pencil(c,w,h,'FORM STUDY  /  CLAY');
      const x=w*.51, top=h*.18, tall=h*.62, unit=Math.min(w*.185,h*.32);
      function profile(t){
        const vase=Math.sin(Math.PI*Math.pow(t,.74))**1.35;
        return unit*(.35+(neck-.35)*Math.pow(t,2.3)+(.35+belly*.57)*vase-.115*Math.exp(-((t-.77)**2)/.008));
      }
      function point(t,angle){
        const radius=profile(t);
        return [x+Math.cos(angle)*radius,top+tall*(1-t)+Math.sin(angle)*radius*.17]
      }
      const baseY=top+tall+9;
      for(let a=0;a<7;a++)oval(c,x,baseY+a*1.2,unit*1.28,unit*.205,'rgba(76,69,57,'+(a===6?.68:.23)+')',a===6?1.2:.7);
      for(let i=0;i<=64;i++){
        const t=i/64;
        const r=profile(t);
        oval(c,x,top+tall*(1-t),r,r*.17,'rgba(54,50,41,'+(i%7===0?.29:.14)+')',i%7===0?.9:.6,0,Math.PI);
      }
      for(let i=0;i<112;i++){
        const theta=(i/112*TAU+rotation)%TAU;
        if(theta>Math.PI)continue;
        let pts=[];
        for(let j=0;j<=52;j++)pts.push(point(j/52,theta+.029*Math.sin(j*.11+i*.2)));
        stroke(c,pts,'rgba(50,45,37,'+(.05+.26*Math.abs(Math.cos(theta))**2)+')',.7);
      }
      for(let edge=0;edge<2;edge++){
        const pts=[];for(let j=0;j<=80;j++)pts.push(point(j/80,edge*Math.PI));stroke(c,pts,'#514a3d',1.65);
      }
      const rim=profile(1);oval(c,x,top,rim,rim*.17,'#514a3d',1.35);oval(c,x,top,rim*.88,rim*.112,'#706956',.85);
      c.setLineDash([3,5]);stroke(c,[[x,top-14],[x,top-3]],'#a96b51',.75);c.setLineDash([]);
    };
    if(turning)animating(true)
  } else if(category==='design'){
    canvas.setAttribute('aria-label','Pencil-drawn radial pattern controlled by symmetry and tension');
    let repeats=9,tension=.67,angle=0;
    slider('Petals',repeats,3,18,1,v=>repeats=v);
    slider('Tension',67,10,95,1,v=>tension=v/100);
    button('Rotate plate',()=>{angle=(angle+Math.PI/12)%TAU;draw()});
    note.textContent='Repeat a pencil curve around a center to draft a rosette.';
    refresh=(c,w,h)=>{
      pencil(c,w,h,'PATTERN STUDY  /  ROSETTE');
      const ox=w*.505,oy=h*.54,r=Math.min(w*.35,h*.385);
      c.setLineDash([3,5]);for(const f of [.32,.65,1])oval(c,ox,oy,r*f,r*f,'#b9ac98',.7);c.setLineDash([]);
      for(let k=0;k<repeats;k++){
        const center=TAU*k/repeats+angle;
        stroke(c,[[ox,oy],[ox+r*1.09*Math.cos(center),oy+r*1.09*Math.sin(center)]],'#b5a48d',.65);
        for(let line=0;line<9;line++){
          const pts=[];
          for(let i=0;i<=115;i++){
            const t=i*TAU/115,rad=r*(.115+.82*(1-Math.cos(t))/2)*(1-line*.018);
            const a=center+Math.sin(t)*Math.PI/repeats*(.5+tension*2.2)*(1-line*.075);
            pts.push([ox+rad*Math.cos(a),oy+rad*Math.sin(a)]);
          }
          stroke(c,pts,line===0?'#4a4236':'rgba(83,70,54,.27)',line===0?1.3:.56,true);
        }
      }
      for(let i=0;i<5;i++)oval(c,ox,oy,r*(.04+i*.015),r*(.04+i*.015),i===0?'#9b543a':'#786853',.75);
    };
  } else {
    canvas.setAttribute('aria-label','Eight-step music sequence with a live score');
    let tempo=110,step=-1,next=0,counter=0,clock=0,context=null,master=null,lastPattern=0;
    let pattern=[true,false,true,true,false,true,false,true];
    const notes=[48,55,58,63,55,58,65,63];
    const pads=[];
    let audioRunning=false;
    const play=button('Play loop',async()=>{
      if(audioRunning){stop();return}
      const AC=window.AudioContext||window.webkitAudioContext;
      if(!AC){note.textContent='This browser does not support the audio instrument.';return}
      try{
        if(!context){context=new AC();master=context.createGain();master.gain.value=.28;master.connect(context.destination)}
        await context.resume();if(!alive||audioRunning)return;
        audioRunning=true;master.gain.cancelScheduledValues(context.currentTime);master.gain.setValueAtTime(.28,context.currentTime);
        play.textContent='Stop loop';play.setAttribute('aria-pressed',true);next=context.currentTime+.075;counter=0;
        schedule();clock=setInterval(schedule,25);animating(true);
      }catch{note.textContent='Audio could not start. Try pressing Play loop again.';}
    });
    play.setAttribute('aria-pressed',false);
    const bpm=slider('Tempo',tempo,68,150,1,v=>{tempo=v;bpm.setAttribute('aria-valuetext',v+' beats per minute')});bpm.setAttribute('aria-valuetext',tempo+' beats per minute');
    const seq=document.createElement('div');seq.className='graphite-seq';controls.append(seq);
    for(let i=0;i<8;i++){
      const b=document.createElement('button');b.type='button';b.textContent=i+1;b.setAttribute('aria-label','Step '+(i+1));b.setAttribute('aria-pressed',pattern[i]);b.onclick=()=>{pattern[i]=!pattern[i];b.setAttribute('aria-pressed',pattern[i]);draw()};seq.append(b);pads.push(b)
    }
    note.textContent='Toggle the eight steps to change the phrase.';
    const events=[];
    function schedule(){
      if(!audioRunning)return;
      while(next<context.currentTime+.12){
        const s=counter++%8;events.push([next,s]);
        if(pattern[s])voice(next,440*2**((notes[s]-69)/12),s%4===0?.42:.25);
        next+=30/tempo;
      }
    }
    function voice(time,freq,duration){
      const o=context.createOscillator(),g=context.createGain(),filter=context.createBiquadFilter();o.type='triangle';o.frequency.value=freq;filter.type='lowpass';filter.frequency.setValueAtTime(2000,time);filter.frequency.exponentialRampToValueAtTime(420,time+duration);
      g.gain.setValueAtTime(.0001,time);g.gain.exponentialRampToValueAtTime(.8,time+.009);g.gain.exponentialRampToValueAtTime(.001,time+duration);
      o.connect(filter).connect(g).connect(master);o.start(time);o.stop(time+duration+.015);o.onended=()=>{o.disconnect();filter.disconnect();g.disconnect()}
    }
    function stop(){
      audioRunning=false;clearInterval(clock);events.length=0;if(context&&context.state!=='closed')master.gain.setTargetAtTime(0,context.currentTime,.014);
      step=-1;pads.forEach(b=>b.dataset.current=false);play.textContent='Play loop';play.setAttribute('aria-pressed',false);animating(false)
    }
    tick=()=>{while(events.length&&events[0][0]<=context.currentTime){const [time,s]=events.shift();step=s;lastPattern=time;pads.forEach((b,i)=>b.dataset.current=i===s)}};
    teardown=()=>{stop();if(context&&context.state!=='closed')context.close().catch(()=>{})};
    refresh=(c,w,h)=>{
      pencil(c,w,h,'SOUND STUDY  /  EIGHT STEPS');
      const l=w*.085, rw=w*.83, base=h*.68;
      for(let i=0;i<5;i++)stroke(c,[[l,base-i*h*.072],[l+rw,base-i*h*.072]],'#b6aa95',.8);
      for(let i=0;i<8;i++){
        const x=l+(i+.5)*rw/8, y=base-(notes[i]-48)*h*.013;
        if(step===i){c.fillStyle='rgba(159,89,53,.09)';c.fillRect(x-rw/17,h*.25,rw/8,h*.55);stroke(c,[[x,h*.25],[x,h*.8]],'#a65b3c',1)}
        c.save();c.translate(x,y);c.rotate(-.3);c.beginPath();c.ellipse(0,0,Math.min(9,rw/28),5,0,0,TAU);c.fillStyle=pattern[i]?'#484239':'#f5f0e4';c.fill();c.strokeStyle='#5c5244';c.lineWidth=1.2;c.stroke();c.restore();
        if(pattern[i])stroke(c,[[x+6,y-1],[x+6,y-h*.16]],'#504638',1.3);
        if(step===i&&pattern[i]&&context){const k=Math.min(1,(context.currentTime-lastPattern)*3);oval(c,x,y,12+k*15,12+k*15,'rgba(163,93,57,'+(.45*(1-k))+')',1)}
      }
      c.fillStyle='#746750';c.font='11px monospace';c.fillText(tempo+' BPM',l,h*.84)
    };
  }
  const observer=new ResizeObserver(()=>{
    const bounds=canvas.getBoundingClientRect();
    if(!bounds.width||!bounds.height)return;
    width=bounds.width;height=bounds.height;const ratio=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);ctx.setTransform(ratio,0,0,ratio,0,0);draw();
  });
  observer.observe(canvas);draw();
  return ()=>{alive=false;playing=false;if(frame)cancelAnimationFrame(frame);observer.disconnect();teardown();root.remove()};
}
