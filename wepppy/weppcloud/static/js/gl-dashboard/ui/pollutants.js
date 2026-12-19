import { createStatisticControl, statisticLabels } from './wepp-statistic.js';
import { formatFlux } from '../data/water-quality.js';

const change = 'hillslope_sediment_change_kg';
const exportFields = [
  ['total_kg', 'Total export', 'kg'],
  ['dissolved_kg', 'Dissolved export', 'kg'],
  ['particulate_kg', 'Particulate export', 'kg'],
];
const fields = {
  hill: [
    ['yield_kg_ha', 'Total yield', 'kg/ha'],
    ...exportFields,
    ['surface_kg', 'Surface export', 'kg'],
    ['lateral_kg', 'Lateral export', 'kg'],
    ['baseflow_kg', 'Baseflow before channel admission', 'kg'],
  ],
  channel: [
    ...exportFields,
    ['discharge_m3', 'Discharge (all sources)', 'm³'],
    ['hillslope_sediment_end_kg', 'Year-end hillslope sediment in bed', 'kg'],
    [change, 'Change in hillslope sediment in bed', 'kg'],
  ],
};

function element(tag, text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}

function select(parent, title) {
  const label = element('label', title + ' ');
  label.className = 'gl-graph__field';
  const field = element('select');
  label.append(field);
  parent.append(label);
  return field;
}

function options(field, choices) {
  const previous = field.value;
  field.replaceChildren(...choices.map(([value, title]) => new Option(title, value)));
  if ([...field.options].some(option => option.value === previous)) field.value = previous;
}

function view(kind, refresh) {
  const controls = element('div');
  controls.hidden = true;
  controls.className = 'gl-wq-controls';
  const toggle = element('input');
  toggle.type = 'radio';
  toggle.name = kind === 'hill' ? 'subcatchment-overlay' : 'wepp-channel-overlay';
  toggle.id = 'gl-pollutant-' + kind;
  const measure = select(controls, 'Measure');
  options(measure, fields[kind].map(([key, label, unit]) => [key, label + ' (' + unit + ')']));
  const year = select(controls, 'Year');
  const stats = createStatisticControl(toggle.id + '-stat', 'mean', refresh);
  const note = element('div');
  const status = element('div');
  status.setAttribute('role', 'status');
  const retry = element('button', 'Retry');
  retry.type = 'button';
  retry.hidden = true;
  controls.append(stats, note, status, retry);
  retry.onclick = measure.onchange = year.onchange = refresh;
  const legend = document.getElementById(toggle.id + '-legend');
  return { controls, toggle, measure, year, stats, note, status, retry, legend };
}

function renderLegend(legend, { heading, diverging, max }) {
  const wrapper = element('div');
  wrapper.className = 'gl-legend-continuous__bar-wrapper';
  const bar = element('div');
  bar.className = 'gl-legend-continuous__bar' + (diverging ? ' gl-legend-diverging__bar' : '');
  wrapper.append(bar);
  const swatch = element('span', '■ ');
  swatch.style.color = 'rgb(169,169,169)';
  legend.replaceChildren(element('strong', heading), wrapper,
    element('div', (diverging ? formatFlux(-max) + ' — 0' : '0') + ' — ' + formatFlux(max)), swatch, 'No data');
}

// Keep the two identifier namespaces separate, including on geometry missing TopazID.
function lookup({ properties: props }, mapped) {
  const topaz = props.TopazID ?? props.topaz_id ?? props.topaz;
  return topaz == null ? mapped.wepp.get(Number(props.WeppID ?? props.wepp_id)) : mapped.topaz.get(Number(topaz));
}

export function createPollutants({ ctx, getState, subscribe, applyLayers, deselectOtherLayers, deck,
  viridisColor, rdbuColor, fetcher = fetch }) {
  const targets = ctx.pollutantTargets;
  const controls = element('div');
  controls.className = 'gl-wq-controls';
  const constituent = select(controls, 'Constituent');
  const report = element('a', 'Pollutant Report');
  const message = element('div');
  controls.append(report, message);
  const hill = view('hill', () => refreshView('hill'));
  const channel = view('channel', () => refreshView('channel'));
  const views = { hill, channel };

  function clear(item) {
    item.pending?.abort();
    item.retry.hidden = true;
    item.legend.replaceChildren();
    if (item.mapped) {
      item.mapped = null;
      applyLayers();
    }
  }

  function deselect(kind) {
    const item = views[kind];
    item.toggle.checked = false;
    item.controls.hidden = true;
    clear(item);
  }

  async function load(target, selection, signal) {
    const url = new URL(target.url, location.href);
    for (const [key, value] of Object.entries(selection)) url.searchParams.set(key, value);
    url.searchParams.set('generation', target.generation);
    const response = await fetcher(url, { signal, cache: 'no-store' });
    if (!response.ok) throw new Error();
    const result = await response.json();
    if (result.generation !== target.generation) throw new Error();
    return result.rows.filter(row => Number.isFinite(row[2]));
  }

  async function refreshView(kind) {
    const path = getState().currentScenarioPath || '';
    const target = targets[path];
    const compare = Boolean(path && getState().comparisonMode);
    const item = views[kind];
    clear(item);
    item.toggle.disabled = !target;
    item.controls.hidden = !target || !item.toggle.checked;
    if (item.controls.hidden) return;
    const pending = new AbortController();
    item.pending = pending;
    const { signal } = pending;
    const [measure, label, units] = fields[kind][item.measure.selectedIndex];
    const signed = measure === change;
    const independent = ['discharge_m3', 'hillslope_sediment_end_kg', change].includes(measure);
    item.note.textContent = independent ? 'Independent of constituent.' : '';
    if (signed) item.note.textContent += ' Positive values indicate net accumulation, negative values net loss. Gross deposition and retained pollutant mass are unavailable.';
    const cv = item.stats.querySelector('[value="cv"]');
    cv.disabled = signed;
    if (signed && cv.checked) item.stats.querySelector('[value="mean"]').checked = true;
    const year = item.year.value;
    item.stats.hidden = year !== 'all';
    const statistic = item.stats.hidden ? 'mean' : item.stats.querySelector(':checked').value;
    const id = constituent.value;
    const base = targets[''];
    if (compare && (!base?.constituents.some(row => row.id === id &&
      row.name === target.constituents[constituent.selectedIndex].name) ||
      (year === 'all' ? base.years.join() !== target.years.join() : !base.years.includes(Number(year))))) {
      item.status.textContent = 'No matching base constituent and period for comparison.';
      return;
    }
    item.status.textContent = 'Loading annual results…';
    try {
      const selection = { id, year, measure, mode: kind, statistic };
      const [rows, baseline] = await Promise.all((compare ? [target, base] : [target])
        .map(source => load(source, selection, signal)));
      if (signal.aborted) return;
      const reference = new Map(baseline?.map(([topaz, , value]) => [topaz, value]));
      const mapped = { topaz: new Map(), wepp: new Map(), diverging: compare || signed, max: 0 };
      for (const [topaz, wepp, value] of rows) {
        if (compare && !reference.has(topaz)) continue;
        const result = compare ? reference.get(topaz) - value : value;
        mapped.topaz.set(topaz, result);
        mapped.wepp.set(wepp, result);
        mapped.max = Math.max(mapped.max, Math.abs(result));
      }
      mapped.unit = statistic === 'cv' ? (compare ? 'percentage points' : '%') : units;
      const period = year === 'all' ? statisticLabels[statistic] + ' · All Years' : year;
      const scenario = [...(ctx.omniScenarios || []), ...(ctx.omniContrasts || [])].find(row => row.path === path);
      mapped.heading = [kind === 'hill' ? 'Hillslopes' : 'Channels', compare && 'Base minus ' + (scenario?.name || 'scenario'),
        !independent && constituent.selectedOptions[0].text, label + ' (' + mapped.unit + ')', period].filter(Boolean).join(' · ');
      item.mapped = mapped;
      renderLegend(item.legend, mapped);
      const feature = kind === 'hill' ? 'hillslope' : 'channel';
      const count = mapped.topaz.size;
      item.status.textContent = count
        ? count + ' ' + feature + (count === 1 ? '' : 's') + ' with data.'
        : 'No data for this selection.';
      applyLayers();
    } catch (error) {
      if (!signal.aborted) {
        item.status.textContent = 'Results unavailable. Reload the dashboard if the run changed.';
        item.retry.hidden = false;
      }
    }
  }

  function refresh() {
    const target = targets[getState().currentScenarioPath || ''];
    message.textContent = target ? '' : 'No current pollutant results for this run.';
    constituent.disabled = report.hidden = !target;
    if (target) report.href = target.report;
    else report.removeAttribute('href');
    options(constituent, (target?.constituents || []).map(row => [row.id, row.name + ' (' + row.id + ')']));
    for (const item of Object.values(views)) {
      options(item.year, [['all', 'All Years'], ...(target?.years || []).map(year => [year, String(year)])]);
    }
    return Promise.all([refreshView('hill'), refreshView('channel')]);
  }

  function layer(kind) {
    const isHill = kind === 'hill';
    const data = isHill ? getState().subcatchmentsGeoJson : getState().channelsGeoJson;
    const { mapped, toggle } = views[kind];
    if (!data || !mapped || !toggle.checked) return null;
    function color(feature) {
      const value = lookup(feature, mapped);
      if (!Number.isFinite(value)) return [169, 169, 169, 195];
      const fraction = mapped.max ? value / mapped.max : 0;
      return mapped.diverging ? rdbuColor((fraction + 1) / 2) : viridisColor(fraction);
    }
    return new deck.GeoJsonLayer({ id: toggle.id, data, pickable: true, stroked: true, filled: true,
      lineWidthUnits: 'pixels', getLineWidth: () => isHill ? 0.5 : 3, getFillColor: color,
      getLineColor: isHill ? [65, 65, 65, 135] : color,
      updateTriggers: { getLineColor: [mapped], getFillColor: [mapped] } });
  }

  function tooltip(info) {
    const item = Object.values(views).find(v => info?.layer?.id?.startsWith(v.toggle.id));
    if (!info?.object?.properties || !item?.mapped) return null;
    const value = lookup(info.object, item.mapped);
    const properties = info.object.properties;
    const id = properties.WeppID ?? properties.wepp_id;
    const feature = id == null ? '' : (item === hill ? 'Hillslope ' : 'Channel ') + id + ' — ';
    return { text: item.mapped.heading + '\n' + feature +
      (value == null ? 'No data' : formatFlux(value) + ' ' + item.mapped.unit) };
  }

  hill.toggle.onchange = () => {
    if (hill.toggle.checked) deselectOtherLayers();
    refreshView('hill');
  };
  channel.toggle.onchange = () => refreshView('channel');
  constituent.onchange = refresh;
  subscribe(['currentScenarioPath', 'comparisonMode'], refresh);
  refresh();
  return { hill, channel, controls, layer, tooltip, refresh, deselect };
}
