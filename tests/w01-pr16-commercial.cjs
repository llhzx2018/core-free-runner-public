'use strict';
// Exact-source W01 PR #16: user journeys, not screenshot counts or trivial route existence.
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const path=require('node:path');
const base='http://127.0.0.1:4173/';
const out=process.env.W01_VISUAL_DIR;
const ready=async (page,selector)=>{await page.locator(selector).first().waitFor({timeout:20000})};
(async()=>{
 const browser=await chromium.launch({headless:true});const results=[];
 try{
  for(const width of [1440,768,390]){
   const context=await browser.newContext({viewport:{width,height:900},deviceScaleFactor:1});const page=await context.newPage();
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   const geometry=async stage=>{
    const m=await page.evaluate(()=>{
      const root=document.documentElement;
      return {width:innerWidth,scroll:root.scrollWidth,body:parseFloat(getComputedStyle(document.body).fontSize),nav:parseFloat(getComputedStyle(document.querySelector('.ws-primary button')).fontSize),control:parseFloat(getComputedStyle(document.querySelector('.ws-primary button')).minHeight)};
    });
    assert(m.scroll<=width+1,`${stage} ${width}px horizontal overflow ${JSON.stringify(m)}`);
    assert.equal(m.body,16,`${stage} D01 16px body`);assert.equal(m.nav,15,`${stage} D01 15px navigation`);
    assert(m.control>=40,`${stage} D01 40px navigation control`);return m;
   };
   try{
    await page.goto(base+'#/projects',{waitUntil:'domcontentloaded'});
    await ready(page,'.ws-project-row');
    assert.equal(await page.locator('.ws-project-row').count(),30,'25 GOV real repos and 5 independent modules');
    assert.equal(await page.locator('.ws-stats').count(),0,'no KPI intermediate area');
    await geometry('projects');
    const search=page.locator('#global-search');await search.fill('A03');
    assert.equal(await page.locator('.ws-project-row').count(),1,'search should produce one real product');
    await page.locator('.ws-project-main').first().click();await ready(page,'.ws-workspace-heading');
    assert.match(await page.locator('.ws-workspace-heading h1').innerText(),/VF Cloud/);
    assert.equal(await page.locator('.ws-sidebar-return').count(),1,'one back to all projects');
    assert.equal(await page.locator('.ws-breadcrumb').count(),0,'no breadcrumb loops');
    assert.equal(await page.locator('.ws-current-project').count(),0,'no duplicate identity card');
    assert.equal(await page.locator('#workspace-project-select').count(),1,'one project chooser');
    assert.equal(await page.locator('.ws-tabs [role="tab"]').count(),5,'single five-item project section strip');
    assert.equal(await page.locator('.ws-sidebar [role="tab"]').count(),0,'no duplicate nav tabs in sidebar');
    await geometry('project overview');
    await page.screenshot({path:path.join(out,`continuous-overview-${width}.png`),fullPage:true});
    await page.locator('.ws-workspace-heading').evaluate(n=>window.__sameProjectHeading=n);
    await page.getByRole('tab',{name:'功能'}).click();
    assert(await page.locator('.ws-workspace-heading').evaluate(n=>n===window.__sameProjectHeading),'tab must swap panel in place without recreating shell');
    await ready(page,'.ws-feature-content');
    assert((await page.locator('.ws-module-preview,.ws-feature-group,.module-row').count())>=3,'product functions retained');
    await page.getByRole('tab',{name:'文档'}).click();await ready(page,'.ws-doc-article');
    assert.equal(new URL(page.url()).hash,'#/projects/A03/docs','enter document within original project center');
    const docLinks=page.locator('.ws-doc-nav [data-action="open-doc"]');
    assert((await docLinks.count())>=2,'left shared project documents');
    if(width>780){await docLinks.last().click()}
    else{const selector=page.locator('#workspace-doc-select');await selector.selectOption({index:1})}
    assert.match(new URL(page.url()).hash,/^#\/projects\/A03\/docs\//,'stay in project reading context');
    const docFont=await page.locator('.ws-doc-article .ws-prose p').first().evaluate(n=>parseFloat(getComputedStyle(n).fontSize));
    assert.equal(docFont,16,'real document body 16px');
    await geometry('project document');
    await page.screenshot({path:path.join(out,`continuous-reading-${width}.png`),fullPage:true});
    await page.locator('#workspace-project-select').selectOption('P11');
    await ready(page,'.ws-workspace-heading');
    assert.match(new URL(page.url()).hash,/^#\/projects\/P11\/docs/,'switch software without central index');
    await page.locator('.ws-sidebar-return').click();await ready(page,'.ws-project-row');
    assert.equal(await search.inputValue(),'A03','return restores the exact search');
    assert.equal(await page.locator('.ws-project-row').count(),1,'return restores filtered list');
    await page.locator('[data-primary="docs"]').click();await ready(page,'.ws-doc-article');
    assert.equal(await page.locator('.ws-doc-index-item').count(),0,'no card gateway to documents');
    assert.equal(await page.locator('#workspace-project-select').count(),1,'document center already has project switcher');
    assert(await page.locator('.ws-doc-article .ws-prose').count(),'document center opens reader directly');
    await geometry('doc center');
    await page.locator('[data-primary="releases"]').click();await ready(page,'.ws-release-item');
    assert((await page.locator('.ws-release-item').count())>=10,'released software list');
    assert.equal(await page.locator('.ws-release-row').count(),0,'no old jump-list row');
    const routeBefore=page.url;
    await page.locator('.ws-release-item[data-release="P04"]>summary').click();
    await ready(page,'.ws-release-item[open] .ws-release-version');
    await page.locator('.ws-release-item[open] .ws-release-version>summary').first().click();
    assert.equal(routeBefore,page.url,'release detail stays inside current center');
    assert((await page.locator('.ws-release-item[open] .ws-release-version[open] a[href^="https://github.com/"]').count())>=1,'real approved download is visible in place');
    await geometry('releases');
    await page.screenshot({path:path.join(out,`continuous-releases-${width}.png`),fullPage:true});
    assert.deepEqual(errors,[],`browser errors ${width}px`);
    results.push({width,paths:['find software','switch software','understand features','read documents in context','return filtered list','read documents directly','expand release and download in place'],docFont,styles:await geometry('final'),errors});
   }catch(e){await page.screenshot({path:path.join(out,`FAILED-${width}.png`),fullPage:true}).catch(()=>{});throw e}
   finally{await context.close()}
  }
  console.log('W01_CONTINUOUS_CUSTOMER_JOURNEYS=PASS;'+JSON.stringify(results));
 }finally{await browser.close()}
})().catch(e=>{console.error('W01_CONTINUOUS_CUSTOMER_JOURNEYS=FAIL:',e.stack);process.exitCode=1});