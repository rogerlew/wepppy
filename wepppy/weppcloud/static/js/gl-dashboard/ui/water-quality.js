import { createWaterQualityData, formatFlux, measures, WaterQualityReadError, WQ_KEY } from '../data/water-quality.js';

import { createStatisticControl, statisticLabels } from './wepp-statistic.js';

function element(tag, text) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  return item;
}

function selectField(parent, title) {
  const label = element('label', title + ' ');
  label.className = 'gl-graph__field';
  const select = element('select');
  label.append(select);
  parent.append(label);
  return select;
}

function viewControls(root, statisticName, refresh) {
  root.classList.add('gl-wq-controls');
  const measure = selectField(root, 'Measure');
  for (const [nutrient, name] of [['N', 'Nitrogen'], ['P', 'Phosphorus']]) {
    const group = element('optgroup');
    group.label = name;
    for (const m of measures.filter(m => m.nutrient === nutrient)) group.append(new Option(m.label, m.key));
    measure.append(group);
  }
  const year = selectField(root, 'Year');
  year.append(new Option('All Years', 'all'));
  const stats = createStatisticControl(statisticName, 'mean', refresh);
  root.append(stats);
  const status = element('div');
  status.setAttribute('role', 'status');
  const retry = element('button', 'Retry');
  retry.type = 'button';
  retry.hidden = true;
  root.append(status, retry);
  return { root, measure, year, stats, status, retry, generation: 0 };
}

const featureId = feature => Number(feature.properties.WeppID ?? feature.properties.wepp_id);
const missingColor = [169, 169, 169, 195];

export function createWaterQuality({ ctx, getState, subscribe, query, applyLayers, deselectOtherLayers, activateGraph, computeBoxStats, scenarioColor, deck, viridisColor, rdbuColor }) {
  if (!ctx.waterQualityTargets?.length) return null;
  const toggle = element('input');
  toggle.type = 'radio';
  toggle.name = 'subcatchment-overlay';
  toggle.id = 'gl-wq-map';
  const paths = ctx.waterQualityTargets;
  const data = createWaterQualityData(query, ctx.flowDuration?.queryScenarioPath);
  const map = viewControls(element('div'), 'wepp-wq-map-stat', refreshMap);
  map.root.id = 'gl-wq-map-options';
  map.root.hidden = true;
  const graph = viewControls(element('div'), 'wepp-wq-graph-stat', activateGraph);
  const targets = element('fieldset');
  targets.append(element('legend', 'Scenarios'));
  graph.root.prepend(targets);
  const legend = document.getElementById('gl-wq-legend');
  const inspector = selectField(map.root, 'Inspect hillslope');
  const inspected = element('output');
  map.root.append(inspected);
  let measure = measures[0];
  let selectedPaths;
  let mapped;
  let inspectedId;
  const fluxUnit = () => 'kg ' + measure.nutrient + '/ha';
  const pathName = path => path ? (ctx.omniScenarios?.find(s => s.path === path)?.name || path.split('/').pop())
    : (ctx.flowDuration?.activeScenarioName || 'Base');
  function describe(id) {
    if (!mapped) return '';
    const value = mapped.values.get(id);
    const unit = ' ' + mapped.unit;
    if (!Number.isFinite(value)) return 'Hillslope ' + id + ' — No data';
    const delta = mapped.base ? ' (base ' + formatFlux(mapped.base.get(id)) + ', scenario ' +
      formatFlux(mapped.scenario.get(id)) + ')' : '';
    return 'Hillslope ' + id + ' — ' + formatFlux(value) + unit + delta;
  }
  inspector.onchange = () => {
    inspectedId = inspector.value || inspectedId;
    inspected.textContent = inspector.value ? describe(Number(inspector.value)) : '';
  };
  function updateInspector() {
    const previous = inspectedId;
    const features = getState().subcatchmentsGeoJson?.features || [];
    const ids = new Set(features.map(featureId).filter(Number.isFinite));
    inspector.replaceChildren(...Array.from(ids).sort((a, b) => a - b).map(id => new Option(String(id), String(id))));
    if (Array.from(inspector.options).some(o => o.value === previous)) inspector.value = previous;
    inspector.onchange();
  }
  function clearMap() {
    mapped = null;
    legend.replaceChildren();
    inspector.replaceChildren();
    inspected.textContent = '';
    applyLayers();
  }
  async function selection(view, pathsForView, generation) {
    const calendars = await Promise.all(pathsForView.map(p => data.years(p)));
    if (view.generation !== generation) return null;
    const years = calendars[0].filter(y => calendars.every(list => list.includes(y)));
    const previous = Number(view.year.value);
    view.year.replaceChildren();
    view.stats.hidden = true;
    if (!years.length) throw new Error('No complete calendar year in common.');
    view.year.append(new Option('All Years', 'all'), ...years.map(y => new Option(String(y), String(y))));
    const allYears = !years.includes(previous);
    view.year.value = allYears ? 'all' : String(previous);
    view.stats.hidden = !allYears;
    const statistic = view.stats.querySelector('input:checked').value;
    const unit = allYears && statistic === 'cv' ? '%' : fluxUnit();
    const period = allYears ? 'All Years · ' + statisticLabels[statistic] : String(previous);
    const values = [];
    for (const path of pathsForView) {
      values.push(allYears ? await data.periodValues(path, years, measure, statistic)
        : await data.values(path, previous, measure));
      if (view.generation !== generation) return null;
    }
    return { values, unit, period };
  }
  async function refreshMap() {
    const generation = ++map.generation;
    map.retry.hidden = true;
    clearMap();
    const path = getState().currentScenarioPath || '';
    const available = paths.includes(path);
    toggle.disabled = !available;
    map.root.hidden = !available || !toggle.checked;
    if (map.root.hidden) return;
    const compare = Boolean(path && getState().comparisonMode);
    if (compare && !paths.includes('')) {
      map.status.textContent = 'The base has no WEPP-WQ results for comparison.';
      return;
    }
    map.status.textContent = 'Loading WEPP-WQ results…';
    try {
      const result = await selection(map, compare ? [path, ''] : [path], generation);
      if (!result) return;
      const [scenario, base] = result.values;
      const values = new Map(scenario);
      if (compare) {
        for (const [id, val] of values) {
          if (base.has(id)) values.set(id, base.get(id) - val);
          else values.delete(id);
        }
      }
      const numbers = Array.from(values.values());
      const max = numbers.reduce((largest, v) => Math.max(largest, Math.abs(v)), 0);
      const unit = compare && result.unit === '%' ? 'percentage points' : result.unit;
      mapped = { values, scenario, base, max, unit };
      updateInspector();
      const heading = (compare ? 'Base minus ' + pathName(path) + ' · ' : '') + measure.label + ' (' + unit + ') · ' + result.period;
      const bar = element('div');
      bar.className = 'gl-legend-continuous__bar' + (compare ? ' gl-legend-diverging__bar' : '');
      const wrapper = element('div');
      wrapper.className = 'gl-legend-continuous__bar-wrapper';
      wrapper.append(bar);
      const swatch = element('span', '■ ');
      swatch.style.color = 'rgb(169,169,169)';
      legend.replaceChildren(element('strong', heading), wrapper,
        element('div', (compare ? formatFlux(-max) : '0') + ' – ' + formatFlux(max)), swatch, 'No data');
      map.status.textContent = values.size ? values.size + ' hillslopes with data.' : 'No matched hillslopes with data.';
      applyLayers();
    } catch (error) {
      if (map.generation === generation) {
        map.status.textContent = error.message;
        map.retry.hidden = !(error instanceof WaterQualityReadError);
      }
    }
  }
  function layer() {
    const geometry = getState().subcatchmentsGeoJson;
    if (!mapped || !geometry) return null;
    const { values, max, base } = mapped;
    return new deck.GeoJsonLayer({ id: 'wepp-wq', data: geometry, pickable: true, stroked: true,
      getLineColor: [65, 65, 65, 135], lineWidthMinPixels: 0.5,
      getFillColor: feature => {
        const value = values.get(featureId(feature));
        if (!Number.isFinite(value)) return missingColor;
        return base ? rdbuColor(max ? 0.5 + 0.5 * value / max : 0.5) : viridisColor(max ? value / max : 0);
      }, updateTriggers: { getFillColor: [values] } });
  }
  function prepareGraph() {
    if (selectedPaths) return;
    const current = getState().currentScenarioPath;
    selectedPaths = paths.includes('') && current && paths.includes(current) ? ['', current] : paths.slice(0, 2);
    for (const path of ['', ...(ctx.omniScenarios || []).map(s => s.path)]) {
      const check = element('input');
      check.type = 'checkbox';
      check.value = path;
      check.checked = selectedPaths.includes(path);
      check.disabled = !paths.includes(path);
      check.onchange = () => {
        selectedPaths = Array.from(targets.querySelectorAll('input:checked'), input => input.value);
        activateGraph();
      };
      const label = element('label');
      label.className = 'gl-layer-item';
      label.append(check, pathName(path) + (check.disabled ? ' (no chemistry)' : ''));
      targets.append(label);
    }
  }
  async function graphData() {
    prepareGraph();
    const generation = ++graph.generation;
    graph.retry.hidden = true;
    const selected = selectedPaths.slice();
    graph.status.textContent = 'Loading WEPP-WQ results…';
    try {
      if (!selected.length) {
        graph.year.replaceChildren();
        graph.stats.hidden = true;
        throw new Error('Select a scenario.');
      }
      const result = await selection(graph, selected, generation);
      if (!result) return null;
      const common = Array.from(result.values[0].keys()).filter(id => result.values.every(v => v.has(id)));
      if (!common.length) throw new Error('No matched hillslopes.');
      const series = selected.map((p, i) => ({
        label: pathName(p), stats: computeBoxStats(common.map(id => result.values[i].get(id))),
        color: scenarioColor(paths.indexOf(p), pathName(p)),
      }));
      graph.status.textContent = common.length + (common.length === 1 ? ' matched hillslope.' : ' matched hillslopes.');
      return { title: measure.label + ' · ' + result.period, yLabel: result.unit,
        type: 'boxplot', source: 'omni', series, linearOnly: true, tickFormat: formatFlux };
    } catch (error) {
      if (graph.generation === generation) {
        graph.status.textContent = error.message;
        graph.retry.hidden = !(error instanceof WaterQualityReadError);
      }
      return null;
    }
  }
  for (const view of [map, graph]) {
    view.measure.onchange = () => {
      measure = measures.find(m => m.key === view.measure.value);
      map.measure.value = graph.measure.value = measure.key;
      refreshMap();
      if (getState().activeGraphKey === WQ_KEY) activateGraph();
    };
  }
  function deselect() {
    if (!toggle.checked && map.root.hidden) return;
    toggle.checked = false;
    refreshMap();
  }
  toggle.onchange = () => {
    if (toggle.checked) deselectOtherLayers();
    refreshMap();
  };
  map.retry.onclick = refreshMap;
  graph.retry.onclick = activateGraph;
  map.year.onchange = () => { map.stats.hidden = map.year.value !== 'all'; refreshMap(); };
  graph.year.onchange = () => { graph.stats.hidden = graph.year.value !== 'all'; activateGraph(); };
  subscribe(['currentScenarioPath', 'comparisonMode'], refreshMap);
  subscribe(['subcatchmentsGeoJson'], () => { if (mapped) updateInspector(); });
  subscribe(['activeGraphKey'], () => {
    graph.root.hidden = getState().activeGraphKey !== WQ_KEY;
    if (graph.root.hidden) graph.generation++;
  });
  toggle.disabled = !paths.includes(getState().currentScenarioPath || '');
  graph.root.hidden = true;
  return { layer, deselect, refreshMap, graphData, graphControls: graph.root,
    mapToggle: toggle, mapControls: map.root,
    isMapSelected: () => toggle.checked && !toggle.disabled,
    tooltip: info => info?.layer?.id?.startsWith('wepp-wq') && info.object ? { text: describe(featureId(info.object)) } : null };
}
