import { describe, expect, it, jest } from '@jest/globals';
import { createPollutants } from '../ui/pollutants.js';
import { buildLayerSections } from '../layers/layer-sections.js';
import { createLayerRenderer } from '../layers/renderer.js';

const child = '_pups/omni/scenarios/wheat';
function fixture() {
  document.body.innerHTML = '<div id="gl-pollutant-hill-legend"></div><div id="gl-pollutant-channel-legend"></div>';
  const state = { currentScenarioPath: '', comparisonMode: false, subcatchmentsGeoJson: {}, channelsGeoJson: {} };
  const result = { generation: 'a', years: [2000, 2001], report: '/report/',
    constituents: [{ id: 'P & N', name: '<custom>' }, { id: 'TP', name: 'Phosphorus' }] };
  const ctx = { pollutantTargets: { '': { ...result, url: '/base' }, [child]: { ...result, url: '/child?pup=xyz' } } };
  const fetcher = jest.fn(async url => ({ ok: true, json: async () => ({
    generation: 'a', rows: [[24, 3, url.pathname === '/base' ? 4 : 5], [14, 1, 0], [34, 5, null]],
  }) }));
  const api = createPollutants({ ctx, getState: () => state, subscribe: jest.fn(), applyLayers: jest.fn(),
    fetcher, deselectOtherLayers: jest.fn(), deck: { GeoJsonLayer: class { constructor(p) { Object.assign(this, p); } } },
    rdbuColor: n => n, viridisColor: n => n });
  document.body.append(api.controls);
  for (const view of [api.hill, api.channel]) document.body.append(view.toggle, view.controls);
  return { api, state, fetcher };
}

describe('Pollutants', () => {
  it('requires a completed target and queries only the selected constituent by generation', async () => {
    expect(buildLayerSections({})).toEqual([]);
    expect(buildLayerSections({}, false, true)[0].title).toBe('Pollutants');
    const { api, state, fetcher } = fixture();
    expect(document.querySelector('custom')).toBeNull();
    api.hill.toggle.checked = true;
    await api.refresh();
    const url = fetcher.mock.calls[0][0];
    expect(Object.fromEntries(url.searchParams)).toMatchObject({ mode: 'hill', id: 'P & N',
      generation: 'a', year: 'all', statistic: 'mean', measure: 'yield_kg_ha' });
    expect(api.layer('hill').getFillColor({ properties: { TopazID: 14 } })).toBe(0);
    state.currentScenarioPath = 'unavailable';
    await api.refresh();
    expect(api.layer('hill')).toBeNull();
    expect(api.hill.toggle.disabled).toBe(true);
  });

  it('centers signed sediment change, suppresses CV and keeps channel and hill selections independent', async () => {
    const { api, state, fetcher } = fixture();
    api.channel.toggle.checked = true;
    api.hill.toggle.checked = true;
    const [measure, year] = api.channel.controls.querySelectorAll('select');
    measure.value = 'hillslope_sediment_change_kg';
    await api.refresh();
    expect(api.channel.controls.querySelector('[value="cv"]').disabled).toBe(true);
    expect(api.layer('channel').getLineColor({ properties: { TopazID: 14 } })).toBe(0.5);
    api.deselect('hill');
    expect(api.layer('hill')).toBeNull();
    expect(api.layer('channel')).toBeTruthy();
    state.currentScenarioPath = child;
    state.comparisonMode = true;
    year.value = '2001';
    await api.refresh();
    const info = { layer: api.layer('channel'), object: { properties: { TopazID: 24, WeppID: 1 } } };
    expect(info.layer.getLineColor(info.object)).toBe(0);
    expect(api.tooltip(info).text).toContain('-1 kg');
    expect(api.tooltip({ ...info, object: { properties: { TopazID: 34 } } }).text).toContain('No data');
    expect(fetcher.mock.calls.some(([url]) => url.searchParams.get('pup') === 'xyz' &&
      url.searchParams.get('year') === '2001')).toBe(true);
  });

  it('does not display a stale response or restore a deselected layer', async () => {
    const { api, fetcher } = fixture();
    api.hill.toggle.checked = true;
    fetcher.mockResolvedValueOnce({ ok: true, json: async () => ({ generation: 'old', rows: [] }) });
    await api.refresh();
    expect(api.layer('hill')).toBeNull();
    const pending = api.refresh();
    api.deselect('hill');
    await pending;
    expect(api.layer('hill')).toBeNull();
  });
});

it('resets existing channel radios both ways, preserving the selected hillslope and both legend containers', async () => {
  const { api, state } = fixture();
  state.channelsLayers = [{ key: 'order', visible: true }];
  state.weppChannelLayers = [{ key: 'loss', visible: false }];
  state.subcatchmentsVisible = true;
  const layerListEl = document.createElement('ul');
  const legendsContentEl = document.createElement('div');
  const legends = [...document.querySelectorAll('[id$="-legend"]')];
  legendsContentEl.append(...legends);
  document.body.append(layerListEl, legendsContentEl);
  const renderer = createLayerRenderer({
    domRefs: { layerListEl, legendsContentEl }, pollutants: api,
    layerUtils: { getActiveLayersForLegend: () => [] },
    getState: () => state, setValue: (key, value) => { state[key] = value; }, applyLayers: jest.fn(),
  });
  renderer.updateLayerList();
  api.hill.toggle.click();
  api.channel.toggle.click();
  await api.refresh();
  expect(state.channelsLayers[0].visible).toBe(false);
  expect(state.channelsVisible).toBe(true);
  renderer.updateLegendsPanel();
  expect(legends.every(legend => !legend.hidden && legend.isConnected && legend.childElementCount)).toBe(true);
  layerListEl.querySelector('#layer-WEPP-Channel-loss').click();
  expect(api.hill.toggle.checked).toBe(true);
  expect(api.layer('channel')).toBeNull();
  expect(api.channel.controls.hidden).toBe(true);
  renderer.updateLegendsPanel();
  expect(legends[1].hidden).toBe(true);
  expect(legends[0].hidden).toBe(false);
});
