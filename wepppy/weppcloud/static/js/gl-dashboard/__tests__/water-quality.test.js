import { describe, expect, it, jest } from '@jest/globals';
import { createWaterQuality } from '../ui/water-quality.js';
import { computeBoxStats, scenarioColor } from '../graphs/graph-loaders.js';
import { createWaterQualityData, measures, summarizeYears, WQ_KEY } from '../data/water-quality.js';

function fixture({ failedReads = 0 } = {}) {
  document.body.innerHTML = '<div id="gl-wq-legend"></div>';
  const child = '_pups/omni/scenarios/wheat';
  const state = { currentScenarioPath: child, comparisonMode: true, activeGraphKey: WQ_KEY,
    subcatchmentsGeoJson: { features: [1, 2, 3, 4].map(id => ({ properties: { WeppID: id } })) } };
  const query = async (payload, path) => {
    if (failedReads > 0) {
      failedReads -= 1;
      throw new TypeError('Failed to fetch');
    }
    let records;
    if (payload.columns?.[0] === 'year(date) AS yr') {
      records = [{ yr: 2020, days: 366 }, { yr: 2021, days: 364 }, { yr: 2022, days: 365 }];
    } else if (payload.order_by) {
      records = [1, 2, 3].map(wepp_id => ({ wepp_id, ofe_id: 1, deepest: 2 }));
    } else {
      records = [1, 2, 3].map((wepp_id, i) => ({ wepp_id, flux: path ? [2, 1, 0][i] : 1 }));
      if (payload.group_by.includes('year(date)')) {
        records = records.flatMap(row => [2020, 2022].map(yr => ({ ...row, yr })));
      }
    }
    return { records, row_count: records.length };
  };
  const api = createWaterQuality({ ctx: { waterQualityTargets: ['', child], omniScenarios: [{path: child, name: 'Wheat'}] },
    getState: () => state, query, computeBoxStats, scenarioColor, subscribe: jest.fn(), activateGraph: jest.fn(), deselectOtherLayers: jest.fn(),
    applyLayers: jest.fn(), deck: { GeoJsonLayer: class { constructor(props) { Object.assign(this, props); } } },
    rdbuColor: normalized => normalized, viridisColor: normalized => normalized });
  document.body.append(api.mapToggle, api.mapControls);
  return { api, state };
}

describe('Water quality dashboard', () => {
  it('centers differences on zero, keeps no data distinct, and reports the signed difference on hover', async () => {
    const { api, state } = fixture();
    document.getElementById('gl-wq-map').checked = true;
    await api.refreshMap();
    const colors = state.subcatchmentsGeoJson.features.map(f => api.layer().getFillColor(f));
    expect(colors).toEqual([0, 0.5, 1, [169, 169, 169, 195]]);
    const [measure, year] = document.querySelectorAll('#gl-wq-map-options select');
    expect([...year.options].map(o => o.value)).toEqual(['all', '2020', '2022']);
    expect(year.value).toBe('all');
    year.value = '2020';
    await api.refreshMap();
    expect(measure.options).toHaveLength(6);
    expect(api.tooltip({ layer: api.layer(), object: state.subcatchmentsGeoJson.features[2] }).text)
      .toBe('Hillslope 3 — 1 kg N/ha (base 1, scenario 0)');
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
    expect(api.graphControls.textContent).toContain('3 matched hillslopes');
    for (const input of api.graphControls.querySelectorAll('input[type=checkbox]')) {
      input.checked = false;
      input.onchange();
    }
    expect(await api.graphData()).toBeNull();
    expect(api.graphControls.textContent).toContain('Select a scenario.');
  });
});

it('uses discrete P90, sample deviation, percent CV and complete common histories', () => {
  const annual = new Map([
    [1, new Map([[2000, 0], [2002, 2], [2003, 7]])],
    [2, new Map([[2000, 0], [2002, 0]])],
    [3, new Map([[2000, 1]])],
  ]);
  const selected = [2000, 2002];
  expect([...summarizeYears(annual, selected, 'mean')]).toEqual([[1, 1], [2, 0]]);
  expect([...summarizeYears(annual, selected, 'p90')]).toEqual([[1, 2], [2, 0]]);
  expect(summarizeYears(annual, selected, 'sd').get(1)).toBeCloseTo(Math.SQRT2);
  expect(summarizeYears(annual, selected, 'cv').get(1)).toBeCloseTo(100 * Math.SQRT2);
  expect(summarizeYears(annual, selected, 'cv').has(2)).toBe(false);
  expect(summarizeYears(annual, [2000], 'sd').size).toBe(0);
});

it('queries native hillslope means once without shape lookups', async () => {
  const query = jest.fn(async () => ({ records: [{ wepp_id: 1, flux: 0 }], row_count: 1 }));
  const data = createWaterQualityData(query, '', { '': ['sediment_p'] });
  expect(await data.values('', 2020, measures[0])).toEqual(new Map());
  expect(await data.values('', 2020, measures[4])).toEqual(new Map([[1, 0]]));
  expect(query).toHaveBeenCalledTimes(1);
  const [payload] = query.mock.calls[0];
  expect(payload.filters[0]).toEqual({ column: 'level', op: '=', value: 'hillslope' });
  expect(payload.aggregations[0].sql).toContain('sum(sediment_p)');
});
