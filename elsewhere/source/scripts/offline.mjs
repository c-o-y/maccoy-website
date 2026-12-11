import fs from 'node:fs';
import path from 'node:path';
const assets={};
for(const name of fs.readdirSync('dist/art')){
 const mime={webp:'image/webp',pdf:'application/pdf',woff2:'font/woff2',html:'text/html',svg:'image/svg+xml'}[name.split('.').pop()];
 assets['/art/'+name]='data:'+mime+';base64,'+fs.readFileSync('dist/art/'+name).toString('base64');
}
let html=fs.readFileSync('dist/index.html','utf8').replace(/<link rel="preload"[^>]+>/,'');
let css=fs.readFileSync('dist/style.css','utf8').replace('/art/caveat.woff2',assets['/art/caveat.woff2']);
html=html.replace('<link rel="stylesheet" href="/style.css">','<style>'+css+'</style>').replace(/(href|src)="(\/art\/[^"]+)"/g,(_,attr,k)=>attr+'="'+assets[k]+'"');
const js=name=>fs.readFileSync('dist/'+name+'.js','utf8').replace(/^export /gm,'');
const setup=fs.readFileSync('scripts/local-store.js','utf8');
let app=js('app').replace(/^import .*?;$/gm,'').replace("const {mountWalk}=await import('./walk.js');",'').replaceAll('await fetch(','await atlasFetch(');
app=app.replace("const url='/media/'+encodeURIComponent(item.id)","const url=localMedia(item.id)");
app=app.replace("artURL:'/art/elsewhere.webp'","artURL:asset('/art/elsewhere.webp')");
app=app.replace('src="/art/\'+arts[key]+\'.webp"','src="\'+asset(\'/art/\'+arts[key]+\'.webp\')+\'"');
app=app.replaceAll('href="/art/Senior-Teagle.pdf"','href="\'+asset(\'/art/Senior-Teagle.pdf\')+\'"');
app=app.replace("await list();form.onsubmit=",`await list();const exportBtn=document.createElement('button');exportBtn.type='button';exportBtn.className='plain-button';exportBtn.textContent='Download updated atlas';form.after(exportBtn);exportBtn.onclick=async()=>{exportBtn.disabled=true;try{await downloadAtlas();status.textContent='Downloaded a standalone atlas with your collection included.'}catch(e){status.textContent=e.message}finally{exportBtn.disabled=false}};const localNote=document.createElement('p');localNote.className='status';localNote.textContent='Uploads stay in this browser. Download an updated atlas to keep or share a copy with your work included.';exportBtn.after(localNote);form.onsubmit=`);
const functions=[['mountWalk','walk'],['mountStudy','studies'],['preparePhoto','photos']].map(([fn,file])=>'const '+fn+'=(()=>{'+js(file)+'\nreturn '+fn+';})();').join('\n');
const script='const packedAssets='+JSON.stringify(assets)+';\n'+setup+'\n'+functions+'\n'+app;
html=html.replace('<script type="module" src="/app.js"></script>',()=>'<script id="included" type="application/json">[]</script><script>'+script.replace(/<\/script/gi,'<\\/script')+'</script>');
const output=process.argv[2];fs.mkdirSync(path.dirname(output),{recursive:true});fs.writeFileSync(output,html);console.log('Standalone website: '+fs.statSync(output).size+' bytes');
