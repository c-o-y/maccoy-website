import {mountStudy} from './studies.js';
import {preparePhoto} from './photos.js';
const $=s=>document.querySelector(s);
const iconPaths={
  sound:'<path d="M3 9h4l5-4v14l-5-4H3z"/><path d="m16 9 5 6m0-6-5 6"/>',
  volume:'<path d="M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8m3-11q7 7 0 14"/>',
  foot:'<ellipse cx="8" cy="8" rx="2.5" ry="4.5" transform="rotate(-17 8 8)"/><path d="M8 15q2-2 3 0t-2 3z"/><ellipse cx="16" cy="13" rx="2.4" ry="4.3" transform="rotate(17 16 13)"/><path d="M13.5 19q2-1 3 1t-3 2z"/>',
  fit:'<path d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/>',
  index:'<path d="m2 5 6-2 8 3 6-2v15l-6 2-8-3-6 2zM8 3v15m8-12v15"/>',
  pen:'<path d="m4 20 4-1 12-12-3-3L5 16zM14 7l3 3"/>',
  compass:'<circle cx="12" cy="12" r="8.1"/><circle cx="12" cy="12" r="6.5"/><path d="m12 .5 2.1 9.4 9.4 2.1-9.4 2.1-2.1 9.4-2.1-9.4L.5 12l9.4-2.1z"/><path d="m12 .5 2.1 9.4L12 12zM12 12l-2.1 2.1 2.1 9.4z" fill="currentColor"/>'
};
function fillIcons(root=document){for(const el of root.querySelectorAll('[data-icon]'))el.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+iconPaths[el.dataset.icon]+'</svg>'}
const names={world:'World map',walk:'On foot',about:'The Observatory',writing:'The Library',creative:'The Workshop',editor:'Portfolio editor',teagle:'Senior Teagle'};
const places={about:'About',writing:'Writing',creative:'Creative works'};
const categories=['pottery','music','design','photography'];
const cap=s=>s.charAt(0).toUpperCase()+s.slice(1);
const escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let route='',previous='',walking=null,studyCleanup=null,rev=0,near=null;
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const indexDialog=$('#index-dialog');
$('#index-list').innerHTML=Object.entries({world:'Map',walk:'First person',...places}).map(([key,s])=>'<a href="#'+key+'">'+names[key]+'<small>'+s+'</small></a>').join('');
$('#index-toggle').onclick=()=>{indexDialog.showModal();$('#index-toggle').setAttribute('aria-expanded','true')};
indexDialog.querySelector('[data-close]').onclick=()=>indexDialog.close();
indexDialog.onclose=()=>$('#index-toggle').setAttribute('aria-expanded','false');
indexDialog.addEventListener('click',e=>{if(e.target.closest('a')||e.target===indexDialog)indexDialog.close()});
fillIcons();
let ctxSound=null,bed=null;
$('#sound').setAttribute('aria-pressed','false');
$('#sound').onclick=async()=>{
 if(!ctxSound){ctxSound=new (window.AudioContext||window.webkitAudioContext)();bed=ctxSound.createGain();bed.gain.value=0;bed.connect(ctxSound.destination);
 const len=ctxSound.sampleRate*7, buf=ctxSound.createBuffer(1,len,ctxSound.sampleRate),row=buf.getChannelData(0);let last=0;for(let i=0;i<len;i++){last=(last+.032*(Math.random()*2-1))/1.03;row[i]=last*(.88+.12*Math.cos(i/len*Math.PI*2))}const wind=ctxSound.createBufferSource();wind.buffer=buf;wind.loop=true;wind.connect(bed);wind.start();
 [110,164.81,220.55].forEach((f,i)=>{const oscillator=ctxSound.createOscillator(),g=ctxSound.createGain();oscillator.frequency.value=f;g.gain.value=.004/(i+1);oscillator.connect(g).connect(bed);oscillator.start()})}
 const next=$('#sound').getAttribute('aria-pressed')!=='true';if(next)await ctxSound.resume();bed.gain.setTargetAtTime(next?.65:0,ctxSound.currentTime,.15);$('#sound').setAttribute('aria-pressed',String(next));$('.sound-label').textContent=next?'Sound on':'Sound off';$('#sound').setAttribute('aria-label',next?'Turn ambient sound off':'Turn ambient sound on');$('#sound [data-icon]').dataset.icon=next?'volume':'sound';fillIcons($('#sound'));
};
let zoom=1,offsetX=0,offsetY=0,planeW=0,planeH=0,baseX=0,baseY=0,drag=null;
const map=$('#atlas'),plane=$('#plane');
function layoutMap(){
 if(map.hidden)return;
 const w=map.clientWidth,h=map.clientHeight,ratio=1672/941;
 planeW=Math.max(w,h*ratio);planeH=planeW/ratio;
 baseX=(w-planeW)*(w<620?.14:.5);baseY=(h-planeH)*.47;
 let x=baseX+offsetX,y=baseY+offsetY;x=Math.min(0,Math.max(w-planeW*zoom,x));y=Math.min(0,Math.max(h-planeH*zoom,y));offsetX=x-baseX;offsetY=y-baseY;
 Object.assign(plane.style,{width:planeW+'px',height:planeH+'px',transform:'translate('+x+'px,'+y+'px) scale('+zoom+')'});
 plane.style.setProperty('--pin-inverse',1/zoom);map.classList.toggle('map-moved',zoom>1.02||Math.abs(offsetX)>35||Math.abs(offsetY)>35);
 $('#zoom-in').disabled=zoom>=2.5;$('#zoom-out').disabled=zoom<=1;
}
function scaleMap(f,px=map.clientWidth/2,py=map.clientHeight/2){
 const old=zoom;zoom=Math.min(2.5,Math.max(1,zoom*f));offsetX=px-(px-baseX-offsetX)*(zoom/old)-baseX;offsetY=py-(py-baseY-offsetY)*(zoom/old)-baseY;layoutMap();
}
$('#zoom-in').onclick=()=>scaleMap(1.3);$('#zoom-out').onclick=()=>scaleMap(1/1.3);
$('#zoom-reset').onclick=()=>{zoom=1;offsetX=offsetY=0;layoutMap()};
plane.addEventListener('pointerdown',e=>{if(e.target.closest('a')||e.button!==0)return;drag=[e.pointerId,e.clientX,e.clientY,offsetX,offsetY];plane.setPointerCapture(e.pointerId);plane.classList.add('dragging')});
plane.addEventListener('pointermove',e=>{if(drag&&drag[0]===e.pointerId){offsetX=drag[3]+e.clientX-drag[1];offsetY=drag[4]+e.clientY-drag[2];layoutMap()}});
plane.addEventListener('lostpointercapture',()=>{drag=null;plane.classList.remove('dragging')});
plane.addEventListener('wheel',e=>{if(!e.ctrlKey&&!e.metaKey)return;e.preventDefault();let b=map.getBoundingClientRect();scaleMap(Math.exp(-e.deltaY*.006),e.clientX-b.left,e.clientY-b.top)},{passive:false});
new ResizeObserver(layoutMap).observe(map);
const sky=$('#sky');sky.width=1672;sky.height=941;const sky2d=sky.getContext('2d');let skyFrame=0;
function birds(time){skyFrame=0;if(map.hidden||document.hidden)return;const t=reduced?1:time/1000;sky2d.clearRect(0,0,1672,941);sky2d.strokeStyle='#554e45';sky2d.lineWidth=1.5;sky2d.lineCap='round';
 for(let i=0;i<8;i++){const x=507+i*18+Math.sin(t*.035+i*.23)*55,y=270+Math.sin(i*1.6+t*.13)*14-i*3,wing=4*Math.sin(t*3+i*2);sky2d.beginPath();sky2d.moveTo(x-6,y-wing);sky2d.quadraticCurveTo(x-3,y-2,x,y+1);sky2d.quadraticCurveTo(x+2,y-3,x+6,y-wing);sky2d.stroke()}if(!reduced)skyFrame=requestAnimationFrame(birds)}
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!skyFrame&&!map.hidden)skyFrame=requestAnimationFrame(birds)});
$('#walk-help').onclick=()=>{$('.walk-guide').hidden=!$('.walk-guide').hidden};
$('#portal-enter').onclick=()=>walking?.enter();
function nearPortal(key){near=key;const b=$('#portal-enter');b.hidden=!key;b.textContent=key?'Enter '+names[key]+' · E':''}
function escapeRoom(){return '<div class="room-back"><a href="#walk">Back on foot</a><a href="#world">World map</a></div>'}
function shell(key,body){
 const arts={about:'observatory',writing:'library',creative:'workshop'};return '<div class="room-shell"><aside class="room-plate"><img src="/art/'+arts[key]+'.webp" alt="Pencil drawing inside '+names[key].toLowerCase()+'"><span class="plate-caption">'+names[key]+'</span></aside><div class="room-body">'+escapeRoom()+'<div class="kicker" style="margin-top:30px"><b></b>'+places[key].toUpperCase()+'</div>'+body+'</div></div>';
}
let items=[];
async function loadItems(){const r=await fetch('/api/items',{cache:'no-store'});if(!r.ok)throw Error('The collection could not be loaded.');const data=await r.json();items=data.items;return data}
function gallery(category){
 return items.filter(i=>i.category===category).map(item=>{const url='/media/'+encodeURIComponent(item.id),t=escape(item.title),desc=escape(item.caption);let media='';
 if(item.type.startsWith('image/'))media='<button data-zoom="'+url+'" data-name="'+t+'" aria-label="Enlarge '+t+'"><img src="'+url+'" loading="lazy" alt="'+(desc||t)+'"></button>';
 else if(item.type.startsWith('audio/'))media='<audio controls preload="none" src="'+url+'"></audio>';
 else media='<a class="quiet-link" target="_blank" rel="noopener" href="'+url+'">Read document</a>';
 return '<article>'+media+'<h3>'+t+'</h3>'+(desc?'<p>'+desc+'</p>':'')+'</article>';
 }).join('');
}
function decorateGallery(){document.querySelectorAll('[data-zoom]').forEach(b=>b.onclick=()=>{const d=document.createElement('dialog');d.id='lightbox';d.innerHTML='<div class="dialog-head"><b>'+escape(b.dataset.name)+'</b><button data-close aria-label="Close photograph">×</button></div><img src="'+b.dataset.zoom+'" alt="'+escape(b.dataset.name)+'">';document.body.append(d);d.querySelector('button').onclick=()=>d.close();d.onclose=()=>d.remove();d.showModal()})}
function refreshCollection(category,token){loadItems().then(()=>{if(token!==rev)return;$('#collection').innerHTML=gallery(category);decorateGallery()}).catch(()=>{if(token===rev)$('#collection').textContent='Uploaded work is temporarily unavailable.'})}
function studio(category,token){
 const key=categories.includes(category)?category:'pottery';
 $('#room').innerHTML=shell('creative','<h1>The Workshop.</h1><div class="subnav" aria-label="Workshop disciplines">'+categories.map(c=>'<button class="'+(c===key?'active':'')+'" data-cat="'+c+'" aria-pressed="'+(c===key)+'">'+cap(c)+'</button>').join('')+'</div><div id="study"></div><div id="collection" class="collection"></div><div class="room-links"><a class="quiet-link" href="#editor/'+key+'">Add '+(key==='photography'?'photographs':key==='music'?'a track':'a piece')+'</a></div>');
 document.querySelectorAll('[data-cat]').forEach(b=>b.onclick=()=>{location.hash='creative/'+b.dataset.cat});
 if(key==='photography')$('#study').innerHTML='<h2 class="studio-heading">Travel photographs</h2><p>A place for photographs from the road. Choose images in the portfolio editor to hang them here.</p>';
 else studyCleanup=mountStudy($('#study'),key);refreshCollection(key,token);
}
function writing(token){$('#room').innerHTML=shell('writing','<h1>The Library.</h1><article class="entry"><span class="meta">Hotchkiss · April 2023 · 16 pages</span><h2>Senior Teagle</h2><p>Can the same art of persuasion destroy a life and help defend it? A reading of Iago, rhetoric, and the ethics of speech in Shakespeare’s <i>Othello</i>.</p><div class="room-links"><a class="ink-button" href="#teagle">Read the essay</a><a class="plain-button" href="/art/Senior-Teagle.pdf" target="_blank" rel="noopener">Original PDF</a></div></article><div class="collection" id="collection"></div><div class="room-links"><a class="quiet-link" href="#editor/writing">Add writing</a></div>');refreshCollection('writing',token)}
async function essay(token){$('#room').innerHTML='<article class="editor reader"><div class="room-back"><a href="#writing">Back to the library</a><a href="/art/Senior-Teagle.pdf" target="_blank" rel="noopener">Original PDF</a></div><h1>Senior Teagle</h1><div class="meta">MacCoy Weil · The Hotchkiss School · April 2023</div><div id="paper-text"></div></article>';try{const r=await fetch('/art/essay.html');if(!r.ok)throw Error();const html=await r.text();if(token===rev)$('#paper-text').innerHTML=html}catch{if(token===rev)$('#paper-text').innerHTML='<p><a class="quiet-link" href="/art/Senior-Teagle.pdf">Read the complete PDF</a></p>'}}
async function editor(category,token){
 const group=['writing',...categories],sel=group.includes(category)?category:'photography';
 $('#room').innerHTML='<section class="editor"><div class="room-back"><a href="#world">World map</a></div><div class="kicker" style="margin-top:28px">PORTFOLIO EDITOR</div><h1>Add to the atlas.</h1><form id="upload"><div class="fields"><label>Collection<select name="category">'+group.map(c=>'<option '+(c===sel?'selected':'')+' value="'+c+'">'+cap(c)+'</option>').join('')+'</select></label><label>Title<input name="title" maxlength="110" placeholder="Uses the filename if left blank"></label></div><label>Caption<textarea name="caption" maxlength="400" placeholder="A place, a material, or a few words about the work"></textarea></label><label>Choose files<input type="file" name="files" multiple required></label><p id="file-hint" class="status"></p><button class="ink-button">Add to collection</button><p id="status" class="status" role="status"></p></form><h2>Your uploads</h2><div id="editor-list">Loading…</div></section>';
 const form=$('#upload'),files=form.elements.files,status=$('#status');
 function hint(){let c=form.elements.category.value;files.accept=c==='music'?'.mp3,.wav,.m4a,.ogg,.aac':c==='writing'?'.pdf,.txt':'.jpg,.jpeg,.png,.webp,.cr3,.cr2';$('#file-hint').textContent=c==='music'?'MP3, WAV, M4A, AAC, or OGG. Up to 32 MB per track.':c==='writing'?'Choose a PDF or plain-text essay.':'Choose one or several images, including Canon CR2 and CR3. The editor creates JPEG previews on your device.'}
 form.elements.category.onchange=hint;hint();
 async function list(){try{const data=await loadItems();if(token!==rev)return;$('#editor-list').innerHTML=items.length?items.map(x=>'<div class="editor-row"><span>'+escape(x.title)+' <small>· '+cap(x.category)+'</small></span><button type="button" data-remove="'+x.id+'">Remove</button></div>').join(''):'<p>Your uploaded pieces will appear here.</p>';form.querySelector('button').disabled=!data.canEdit;if(!data.canEdit){status.textContent='Open the atlas with the owner account to add work.';document.querySelectorAll('[data-remove]').forEach(b=>b.hidden=true)}
 document.querySelectorAll('[data-remove]').forEach(b=>b.onclick=async()=>{if(!confirm('Remove this upload from the atlas?'))return;const r=await fetch('/api/items/'+b.dataset.remove,{method:'DELETE'});if(r.ok)await list();else status.textContent='Could not remove this item.'})}catch{if(token===rev){status.textContent='The upload service is unavailable.';$('#editor-list').textContent='Could not load uploads.'}}}
 await list();form.onsubmit=async e=>{e.preventDefault();const chosen=Array.from(files.files);if(!chosen.length)return;let success=0;const failed=[];const c=form.elements.category.value,title=form.elements.title.value.trim(),caption=form.elements.caption.value.trim(),btn=form.querySelector('button');btn.disabled=true;
 for(let ix=0;ix<chosen.length;ix++){const file=chosen[ix];status.textContent='Preparing '+(ix+1)+' of '+chosen.length+' · '+file.name;
 try{let blob=file;if(!['writing','music'].includes(c))blob=await preparePhoto(file);if(blob.size>32*1024*1024)throw Error('File exceeds 32 MB.');const formData=new FormData();formData.set('category',c);formData.set('title',title?(chosen.length>1?title+' · '+(ix+1):title):file.name.replace(/\.[^.]+$/,''));formData.set('caption',caption);formData.set('file',blob,blob===file?file.name:'preview.jpg');const r=await fetch('/api/items',{method:'POST',body:formData});if(!r.ok)throw Error((await r.json()).error||'Upload failed.');success++}catch(err){failed.push(file.name+' — '+err.message)}}
 status.textContent=success+' added.'+(failed.length?' '+failed.join(' / '):'');if(!failed.length){files.value='';form.elements.title.value='';form.elements.caption.value=''}btn.disabled=false;await list()};
}
async function render(){
 const [choice='world',sub='']=(location.hash.slice(1)||'world').split('/');const key=Object.hasOwn(names,choice)?choice:'world';const token=++rev;previous=route;route=key;
 if(indexDialog.open)indexDialog.close();walking?.destroy();walking=null;studyCleanup?.();studyCleanup=null;nearPortal(null);$('.walk-guide').hidden=true;
 if(skyFrame)cancelAnimationFrame(skyFrame);skyFrame=0;map.hidden=key!=='world';$('#onfoot').hidden=key!=='walk';$('#room').hidden=['world','walk'].includes(key);document.title=(key==='world'?'Elsewhere':names[key]+' · Elsewhere')+' — MacCoy Weil';
 document.querySelectorAll('[data-nav]').forEach(a=>{const active=a.dataset.nav===(key==='walk'?'world':key==='teagle'?'writing':key);if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});$('#current-location').textContent=key==='world'?'Atlas view':names[key];$('#foot-note').textContent=key==='world'?'Select a destination or explore on foot.':key==='walk'?'WASD to walk · Drag to look · E to enter':'MacCoy Weil’s personal atlas';window.scrollTo(0,0);
 if(key==='world'){layoutMap();skyFrame=requestAnimationFrame(birds)}
 else if(key==='walk'){try{const {mountWalk}=await import('./walk.js');if(token!==rev)return;walking=mountWalk($('#walk-surface'),{onEnter:id=>{location.hash=id},onExit:()=>{location.hash='world'},onNear:nearPortal,onHeading:()=>{},artURL:'/art/elsewhere.webp'});if(places[previous]&&walking.face)walking.face(previous)}catch(err){if(token===rev)$('#walk-surface').innerHTML='<div class="editor"><h2>Walking view could not start.</h2><a class="quiet-link" href="#world">Return to the atlas</a></div>';console.error(err)}}
 else if(key==='about')$('#room').innerHTML=shell('about','<h1>MacCoy Weil.</h1><p class="lede">I study computer science and philosophy at Duke. I also spend time at a pottery wheel, behind a camera, and listening to deep house.</p><p>I grew up between Southern California, Denver, and London before heading to Hotchkiss and then Durham. This atlas brings together the things I make along the way.</p><div class="signature">MacCoy</div><div class="room-links"><a class="plain-button" href="#writing">Explore the writing</a><a class="plain-button" href="#creative">Visit the workshop</a></div>');
 else if(key==='writing')writing(token);else if(key==='creative')studio(sub,token);else if(key==='teagle')essay(token);else editor(sub,token);
 $('#announce').textContent=names[key];
}
window.addEventListener('hashchange',render);render();
