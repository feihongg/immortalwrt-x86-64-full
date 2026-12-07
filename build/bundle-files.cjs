const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'..');
function walk(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>{
  if(['downloads','.git','__pycache__','.github'].includes(e.name))return [];
  const p=path.join(dir,e.name);return e.isDirectory()?walk(p):[p];
});}
const files=walk(root).filter(p=>path.basename(p)!=='bundle.sha256').sort();
const entries=[];
for(const p of files){const content=fs.readFileSync(p,'utf8').replace(/\r\n/g,'\n');fs.writeFileSync(p,content,'utf8');entries.push({path:path.relative(root,p).split(path.sep).join('/'),mode:'100644',type:'blob',content});}
const sums=entries.map(x=>crypto.createHash('sha256').update(x.content).digest('hex')+'  '+x.path).join('\n')+'\n';
fs.writeFileSync(path.join(root,'bundle.sha256'),sums);
entries.push({path:'bundle.sha256',mode:'100644',type:'blob',content:sums});
process.stdout.write(JSON.stringify(entries));
