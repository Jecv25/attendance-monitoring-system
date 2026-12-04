// Real Flutter browser verification. Never record login bodies, cookies, or .env values.
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const root = path.resolve(__dirname, '..');
process.env.PLAYWRIGHT_BROWSERS_PATH ||= path.join(root, '.tools', 'playwright');
let chromium, firefox;
try { ({chromium, firefox} = require('playwright')); }
catch { ({chromium, firefox} = require('../.tools/browser/node_modules/playwright')); }
const base = process.env.ATTENDANCE_TEST_URL || 'http://127.0.0.1:8000';
const caPath = process.env.ATTENDANCE_BROWSER_CA;
const origin = new URL(base);
if (!['localhost', '127.0.0.1'].includes(origin.hostname)) throw Error('Browser rehearsal requires a loopback test instance');
if (caPath && origin.protocol !== 'https:') throw Error('The project test CA requires an HTTPS test URL');
const env = process.env.ATTENDANCE_TEACHER_PASSWORD ? {} : Object.fromEntries(fs.readFileSync(path.join(root, '.env'), 'utf8').split(/\r?\n/).filter(x => x.includes('=') && !x.startsWith('#')).map(x => [x.slice(0,x.indexOf('=')),x.slice(x.indexOf('=')+1)]));
const teacherPassword = process.env.ATTENDANCE_TEACHER_PASSWORD || env.ATTENDANCE_TEACHER_PASSWORD || env.DEMO_TEACHER_PASSWORD;
const supervisorPassword = process.env.ATTENDANCE_SUPERVISOR_PASSWORD;
const folder = path.resolve(root, process.env.ATTENDANCE_BROWSER_OUTPUT || '.local/browser-evaluation');
fs.mkdirSync(folder, {recursive:true});
const results = [];
function cleanError(error) {
  return [teacherPassword, supervisorPassword].filter(Boolean).reduce((message, value) => message.split(value).join('[REDACTED]'), error.message);
}

async function browserChecks(browser, trustedCertificate, existingContext) {
  const context = existingContext || await browser.newContext({viewport:{width:1440,height:1000}, ignoreHTTPSErrors:false});
  const page = await context.newPage();
  page.setDefaultTimeout(18000);
  const errors=[];
  const label = value => page.getByLabel(value,{exact:false}).or(page.getByText(value,{exact:false})).first();
  page.on('pageerror', error=>errors.push(cleanError(error)));
  const shot = async name => { await page.screenshot({path:path.join(folder,name+'.png'),fullPage:true}); };
  async function navigate(name) {
    const menu = page.getByRole('button',{name:'Open navigation',exact:true});
    if (await menu.isVisible()) await menu.click();
    await page.getByRole('button',{name,exact:true}).click();
  }
  async function login(username, password) {
    await page.getByRole('textbox',{name:'Username'}).click();
    await page.getByRole('textbox',{name:'Username'}).pressSequentially(username,{delay:20});
    await page.getByRole('textbox',{name:'Password',exact:true}).click();
    await page.getByRole('textbox',{name:'Password',exact:true}).pressSequentially(password,{delay:20});
    await page.getByRole('button',{name:'Sign in',exact:true}).click();
    await label('Your attendance overview').waitFor();
  }
  try {
    const document = await page.goto(base,{waitUntil:'networkidle'});
    if (trustedCertificate) {
      const security = await document.securityDetails();
      if (!security?.protocol.startsWith('TLS') || security.issuer !== 'Attendance local test CA') throw Error('Expected the validated project TLS endpoint');
      results.push({scenario:'Flutter document served over trusted HTTPS',result:'Passed',tls:security.protocol,issuer:security.issuer});
    }
    await page.waitForSelector('flutter-view');
    if(await page.locator('flt-semantics-placeholder').count()) await page.locator('flt-semantics-placeholder').evaluate(el=>el.click());
    await page.getByRole('textbox',{name:'Username'}).waitFor();
    await shot('01-login-desktop');
    await page.getByRole('button',{name:'Sign in',exact:true}).click();
    await page.getByText('Enter your password',{exact:true}).waitFor();
    results.push({scenario:'client required-field validation',result:'Passed'});
    await login('teacher', teacherPassword);
    await label('Attendance at a glance').waitFor();
    await shot('02-dashboard-desktop');
    await navigate('Sessions');
    await label('Class attendance').click();
    await page.getByText('Mark all present',{exact:true}).click();
    if (supervisorPassword) {
      await label('Status · STU-001').click();
      await page.getByRole('menuitem',{name:'Absent',exact:true}).click();
    }
    await page.waitForTimeout(250);
    await page.mouse.move(1100,750);
    await page.mouse.wheel(0,1800);
    await page.waitForTimeout(500);
    const [saved] = await Promise.all([page.waitForResponse(r=>r.url().endsWith('/attendance') && r.request().method()==='PUT'),page.getByRole('button',{name:'Save attendance',exact:true}).click()]);
    if (saved.status()!==200) throw Error('Attendance save did not succeed');
    await label('Saved to the attendance record.').waitFor();
    await shot('03-attendance-saved');
    await page.getByRole('button',{name:'Finalize session',exact:true}).click();
    const [finalized] = await Promise.all([page.waitForResponse(r=>r.url().endsWith('/finalize') && r.request().method()==='POST'),page.getByRole('button',{name:'Confirm',exact:true}).click()]);
    if (finalized.status()!==200) throw Error('Attendance finalization did not succeed');
    await label('Finalized record. Corrections retain their reason and audit history.').waitFor();
    await shot('04-attendance-finalized');
    results.push({scenario:'teacher login → roster → save → finalize',result:'Passed',save_status:200,finalize_status:200});
    await navigate('Reports');
    await label('Attendance summary').waitFor();
    await shot('05-reports-desktop');
    await navigate('Audit history');
    await label('Session finalized').waitFor();
    await shot('06-audit-desktop');
    results.push({scenario:'persisted report and audit history',result:'Passed'});
    await page.route('**/api/dashboard',route=>route.abort('failed'));
    await navigate('Overview');
    await label('Cannot reach the service. Check your connection and retry.').waitFor();
    await shot('07-unavailable-service');
    await page.unroute('**/api/dashboard');
    await page.getByRole('button',{name:'Retry',exact:true}).click();
    await label('Attendance at a glance').waitFor();
    results.push({scenario:'unavailable service and retry recovery',result:'Passed'});
    for (const width of [768,390]) {
      await page.setViewportSize({width,height:1000});
      await page.waitForTimeout(500);
      await shot('08-dashboard-'+width);
      await navigate('Sessions');
      await label('Class attendance').waitFor();
      await shot('09-sessions-'+width);
      await navigate('Overview');
      results.push({scenario:'responsive browser width '+width,result:'Passed',scope:'visual capture; Flutter widget tests assert no layout exceptions'});
    }
    await page.keyboard.press('Tab');
    results.push({scenario:'keyboard focus',result:await page.evaluate(()=>document.activeElement!==document.body)?'Passed':'Review required'});
    const anonymous=await browser.newContext({ignoreHTTPSErrors:false});
    try {
      const guest=await anonymous.newPage();
      const unauthorized=await guest.goto(base+'/api/students');
      if(unauthorized.status()!==401) throw Error('Anonymous access was not rejected');
      results.push({scenario:'anonymous API access in browser',expected_status:401,actual_status:unauthorized.status(),result:'Passed'});
    } finally {await anonymous.close();}
    if (supervisorPassword) {
      await page.setViewportSize({width:1440,height:1000});
      await navigate('Interventions');
      await label('3 finalized absences · Threshold 3').waitFor();
      if (await page.getByRole('button',{name:'Acknowledge',exact:true}).count()) throw Error('Assigned teacher should have read-only access to an intervention');
      await shot('10-intervention-teacher');
      await page.getByRole('button',{name:'Sign out',exact:true}).click();
      await login('supervisor', supervisorPassword);
      await navigate('Interventions');
      const acknowledge = page.waitForResponse(r=>r.url().endsWith('/acknowledge') && r.request().method()==='POST');
      await page.getByRole('button',{name:'Acknowledge',exact:true}).click();
      if ((await acknowledge).status()!==200) throw Error('Supervisor could not acknowledge the intervention');
      await page.getByRole('button',{name:'Record follow-up',exact:true}).click();
      const message = 'Agreed to review attendance progress next week.';
      const note = page.getByRole('textbox',{name:'Follow-up note (avoid personal information)'});
      await note.click();
      await note.pressSequentially(message, {delay:10});
      const [follow] = await Promise.all([
        page.waitForResponse(r=>r.url().endsWith('/follow-up') && r.request().method()==='POST'),
        page.getByRole('button',{name:'Save',exact:true}).click(),
      ]);
      if (follow.status()!==200) throw Error('Supervisor could not save the follow-up');
      await label('Follow-up note: '+message).waitFor();
      await shot('11-intervention-follow-up');
      results.push({scenario:'third finalized absence opens one intervention; teacher reads and supervisor acknowledges and follows up',result:'Passed'});
    }
    if(errors.length) throw Error('Browser reported application errors');
    fs.writeFileSync(path.join(folder,'results.json'),JSON.stringify({executed_at_utc:new Date().toISOString(),browser:browser.version(),browser_type:browser.browserType().name(),base_url:base,certificate_validation:true,project_ca_trusted:trustedCertificate,command:'node scripts/browser.cjs',dataset:'Fictional seeded class and 12 learners',results,page_errors:errors},null,2)+'\n');
    console.log(JSON.stringify({browser_checks:results.length,result:'Passed'}));
  } catch(error) {
    await shot('failure');
    const semantics=await page.locator('flt-semantics').evaluateAll(elements=>elements.map(el=>({role:el.getAttribute('role'),label:el.getAttribute('aria-label')})).filter(el=>el.role||el.label));
    fs.writeFileSync(path.join(folder,'failure-semantics.json'),JSON.stringify(semantics,null,2));
    const safeError=cleanError(error);
    fs.writeFileSync(path.join(folder,'failure.json'),JSON.stringify({executed_at_utc:new Date().toISOString(),results,error:safeError,page_errors:errors},null,2));
    throw Error(safeError);
  } finally {await context.close();}
}

async function main() {
  if (!caPath) {
    const candidates = [process.env.ATTENDANCE_BROWSER, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean);
    const executablePath = candidates.find(x=>fs.existsSync(x));
    const browser = await chromium.launch({headless:true, ...(executablePath ? {executablePath} : {})});
    try {await browserChecks(browser, false);} finally {await browser.close();}
    return;
  }

  // Preload the local CA into a new test profile. Browser validation stays enabled.
  const executable = fs.realpathSync(firefox.executablePath());
  const install = fs.realpathSync(path.join(root, '.tools', 'playwright'));
  const relative = path.relative(install, executable);
  if (relative.startsWith('..') || path.isAbsolute(relative)) throw Error('Install Firefox under the project .tools/playwright directory');
  const local = fs.realpathSync(path.join(root, '.local'));
  const ca = fs.realpathSync(caPath);
  const caRelative = path.relative(local, ca);
  if (caRelative.startsWith('..') || path.isAbsolute(caRelative)) throw Error('Keep the generated test CA under the project .local directory');
  const untrusted = await firefox.launch({headless:true});
  try {
    const context = await untrusted.newContext({ignoreHTTPSErrors:false});
    const page = await context.newPage();
    let rejection;
    try {await page.goto(base + '/api/health/live');} catch (error) {rejection = error;}
    if (!rejection || !/SEC_ERROR_UNKNOWN_ISSUER|MOZILLA_PKIX_ERROR_SELF_SIGNED_CERT|NS_ERROR_UNKNOWN_ISSUER/.test(rejection.message)) {
      throw Error('Expected the isolated Firefox to reject the untrusted issuer');
    }
    results.push({scenario:'Firefox rejects untrusted test CA',result:'Passed'});
  } finally {await untrusted.close();}

  const profile = path.join(path.dirname(ca), 'firefox-profile');
  const python = process.env.ATTENDANCE_TEST_PYTHON || path.join(root, '.tools', 'python', 'python.exe');
  execFileSync(python, ['-m', 'scripts.firefox_trust', executable, ca, profile], {cwd:root,stdio:'inherit'});
  const trusted = await firefox.launchPersistentContext(profile, {
    headless:true,
    viewport:{width:1440,height:1000},
    ignoreHTTPSErrors:false,
    firefoxUserPrefs:{'security.enterprise_roots.enabled':false},
  });
  try {
    await browserChecks(trusted.browser(), true, trusted);
  } finally {await trusted.close();}
}
main().catch(error=>{
  const message = cleanError(error);
  const report = path.join(folder, 'failure.json');
  if (!fs.existsSync(report)) {
    fs.writeFileSync(report, JSON.stringify({executed_at_utc:new Date().toISOString(),results,error:message},null,2)+'\n');
  }
  console.error(message);
  process.exitCode=1;
});
