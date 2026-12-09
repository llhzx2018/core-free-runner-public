import {createServer} from 'node:http'
import {readFileSync,statSync,mkdirSync,writeFileSync} from 'node:fs'
import {resolve,relative,isAbsolute,extname,join} from 'node:path'
import {once} from 'node:events'
import {chromium} from '@playwright/test'
const root=resolve(process.env.RUNNER_TEMP,'dev012/unpacked')
const out=resolve(process.env.RUNNER_TEMP,'dev012/visuals')
mkdirSync(out,{mode:0o700})
const mime={'.html':'text/html;charset=utf-8','.css':'text/css','.js':'text/javascript','.json':'application/json','.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.woff':'font/woff','.webp':'image/webp','.txt':'text/plain'}
const server=createServer((req,res)=>{
 const pathname=decodeURIComponent(new URL(req.url||'/','http://127.0.0.1').pathname)
 const file=resolve(root,'.'+(pathname==='/'?'/index.html':pathname)),rel=relative(root,file)
 if(rel==='..'||rel.startsWith('../')||isAbsolute(rel)){res.writeHead(403);res.end();return}
 try{if(!statSync(file).isFile())throw Error('not file');res.writeHead(200,{'Content-Type':mime[extname(file)]||'application/octet-stream','Cache-Control':'no-store'});res.end(readFileSync(file))}catch{res.writeHead(404);res.end()}
})
server.listen(0,'127.0.0.1');await once(server,'listening')
const origin='http://127.0.0.1:'+server.address().port
let browser
try{
 browser=await chromium.launch({headless:true})
 for(const width of [390,768,1440]){
  for(const theme of ['light','dark']){
   const ctx=await browser.newContext({viewport:{width,height:900},deviceScaleFactor:1,reducedMotion:'reduce'})
   const page=await ctx.newPage(),shots=[]
   for(const area of ['dev-web','dev-wordpress']){
    const web=area==='dev-web'
    await page.goto(origin+'/#/'+area+'?view='+(web?'showcase':'theme')+'&item='+(web?'setup':'customizer'),{waitUntil:'networkidle'})
    await page.locator('.engineering-center').waitFor()
    if(await page.locator('.vf-curated-site').getAttribute('data-vf-theme')!==theme)await page.locator('.vf-theme-trigger').click()
    if(await page.locator('.vf-curated-site').getAttribute('data-vf-theme')!==theme)throw Error('VISUAL_THEME')
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2))throw Error('VISUAL_PORTAL_OVERFLOW')
    await page.evaluate(()=>window.scrollTo(0,0))
    await page.locator('.vf-dev-hero').waitFor()
    shots.push((await page.screenshot({type:'jpeg',quality:75,animations:'disabled'})).toString('base64'))
    const launch=page.getByRole('button',{name:web?'进入完整 Web Starter 原型':'进入完整 WordPress 原型',exact:true})
    await launch.click()
    const proto=page.locator('dialog.engineering-prototype')
    await proto.waitFor({state:'visible'})
    const nav=proto.getByRole('navigation',{name:'原型功能导航'})
    await nav.getByRole('button',{name:web?'账户与权限':'Customizer',exact:true}).click()
    if(await proto.evaluate(el=>el.scrollWidth>el.clientWidth+2))throw Error('VISUAL_PROTOTYPE_OVERFLOW')
    await proto.evaluate(el=>el.scrollTop=0)
    shots.push((await page.screenshot({type:'jpeg',quality:75,animations:'disabled'})).toString('base64'))
    await proto.getByRole('button',{name:'退出完整原型'}).click()
   }
   // All four tiles are direct browser captures, not recreated design renders.
   const montage=await ctx.newPage()
   const data=await montage.evaluate(async({shots,width})=>{
    const canvas=document.createElement('canvas')
    const target=Math.min(width,1050),h=Math.round(900*target/width)
    canvas.width=2*target;canvas.height=2*h
    const c=canvas.getContext('2d')
    for(const [i,src] of shots.entries()){
      const im=new Image();im.src='data:image/jpeg;base64,'+src;await im.decode()
      c.drawImage(im,(i%2)*target,Math.floor(i/2)*h,target,h)
    }
    return canvas.toDataURL('image/jpeg',.84).split(',')[1]
   },{shots,width})
   writeFileSync(join(out,'dev012-'+width+'-'+theme+'.jpg'),Buffer.from(data,'base64'),{mode:0o600})
   await ctx.close()
  }
 }
 console.log('DEV012_ACTUAL_INTERNAL_VISUALS=PASS;SIX_PRIVATE_CONTACT_SHEETS;24_BROWSER_CAPTURES')
}finally{await browser?.close();server.close()}
