// node run.cjs <папка> <ширина> sheet t1 t2 … | video a b fps
const http=require('http'),fs=require('fs'),path=require('path'),{chromium}=require('playwright')
const [,,dir,w,mode,...a]=process.argv,root=__dirname,mt={'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg'}
;(async()=>{const srv=http.createServer((q,r)=>{const p=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':mt[path.extname(p)]||'application/octet-stream'});r.end(d)})}).listen(0)
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),pg=await b.newPage();pg.on("console",m=>{if(!m.text().includes("GPU stall"))console.log(">",m.text())});pg.on('pageerror',e=>console.log('ERR',e.message,(e.stack||'').split('\n')[1]))
 await pg.goto(`http://127.0.0.1:${srv.address().port}/index.html?w=${w}`);await pg.waitForFunction('window.ready',{timeout:50000});fs.mkdirSync(dir,{recursive:true})
 let ts=[];if(mode==='sheet')ts=a.map(Number);else{const [x,y,f]=a.map(Number);for(let i=Math.round(x*f);i<Math.round(y*f);i++)ts.push(i/f)}
 console.log('промах лап',JSON.stringify(await pg.evaluate('F.miss.concat(ENDT)')));const t0=Date.now();for(const [i,t] of ts.entries()){const u=await pg.evaluate(`shot(${t})`);const n=mode==='sheet'?`s_${t.toFixed(2).padStart(5,'0')}`:`f_${String(Math.round(t*Number(a[2]))).padStart(5,'0')}`;fs.writeFileSync(path.join(dir,n+'.jpg'),Buffer.from(u.split(',')[1],'base64'))}
 console.log(ts.length,'кадров',((Date.now()-t0)/1000).toFixed(1),'с');await b.close();srv.close()})().catch(e=>{console.log('FAIL',e.message);process.exit(1)})
