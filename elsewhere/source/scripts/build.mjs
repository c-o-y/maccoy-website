import fs from 'node:fs';
import path from 'node:path';
const root=process.cwd(),dist=path.join(root,'dist');
const mime={html:'text/html; charset=utf-8',js:'text/javascript; charset=utf-8',css:'text/css; charset=utf-8',svg:'image/svg+xml',webp:'image/webp',pdf:'application/pdf',woff2:'font/woff2'};
const files={};
function visit(dir){for(const e of fs.readdirSync(dir,{withFileTypes:true})){if(e.name==='server'||e.name.startsWith('.'))continue;const p=path.join(dir,e.name);if(e.isDirectory())visit(p);else{const name='/'+path.relative(dist,p);files[name]=[mime[e.name.split('.').pop()],fs.readFileSync(p).toString('base64')]}}}
visit(dist);fs.mkdirSync('dist/server',{recursive:true});
const api=fs.readFileSync('worker/api.mjs','utf8').replace('export async function serveAPI','async function serveAPI');
const runtime=`
export default {async fetch(req,env){
 const url=new URL(req.url);
 try{
 if(url.pathname.startsWith('/api/')||url.pathname.startsWith('/media/'))return await serveAPI(req,env);
 const asset=assets[url.pathname==='/'?'/index.html':url.pathname];
 if(!asset)return new Response('Not found',{status:404});
 if(!['GET','HEAD'].includes(req.method))return new Response(null,{status:405});
 const data=req.method==='HEAD'?null:Uint8Array.from(atob(asset[1]),c=>c.charCodeAt(0));
 return new Response(data,{headers:{'Content-Type':asset[0],'X-Content-Type-Options':'nosniff','Cache-Control':url.pathname.startsWith('/art/')?'public, max-age=3600':'no-cache'}});
 }catch{return Response.json({error:'The request could not be completed. Please try again.'},{status:500})}
}};
`;
fs.writeFileSync('dist/server/index.js',api+'\nconst assets='+JSON.stringify(files)+';\n'+runtime);
if(fs.existsSync('.openai/hosting.json')) {
  fs.mkdirSync('dist/.openai',{recursive:true});
  fs.copyFileSync('.openai/hosting.json','dist/.openai/hosting.json');
}
console.log('Built atlas with '+Object.keys(files).length+' assets.');
