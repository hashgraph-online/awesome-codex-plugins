// Offline deterministic render check. Run in a prepared project with Puppeteer.
// node tools/seek-check.cjs film.html [--loop] [--fps 30]
const path = require('node:path');
const {pathToFileURL}=require('node:url');
const puppeteer=require('puppeteer');
const args=process.argv.slice(2);
async function main(){
  const fps=args.includes('--fps')?Number(args[args.indexOf('--fps')+1]):30;
  if(!args[0]||!Number.isFinite(fps)||fps<=0)throw Error('Expected local HTML and positive fps');
  const url=pathToFileURL(path.resolve(args[0]));url.searchParams.set('render','1');
  const browser=await puppeteer.launch({headless:true,executablePath:process.env.CHROME});
  try{
    const page=await browser.newPage(),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(url.href,{timeout:15000});
    const report=await page.evaluate(async (fps,loop)=>{
      await Promise.race([window.READY,new Promise((_,reject)=>setTimeout(()=>reject(Error('READY timeout')),15000))]);
      const dur=window.DUR,c=document.getElementById('c');
      if(!c||typeof window.render!=='function'||!Number.isFinite(dur)||dur<=2/fps)throw Error('Expected #c, render(t), DUR > 2 frames');
      const frame=async t=>{await window.render(t);return c.toDataURL('image/png')};
      const ts=[0,.13,.37,.69,.91].map(v=>dur*v);
      const first=[];
      for(const t of ts)first.push(await frame(t));
      for(const i of [3,0,4,2,1])if(await frame(ts[i])!==first[i])throw Error('Non-repeatable frame at '+ts[i]);
      if(new Set(first).size===1)throw Error('No visible movement at sampled times');
      const result={duration:dur,unique:new Set(first).size,reverse:'pass'};
      if(loop){
        if(await frame(dur)!==first[0])throw Error('Loop endpoint differs from first frame');
        const probe=document.createElement('canvas');probe.width=128;probe.height=128;
        const ctx=probe.getContext('2d',{willReadFrequently:true});
        const sample=async t=>{await window.render(t);ctx.clearRect(0,0,128,128);ctx.drawImage(c,0,0,128,128);return ctx.getImageData(0,0,128,128).data};
        const diff=(a,b)=>a.reduce((s,x,i)=>s+Math.abs(x-b[i]),0)/a.length;
        const last=await sample(dur-1/fps),start=await sample(0);
        const join=diff(last,start),before=diff(await sample(dur-2/fps),last),after=diff(start,await sample(1/fps));
        result.seam={before,join,after};
        if(join>Math.max(2,3*Math.max(before,after)))throw Error('Large seam change: '+JSON.stringify(result.seam));
      }
      return result;
    },fps,args.includes('--loop'));
    if(errors.length)throw Error(errors.join('; '));
    console.log(JSON.stringify(report,null,2))
  }finally{await browser.close()}
}
main().catch(e=>{console.error(e.message);process.exitCode=1});
