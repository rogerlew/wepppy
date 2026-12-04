import { test, expect } from '@playwright/test';

// Use a completed Palouse parent containing the verified wheat–lentil 45/90 pair.
const url = process.env.AGRICULTURE_REPORT_URL;
test.skip(!url, 'Set AGRICULTURE_REPORT_URL to a qualified Palouse comparison report.');

test('compare two wheat treatments and retain the economic assumptions in print', async ({ page }) => {
  test.setTimeout(240_000);
  const writes = [];
  page.on('request', request => {
    if (request.method() === 'POST' && request.url().includes('agriculture_report_price')) writes.push(request.url());
  });
  await page.goto(url);
  const report = page.locator('#ag-report');
  await report.locator('summary').filter({hasText: 'Scenarios to compare'}).click();
  const form = report.locator('#ag-target-form');
  const pair = ['agriculture_221', 'agriculture_222'];
  for (const checkbox of await form.getByRole('checkbox').all()) {
    await checkbox.setChecked(pair.includes(await checkbox.inputValue()));
  }
  await form.getByRole('button', {name: 'Apply selection'}).click();
  const reference = report.getByLabel('Reference scenario');
  await expect(reference.locator('option')).toHaveCount(2, {timeout: 120_000});
  const selectedUrl = new URL(page.url());
  expect(selectedUrl.searchParams.getAll('omni_scenario').sort()).toEqual(pair);
  await reference.selectOption(pair[0]);
  await report.getByLabel('Wheat price (optional)').fill('7');
  const threshold = report.locator('#ag-break-even-results');
  const description = await threshold.innerText();
  expect(description).toMatch(/Reference N needs [\d,.]+ bu\/treated acre more winter wheat/i);
  await reference.selectOption(pair[1]);
  await expect(threshold).toHaveText(description);
  await expect(report.locator('[data-metric="cost"][data-reduction][data-target="agriculture_221"]')).not.toHaveText('Unavailable');
  await page.emulateMedia({media: 'print'});
  await expect(report.locator('#ag-reference-text')).toContainText('Reference N');
  await expect(report.locator('#ag-price-text')).toBeVisible();
  await expect(report.locator('#ag-wheat-price-text')).toHaveText('Wheat price: $7/bu.');
  await expect(threshold).toBeVisible();
  expect(writes).toEqual([]);
});
