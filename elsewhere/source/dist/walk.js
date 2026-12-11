// A compact software renderer for the atlas. All movement and geometry use world metres.
const TAU = 2 * Math.PI;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const mix = (a, b, t) => a + (b - a) * t;
const v = (x, y, z) => [x, y, z];

const islands = [
  { key: 'about', title: 'The Observatory', x: -20, z: 32, radius: 7.1, width: 17.8, height: 16.1, elevation: 1.8 },
  { key: 'writing', title: 'The Library', x: 0, z: 49, radius: 9.1, width: 30, height: 25.3, elevation: 4.3 },
  { key: 'creative', title: 'The Workshop', x: 20, z: 32, radius: 7.5, width: 20.7, height: 13.7, elevation: -.65 }
];
const hub = { x: 0, z: 0, radius: 8.6 };
const routes = islands.map(island => {
  const d = Math.hypot(island.x, island.z);
  const ux = island.x / d, uz = island.z / d;
  return { ...island, ux, uz, start: hub.radius - 1.5, end: d - island.radius + 1.5, d,
    gateX: island.x - ux * 1.8, gateZ: island.z - uz * 1.8 };
});

function seeded(seed) {
  return () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
}

function pointOnRoute(r, s, lateral, h) {
  return v(r.ux * s + r.uz * lateral, h, r.uz * s - r.ux * lateral);
}
function deckHeight(r, s) {
  const k = clamp((s - r.start) / (r.end - r.start), 0, 1);
  return r.elevation * (k*k*(3-2*k)) - .85 * Math.sin(Math.PI * k);
}
function ground(x, z) {
  if (Math.hypot(x - hub.x, z - hub.z) < hub.radius - .48) return 0;
  for (const r of routes) {
    if (Math.hypot(x - r.x, z - r.z) < r.radius - .45) return r.elevation;
    const s = x * r.ux + z * r.uz, lateral = x * r.uz - z * r.ux;
    if (s >= r.start - .4 && s <= r.end + .4 && Math.abs(lateral) < 1.39) return deckHeight(r, s);
  }
  return null;
}

function buildScene() {
  const rand = seeded(24), objects = [];
  const face = (points, color, hatch = 0, edge = 'rgba(51,45,39,.54)') =>
    objects.push({ kind: 'face', points, color, hatch, edge });
  const line = (a, b, color = '#685f53', width = 1) =>
    objects.push({ kind: 'line', points: [a, b], color, width });
  const alternating = (list) => list[Math.floor(rand() * list.length)];
  const stone = ['#d6cfbf', '#e3d9c8', '#e9dfcf', '#c4bbab', '#d1c6b6'];
  const shades = ['#a9a090', '#bbb1a1', '#898477', '#c9c1b1', '#968c7e'];
  function plinth(x,z,r,depth,isHub=false) {
    const n = isHub ? 30 : 26, rings = [[],[],[]];
    for (let i=0;i<n;i++) {
      const a=i/n*TAU, rr=r*(1+.02*rand());
      rings[0].push(v(x+rr*Math.cos(a),0,z+rr*Math.sin(a)));
      rings[1].push(v(x+(rr+.15)*Math.cos(a),-.55-rand()*.4,z+(rr+.15)*Math.sin(a)));
      const er=rr*(.63+.32*rand());
      rings[2].push(v(x+er*Math.cos(a),-depth*(.35+.6*rand()),z+er*Math.sin(a)));
    }
    for (let i=0;i<n;i++) {
      const j=(i+1)%n, a=rings[0][i], b=rings[0][j], c=rings[1][i], d=rings[1][j], e=rings[2][i], f=rings[2][j];
      face([v(x,0,z),a,b],isHub?'#e1d7c5':'#d5cebb',3,null);
      face([a,b,d,c],alternating(stone),2);
      face([c,d,f,e],alternating(shades),1);
      face([e,f,v(x+(rand()-.5)*r*.5,-depth*(.95+rand()*.4),z+(rand()-.5)*r*.5)],alternating(shades),1);
      for(let j=0;j<4;j++) {
        const t=rand(),k=rand()*.6+.2;
        const p=v(mix(c[0],d[0],t),mix(c[1],d[1],t),mix(c[2],d[2],t));
        line(p,v(mix(p[0],e[0],k),mix(p[1],e[1],k),mix(p[2],e[2],k)),'#776e60',.6);
      }
    }
    // Uneven concentric courses of old paving with short, offset radial joints.
    for(let ring=.85;ring<r-.15;ring+=.77) {
      const count=Math.max(9,Math.floor(ring*3.6)), offset=rand()*.8;
      for(let i=0;i<count;i++) {
        const a=TAU*i/count+offset, b=TAU*(i+1)/count+offset;
        const loc=(r,angle)=>v(x+r*Math.cos(angle),.012,z+r*Math.sin(angle));
        line(loc(ring,a),loc(ring,b),'rgba(94,84,71,.47)',.8);
        line(loc(ring,a),loc(Math.min(r-.15,ring+.73),a+.01*rand()),'rgba(96,85,72,.4)',.8);
      }
    }
  }
  plinth(0,0,hub.radius,14,true);
  for(const r of routes) {
    const floorIndex=objects.length;
    plinth(r.x,r.z,r.radius,15);
    const lifted=new Set();
    for(const o of objects.slice(floorIndex)) for(const p of o.points) lifted.add(p);
    for(const p of lifted)p[1]+=r.elevation;
    const P=(s,l,y)=>pointOnRoute(r,s,l,y);
    const count=Math.ceil((r.end-r.start)/.52);
    // Each board and its two handrails live in 3D, with a slight catenary sag.
    for(let k=0;k<count;k++) {
      const s=mix(r.start,r.end,k/count),t=mix(r.start,r.end,(k+1)/count);
      const h=deckHeight(r,s)+.02, hh=deckHeight(r,t)+.02;
      face([P(s,-1.72,h),P(t,-1.72,hh),P(t,1.72,hh),P(s,1.72,h)],alternating(['#d9cbb5','#cdbfa9','#ddd0bb','#c8baa5']),0,'#857865');
      for(let q=0;q<3;q++) {
        const ss=s+.07+rand()*(t-s-.12), l=-1.6+rand()*.8;
        line(P(ss,l,h+.013),P(ss+.025,Math.min(1.57,l+1.0+rand()*1.65),h+.013),'rgba(106,91,72,.5)',.55);
      }
      for(const side of [-1,1]) {
        for(const hhRail of [.36,1.04]) {
          const wave=.08*Math.sin((k%5)/5*Math.PI);
          const nextWave=.08*Math.sin(((k+1)%5)/5*Math.PI);
          line(P(s,1.68*side,h+hhRail-wave),P(t,1.68*side,hh+hhRail-nextWave),'#655a48',hhRail>.5?2.0:1.15);
        }
        if(k%5===0 || k===count-1) {
          const a=P(s,1.68*side,h-.18),b=P(s,1.68*side,h+1.16);
          line(a,b,'#4c4538',3); line(P(s+.06,1.68*side,h-.15),P(s+.045,1.68*side,h+1.1),'#91806b',1);
        }
      }
    }
    // The threshold is a real freestanding arch with an open passage.
    const s=r.d-1.8, width=1.18, thick=.32;
    const G=(s,l,h)=>P(s,l,h+r.elevation);
    const ext=width+thick, shoulder=2;
    for(const side of [-1,1]) {
      const l1=side*width,l2=side*ext;
      for(let i=0;i<5;i++) {
        const a=i*.4,b=a+.39;
        face([G(s,l1,a),G(s,l2,a),G(s,l2,b),G(s,l1,b)],alternating(stone),2);
        face([G(s,l1,a),G(s+.65,l1,a),G(s+.65,l1,b),G(s,l1,b)],'#a69d8c',1);
      }
    }
    for(let k=0;k<15;k++) {
      const a=k*Math.PI/15,b=(k+1)*Math.PI/15;
      const ap=(ang,rad,depth)=>G(s+depth,Math.cos(ang)*rad,shoulder+Math.sin(ang)*rad);
      face([ap(a,width,0),ap(b,width,0),ap(b,ext,0),ap(a,ext,0)],alternating(stone),2);
      face([ap(a,width,0),ap(b,width,0),ap(b,width,.65),ap(a,width,.65)],'#9a907e',1);
      face([ap(a,ext,0),ap(b,ext,0),ap(b,ext,.65),ap(a,ext,.65)],'#c0b4a1',2);
    }
    // The original graphite drawing supplies the architecture, silhouetted against a layered sky.
    objects.push({kind:'plate', key:r.key, center:G(r.d+5.3,0,-.30), w:r.width,h:r.height});
    objects.push({kind:'sign',key:r.key,center:G(s-.3,0,4.18),title:r.title});
    for(let i=0;i<18;i++) {
      const angle=rand()*TAU, rad=r.radius*(.63+.29*rand());
      const x=r.x+Math.cos(angle)*rad,z=r.z+Math.sin(angle)*rad;
      if(Math.abs((x-r.x)*r.uz-(z-r.z)*r.ux)<2.3) continue;
      objects.push({kind:'tree', center:v(x,r.elevation,z), variant:i%5,h:1.8+rand()*2.9});
    }
  }
  // Distant crags and pines wrap behind the lookout as well.
  for(let j=0;j<26;j++) {
    const angle=TAU*j/26+(rand()-.5)*.09, distance=78+rand()*60;
    objects.push({kind:'far',center:v(Math.sin(angle)*distance,-9+rand()*11,Math.cos(angle)*distance),h:8+rand()*19,w:12+rand()*19,variant:j%3});
  }
  for(let i=0;i<24;i++) {
    const a=TAU*i/24+.07, gap=routes.some(r=>Math.abs(Math.atan2(Math.sin(a-Math.atan2(r.ux,r.uz)),Math.cos(a-Math.atan2(r.ux,r.uz))))<.3);
    if(gap) continue;
    const r=hub.radius-.35;
    const post=(ang,h)=>v(Math.sin(ang)*r,h,Math.cos(ang)*r);
    line(post(a,0),post(a,1), '#605748',3);
    const next=a+TAU/24;
    if(!routes.some(r=>Math.abs(Math.atan2(Math.sin(next-Math.atan2(r.ux,r.uz)),Math.cos(next-Math.atan2(r.ux,r.uz))))<.3)) {
      line(post(a,.91),post(next,.91),'#796e5a',2);
      line(post(a,.44),post(next,.44),'#918774',1.1);
    }
  }
  return objects;
}

const cutouts={
  writing:[[.38,.405],[.399,.347],[.439,.336],[.452,.281],[.464,.25],[.479,.241],[.487,.177],[.494,.209],[.505,.182],[.507,.163],[.517,.171],[.518,.131],[.528,.152],[.541,.161],[.549,.099],[.558,.164],[.569,.145],[.581,.108],[.588,.152],[.595,.048],[.607,.116],[.620,.071],[.630,.126],[.654,.101],[.670,.003],[.685,.11],[.702,.089],[.710,.061],[.718,.137],[.738,.129],[.746,.086],[.754,.106],[.763,.018],[.773,.098],[.782,.107],[.786,.197],[.809,.124],[.833,.134],[.837,.317],[.855,.353],[.841,.415],[.825,.447],[.782,.453],[.742,.472],[.687,.461],[.62,.485],[.546,.477],[.492,.45],[.437,.449],[.38,.428]],
  about:[[.068,.80],[.062,.746],[.078,.711],[.094,.636],[.107,.615],[.109,.562],[.122,.598],[.129,.613],[.139,.553],[.152,.544],[.155,.511],[.165,.487],[.162,.421],[.198,.432],[.165,.443],[.166,.478],[.181,.465],[.206,.464],[.230,.499],[.249,.469],[.257,.48],[.232,.517],[.247,.561],[.251,.602],[.282,.614],[.300,.622],[.299,.659],[.318,.688],[.329,.738],[.328,.799],[.302,.824],[.257,.836],[.200,.827],[.157,.838],[.113,.817]],
  creative:[[.616,.759],[.635,.681],[.658,.654],[.664,.608],[.682,.603],[.681,.557],[.700,.579],[.711,.559],[.717,.604],[.738,.583],[.751,.534],[.770,.511],[.782,.455],[.803,.486],[.822,.432],[.825,.451],[.836,.433],[.835,.507],[.850,.486],[.866,.448],[.891,.509],[.894,.400],[.906,.394],[.909,.450],[.923,.504],[.932,.490],[.945,.517],[.955,.532],[.968,.522],[.986,.567],[.978,.645],[.987,.685],[.964,.727],[.958,.761],[.931,.771],[.881,.774],[.840,.8],[.789,.792],[.748,.806],[.699,.802],[.645,.780]]
};
function buildArt(image) {
  const out={};
  for(const [key,poly] of Object.entries(cutouts)) {
    const xs=poly.map(p=>p[0]),ys=poly.map(p=>p[1]);
    const x=Math.min(...xs),y=Math.min(...ys),w=Math.max(...xs)-x,h=Math.max(...ys)-y;
    const c=document.createElement('canvas');c.width=Math.ceil(image.width*w);c.height=Math.ceil(image.height*h);
    const ctx=c.getContext('2d');ctx.beginPath();
    poly.forEach(([px,py],i)=>ctx[i?'lineTo':'moveTo']((px-x)*image.width,(py-y)*image.height));
    ctx.closePath();ctx.clip();ctx.drawImage(image,-x*image.width,-y*image.height);out[key]=c;
  }
  return out;
}

function treeTexture(i) {
  const c=document.createElement('canvas');c.width=110;c.height=190;
  const ctx=c.getContext('2d'),rand=seeded(i+817);
  ctx.fillStyle='#776d58';ctx.fillRect(54,37,2,149);
  for(let row=3;row<37;row++) {
    const y=row*4.6,w=row*1.14;
    for(let i=0;i<8;i++) {
      const side=i%2?1:-1, ww=w*(.45+.55*rand()),start=55+rand()*2;
      ctx.strokeStyle=rand()>.48?'rgba(73,72,55,.70)':'rgba(100,97,75,.80)';
      ctx.lineWidth=.7+rand()*1.4;ctx.beginPath();ctx.moveTo(start,y-5);
      ctx.quadraticCurveTo(start+side*ww*.62,y+9,start+side*ww,y+1+rand()*10);ctx.stroke();
      for(let j=0;j<5;j++) {
        const t=.2+j*.16;ctx.beginPath();ctx.moveTo(start+side*ww*t,y+t*6-1);
        ctx.lineTo(start+side*(ww*t+rand()*6),y+t*8+rand()*4);ctx.stroke();
      }
    }
  }
  return c;
}

function makeHatch(ctx, n) {
  const c=document.createElement('canvas'); c.width=c.height=96;
  const p=c.getContext('2d'),rand=seeded(94+n);
  for(let i=0;i<(n===1?190:100);i++) {
    const x=rand()*110-10,y=rand()*110-10,len=2+rand()*13;
    p.strokeStyle=n===1?'rgba(51,47,40,.18)':'rgba(61,54,44,.13)';p.lineWidth=.4+rand()*.5;
    p.beginPath();p.moveTo(x,y);p.lineTo(x+len*.7,y-len);p.stroke();
  }
  return ctx.createPattern(c,'repeat');
}

function mountControls(container, handlers, signal) {
  const layer=document.createElement('div');
  layer.className='atlas-walk-input';
  layer.innerHTML='<style>.atlas-walk-input{position:absolute;inset:0;z-index:2;pointer-events:none}.atlas-walk-stick{display:none;position:absolute;bottom:78px;left:22px;width:94px;height:94px;border:1px solid #6a6050;border-radius:50%;background:#faf3dfaa;touch-action:none;pointer-events:auto;user-select:none}.atlas-walk-stick:before,.atlas-walk-stick:after{content:"";position:absolute;background:#71685955}.atlas-walk-stick:before{height:1px;left:12%;right:12%;top:50%}.atlas-walk-stick:after{width:1px;top:12%;bottom:12%;left:50%}.atlas-walk-stick b{position:absolute;z-index:1;width:33px;height:33px;left:calc(50% - 16.5px);top:calc(50% - 16.5px);border-radius:50%;background:#e4d9c3;border:1px solid #63594b;box-shadow:0 2px 5px #382e1c30}@media(pointer:coarse),(max-width:650px){.atlas-walk-stick{display:block}}</style><div class="atlas-walk-stick" role="group" aria-label="Movement joystick"><b></b></div>';
  container.append(layer);
  const pad=layer.querySelector('.atlas-walk-stick'),knob=pad.querySelector('b');let active=null;
  const set=e=>{const b=pad.getBoundingClientRect();let x=(e.clientX-b.left-b.width/2)/(b.width*.35),y=(e.clientY-b.top-b.height/2)/(b.height*.35);
    const mag=Math.max(1,Math.hypot(x,y));x/=mag;y/=mag;knob.style.transform='translate('+x*26+'px,'+y*26+'px)';handlers.axis(x,-y);};
  pad.addEventListener('pointerdown',e=>{active=e.pointerId;pad.setPointerCapture(active);set(e);e.preventDefault();},{signal});
  pad.addEventListener('pointermove',e=>{if(e.pointerId===active)set(e);},{signal});
  const release=()=>{active=null;knob.style.transform='';handlers.axis(0,0);};
  pad.addEventListener('lostpointercapture',release,{signal});
  return layer;
}

export function mountWalk(container, {onEnter=()=>{},onExit=()=>{},onNear=()=>{},onHeading=()=>{},artURL='/art/elsewhere.webp'}={}) {
  const controller=new AbortController(), signal=controller.signal;
  const canvas=document.createElement('canvas'); canvas.setAttribute('aria-label','Walk through Elsewhere. W A S D to move, arrow keys to turn or walk, drag to look, and E to enter a doorway.');
  canvas.tabIndex=0; canvas.style.cssText='position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;outline:none;cursor:grab;background:#eee4d0';
  container.append(canvas);const ctx=canvas.getContext('2d',{alpha:false});
  const objects=buildScene(), trees=Array.from({length:5},(_,i)=>treeTexture(i)), hatch=[null,makeHatch(ctx,1),makeHatch(ctx,2)];
  let art=null, original=null, rockPattern=null, frame=0,prevTime=0,lastDraw=0,near=null,lastHeading=-99,destroyed=false,transitioned=false,hold=false;
  const image=new Image();image.onload=()=>{if(!destroyed){art=buildArt(image);original=image;
    // Pull paper grain and the rock striations from the original pencil plate.
    const paper=document.createElement('canvas');paper.width=paper.height=230;const pc=paper.getContext('2d');
    pc.globalAlpha=.38;pc.drawImage(image,28,14,230,230,0,0,230,230);hatch[3]=ctx.createPattern(paper,'repeat');
    const rock=document.createElement('canvas');rock.width=130;rock.height=116;const rc=rock.getContext('2d');
    rc.globalAlpha=.39;rc.drawImage(image,image.width*.533,image.height*.51,image.width*.068,image.height*.108,0,0,130,116);rockPattern=ctx.createPattern(rock,'repeat');lastDraw=0;}};image.src=artURL;
  let w=0,h=0,ratio=1,f=1, x=0,z=-.6,yaw=0,pitch=.08,eye=1.77, bob=0;
  let cx=0,cz=1,cp=Math.cos(pitch),sp=Math.sin(pitch);
  const keys=new Set();let stickX=0,stickY=0,lookId=null,lx=0,ly=0;
  const controls=mountControls(container,{axis:(a,b)=>{stickX=a;stickY=b;}},signal);
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const resize=()=>{w=Math.max(1,container.clientWidth);h=Math.max(1,container.clientHeight);ratio=Math.min(1.65,window.devicePixelRatio||1);
    canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
    // Limit horizontal crop in portrait while preserving the architectural scale on large displays.
    f=w>h ? Math.min(w*.62,h*1.15) : w*.84;lastDraw=0;};
  const obs=new ResizeObserver(resize);obs.observe(container);resize();
  function reset(){x=0;z=-.6;yaw=0;pitch=.08;eye=1.77;bob=0;transitioned=false;keys.clear();near=null;onNear(null);lastDraw=0;}
  function face(key) {const r=routes.find(r=>r.key===key);if(r){yaw=Math.atan2(r.gateX-x,r.gateZ-z);pitch=.06;lastDraw=0;}}
  function enter() {if(!near||transitioned)return false;transitioned=true;keys.clear();onEnter(near);return true;}
  const permitted=new Set(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowLeft','ArrowDown','ArrowRight','ShiftLeft','ShiftRight','KeyE','Enter','Escape']);
  window.addEventListener('keydown',e=>{
    if(!permitted.has(e.code)||e.metaKey||e.ctrlKey||e.altKey||e.target?.closest?.('input,select,textarea,[contenteditable=true]'))return;
    // Let a focused UI button handle its own Enter action.
    if(e.code==='Enter'&&e.target?.closest?.('button,a'))return;
    e.preventDefault();if(e.code==='Escape'){if(!e.repeat)onExit();return;}
    if(e.code==='KeyE'||e.code==='Enter'){if(!e.repeat)enter();return;}keys.add(e.code);
  },{signal});
  window.addEventListener('keyup',e=>keys.delete(e.code),{signal});
  window.addEventListener('blur',()=>{keys.clear();stickX=stickY=0;},{signal});
  canvas.addEventListener('pointerdown',e=>{if(lookId!==null)return;lookId=e.pointerId;lx=e.clientX;ly=e.clientY;canvas.setPointerCapture(lookId);canvas.style.cursor='grabbing';canvas.focus({preventScroll:true});},{signal});
  canvas.addEventListener('pointermove',e=>{if(e.pointerId!==lookId)return;const dx=e.clientX-lx,dy=e.clientY-ly;lx=e.clientX;ly=e.clientY;
    yaw+=dx*.0040;pitch=clamp(pitch-dy*.0034,-.88,.92);lastDraw=0;},{signal});
  canvas.addEventListener('lostpointercapture',()=>{lookId=null;canvas.style.cursor='grab';},{signal});
  function camera(p) {
    const dx=p[0]-x,dz=p[2]-z,dy=p[1]-eye,depth=dx*cx+dz*cz;
    return [dx*cz-dz*cx,dy*cp-depth*sp,depth*cp+dy*sp];
  }
  function clip(pts,closed) {
    const result=[],cut=.22;
    let a=closed?pts[pts.length-1]:pts[0];
    if(!closed&&a[2]>=cut)result.push(a);
    for(let i=closed?0:1;i<pts.length;i++){
      const b=pts[i];if((a[2]>=cut)!==(b[2]>=cut)){
        const t=(cut-a[2])/(b[2]-a[2]);result.push([mix(a[0],b[0],t),mix(a[1],b[1],t),cut]);
      }if(b[2]>=cut)result.push(b);a=b;
    }
    return result;
  }
  const SX=p=>w/2+f*p[0]/p[2],SY=p=>h/2-f*p[1]/p[2];
  function update(dt) {
    const oldYaw=yaw;
    yaw+=((keys.has('ArrowRight')?1:0)-(keys.has('ArrowLeft')?1:0))*dt*1.55;
    const forward=(keys.has('KeyW')||keys.has('ArrowUp')?1:0)-(keys.has('KeyS')||keys.has('ArrowDown')?1:0)+stickY;
    const right=(keys.has('KeyD')?1:0)-(keys.has('KeyA')?1:0)+stickX;
    const running=keys.has('ShiftLeft')||keys.has('ShiftRight'), mag=Math.max(1,Math.hypot(forward,right));
    const speed=(running?8.2:5.5)*dt/mag;
    const dx=(Math.sin(yaw)*forward+Math.cos(yaw)*right)*speed,dz=(Math.cos(yaw)*forward-Math.sin(yaw)*right)*speed;
    if(ground(x+dx,z+dz)!==null){x+=dx;z+=dz;}
    else {if(ground(x+dx,z)!==null)x+=dx;if(ground(x,z+dz)!==null)z+=dz;}
    if(Math.abs(dx)+Math.abs(dz)>.0001&&!reduced)bob+=dt*(running?13:9.1);
    const targetEye=(ground(x,z)||0)+1.77+(!reduced&&(dx||dz)?Math.sin(bob)*.034:0);
    eye=mix(eye,targetEye,Math.min(1,dt*15));
    const close=routes.find(r=>Math.hypot(x-r.gateX,z-r.gateZ)<3.5);
    if((close?.key||null)!==near){near=close?.key||null;onNear(near);if(!near)transitioned=false;}
    if(close&&!hold) {
      const ds=(x-close.gateX)*close.ux+(z-close.gateZ)*close.uz;
      const lateral=(x-close.gateX)*close.uz-(z-close.gateZ)*close.ux;
      if(ds>-.01&&ds<1.2&&Math.abs(lateral)<1.08)enter();
    }
    hold=false;
    const heading=(Math.round(yaw*180/Math.PI)%360+360)%360;
    if(lastHeading!==heading){lastHeading=heading;onHeading(heading);}
    return !!(dx||dz||oldYaw!==yaw);
  }
  function draw(time) {
    ctx.setTransform(ratio,0,0,ratio,0,0);
    const sky=ctx.createLinearGradient(0,0,0,h);
    sky.addColorStop(0,'#efe4cf');sky.addColorStop(.63,'#faf2e3');sky.addColorStop(1,'#e1d7c4');
    ctx.fillStyle=sky;ctx.fillRect(0,0,w,h);
    cx=Math.sin(yaw);cz=Math.cos(yaw);cp=Math.cos(pitch);sp=Math.sin(pitch);
    const horizon=h/2+f*Math.tan(pitch);
    if(original){
      ctx.save();const tile=Math.max(w,920),file=original;
      const drift=((yaw/TAU*tile*3)%tile+tile)%tile;ctx.globalAlpha=.21;
      for(let i=-1;i<=2;i++)ctx.drawImage(file,0,0,file.width*.41,file.height*.4,i*tile-drift,horizon-h*.69,tile,h*.72);
      ctx.restore();
      ctx.save();ctx.globalAlpha=.27;
      for(let i=-1;i<=2;i++)ctx.drawImage(file,file.width*.35,file.height*.79,file.width*.25,file.height*.205,i*tile-drift,horizon-14,tile,h*.36);
      ctx.restore();
    }
    const list=[];
    for(const o of objects) {
      if(o.center){
        const p=camera(o.center);if(p[2]<.7)continue;
        const px=SX(p),py=SY(p),s=f/p[2];
        if(Math.abs(px-w*.5)>w*.6+(o.w||o.h||4)*s)continue;
        list.push({o,p,px,py,s,d:p[2]});continue;
      }
      let pts=o.points.map(camera);if(pts.every(p=>p[2]<.22))continue;
      if(pts.some(p=>p[2]<.22))pts=clip(pts,o.kind==='face');
      if(pts.length<(o.kind==='face'?3:2))continue;
      const d=pts.reduce((a,p)=>a+p[2],0)/pts.length;
      const ps=pts.map(p=>[SX(p),SY(p)]);
      if(ps.every(p=>p[0]<-3)||ps.every(p=>p[0]>w+3)||ps.every(p=>p[1]<-3)||ps.every(p=>p[1]>h+3))continue;
      list.push({o,ps,d});
    }
    // Bias fine graphite strokes toward the camera to keep them on their surfaces.
    list.sort((a,b)=>(b.d-(b.o.kind==='line'?.07:0))-(a.d-(a.o.kind==='line'?.07:0)));
    ctx.lineJoin='round';ctx.lineCap='round';const signs=[];
    for(const item of list) {
      const {o,ps,px,py,s}=item;
      if(o.kind==='sign'){signs.push(item);continue;}
      if(o.kind==='tree'){ctx.drawImage(trees[o.variant],px-o.h*s*.31,py-o.h*s,o.h*s*.62,o.h*s);continue;}
      if(o.kind==='far'||o.kind==='plate') {
        const key=o.key||islands[o.variant].key,img=art?.[key];if(!img)continue;
        ctx.save();if(o.kind==='far')ctx.globalAlpha=.19;
        ctx.drawImage(img,px-o.w*s*.5,py-o.h*s,o.w*s,o.h*s);ctx.restore();continue;
      }
      ctx.beginPath();ps.forEach((p,i)=>ctx[i?'lineTo':'moveTo'](p[0],p[1]));
      if(o.kind==='face'){ctx.closePath();ctx.fillStyle=o.color;ctx.fill();
        if(o.hatch && hatch[o.hatch]){ctx.fillStyle=hatch[o.hatch];ctx.fill();}
        if(o.hatch===1 && rockPattern){ctx.fillStyle=rockPattern;ctx.fill();}
        if(o.edge){ctx.strokeStyle=o.edge;ctx.lineWidth=.7;ctx.stroke();}
      }else {ctx.strokeStyle=o.color;ctx.lineWidth=clamp(o.width*(.74+f/(item.d*125)),.48,3.4);ctx.stroke();}
    }
    // A few small, independently moving pencil strokes form distant swifts.
    for(let i=0;i<10;i++) {
      const a=.27*i-.82+Math.sin(time*.000055+i)*.11;
      const p=camera(v(Math.sin(a)*61,12+i%4+Math.sin(time*.00045+i)*.44,Math.cos(a)*61));
      if(p[2]<1)continue;const bx=SX(p),by=SY(p),sz=clamp(f/p[2]*.30,1,7),flap=Math.sin(time*.004+i)*sz*.45;
      ctx.beginPath();ctx.moveTo(bx-sz,by+flap);ctx.quadraticCurveTo(bx-sz*.5,by-sz*.3,bx,by+sz*.14);
      ctx.quadraticCurveTo(bx+sz*.4,by-sz*.35,bx+sz,by+flap);ctx.strokeStyle='#686052';ctx.lineWidth=.9;ctx.stroke();
    }
    for(const {o,px,py,d} of signs) {
      if(d<2||py<12||py>h-35||px<40||px>w-40)continue;
      const size=clamp(17-d*.07,11,16);ctx.font='italic '+size+'px Georgia, serif';ctx.textAlign='center';
      const width=ctx.measureText(o.title).width+20;
      ctx.fillStyle='rgba(250,243,226,.94)';ctx.fillRect(px-width/2,py-13,width,22);
      ctx.strokeStyle='rgba(95,82,65,.55)';ctx.lineWidth=.7;ctx.strokeRect(px-width/2,py-13,width,22);
      ctx.fillStyle='#342d24';ctx.fillText(o.title,px,py+2);
    }
    const shadow=ctx.createRadialGradient(w/2,h*.5,h*.24,w/2,h*.5,Math.max(w,h)*.67);
    shadow.addColorStop(0,'rgba(69,54,28,0)');shadow.addColorStop(1,'rgba(69,54,28,.13)');ctx.fillStyle=shadow;ctx.fillRect(0,0,w,h);
  }
  function tick(t){
    if(destroyed)return;
    const dt=prevTime?clamp((t-prevTime)/1000,0,.065):0;prevTime=t;
    if(!document.hidden) {
      const moving=update(dt);
      if(destroyed)return;
      if(!lastDraw||moving||lookId!==null||t-lastDraw>(reduced?850:95)){draw(t);lastDraw=t;}
    }
    frame=requestAnimationFrame(tick);
  }
  frame=requestAnimationFrame(tick);
  return {reset,enter,face,destroy(){destroyed=true;cancelAnimationFrame(frame);controller.abort();obs.disconnect();image.onload=null;controls.remove();canvas.remove();}};
}
