'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const base='http://127.0.0.1:4173/';
const out=process.env.W01_VISUAL_DIR;
const run=async()=>{
 const browser=await chromium.launch({headless:true});
 let tested=0;const failures=[];
 try{
  for(const width of [1440,768,390]){
   const context=await browser.newContext({viewport:{width,height:900},permissions:['clipboard-read','clipboard-write'],deviceScaleFactor:1});
   const page=await context.newPage();
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   try{
    await page.goto(base,{waitUntil:'domcontentloaded',timeout:30000});
    await page.getByRole('heading',{name:'项目总览'}).waitFor({timeout:16000});
    assert.equal(await page.locator('.ws-project-row').count(),28,'all governed repository+module entries');
    assert.equal(await page.locator('section.hero').count(),0,'unneeded marketing hero removed');
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'overview overflow');
    await page.screenshot({path:out+'/overview-'+width+'.png',fullPage:true});
    // Owner project-lookup contract: validated GOV management IDs and physical renamed repos.
    const search=page.getByRole('searchbox',{name:'全局搜索项目、编号及功能'});
    await search.fill('A03');
    assert.equal(await page.locator('.ws-project-row').count(),1,'A03 exact management ID lookup');
    assert((await page.locator('.ws-project-row').first().innerText()).includes('app-cloud'),'A03 physical rename in list');
    await page.locator('.ws-project-main').first().click();
    assert.equal(new URL(page.url()).hash,'#/projects/A03/overview');
    assert.equal(await page.getByRole('heading',{name:'VF Cloud'}).count(),1);
    assert(await page.locator('a[href="https://github.com/llhzx2018/app-cloud"]').count()>0);
    await page.screenshot({path:out+'/A03-cloud-'+width+'.png',fullPage:true});
    await page.getByRole('tab',{name:'功能',exact:true}).click();
    assert.equal(await page.getByRole('heading',{name:'VF Cloud'}).count(),1,'project context preserved');
    await page.goto(base,{waitUntil:'domcontentloaded'});
    await search.fill('G01');
    assert.equal(await page.locator('.ws-project-row').count(),1,'GOV project explicitly present');
    assert((await page.locator('.ws-project-row').innerText()).includes('gov-doc'));
    await search.fill('S02');
    assert.equal(await page.locator('.ws-project-row').count(),1,'SYSTEM S02 present');
    assert((await page.locator('.ws-project-row').innerText()) .includes('system-updates'),'S02 canonical physical repository ID after rename');
    assert((await page.locator('.ws-project-row').innerText()).includes('未登记正式发行'),'no fake version');
    await page.screenshot({path:out+'/S02-system-'+width+'.png',fullPage:true});
    await search.fill('P07-M02');
    assert.equal(await page.locator('.ws-project-row').count(),1,'independent CLI module');
    await search.press('Escape');
    assert.equal(await page.locator('.ws-project-row').count(),28,'clear query restores complete directory');
    await page.screenshot({path:out+'/full-directory-'+width+'.png',fullPage:false});
    // Prior approved W01 project-context and D01 checks continue unchanged.
    // Explicit selection by ID and functional text; row gives immediate document/release access.
    await page.getByRole('searchbox',{name:'全局搜索项目、编号及功能'}).fill('P08');
    assert.equal(await page.locator('.ws-project-row').count(),1,'global search should filter project instantly');
    await page.locator('.ws-project-main').first().click();
    assert.equal(new URL(page.url()).hash,'#/projects/A06/overview');
    assert.equal(await page.locator('.ws-inline-tab').count(),5);
    assert(await page.getByRole('heading',{name:'VF AdOps'}).count());
    await page.screenshot({path:out+'/project-'+width+'.png',fullPage:true});
    await page.getByRole('tab',{name:'功能',exact:true}).click();
    await page.locator('[data-d01-features] .features').waitFor({timeout:13000});
    assert(await page.locator('[data-d01-features] .feature').count()>0,'real D01 feature module');
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'D01 features overflow');
    await page.getByRole('tab',{name:'文档',exact:true}).click();
    assert(await page.locator('.ws-doc-list>div').count()>=4,'product-local approved guide list');
    await page.getByRole('button',{name:'文档中心',exact:true}).first().click();
    assert.equal(await page.locator('.ws-doc-left').count(),1,'project doc sidebar');
    assert.equal(await page.locator('.ws-doc-article').count(),1,'main article');
    assert.equal(await page.locator('.ws-doc-toc').count(),1,'right TOC');
    await page.screenshot({path:out+'/docs-'+width+'.png',fullPage:true});
    await page.locator('.ws-doc-nav').getByRole('button',{name:'安装指南'}).click();
    assert.equal(new URL(page.url()).hash,'#/docs/P08/install');
    assert(await page.locator('.ws-guide-list>li').count()>0,'actual matching version guide');
    const prev=await page.locator('select#doc-project-select').inputValue();assert.equal(prev,'P08');
    const others=await page.locator('#doc-project-select option').evaluateAll(xs=>xs.map(x=>x.value).filter(x=>x&&x!=='P08'));
    assert(others.length>=1,'at least one other project has explicitly approved documents');
    await page.selectOption('#doc-project-select',others[0]);
    assert(new URL(page.url()).hash.startsWith('#/docs/'+encodeURIComponent(others[0])+'/'),'doc context switches to an actually available project');
    await page.getByRole('button',{name:'发行中心',exact:true}).first().click();
    assert.equal(await page.locator('.ws-release-row').count(),1,'P08 search filter persists across sections');
    await page.screenshot({path:out+'/releases-'+width+'.png',fullPage:true});
    await page.getByRole('button',{name:'清空筛选'}).click();
    assert((await page.locator('.ws-release-row').count())>=9,'release center lists only actually indexed issuances');
    await page.getByRole('searchbox',{name:'全局搜索项目、编号及功能'}).fill('P07-M02');
    // Release-center filtered project row -> download panel -> copy verified CLI.
    await page.locator('.ws-release-row>button').first().click();
    await page.getByRole('button',{name:'下载',exact:true}).last().click();
    assert(await page.locator('.ws-copy-box code').textContent() .then(x=>x.includes('bash <(curl')));
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'last page overflow');
    assert.equal(errors.length,0,'no runtime page errors: '+errors.join('; '));
    console.log('W01_UX_OWNER_TASK=PASS;width='+width+';resources=28;D01=real;doc=three-column;download=ssh;filter=retained;errors=0');
    tested++;
   }catch(e){console.error('W01_UX_OWNER_TASK=FAIL;width='+width+';detail='+e.message);failures.push({width,error:e.message.slice(0,350),pageErrors:errors});try{await page.screenshot({path:out+'/failure-'+width+'.png',fullPage:true})}catch{}}
   await context.close();
  }
 }finally{await browser.close()}
 console.log('W01_UX_BROWSER_RESULT='+JSON.stringify({passed:tested,total:3,failures}));
 if(failures.length)process.exitCode=1;
};run().catch(e=>{console.error(e);process.exitCode=1});
