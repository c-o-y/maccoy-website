const maxBytes=32*1024*1024;
const categories=new Set(['writing','pottery','design','photography','music']);
const mediaTypes={pdf:'application/pdf',txt:'text/plain; charset=utf-8',mp3:'audio/mpeg',wav:'audio/wav',aac:'audio/aac',ogg:'audio/ogg',m4a:'audio/mp4',jpg:'image/jpeg',jpeg:'image/jpeg'};
const validKey=/^[0-9a-f-]{36}$/;
function json(data,status=200){return Response.json(data,{status,headers:{'Cache-Control':'no-store'}})}
function failure(message,status){return json({error:message},status)}
function unsupported(){return failure('This file format is unsupported for the selected collection.',415)}
export async function serveAPI(req,env){
 const u=new URL(req.url),bucket=env.BUCKET;
 if(!bucket)return failure('Photo and portfolio storage is unavailable.',503);
 const id=req.headers.get('oai-authenticated-user-id');
 const ownerKey='settings/editor';
 const readOwner=async()=>{const row=await bucket.get(ownerKey);return row?await row.text():null};
 if(u.pathname.startsWith('/media/')){
  const key=u.pathname.slice(7);if(!validKey.test(key)||!['GET','HEAD'].includes(req.method))return new Response('Not found',{status:404});
  const object=await bucket.get('pieces/'+key,{range:req.headers});if(!object)return new Response('Not found',{status:404});
  const headers=new Headers({'Content-Type':object.customMetadata.type,'X-Content-Type-Options':'nosniff','Content-Security-Policy':"sandbox",'Cache-Control':'private, max-age=1800','Accept-Ranges':'bytes'});
  if(object.range){headers.set('Content-Range','bytes '+object.range.offset+'-'+(object.range.offset+object.range.length-1)+'/'+object.size);headers.set('Content-Length',object.range.length)}else headers.set('Content-Length',object.size);
  return new Response(req.method==='HEAD'?null:object.body,{status:object.range?206:200,headers});
 }
 if(u.pathname==='/api/items'&&req.method==='GET'){
  const owner=await readOwner();const items=[];let cursor;
  do{const page=await bucket.list({prefix:'pieces/',include:['customMetadata'],cursor});for(const o of page.objects)items.push({id:o.key.slice(7),...o.customMetadata});cursor=page.truncated?page.cursor:null}while(cursor);
  items.sort((a,b)=>b.created.localeCompare(a.created));return json({items,canEdit:!!id&&(!owner||owner===id)});
 }
 if(!id)return failure('Sign in to the owner account to edit.',403);
 if(req.headers.get('origin')!==u.origin)return failure('Open the editor on this site to make changes.',403);
 const owner=await readOwner();if(owner&&owner!==id)return failure('Only the atlas owner can edit this collection.',403);
 if(req.method==='DELETE'&&u.pathname.startsWith('/api/items/')){
  const key=u.pathname.slice(11);if(!validKey.test(key)||!owner)return failure('Unknown item.',404);
  await bucket.delete('pieces/'+key);return json({removed:true});
 }
 if(u.pathname!=='/api/items'||req.method!=='POST')return failure('Unknown request.',404);
 if(Number(req.headers.get('Content-Length'))>maxBytes+65536)return failure('Maximum size is 32 MB.',413);
 const form=await req.formData(),file=form.get('file'),category=String(form.get('category')||''),title=String(form.get('title')||'').trim(),caption=String(form.get('caption')||'').trim();
 if(!categories.has(category)||!title||title.length>110||caption.length>400||!file||typeof file==='string'||!file.size)return failure('Choose a file, collection, and title.',400);
 if(file.size>maxBytes)return failure('Maximum size is 32 MB.',413);
 const ext=file.name.toLowerCase().split('.').pop(),type=mediaTypes[ext];
 if(!type||!(category==='music'?type.startsWith('audio/'):category==='writing'?['pdf','txt'].includes(ext):type==='image/jpeg'))return unsupported();
 if(type==='image/jpeg'||type==='application/pdf'){const prefix=new Uint8Array(await file.slice(0,5).arrayBuffer());if(type==='image/jpeg'?prefix[0]!==255||prefix[1]!==216:String.fromCharCode(...prefix)!=='%PDF-')return unsupported()}
 if(!owner){await bucket.put(ownerKey,id,{onlyIf:{etagDoesNotMatch:'*'}});if(await readOwner()!==id)return failure('Only the owner can add work.',403)}
 const key=crypto.randomUUID(),metadata={category,title,caption,type,created:new Date().toISOString()};
 await bucket.put('pieces/'+key,file.stream(),{customMetadata:metadata,httpMetadata:{contentType:type}});return json({id:key,...metadata},201);
}
