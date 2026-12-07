'use strict';
// W01 PR16 targeted commercial-UX verification: new typography, navigation, coverage.
// Never reads private source or requires logins; operates against the approved projected site.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {chromium}=require('playwright');
const base='http://127.0.0.1:4173/';
const out=process.env.W01_VISUAL_DIR;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const browserTest=async()=>{
 const browser=await chromium.launch({headless:true});
 const metrics=[];let checkedProjects=0;
 try{
  for(const width of [1440,768,390]){
   const context=await browser.newContext({viewport:{width,height:900},deviceScaleFactor:1});
   const page=await context.newPage();
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   try{
    await page.goto(base,{waitUntil:'domcontentloaded'});
    await page.getByRole('heading',{name:'项目总览'}).waitFor({timeout:25000});
    await page.locator('.ws-project-row').first().waitFor();
    const listMetrics=await page.evaluate(()=>{
     const el=(s)=>document.querySelector(s),sz=(s)=>{const x=el(s);return x?parseFloat(getComputedStyle(x).fontSize):null};
     const css=getComputedStyle(document.documentElement);
     return {width:innerWidth,scrollWidth:document.documentElement.scrollWidth,items:document.querySelectorAll('.ws-project-row').length,body:parseFloat(getComputedStyle(document.body).fontSize),nav:sz('.ws-primary button'),text:sz('.ws-page-heading p'),controlHeight:parseFloat(getComputedStyle(el('.ws-primary button')).minHeight),tokenBody:css.getPropertyValue('--vf-type-body').trim(),tokenNav:css.getPropertyValue('--vf-type-nav').trim()};
    });
    assert.equal(listMetrics.items,30,'GOV 25 real repos + P07 five independently versioned CLI modules');
    assert(listMetrics.body>=16 && listMetrics.text>=16 && listMetrics.nav>=15,'D01 16/15px computed typography');
    assert(listMetrics.controlHeight>=40,'D01 standard 40px primary control');
    assert(listMetrics.scrollWidth<=width+1,'overview horizontal overflow');
    assert.equal(listMetrics.tokenBody,'1rem','actual D01 semantic body token present');
    await page.screenshot({path:out+'/overview-'+width+'.png',fullPage:true});
    const search=page.getByRole('searchbox',{name:'全局搜索项目、编号及功能'});
    await search.fill('A03');
    assert.equal(await page.locator('.ws-project-row').count(),1);
    await page.locator('.ws-project-main').first().click();
    await page.getByRole('heading',{name:'VF Cloud'}).waitFor();
    assert.equal(new URL(page.url()).hash,'#/projects/A03/overview');
    assert.equal(await page.locator('.ws-tabs [role="tab"]').count()>0,true);
    assert.equal(await page.locator('.ws-sidebar [role="tab"]').count(),0,'duplicate sidebar tabs removed');
    assert(await page.locator('.ws-return-button').count()>0,'prominent context return button');
    assert(await page.locator('a[href="https://github.com/llhzx2018/app-cloud"]').count()>0);
    const bodyFont=await page.locator('.ws-lead').first().evaluate(e=>parseFloat(getComputedStyle(e).fontSize));
    assert(bodyFont>=16,'product substantive intro 16px');
    await page.screenshot({path:out+'/A03-detail-'+width+'.png',fullPage:true});
    await page.locator('.ws-return-button').first().click();
    assert.equal(await search.inputValue(),'A03','search preserved after returning');
    assert.equal(await page.locator('.ws-project-row').count(),1,'filtered list restored');
    await search.fill('D02');
    await page.locator('.ws-project-main').first().click();
    assert(await page.locator('.ws-project-header').innerText().then(t=>t.includes('建设中')),'new Dev project clearly in development');
    assert.equal(await page.locator('.ws-tabs [role="tab"]').count(),1,'unbuilt repo cannot show empty feature/docs/download tabs');
    await page.locator('.ws-return-button').first().click();
    await search.fill('D03');
    await page.locator('.ws-project-main').first().click();
    assert(await page.locator('.ws-project-header').innerText().then(t=>t.includes('建设中')));
    assert.equal(await page.locator('.ws-tabs [role="tab"]').count(),1);
    await page.getByRole('button',{name:'文档中心',exact:true}).first().click();
    await page.getByRole('heading',{name:'文档中心'}).waitFor();
    // Global search is intentionally retained across centers. Clear the prior
    // D03 project term before asserting the unfiltered knowledge index.
    await search.fill('');
    assert(await page.locator('.ws-doc-index-item').count()>=17,'real customer-reading index');
    await search.fill('D01');
    assert.equal(await page.locator('.ws-doc-index-item').count(),1,'knowledge center scoped search');
    await page.locator('.ws-doc-index-item [data-action="open-doc"]').first().click();
    await page.locator('.ws-doc-article').waitFor();
    const articleFont=await page.locator('.ws-doc-article .ws-prose p').first().evaluate(e=>parseFloat(getComputedStyle(e).fontSize));
    assert(articleFont>=16,'customer knowledge content 16px');
    assert(await page.locator('.ws-doc-toc .ws-toc-link').count()>=3,'in-page table of contents');
    assert(await page.locator('.ws-doc-left .ws-doc-nav-item').count()>=3,'continuous on-site document navigation');
    assert(await page.locator('.ws-return-button').count()>0,'document return entry');
    const docWidth=await page.evaluate(()=>document.documentElement.scrollWidth);
    assert(docWidth<=width+1,'document horizontal overflow');
    metrics.push({width,...listMetrics,productIntroFont:bodyFont,articleFont,docScrollWidth:docWidth,pageErrors:errors});
    assert.deepEqual(errors,[],'no browser errors');
    await context.close();
   }catch(e){await page.screenshot({path:out+'/FAILED-'+width+'.png',fullPage:true}).catch(()=>{});throw e;}
  }
  // Portfolio-wide direct route review only at desktop; no re-running legacy screenshot matrix.
  const context=await browser.newContext({viewport:{width:1440,height:900}}),page=await context.newPage();
  try{
   await page.goto(base,{waitUntil:'domcontentloaded'});await page.getByRole('heading',{name:'项目总览'}).waitFor();
   const list=await page.locator('.ws-project-row').evaluateAll(rows=>rows.map(n=>n.getAttribute('data-item')));
   assert.equal(new Set(list).size,30,'30 unique project/module identities');
   for(const ident of list){
    await page.goto(base+'#/projects/'+encodeURIComponent(ident)+'/overview',{waitUntil:'domcontentloaded'});
    await page.locator('.ws-project-header h1').waitFor({timeout:15000});
    const tabs=await page.locator('.ws-tabs [role="tab"]').count();
    assert(tabs>=1 && tabs<=5,'contextual tabs for '+ident);
    assert.equal(await page.locator('.ws-sidebar [role="tab"]').count(),0,'no duplicate left-nav');
    checkedProjects++;
   }
  }finally{await context.close();}
  console.log('W01_PR16_CUSTOMER_UX_PROOF=PASS;'+JSON.stringify({computedStyles:metrics,projectsWithRealDetailRoutes:checkedProjects}));
 }finally{await browser.close();}
};
browserTest().catch(e=>{console.error('W01_PR16_CUSTOMER_UX_PROOF=FAIL:',e.stack);process.exitCode=1});