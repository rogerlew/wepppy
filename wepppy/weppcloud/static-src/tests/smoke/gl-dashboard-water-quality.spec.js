import { test, expect } from '@playwright/test';

// Known native p1 values in the completed fractious-injustice Palouse run.
const url = process.env.GL_WQ_DASHBOARD_URL;
test.skip(!url, 'Requires the qualified fractious-injustice dashboard.');
test('public map and matched Omni graph resolve annual chemistry', async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto(url);
  await page.waitForFunction(() => typeof window.glDashboardSetScenario === 'function');
  const map = page.locator('#gl-wq-map-options');
  const groups = page.locator('#gl-layer-list > details.gl-layer-details');
  const event = groups.filter({ has: page.locator('summary.gl-layer-group', { hasText: /^WEPP Event$/ }) });
  const wq = event.locator('xpath=following-sibling::*[1]');
  await expect(wq.locator('summary.gl-layer-group')).toHaveText('WEPP-WQ', { timeout: 60000 });
  await expect(page.locator('#gl-wq-map')).toHaveCount(1);
  if (!await wq.evaluate(el => el.open)) await wq.locator('summary').click();
  const toggle = wq.getByRole('radio', { name: 'Annual nutrient flux' });
  await toggle.check();
  await expect(map.getByRole('combobox')).toHaveCount(2);
  await expect(map.locator('output')).toHaveCount(0);

  async function expectHillslopeValue(value) {
    await expect(map.getByRole('status')).toHaveText('144 hillslopes with data.', { timeout: 60000 });
    const point = await page.evaluate(() => {
      const deck = window.glDashboardDeck;
      // Interior of hillslope 1 in this fixture, away from channel overlays.
      const [x, y] = deck.getViewports()[0].project([-117.242705, 46.891954]);
      const box = deck.getCanvas().getBoundingClientRect();
      return { x: box.left + x, y: box.top + y };
    });
    await page.mouse.move(point.x + 1, point.y + 1);
    await page.mouse.move(point.x, point.y);
    await expect(page.locator('.deck-tooltip:visible')).toHaveText('Hillslope 1 — ' + value);
  }
  const measure = map.getByLabel('Measure');
  await expect(measure.locator('option')).toHaveCount(6);
  const year = map.getByRole('combobox', { name: 'Year', exact: true });
  await expect(year).toHaveValue('all');
  const statistic = map.getByRole('radiogroup', { name: 'Statistic' });
  for (const [label, value] of [
    ['Mean (Annual Average)', '0.1923 kg N/ha'],
    ['90th Percentile (Risk)', '0.495 kg N/ha'],
    ['Std. Deviation (Variability)', '0.2011 kg N/ha'],
    ['CV % (Instability)', '104.6 %'],
  ]) {
    await statistic.getByRole('radio', { name: label }).check();
    await expectHillslopeValue(value);
  }
  await year.selectOption('2024');
  await expect(statistic).toBeHidden();
  await expectHillslopeValue('0 kg N/ha');
  const scenario = page.locator('#gl-scenario-select');
  await scenario.selectOption('_pups/omni/scenarios/agriculture_201');
  const native = [
    ['runoff_n', '0.017 kg N/ha'], ['sediment_n', '0 kg N/ha'],
    ['vertical_n', '0.029 kg N/ha'], ['runoff_p', '0.007 kg P/ha'],
    ['sediment_p', '0 kg P/ha'], ['vertical_p', '0 kg P/ha'],
  ];
  for (const [key, expected] of native) {
    await measure.selectOption(key);
    await expectHillslopeValue(expected);
  }
  await measure.selectOption('runoff_n');
  await page.locator('#gl-comparison-toggle').check();
  await expectHillslopeValue('-0.017 kg N/ha (base 0, scenario 0.017)');
  await page.locator('#gl-subcatchments-toggle').uncheck();
  await expect(page.locator('#gl-wq-legend')).toBeHidden();
  await page.locator('#gl-subcatchments-toggle').check();
  await expect(page.locator('#gl-wq-legend')).toContainText('Base minus agriculture_201');
  const omni = page.locator('details').filter({ has: page.locator('#graph-omni-water-quality') });
  if (!await omni.evaluate(el => el.open)) await omni.locator('summary').click();
  await omni.getByRole('radio', { name: 'WEPP-WQ', exact: true }).check();
  const stats = omni.getByRole('status');
  await expect(stats).toHaveText('144 matched hillslopes.', { timeout: 90000 });
  const graphYear = omni.getByRole('combobox', { name: 'Year', exact: true });
  await expect(graphYear).toHaveValue('all');
  await omni.getByRole('radio', { name: '90th Percentile (Risk)' }).check();
  await expect(stats).toHaveText('144 matched hillslopes.');
  await graphYear.selectOption('2024');
  await expect(omni.getByRole('radiogroup', { name: 'Statistic' })).toBeHidden();
  const picker = omni.getByRole('group', { name: 'Scenarios' });
  await picker.getByText('Base', { exact: true }).click();
  await picker.getByText('agriculture_203', { exact: true }).click();
  await expect(stats).toHaveText('144 matched hillslopes.', { timeout: 60000 });
  await picker.getByText('agriculture_201', { exact: true }).click();
  await picker.getByText('agriculture_203', { exact: true }).click();
  await expect(stats).toHaveText('Select a scenario.');
  await expect(picker).toBeVisible();

  const eventRadio = event.getByRole('radio').first();
  if (!await event.evaluate(el => el.open)) await event.locator('summary').click();
  await eventRadio.check();
  await expect(toggle).not.toBeChecked();
  await expect(map).toBeHidden();
  await expect(page.locator('#gl-wq-legend')).toBeEmpty();
});
