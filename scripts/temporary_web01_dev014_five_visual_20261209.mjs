/* Scoped live browser capture from verified compiled Dev ZIP. No public artifact. */
import {createServer} from 'node:http'
import {readFileSync,statSync,mkdirSync,writeFileSync} from 'node:fs'
import {resolve,relative,isAbsolute,extname,join} from 'node:path'
import {once} from 'node:events'
import {chromium} from '@playwright/test'
const root=resolve(process.env.RUNNER_TEMP,'dev014/unpacked')
const out=resolve(process.env.RUNNER_TEMP,'dev014/visuals')
mkdirSync(out,{recursive:true,mode:0o700})
const mime={'.html':'text/html;charset=utf-8','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.webp':'image/webp','.txt':'text/plain'}
const server=createServer((req,res)=>{
 const pathname=decodeURIComponent(new URL(req.url||'/','http://127.0.0.1').pathname)
 const path=resolve(root,'.'+(pathname==='/'?'/index.html':pathname)),rel=relative(root,path)
 if(rel==='..'||rel.startsWith('../')||isAbsolute(rel)){res.writeHead(403);res.end();return}
 try{if(!statSync(path).isFile())throw Error('file');res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'});res.end(readFileSync(path))}catch{res.writeHead(404);res.end()}
})
server.listen(0,'127.0.0.1');await once(server,'listening')
const origin='http://127.0.0.1:'+server.address().port
let browser
try{
 browser=await chromium.launch({headless:true})
 for(const width of [390,768,1440]){
  const height=width===1440?720:width===768?800:740
  for(const theme of ['light','dark']){
   const ctx=await browser.newContext({viewport:{width,height},deviceScaleFactor:1,reducedMotion:'reduce'})
   const page=await ctx.newPage(),shots=[]
   for(const [area,sections] of [
    ['dev-web',['overview','experience','experience-shot','modules','guide','release']],
    ['dev-wordpress',['overview','experience','experience-shot','modules','guide','release']]
   ]){
    for(const view of sections){
     await page.goto(origin+'/#/'+area+'?view='+(view==='experience-shot'?'experience':view),{waitUntil:'networkidle'})
     if(view==='experience-shot')await page.locator('.engineering-mode-switch').getByRole('button',{name:'真实截图'}).click()
     if(await page.locator('.vf-curated-site').getAttribute('data-vf-theme')!==theme)
       await page.locator('.vf-theme-trigger').click()
     if(await page.locator('.vf-curated-site').getAttribute('data-vf-theme')!==theme)throw Error('THEME_UNSTABLE')
     await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}))
     await page.waitForTimeout(80)
     const structure=await page.evaluate(view=>{
      const header=document.querySelector('.vf-site-header').getBoundingClientRect()
      const workspace=document.querySelector('.engineering-center').getBoundingClientRect()
      const title=document.querySelector('.engineering-page-heading')?.getBoundingClientRect()
      const real=document.querySelector('.engineering-page-heading + section')?.getBoundingClientRect()
      const scrollbars=[...document.querySelectorAll('.engineering-center *')].filter(el=>{const s=getComputedStyle(el);return ['auto','scroll'].includes(s.overflowY)&&el.scrollHeight>el.clientHeight+3}).length
      return {width:innerWidth,overflow:document.documentElement.scrollWidth-innerWidth,headerBottom:header.bottom,workspaceTop:workspace.top,titleTop:title?.top,titleBottom:title?.bottom,realTop:real?.top,scrollbars,hasHero:!!document.querySelector('.engineering-center .vf-dev-hero')}
     },view)
     if(structure.overflow>2||structure.scrollbars||structure.hasHero||structure.titleTop===undefined||structure.titleTop<structure.headerBottom-3||((structure.realTop===undefined||structure.realTop<structure.titleBottom-3)))throw Error('REAL_LAYOUT_'+area+'_'+view+'_'+width+'_'+theme+'_'+JSON.stringify(structure))
     if(width===390&&await page.locator('.vf-context-row').isVisible())throw Error('MOBILE_NAV_OCCLUSION')
     if(width===1440&&structure.titleBottom>height/2)throw Error('SHORT_SCREEN_FIRST_CONTENT')
     shots.push((await page.screenshot({type:'jpeg',quality:62,animations:'disabled'})).toString('base64'))
    }
   }
   const montage=await ctx.newPage()
   const data=await montage.evaluate(async({shots,width,height})=>{
    const target=Math.min(width,520),h=Math.round(height*target/width),canvas=document.createElement('canvas')
    canvas.width=target*4;canvas.height=h*3;const pen=canvas.getContext('2d')
    for(const [i,src] of shots.entries()){
      const im=new Image();im.src='data:image/jpeg;base64,'+src;await im.decode()
      pen.drawImage(im,(i%4)*target,Math.floor(i/4)*h,target,h)
    }
    return canvas.toDataURL('image/jpeg',.76).split(',')[1]
   },{shots,width,height})
   writeFileSync(join(out,'dev014-'+width+'-'+theme+'.jpg'),Buffer.from(data,'base64'),{mode:0o600})
   await ctx.close()
   console.log('DEV014_ACTUAL_LAYOUT_REVIEW=PASS;WIDTH='+width+';HEIGHT='+height+';THEME='+theme+';AREAS=2;VIEWS=12;NO_NESTED_SCROLL=YES')
  }
 }
}finally{await browser?.close();server.close()}
