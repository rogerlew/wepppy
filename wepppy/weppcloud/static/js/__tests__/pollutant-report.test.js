/* eslint-env node, jest */
const fs = require('node:fs');
const path = require('node:path');
const read = filename => fs.readFileSync(path.join(__dirname, '..', filename), 'utf8');
const byId = name => document.getElementById('pollutant-' + name);
const flush = () => new Promise(resolve => setTimeout(resolve, 0));

function mount(year) {
    document.body.innerHTML = `
      <div id="pollutant-plot" data-url="/query/" data-generation="abc">
        <select id="pollutant-id"><option>P</option><option>N</option></select>
        <select id="pollutant-mode"><option>delivery</option><option>concentration</option></select>
        <label><input type="checkbox" checked data-series="0">Total</label>
        <label><input type="checkbox" checked data-series="1">In water</label>
        <label><input type="checkbox" checked data-series="2">On sediment</label>
        <div id="pollutant-concentration"></div>
        <div id="pollutant-chart"></div><div id="pollutant-readout"></div>
        <input type="date" id="pollutant-start"><input type="date" id="pollutant-end">
        <button id="pollutant-reset"></button>
      </div>`;
    window.ResizeObserver = class { observe() {} };
    window.fetch = jest.fn(async url => {
        const rows = [58, 59, 60, 61, 62].map(day => [year, day, ...(url.searchParams.get('mode') === 'delivery'
            ? [3, 1, 2] : day === 60 ? [null, null] : [6, 2])]);
        return {ok: true, json: async () => ({generation: 'abc', rows})};
    });
    window.eval(read('d3.js'));
    window.eval(read('pollutant-report.js'));
}

async function change(name, value) {
    byId(name).value = value;
    byId(name).dispatchEvent(new Event('change'));
    await flush();
}

test('uses daily rows, leaves dry gaps in both panes and keeps the brush dates when changing constituent', async () => {
    mount(2000);
    await flush();
    expect(byId('end').value).toBe('2000-03-02');
    expect(byId('chart').querySelector('.selection')).not.toBeNull();
    await change('mode', 'concentration');
    const paths = byId('chart').querySelectorAll('path[stroke-linecap=round]');
    expect(paths).toHaveLength(4);
    for (const line of paths) expect(line.getAttribute('d').match(/M/g)).toHaveLength(2);
    await change('start', '2000-02-29');
    await change('end', '2000-02-29');
    await change('id', 'N');
    expect(byId('readout').textContent).toMatch(/No flow/);
    expect(byId('start').value).toBe('2000-02-29');
    expect(Object.fromEntries(window.fetch.mock.calls.at(-1)[0].searchParams))
        .toEqual({id: 'N', generation: 'abc', mode: 'concentration'});
    byId('reset').click();
    expect(byId('start').value).toBe('2000-02-27');
});

test('preserves simulation year 1', async () => {
    mount(1);
    await flush();
    expect(byId('start').value).toBe('0001-02-27');
    expect(byId('end').value).toBe('0001-03-03');
});
