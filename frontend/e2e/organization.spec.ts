import { expect, test, Page } from '@playwright/test';

async function register(page: Page) {
  const email = 'qa_team_' + Date.now() + '@example.com';
  await page.goto('/auth?mode=register');
  await page.getByLabel('Full Name').fill('QA Operator');
  await page.getByLabel('Email Address').fill(email);
  await page.getByLabel('Password').fill('short');
  await page.getByRole('button', {name: 'Create Workspace Account'}).click();
  await expect(page.getByText('Password must be at least 8 characters')).toBeVisible();
  await page.getByLabel('Password').fill('QaAccess123!');
  await page.getByRole('button', {name: 'Create Workspace Account'}).click();
  await expect(page.getByRole('link', {name:'Open monitoring'})).toBeVisible();
  return email;
}

test('create and switch organizations, inspect trial, log in again and navigate at smaller widths', async ({ page }) => {
  const email = await register(page);
  await page.getByRole('link', {name:'Workspaces & team'}).click();
  await page.getByLabel('Organization', {exact:true}).fill('Lab');
  await page.getByRole('button', {name:'Create organization'}).click();
  await expect(page.locator('#active-workspace option:checked')).toHaveText('Lab / Main');
  await page.getByRole('link', {name:'Workspaces & team'}).click();
  await page.getByLabel('Workspace', {exact:true}).last().fill('QA');
  await page.getByRole('button', {name:'Create workspace'}).click();
  await expect(page.locator('#active-workspace option:checked')).toHaveText('Lab / QA');
  await page.locator('#active-workspace').selectOption({label:'Personal / Main'});
  await page.waitForLoadState('networkidle');
  await page.getByRole('button', {name:'Sign out'}).click();
  await expect(page).toHaveURL(/\/auth/);
  await page.getByLabel('Email Address').fill(email);
  await page.getByLabel('Password').fill('QaAccess123!');
  await page.locator('form').getByRole('button', {name:'Sign In'}).click();
  await expect(page.getByRole('link', {name:'Open monitoring'})).toBeVisible();
  for (const width of [768, 375]) {
    await page.setViewportSize({width, height: 820});
    const menu = page.getByRole('button', {name: 'Open menu'});
    await menu.focus();
    await page.keyboard.press('Enter');
    await expect(menu).toHaveAttribute('aria-expanded', 'true');
    await expect(page.getByRole('button', {name:'Close sidebar'})).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(menu).toBeFocused();
    await expect(menu).toHaveAttribute('aria-expanded', 'false');
    for (const [link, content] of [
      ['Usage & subscription', 'Trial provisioned'],
      ['Monitoring & incidents', 'No scans scheduled'],
      ['Workspaces & team', 'Recent activity'],
      ['Dashboard', 'Upload your first structured dataset'],
    ]) {
      await page.getByRole('button', {name:'Open menu'}).click();
      await page.getByRole('link', {name:link, exact:true}).click();
      await expect(page.getByText(content, {exact:false}).first()).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth), link + ' at ' + width).toBeLessThanOrEqual(width);
    }
  }
});

test('a read-only connection measures a table and enforces the trial cap', async ({ page, baseURL }) => {
  page.setDefaultTimeout(12000);
  const file = process.env.DD_FILE_DEMO === '1';
  const relation = file ? 'import' : 'orders';
  test.skip(!file && !process.env.DD_DEMO_PASSWORD, 'Requires the isolated orders-demo fixture and the monitor worker.');
  expect(['127.0.0.1','localhost']).toContain(new URL(baseURL!).hostname);
  await register(page);
  await page.getByRole('link', {name:'Open monitoring'}).click();
  await page.getByLabel('Approved endpoint').selectOption('orders-demo');
  await page.getByLabel('Connection name').fill('Demo');
  if (!file) await page.getByLabel('Reader password').fill(process.env.DD_DEMO_PASSWORD!);
  await page.getByRole('button', {name:'Test & connect'}).click();
  await expect(page.getByText('Monitor Demo', {exact:true})).toBeVisible();
  await page.getByRole('combobox', {name:'Table', exact:true}).selectOption(relation);
  await page.getByText('Validation rules (0)').click();
  await page.getByLabel('Rule name').fill('Minimum order');
  await page.getByRole('combobox', {name:'Check', exact:true}).selectOption('min');
  await page.getByRole('combobox', {name:'Column', exact:true}).selectOption('amount');
  await page.getByLabel('Limit', {exact:true}).fill('20');
  await page.getByLabel('Severity').selectOption('critical');
  await page.getByRole('button', {name:'Add rule'}).click();
  const exportedRules = page.waitForEvent('download');
  await page.getByRole('button', {name: 'Export rules'}).click();
  const rulesFile = await exportedRules;
  expect(rulesFile.suggestedFilename()).toBe('rules.json');
  await page.getByRole('button', {name: 'Duplicate', exact: true}).click();
  await page.getByRole('button', {name: 'Add key template'}).click();
  await expect(page.getByText('Validation rules (4)')).toBeVisible();
  await page.getByRole('button', {name: 'Disable all'}).click();
  await expect(page.getByText(/· inactive/)).toHaveCount(4);
  await page.getByRole('button', {name: 'Activate all'}).click();
  await expect(page.getByText(/· inactive/)).toHaveCount(0);
  await page.getByLabel('Import JSON').setInputFiles((await rulesFile.path())!);
  await expect(page.getByText('Validation rules (1)')).toBeVisible();
  await page.getByLabel('Frequency').selectOption('60');
  await page.getByRole('button', {name:'Start monitoring'}).click();
  await expect(page.getByText('Demo / ' + relation)).toBeVisible();
  await expect(page.getByText('Open incident · Data Autopsy')).toBeVisible({ timeout:35000 });
  await expect(page.getByText('100 rows', {exact:true})).toBeVisible();
  const investigation = page.waitForEvent('download');
  await page.getByRole('button', {name:'Download investigation'}).click();
  expect((await investigation).suggestedFilename()).toMatch(/^data-autopsy-.*\.json$/);
  await page.getByRole('button', {name:'Acknowledge'}).click();
  await page.getByRole('button', {name:'Scan now'}).click();
  await expect(page.getByText('Compare snapshots')).toBeVisible({timeout:35000});
  await page.getByText('Compare snapshots').click();
  await page.getByRole('button', {name:'Compare scans'}).click();
  await expect(page.getByText(/Same rules/)).toBeVisible();
  await expect(page.getByText('Acknowledged · Data Autopsy')).toBeVisible();
  await page.getByLabel('Connection name').fill('Beyond trial');
  if (!file) await page.getByLabel('Reader password').fill(process.env.DD_DEMO_PASSWORD!);
  await page.getByRole('button', {name:'Test & connect'}).click();
  await expect(page.getByRole('main').getByRole('alert')).toContainText('usage limit');
  await page.getByRole('button', {name:'Pause', exact:true}).click();
  await expect(page.getByRole('button', {name:'Resume'})).toBeVisible();
  await page.goto('/dashboard');
  await expect(page.getByText('1 open incident', {exact:true})).toBeVisible();
  await expect(page.getByText(/1 critical · 0 awaiting review/)).toBeVisible();
  await page.getByRole('link',{name:'Notifications',exact:true}).click();
  await expect(page.getByText('Critical incident on ' + relation)).toBeVisible();
  await page.getByRole('button',{name:'Mark all read'}).click();
  await expect(page.getByText('0 unread')).toBeVisible();
  await page.getByLabel('Weekly health report').check();
  await page.getByRole('button',{name:'Save preferences'}).click();
  await expect(page.getByText('Preferences saved.')).toBeVisible();
  await page.getByRole('link',{name:'Data Time Machine'}).click();
  await page.setViewportSize({width:375,height:820});
  await page.getByRole('button',{name:'Check forecast'}).click();
  await expect(page.getByText(/Need 24 consecutive scans/)).toBeVisible();
  await page.getByLabel('Earlier',{exact:true}).last().check();
  await page.getByLabel('Later',{exact:true}).first().check();
  await page.getByRole('button',{name:'Compare selected'}).click();
  await expect(page.getByText('Snapshot comparison',{exact:true})).toBeVisible();
  const exported = page.waitForEvent('download');
  await page.getByRole('button',{name:'Export JSON'}).click();
  expect((await exported).suggestedFilename()).toBe('monitor-comparison.json');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
});

test('chronological evaluation saves the split and account deletion stays reversible', async ({ page }) => {
  await register(page);
  await page.goto('/upload');
  const csv = ['when,x,price', ...Array.from({length:120}, (_, i) =>
    [new Date(Date.UTC(2025, 0, i + 1)).toISOString().slice(0,10), i, i * 3].join(','))].join('\n');
  await page.locator('input[type=file]').setInputFiles({name:'time.csv', mimeType:'text/csv', buffer:Buffer.from(csv)});
  await page.locator('#ds-target').fill('price');
  await page.getByRole('button', {name:/Ingest & Profile Dataset/}).click();
  await expect(page.getByText(/Dataset ingested cleanly/i)).toBeVisible();
  await page.goto('/diagnostics');
  await page.getByLabel('Task Type').selectOption('regression');
  await page.getByLabel('Evaluation split').selectOption('time');
  await expect(page.getByRole('button', {name:'Train & Diagnose Models'})).toBeDisabled();
  await page.getByLabel('Timestamp column').selectOption('when');
  await page.getByRole('button', {name:'Ridge'}).click();
  await page.getByRole('button', {name:'Train & Diagnose Models'}).click();
  await expect(page.getByText(/Split time when/)).toBeVisible({timeout:45000});
  await page.goto('/settings');
  await page.getByText('Request account deletion').click();
  for (const action of ['Submit for review', 'Withdraw request']) {
    await page.getByLabel('Current password').fill('QaAccess123!');
    page.once('dialog', dialog => dialog.accept());
    await page.getByRole('button', {name:action}).click();
    await expect(page.getByText(action === 'Withdraw request' ? 'Request withdrawn.' : 'Request recorded for review.')).toBeVisible();
  }
});

test('synthetic demo computes diagnostics and recovery at phone width', async ({page})=>{
  await page.setViewportSize({width:375,height:812});
  await page.goto('/demo');
  await expect(page.getByText('Healthy import',{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Simulate import fault'}).click();
  await expect(page.getByText('48 missing customer IDs')).toBeVisible();
  await expect(page.getByText('8 repeated orders')).toBeVisible();
  await page.getByRole('button',{name:'Inspect corrected import'}).click();
  await expect(page.getByText('Incident resolved',{exact:true})).toBeVisible();
  const pdf=page.waitForEvent('download');
  await page.getByRole('button',{name:'Download investigation PDF'}).click();
  expect((await pdf).suggestedFilename()).toBe('synthetic-order-investigation.pdf');
  await page.getByRole('button',{name:'Reset demo'}).click();
  await expect(page.getByRole('button',{name:'Simulate import fault'})).toBeVisible();
  await page.getByRole('button',{name:'Explore delivery ML'}).click();
  await expect(page.getByText('Distance present · 45 failures')).toBeVisible();
  await page.getByRole('button',{name:'Inspect corrected import'}).click();
  await expect(page.getByText('Distance present · 0 failures')).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
});

test('trial owner can revisit setup, invite a viewer, and withdraw an annual request', async ({page,browser,baseURL})=>{
  const guest = await browser.newPage({baseURL});
  try {
    const email = await register(guest);
    await register(page);
    await page.getByRole('button',{name:'Skip checklist'}).click();
    await page.reload();
    await page.getByRole('button',{name:/Show setup checklist/}).click();
    await expect(page.getByRole('heading',{name:/Workspace setup/})).toBeVisible();
    await page.goto('/team');
    await page.getByLabel('Teammate email').fill(email);
    await page.getByLabel('Invitation role').selectOption('viewer');
    await page.getByRole('button',{name:'Generate invitation'}).click();
    const code = await page.getByRole('status').locator('code').innerText();
    await guest.goto('/team');
    await guest.getByLabel('Invitation code').fill(code);
    await guest.getByRole('button',{name:'Join workspace'}).click();
    await expect(guest).toHaveURL(/dashboard/);
    await guest.goto('/team');
    await expect(guest.getByText('viewer',{exact:true}).first()).toBeVisible();
    await expect(guest.getByRole('button',{name:'Generate invitation'})).toHaveCount(0);
    await page.reload();
    const role=page.getByRole('combobox',{name:/Change role for/});
    page.once('dialog',dialog=>dialog.accept());
    await role.selectOption('analyst');
    await expect(role).toHaveValue('analyst');
    await guest.reload();
    await expect(guest.getByText('analyst',{exact:true}).first()).toBeVisible();
    await page.goto('/subscription');
    await page.getByRole('combobox',{name:'Plan',exact:true}).selectOption('business');
    await page.getByRole('combobox',{name:'Term',exact:true}).selectOption('annual');
    await page.getByRole('button',{name:'Submit request'}).click();
    await expect(page.getByText(/Pending · business · annual/)).toBeVisible();
    await page.getByRole('button',{name:'Withdraw plan request'}).click();
    await expect(page.getByRole('button',{name:'Submit request'})).toBeVisible();
  } finally {await guest.close()}
});
