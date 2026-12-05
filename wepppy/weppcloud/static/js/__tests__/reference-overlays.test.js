/* eslint-env node, jest */
const fs = require('node:fs');
const path = require('node:path');

const source = {
    label: 'CAF', id: 'first', visible: false, max_zoom: 15, opacity: 0.74,
    url: 'https://tiles.arcgis.com/service/{z}/{y}/{x}', credit: 'CAF',
    credit_url: 'https://www.cafltar.org/', legend: [{ color: '#247400', label: 'Crop' }]
};
const deck = { TileLayer: class { constructor(props) { this.props = props; } } };
function mount(sources) {
    document.body.innerHTML = '<div id="reference-overlay-controls"></div><div id="reference-overlay-legends"></div>';
    window.eval(fs.readFileSync(path.join(__dirname, '../reference-overlays.js'), 'utf8'));
    return window.ReferenceOverlays.mount(deck, sources, jest.fn());
}

test('reverse toggles retain config order, independent legend and fresh retry state', () => {
    const controls = mount([source, { ...source, id: 'second', label: 'Second' }]);
    const [a, b] = document.querySelectorAll('input');
    expect(controls.layers()).toEqual([]);
    b.click(); a.click();
    const [first, second] = controls.layers();
    expect(first.props.id).toContain('first');
    expect(second.props.id).toContain('second');
    expect([...document.querySelectorAll('section:not([hidden]) h4')].map(el => el.textContent)).toEqual(['Second', 'CAF']);
    first.props.onTileError(new Error());
    expect(document.getElementById(a.getAttribute('aria-describedby')).textContent).toContain('CAF:');
    a.click(); a.click();
    first.props.onTileError(new Error());
    expect(document.getElementById(a.getAttribute('aria-describedby')).textContent).toBe('');
    expect(controls.layers()[0].props.id).not.toBe(first.props.id);
    expect(controls.layers()[1]).toBe(second);
});

test('only active layers request approved XYZ images and distinguish empty coverage from failure', async () => {
    window.fetch = jest.fn().mockResolvedValue({ status: 404 });
    const controls = mount([source]);
    expect(window.fetch).not.toHaveBeenCalled();
    document.querySelector('input').click();
    const layer = controls.layers()[0].props;
    const params = { index: { x: 178, y: 361, z: 10 }, signal: new AbortController().signal };
    expect(layer.maxZoom).toBe(15);
    await expect(layer.getTileData(params)).resolves.toBeNull();
    expect(window.fetch).toHaveBeenCalledWith('https://tiles.arcgis.com/service/10/361/178',
        { signal: params.signal, mode: 'cors', credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error' });
    window.fetch.mockResolvedValue({ status: 204 });
    await expect(layer.getTileData(params)).resolves.toBeNull();
    window.fetch.mockResolvedValue({ status: 500, ok: false });
    await expect(layer.getTileData(params)).rejects.toThrow();
    window.fetch.mockClear();
    const bad = mount([{ ...source, visible: true, url: 'https://example.org/{z}/{y}/{x}' }]);
    await expect(bad.layers()[0].props.getTileData(params)).rejects.toThrow('Unapproved');
    expect(window.fetch).not.toHaveBeenCalled();
});

test('malformed saved legend is isolated and literal text is rendered safely', () => {
    const controls = mount([null, { ...source, credit_url: 'invalid' },
        { ...source, id: 'safe', visible: true, label: '<img onerror=bad>' }]);
    expect(document.querySelector('input').disabled).toBe(true);
    expect(controls.layers()).toHaveLength(1);
    expect(document.querySelectorAll('img')).toHaveLength(0);
});
