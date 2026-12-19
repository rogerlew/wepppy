/* global d3 */
(() => {
  'use strict';
  const byId = name => document.getElementById('pollutant-' + name);
  const plot = byId('plot');
  if (!plot) return;
  const chart = byId('chart');
  const readout = byId('readout');
  const from = byId('start');
  const through = byId('end');
  const mode = byId('mode');
  const constituent = byId('id');
  const lines = [...plot.querySelectorAll('[data-series]')];
  const iso = d3.utcFormat('%Y-%m-%d');
  const parseDay = d3.utcParse('%Y-%j');
  const fmt = d3.format('.5~g');
  const delivery = { label: 'kg/day', scale: 1 };
  const concentration = { label: 'mg/L', scale: 1 };
  const tableNumber = d3.format('.6~g');
  let rows = [];
  let request;
  let width;

  function applyUnits(client) {
    const preferences = client.getPreferencePayload();
    const mass = preferences['sm-weight'];
    const annual = preferences['sm-weight-annual'];
    // Each daily delivery is a mass for one day. Unitizer keeps annual rates separate.
    delivery.label = mass + '/day';
    delivery.scale = client.convert(1, 'kg', mass);
    concentration.label = preferences['sm-concentration'];
    concentration.scale = client.convert(1, 'mg/L', concentration.label);
    mode.querySelector('[value="delivery"]').textContent = 'Delivery (' + delivery.label + ')';
    mode.querySelector('[value="concentration"]').textContent = 'Concentration (' + concentration.label + ')';
    byId('annual-unit').textContent = annual;
    byId('mass-unit').textContent = mass;
    for (const cell of document.querySelectorAll('[data-pollutant-unit]')) {
      const unit = cell.dataset.pollutantUnit;
      cell.textContent = tableNumber(client.convert(Number(cell.dataset.value), unit, unit === 'kg' ? mass : annual));
    }
    render();
  }

  function dates() {
    return [from, through].map(input => d3.utcParse('%Y-%m-%d')(input.value));
  }

  function render() {
    if (!rows.length || !from.value || !through.value || !from.validity.valid || !through.validity.valid || from.value > through.value) return;
    const visible = lines.filter(box => box.checked && !box.parentElement.hidden);
    chart.replaceChildren();
    readout.textContent = visible.length ? '' : 'Select at least one series.';
    if (!visible.length) return;
    width = chart.clientWidth;
    const right = Math.max(width, 250) - 18;
    const left = 76;
    const svg = d3.select(chart).append('svg').attr('width', '100%').attr('height', 427)
      .attr('role', 'img').attr('aria-label', constituent.selectedOptions[0].text + ' · ' + mode.selectedOptions[0].text);
    const focus = svg.append('g');
    const overview = svg.append('g').attr('transform', 'translate(0,330)');
    const unit = mode.value === 'delivery' ? delivery : concentration;
    const value = (d, box) => {
      const raw = d[Number(box.dataset.series) + 1];
      return raw === null ? null : raw * unit.scale;
    };

    function draw(group, samples, height, main) {
      const domain = [samples[0][0], samples[samples.length - 1][0]];
      if (samples.length === 1) domain[1] = d3.utcDay.offset(domain[0], 1);
      const x = d3.scaleUtc().domain(domain).range([left, right]);
      const max = d3.max(samples, d => d3.max(visible, box => value(d, box)));
      const y = d3.scaleLinear().domain([0, max || 1]).nice().range([height, 12]);
      group.selectAll('*').remove();
      const ticks = Math.max(1, Math.floor((right - left) / 94));
      const axis = d3.axisBottom(x).ticks(ticks);
      if (samples.length <= ticks) axis.tickValues(samples.map(row => row[0])).tickFormat(d3.utcFormat('%b %d'));
      group.append('g').attr('transform', 'translate(0,' + height + ')').call(axis);
      if (main) {
        group.append('g').attr('transform', 'translate(' + left + ',0)')
          .call(d3.axisLeft(y).ticks(6, '.3~g'));
      }
      for (const box of visible) {
        const line = d3.line().defined(d => Number.isFinite(value(d, box)))
          .x(d => x(d[0])).y(d => y(value(d, box)));
        group.append('path').attr('d', line(samples)).attr('stroke', box.dataset.color)
          .attr('stroke-dasharray', box.dataset.dash || null)
          .attr('fill', 'none').attr('stroke-linecap', 'round').attr('stroke-width', main ? 2 : 1.5);
      }
      if (main) {
        readout.textContent = max === undefined ? 'No flow during the selected period.' : '';
        const cursor = group.append('line').attr('stroke', 'currentColor').attr('y2', height).attr('visibility', 'hidden');
        group.append('rect').attr('x', left).attr('width', right - left).attr('height', height)
          .attr('fill', 'transparent').on('pointermove', event => {
            const d = samples[d3.bisector(row => row[0]).center(samples, x.invert(d3.pointer(event)[0]))];
            cursor.attr('x1', x(d[0])).attr('x2', x(d[0])).attr('visibility', 'visible');
            readout.textContent = [iso(d[0]), ...visible.map(box => {
              const v = value(d, box);
              return box.parentElement.textContent.trim() + ' ' + (Number.isFinite(v)
                ? fmt(v) + ' ' + unit.label : '—');
            })].join(' · ');
          });
      }
      return x;
    }

    const x = draw(overview, rows, 66, false);
    const index = d3.bisector(d => d[0]).center;
    const drawFocus = range => {
      const [first, last] = range.map(date => index(rows, date));
      from.value = iso(rows[first][0]);
      through.value = iso(rows[last][0]);
      draw(focus, rows.slice(first, last + 1), 286, true);
    };
    const brush = d3.brushX().extent([[left, 0], [right, 66]])
      .on('brush end', event => drawFocus(event.selection ? event.selection.map(x.invert) : x.domain()));
    overview.append('g').call(brush).call(brush.move, dates().map(x));
  }

  function reset() {
    from.value = from.min;
    through.value = through.max;
    render();
  }

  async function load() {
    request?.abort();
    const pending = new AbortController();
    request = pending;
    rows = [];
    chart.replaceChildren();
    readout.textContent = 'Loading daily results…';
    lines[2].parentElement.hidden = mode.value === 'concentration';
    byId('concentration').hidden = mode.value !== 'concentration';
    const url = new URL(plot.dataset.url, location.href);
    url.searchParams.set('mode', mode.value);
    url.searchParams.set('id', constituent.value);
    url.searchParams.set('generation', plot.dataset.generation);
    try {
      const response = await fetch(url, { signal: pending.signal, cache: 'no-store' });
      if (!response.ok) throw new Error();
      const payload = await response.json();
      if (pending.signal.aborted) return;
      if (payload.generation !== plot.dataset.generation || !payload.rows.length) throw new Error();
      rows = payload.rows.map(([year, day, ...values]) => [parseDay(String(year).padStart(4, '0') + '-' + day), ...values]);
      from.min = through.min = iso(rows[0][0]);
      from.max = through.max = iso(rows[rows.length - 1][0]);
    } catch (error) {
      if (!pending.signal.aborted) readout.textContent = 'Daily results unavailable. Reload the report to try again.';
      return;
    }
    if (!from.value || !through.value || !from.validity.valid || !through.validity.valid || from.value > through.value) reset();
    else render();
  }

  for (const field of [from, through]) {
    field.addEventListener('change', () => {
      if (!field.value || !field.validity.valid || from.value > through.value) {
        readout.textContent = 'Enter a valid range within the simulation dates.';
        return;
      }
      render();
    });
  }
  byId('reset').addEventListener('click', reset);
  for (const box of lines) box.addEventListener('change', render);
  mode.addEventListener('change', load);
  constituent.addEventListener('change', load);
  new ResizeObserver(() => { if (width !== chart.clientWidth) render(); }).observe(chart);
  load();
  window.UnitizerClient.ready().then(client => {
    client.syncPreferencesFromDom(document);
    document.addEventListener('unitizer:preferences-changed', () => applyUnits(client));
    applyUnits(client);
  });
})();
