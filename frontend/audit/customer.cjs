// Run only with a disposable local development stack and synthetic orders-demo fixture.
const { chromium, expect } = require('@playwright/test');
const fs = require('node:fs');
const path = require('node:path');
const phase=process.argv[2];
if (!['before','after','release'].includes(phase) || process.env.DD_DISPOSABLE_AUDIT !== '1') throw Error('Use the isolated audit stack.');
const out=path.resolve(__dirname,'../../docs/audit-screenshots',phase);
fs.mkdirSync(out,{recursive:true});
const sizes=[[1440,900],[360,800],[1920,1080],[1366,768],[1024,768],[768,1024],[390,844]];
const evidence={pages:{},failures:[],downloads:[],requests:{}};
let current='landing';
function save(){fs.writeFileSync(path.join(out,'observations.json'),JSON.stringify(evidence,null,2));}
async function run(){
 const browser=await chromium.launch({channel:'chrome'});
 const page=await browser.newPage({baseURL:'http://localhost:13274',viewport:{width:1440,height:900},reducedMotion:'reduce'});
 page.setDefaultTimeout(30000);
 const button=name=>page.getByRole('button',{name,exact:typeof name==='string'});
 const click=async name=>button(name).first().click();
 const seen=async label=>page.getByText(label).first().waitFor({state:'visible',timeout:90000});
 const visit=async route=>{current=route;await page.goto('/'+route);await page.waitForLoadState('networkidle')};
 page.on('pageerror',e=>evidence.failures.push([current,e.message.slice(0,150)]));
 page.on('response',r=>{
   const url=new URL(r.url());
   if(!url.pathname.startsWith('/api/')||r.request().method()==='OPTIONS')return;
   const key=current+' '+r.request().method()+' '+url.pathname.replace(/[a-f0-9-]{32,}/gi,'ID');
   evidence.requests[key]=(evidence.requests[key]||0)+1;
   if(r.status()>=400)evidence.failures.push([key,r.status()]);
 });
 async function capture(name){
  await page.waitForLoadState('networkidle');
  await page.evaluate(()=>document.fonts.ready);
  if(!await page.evaluate(()=>!!window.axe))await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
  const record=evidence.pages[name]={widths:{},controls:[],violations:[]};
  for(const [width,height] of (phase==='before'?sizes.slice(0,2):sizes)){
   await page.setViewportSize({width,height});
   await page.evaluate(async()=>{scrollTo(0,0);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))});
   if(name==='preview')await page.getByText(/Dry-Run Optimization Preview/i).first().evaluate(el=>el.scrollIntoView({block:'start'}));
   const folder=path.join(out,width+'x'+height);fs.mkdirSync(folder,{recursive:true});
   await page.screenshot({path:path.join(folder,name+'.jpg'),quality:78,animations:'disabled',timeout:45000});
   record.widths[width]=await page.evaluate(()=>document.documentElement.scrollWidth);
   if(record.widths[width]>width) console.log(name,width,await page.evaluate(()=>Array.from(document.querySelectorAll('main *')).filter(e=>e.getBoundingClientRect().right>innerWidth && !e.closest('.overflow-x-auto')).slice(0,3).map(e=>e.outerHTML.slice(0,95))));
   if(width===1440){
    record.controls=await page.evaluate(()=>Array.from(document.querySelectorAll('a,button,select,input,summary,textarea')).filter(e=>e.getClientRects().length).map(e=>[e.tagName,e.getAttribute('aria-label')||e.labels?.[0]?.innerText.slice(0,45)||e.innerText.trim().slice(0,55)||e.placeholder||'',e.getAttribute('href')||'']));
    record.violations=await page.evaluate(async()=> (await window.axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>[v.id,v.nodes.length,v.nodes.slice(0,5).map(n=>[n.target.join(' '),n.html.slice(0,135),n.failureSummary.slice(0,165)])]));
   }
  }
  await page.setViewportSize({width:1440,height:900});save();
  console.log(name, record.violations.map(v=>v[0]+':'+v[1]).join(','),record.widths[360]);
 }
 async function download(action){
  const [d]=await Promise.all([page.waitForEvent('download'),action()]);
  const size=fs.statSync(await d.path()).size;
  expect(size).toBeGreaterThan(0);evidence.downloads.push([current,path.extname(d.suggestedFilename()),size]);save();
 }
 try{
  await visit('');await capture('home');
  await visit('demo');await seen(/Scan quality|Data Time Machine/);await capture('demo');
  await click('Simulate import fault');await capture('incident');await click('Inspect corrected import');await capture('recovery');await download(()=>click('Download investigation PDF'));
  await click('Explore delivery ML');await seen(/Distance present/);await capture('delivery');
  await visit('auth');await capture('login');
  await visit('auth?mode=register');await capture('register');
  await page.getByLabel('Full Name').fill('Morgan Taylor');
  await page.getByLabel('Email Address').fill('pilot'+Date.now()+'@example.com');
  await page.getByLabel('Password').fill('PilotOnly-1234!');
  await click('Create Workspace Account');await seen(/Upload your first structured dataset/);
  await seen(/Workspace setup/);await capture('trial');
  await click('Skip checklist');await page.reload();await click(/Show setup checklist/);await seen(/Workspace setup/);
  await visit('upload');await capture('upload');
  await page.locator('input[type=file]').setInputFiles(path.resolve(__dirname,'../../sample_churn_dataset.csv'));
  await page.locator('#ds-target').fill('churn');await page.locator('#ds-sensitive').fill('gender_group');
  await click(/Ingest & Profile Dataset/);await seen(/Dataset ingested cleanly/i);
  await visit('explorer');await seen(/customer_age/);await capture('explorer');
  for(const format of ['CSV','XLSX']) await download(()=>click(format));
  await visit('health-report');await seen(/Transparent Health Score Formula/);
  await page.getByRole('combobox',{name:'Purpose',exact:true}).selectOption('classification');
  await click('Assess readiness');await seen(/Class support/);await capture('health');
  for(const [route,action,result] of [['imbalance',/Run Imbalance Analysis/,/Imbalance Ratio/],['fairness',/Run Fairness Audit/,/Fairlearn Model-Level/],['diagnostics',/Train & Diagnose Models/,/Trained Models Leaderboard/],['optimization',/Load Recommended/,/Smart Prescriptions/]]){
   await visit(route);
   if(route==='diagnostics'){await click('Logistic Regression');await click('Random Forest')}
   await click(action);await seen(result);await capture(route);
  }
  await click('Mark recommendations reviewed');await seen(/Reviewed on this device/);
  await click(/Preview Impact/);await seen(/Dry-Run Optimization Preview/);await capture('preview');
  await click(/Apply Optimization & Save Version/);await seen(/Original dataset remains preserved/);
  for(const route of ['comparison','assistant','executive','reports']){await visit(route);
   if(route==='reports'){
    for(const ext of ['pdf','xlsx','csv','json']){
     await page.locator('#rep-format').selectOption(ext);
     await Promise.all([page.waitForResponse(r=>r.request().method()==='POST'&&r.url().includes('report')),click(/Generate Report/)]);
     await page.waitForLoadState('networkidle');await seen(/Generated "DataDoctor AI/);
     await seen(new RegExp('Generated .+\\('+ext.toUpperCase()+','));
     await download(()=>click('Download'));
     expect(evidence.downloads.at(-1)[1]).toBe('.'+ext);
    }
   }
   if(route==='executive'){await page.getByLabel('Threshold').fill('1');await click('Measure metric');await seen(/Goal met|Below|threshold/i);await download(()=>click('Export report'))}
   await capture(route);
  }
  await visit('monitoring');await page.getByLabel('Approved endpoint').selectOption('orders-demo');
  await page.getByLabel('Connection name').fill('Order fulfilment');await click('Test & connect');
  await page.getByText('Validation rules (0)').click();await page.getByLabel('Rule name').fill('Minimum order');
  await page.getByRole('combobox',{name:'Check',exact:true}).selectOption('min');
  await page.getByRole('combobox',{name:'Column',exact:true}).selectOption('amount');
  await page.getByLabel('Limit',{exact:true}).fill('20');await page.getByLabel('Severity').selectOption('critical');
  await click('Add rule');await page.getByLabel('Frequency').selectOption('60');await click('Start monitoring');
  await seen(/Open incident/);await click('Scan now');await seen(/Compare snapshots/);
  await capture('monitoring');await download(()=>click('Download investigation'));
  for(const route of ['time-machine','notifications','team','subscription','settings','platform','dashboard']){
   await visit(route);
   if(route==='time-machine'){
    await page.getByLabel('Earlier',{exact:true}).last().check();await page.getByLabel('Later',{exact:true}).first().check();
    await click('Compare selected');await seen(/Snapshot comparison/);await download(()=>click('Export JSON'));
   }
   await capture(route);
  }
  await click('Dark theme');await capture('dark');
  if(process.env.DD_AUDIT_OPERATOR_PASSWORD){
    await click('Sign out');await page.waitForURL(/auth/);
    await page.getByLabel('Email Address').fill('operator-audit@example.com');
    await page.getByLabel('Password').fill(process.env.DD_AUDIT_OPERATOR_PASSWORD);
    await page.locator('form').getByRole('button',{name:'Sign In'}).click();
    await seen(/Open monitoring/);await click('Dark theme');
    await visit('platform');await seen(/Pending access requests/);await capture('operator');
  }
 }catch(e){console.error(current,e);await page.screenshot({path:path.join(out,'interruption.jpg')});process.exitCode=1}
 finally{save();await browser.close()}
}
run();
