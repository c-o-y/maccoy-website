const initialDocument='<!doctype html>\n'+document.documentElement.outerHTML;
const assetURLs=new Map();
function asset(key){if(!assetURLs.has(key)){const data=packedAssets[key],split=data.indexOf(','),type=data.slice(5,data.indexOf(';'));const blob=new Blob([Uint8Array.from(atob(data.slice(split+1)),c=>c.charCodeAt(0))],{type});assetURLs.set(key,URL.createObjectURL(blob))}return assetURLs.get(key)}
const bundled=JSON.parse(document.querySelector('#included').textContent);
const cacheURLs=new Map();let workingItems=new Map();
const disk=async()=>{if(!window.indexedDB)throw Error('Browser storage is unavailable. Open the downloaded file in Chrome or Safari.');return await new Promise((resolve,reject)=>{const req=indexedDB.open('maccoy-elsewhere-editor-v1',1);req.onupgradeneeded=()=>req.result.createObjectStore('pieces',{keyPath:'id'});req.onerror=()=>reject(req.error);req.onsuccess=()=>resolve(req.result)})};
async function dbAction(mode,fn){const db=await disk();try{return await new Promise((resolve,reject)=>{const tx=db.transaction('pieces',mode);const req=fn(tx.objectStore('pieces'));tx.oncomplete=()=>resolve(req.result);tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error)})}finally{db.close()}}
async function fromDataURL(s){const pos=s.indexOf(',');return new Blob([Uint8Array.from(atob(s.slice(pos+1)),c=>c.charCodeAt(0))],{type:s.slice(5,s.indexOf(';'))})}
async function rebuildLocal(){const map=new Map();for(const b of bundled){map.set(b.id,{...b,blob:await fromDataURL(b.data)})}let local=[];try{local=await dbAction('readonly',s=>s.getAll())}catch{}for(const r of local){if(r.removed)map.delete(r.id);else map.set(r.id,r)}workingItems=map;}
function localMedia(id){if(!cacheURLs.has(id))cacheURLs.set(id,URL.createObjectURL(workingItems.get(id).blob));return cacheURLs.get(id)}
function readDataURL(blob){return new Promise((resolve,reject)=>{const f=new FileReader();f.onload=()=>resolve(f.result);f.onerror=()=>reject(f.error);f.readAsDataURL(blob)})}
async function downloadAtlas(){await rebuildLocal();const entries=[];for(const {blob,data,...rest} of workingItems.values())entries.push({...rest,data:await readDataURL(blob)});const safe=JSON.stringify(entries).replace(/</g,'\\u003c');const start='<script id="included" type="application/json">',end='</scr'+'ipt>';const at=initialDocument.indexOf(start)+start.length,finish=initialDocument.indexOf(end,at);const complete=initialDocument.slice(0,at)+safe+initialDocument.slice(finish);const fileURL=URL.createObjectURL(new Blob([complete],{type:'text/html'}));const a=document.createElement('a');a.href=fileURL;a.download='Elsewhere-Atlas.html';a.click();setTimeout(()=>URL.revokeObjectURL(fileURL),30000)}
async function atlasFetch(url,init={}){
 if(url==='/art/essay.html')return fetch(asset(url));
 if(url==='/api/items'&&(!init.method||init.method==='GET')){await rebuildLocal();return Response.json({canEdit:true,items:Array.from(workingItems.values(),({blob,data,...rest})=>rest).sort((a,b)=>b.created.localeCompare(a.created))})}
 if(url==='/api/items'&&init.method==='POST'){
  const f=init.body,blob=f.get('file'),id=crypto.randomUUID(),category=f.get('category');const types={mp3:'audio/mpeg',wav:'audio/wav',m4a:'audio/mp4',ogg:'audio/ogg',aac:'audio/aac',pdf:'application/pdf',txt:'text/plain',jpg:'image/jpeg',jpeg:'image/jpeg'};const ext=blob.name.split('.').pop().toLowerCase(),type=types[ext];if(!type||!(category==='music'?type.startsWith('audio/'):category==='writing'?['pdf','txt'].includes(ext):type==='image/jpeg'))return Response.json({error:'Choose a supported file for this collection.'},{status:415});
  const entry={id,category,title:f.get('title'),caption:f.get('caption'),type,created:new Date().toISOString(),blob:blob.slice(0,blob.size,type)};
  try{await dbAction('readwrite',s=>s.put(entry));return Response.json({id},{status:201})}catch{return Response.json({error:'Browser storage is full or unavailable. Open the file in a normal Chrome or Safari window.'},{status:507})}}
 if(url.startsWith('/api/items/')&&init.method==='DELETE'){const id=url.slice(11);await dbAction('readwrite',s=>s.put({id,removed:true}));if(cacheURLs.has(id)){URL.revokeObjectURL(cacheURLs.get(id));cacheURLs.delete(id)}return Response.json({removed:true})}
 return new Response('Not found',{status:404});
}
