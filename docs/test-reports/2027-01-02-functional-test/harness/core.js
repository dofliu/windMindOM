// 兩種錄法共用：StepRec＝逐格（3D 用，假時鐘一格一格走）；真時間的用 repo 的 rec.js
const fs=require('fs'),path=require('path'),{execFileSync}=require('child_process'); const {chromium}=require('playwright');
const HARN='/path/to/windMindOM/docs/test-reports/2026-12-10-full-functional-test/harness/ui/rec.js';
const {Recorder}=require(HARN); const W=__dirname, PW=JSON.parse(fs.readFileSync(W+'/secrets.json')), B='http://127.0.0.1:8320';
const OVERLAY=require(HARN).OVERLAY;
async function open({clock=false,vw=1440,vh=810,dsf=1.333333,mobile=false}={}){
  const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--force-device-scale-factor='+dsf]});
  const c=await b.newContext({viewport:{width:vw,height:vh},deviceScaleFactor:dsf,isMobile:mobile,locale:'zh-TW',timezoneId:'Asia/Taipei',acceptDownloads:true});
  const p=await c.newPage(); p.setDefaultTimeout(30000); const errors=[];
  p.on('pageerror',e=>errors.push('pageerror '+e.message.slice(0,200)));
  p.on('response',r=>{if(r.status()>=400&&r.url().startsWith(B))errors.push(`HTTP ${r.status()} ${r.request().method()} ${r.url().replace(B,'')}`)});
  if(clock) await p.clock.install(); return {b,c,p,errors};
}
async function login(p,u='boss'){await p.goto(B); await p.getByLabel('帳號').fill(u); await p.getByLabel('密碼').fill(PW[u]); await p.getByRole('button',{name:'登入'}).last().click(); await p.getByRole('button',{name:'風場總覽'}).first().waitFor();}
class StepRec{
  constructor(p,dir,fps=30){this.p=p;this.dir=dir;this.fps=fps;this.n=0;this.mouse={x:760,y:420};fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir,{recursive:true});}
  async start(){this.cdp=await this.p.context().newCDPSession(this.p); await this.p.clock.pauseAt(new Date(await this.p.evaluate(()=>Date.now())+4000)); await this.p.evaluate(OVERLAY); await this.p.addStyleTag({content:'#demo-cap{left:auto!important;right:22px!important;transform:none!important;bottom:20px!important}'});}
  async frame(){const k=this.n++; await this.p.clock.fastForward(Math.round((k+1)*1000/this.fps)-Math.round(k*1000/this.fps));
    const s=await this.cdp.send('Page.captureScreenshot',{format:'jpeg',quality:93}); fs.writeFileSync(path.join(this.dir,`f${String(k).padStart(5,'0')}.jpg`),Buffer.from(s.data,'base64'));}
  async hold(ms){for(let i=0;i<Math.round(ms*this.fps/1000);i++)await this.frame();}
  async cap(n,t,s){await this.p.evaluate(([n,t,s])=>window.__setCap(n,t,s),[n,t,s]);}
  async moveTo(l,{dx=0,dy=0,ms=500}={}){await l.scrollIntoViewIfNeeded().catch(()=>{}); const b=await l.boundingBox(); const x=b.x+b.width/2+dx,y=b.y+b.height/2+dy,a={...this.mouse},N=Math.max(4,Math.round(ms*this.fps/1000));
    for(let i=1;i<=N;i++){const u=i/N,e=u*u*(3-2*u); await this.p.mouse.move(a.x+(x-a.x)*e,a.y+(y-a.y)*e); await this.frame();} this.mouse={x,y};}
  async click(l,o){await this.moveTo(l,o); await l.click({force:true,...(o&&(o.dx||o.dy)?{position:undefined}:{})}); await this.hold(200);}
  async stop(out){execFileSync('ffmpeg',['-loglevel','error','-y','-framerate',String(this.fps),'-i',path.join(this.dir,'f%05d.jpg'),'-vf','scale=1920:1080:flags=lanczos,format=yuv420p','-r','30','-c:v','libx264','-preset','medium','-crf','18',out]); return this.n/this.fps;}
}
module.exports={open,login,StepRec,Recorder,OVERLAY,PW,B,W,sleep:ms=>new Promise(r=>setTimeout(r,ms))};
