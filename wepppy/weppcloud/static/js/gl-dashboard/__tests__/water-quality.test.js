import { describe, expect, it, jest } from '@jest/globals';
import { createWaterQuality } from '../ui/water-quality.js';
import { computeBoxStats, scenarioColor } from '../graphs/graph-loaders.js';
import { WQ_KEY } from '../data/water-quality.js';

function fixture({ failedReads = 0 } = {}) {
  document.body.innerHTML = '<input id="gl-wq-map" type="checkbox"><div id="gl-wq-map-options"></div><div id="gl-wq-legend"></div>';
  const child = '_pups/omni/scenarios/wheat';
  const state = { currentScenarioPath: child, comparisonMode: true, activeGraphKey: WQ_KEY,
    subcatchmentsGeoJson: { features: [1, 2, 3, 4].map(id => ({ properties: { WeppID: id } })) } };
  const query = async (payload, path) => {
    if (failedReads > 0) {
      failedReads -= 1;
      throw new TypeError('Failed to fetch');
    }
    let records;
    if (payload.group_by.includes('year(date)')) {
      records = [{ yr: 2020, days: 366 }, { yr: 2021, days: 364 }, { yr: 2022, days: 365 }];
    } else if (payload.order_by) {
      records = [1, 2, 3].map(wepp_id => ({ wepp_id, ofe_id: 1, deepest: 2 }));
    } else {
      records = [1, 2, 3].map((wepp_id, i) => ({ wepp_id, flux: path ? [2, 1, 0][i] : 1 }));
    }
    return { records, row_count: records.length };
  };
  const api = createWaterQuality({ ctx: { waterQualityTargets: ['', child], omniScenarios: [{path: child, name: 'Wheat'}] },
    getState: () => state, query, computeBoxStats, scenarioColor, subscribe: jest.fn(), activateGraph: jest.fn(), deselectOtherLayers: jest.fn(),
    applyLayers: jest.fn(), deck: { GeoJsonLayer: class { constructor(props) { Object.assign(this, props); } } },
    rdbuColor: normalized => normalized, viridisColor: normalized => normalized });
  return { api, state };
}

describe('Water quality dashboard', () => {
  it('centers differences on zero, keeps no data distinct, and retains the inspected hillslope', async () => {
    const { api, state } = fixture();
    document.getElementById('gl-wq-map').checked = true;
    await api.refreshMap();
    const colors = state.subcatchmentsGeoJson.features.map(f => api.layer().getFillColor(f));
    expect(colors).toEqual([0, 0.5, 1, [169, 169, 169, 195]]);
    const [measure, year, inspector] = document.querySelectorAll('#gl-wq-map-options select');
    expect([...year.options].map(o => o.value)).toEqual(['2020', '2022']);
    expect(year.value).toBe('2022');
    inspector.value = '3';
    inspector.onchange();
    year.value = '2020';
    await api.refreshMap();
    expect(inspector.value).toBe('3');
    expect(measure.options).toHaveLength(6);
    expect(document.querySelector('output').textContent).toContain('base 1, scenario 0');
    expect(document.querySelector('#gl-wq-legend .gl-legend-continuous__bar-wrapper')).not.toBeNull();
    api.deselect();
    expect(api.layer()).toBeNull();
  });

  it('retries a failed read without retaining the rejected result', async () => {
    const { api } = fixture({ failedReads: 1 });
    document.getElementById('gl-wq-map').checked = true;
    await api.refreshMap();
    const retry = document.querySelector('#gl-wq-map-options button');
    expect(retry.hidden).toBe(false);
    expect(api.layer()).toBeNull();
    await retry.onclick();
    expect(api.layer()).not.toBeNull();
    expect(retry.hidden).toBe(true);
  });

  it('compares matching hillslopes and lets the reader clear every target', async () => {
    const { api } = fixture();
    const data = await api.graphData();
    expect(data.series.map(s => s.stats.median)).toEqual([1, 1]);
    expect(api.graphControls.textContent).toContain('Matched hillslopes 3');
    for (const input of api.graphControls.querySelectorAll('input')) {
      input.checked = false;
      input.onchange();
    }
    expect(await api.graphData()).toBeNull();
    expect(api.graphControls.textContent).toContain('Select a scenario.');
  });
});
