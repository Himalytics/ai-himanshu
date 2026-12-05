// Exact allowlist: never copy the local app, database, exports, .env or owner UI.
import {mkdir,rm,copyFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const base=fileURLToPath(new URL('.',import.meta.url));
const source=fileURLToPath(new URL('../static/',import.meta.url));
await rm(base+'public',{recursive:true,force:true});await mkdir(base+'public/static',{recursive:true});
for(const name of ['app.js','chat-state.js','markdown.js','style.css','portfolio.json','Himanshu_Jadaun_Resume.pdf','favicon.svg'])await copyFile(source+name,base+'public/static/'+name);
await copyFile(source+'index.html',base+'public/index.html');
await writeFile(base+'public/_headers',`/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: same-origin\n  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'\n`);
console.log('Built public portfolio from 8 allowlisted assets. No private application data included.');
