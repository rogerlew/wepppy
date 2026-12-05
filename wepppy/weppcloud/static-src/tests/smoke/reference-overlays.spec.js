import fs from 'node:fs';
import path from 'node:path';
import { test, expect } from '@playwright/test';
import { supportRequest } from './support-request.js';

// Run with --config palouse-agriculture or a disposable two-source preset.
test('configured reference overlays on both new project maps', async ({ context, baseURL }) => {
  test.skip(process.env.SMOKE_REFERENCE_OVERLAYS !== 'true', 'Requires a configured development preset.');
  test.setTimeout(240000);
  const response = await supportRequest.post('/tests/api/create-run', {
    data: { config: process.env.SMOKE_RUN_CONFIG }
  });
  expect(response.status()).toBe(201);
  const { run } = await response.json();
  const base = new URL(run.url, baseURL);
  const clean = base.pathname.replace(/\/$/, '');
  const evidence = process.env.OVERLAY_EVIDENCE_DIR;
  let snapshot;
  try {
    for (const surface of ['run', 'dashboard']) {
      const page = await context.newPage();
      const isRun = surface === 'run';
      const url = new URL(clean + (isRun ? '/' : '/gl-dashboard'), baseURL);
      const tilePattern = '**/dynamicAec_mapTiles_20180309/MapServer/tile/**';
      const requests = [];
      const watch = req => { if (req.url().includes('/dynamicAec_mapTiles_20180309/')) requests.push(req); };
      page.on('request', watch);
      await page.goto(url.href, { waitUntil: 'domcontentloaded' });
      const controls = page.locator('#reference-overlay-controls');
      const boxes = controls.getByRole('checkbox');
      const first = boxes.first();
      await expect(first).toBeAttached();
      await expect(first).not.toBeChecked();
      const definitions = await page.evaluate(() =>
        (window.GL_DASHBOARD_CONTEXT || window.runContext).map.referenceOverlays);
      if (isRun) {
        snapshot = definitions;
        // Optional on-host witness to the exact Ron record used by both pages.
        if (process.env.OVERLAY_RUN_ROOT) {
          expect(run.runid).toMatch(/^[a-zA-Z0-9_-]+$/);
          const file = path.join(process.env.OVERLAY_RUN_ROOT, run.runid.slice(0,2), run.runid, 'ron.nodb');
          const stored = JSON.parse(fs.readFileSync(file,'utf8'))['py/state']._reference_overlays;
          expect(stored).toEqual(snapshot);
          if (evidence) {
            fs.mkdirSync(evidence, {recursive:true});
            fs.writeFileSync(path.join(evidence,'ron-overlays.json'), JSON.stringify(stored,null,2));
          }
        }
      }
      expect(definitions).toEqual(snapshot);
      expect(requests).toHaveLength(0);
      expect(definitions[0].legend).toHaveLength(10);
      // Pin the same geography in both real map instances for the live coverage check.
      await page.evaluate(isRun => {
        if (isRun) window.MapController.getInstance().setView([46.73, -117.18], 10);
        else window.glDashboardDeck.setProps({viewState:{latitude:46.73,longitude:-117.18,zoom:10}});
      }, isRun);
      const tile = page.waitForResponse(r => r.url().includes('/dynamicAec_mapTiles_20180309/') &&
        r.status() === 200, {timeout:60000});
      if (isRun) {
        const picker = page.locator('[data-map-layer-control]');
        await picker.getByRole('button', {name:'Layers'}).click();
        const entry = picker.getByRole('checkbox', {name:definitions[0].label, exact:true});
        const baseLayer = await picker.locator('input[type=radio]:checked').inputValue();
        await entry.check();
        await expect(first).toBeChecked();
        await expect(picker.locator('input[type=radio]:checked')).toHaveValue(baseLayer);
        await first.uncheck();
        await expect(entry).not.toBeChecked();
        await entry.check();
        await picker.getByRole('button', {name:'Layers'}).click();
      } else {
        await first.check();
      }
      const image = await tile;
      expect((await image.body()).subarray(1,4).toString()).toBe('PNG');
      const headers = await image.request().allHeaders();
      expect(headers.cookie).toBeUndefined();
      expect(headers.referer || '').toBe('');
      const legends = page.locator('#reference-overlay-legends');
      await expect(legends.locator('section:visible').getByText('Stable Annual Crop', {exact:true})).toBeVisible();
      const canvas = page.locator(isRun ? '#mapid canvas' : '#gl-dashboard-map canvas').last();
      await page.waitForFunction(isRun => {
        const deck = isRun ? window.MapController.getInstance()._deck : window.glDashboardDeck;
        const layer = deck.layerManager.getLayers().find(l => l.id.startsWith('reference-overlay-'));
        return layer?.isLoaded && layer.state.tileset.selectedTiles.some(t => t.content);
      }, isRun, {timeout:60000});
      if (evidence) {
        fs.mkdirSync(evidence, {recursive:true});
        await canvas.screenshot({path:path.join(evidence, surface + '-caf.png')});
        fs.writeFileSync(path.join(evidence, surface + '-definitions.json'), JSON.stringify(definitions,null,2));
      }
      const nativeTile = page.waitForRequest(req => req.url().includes('/MapServer/tile/15/'));
      await page.evaluate(isRun => {
        if (isRun) window.MapController.getInstance().setView([46.73,-117.18], 16);
        else window.glDashboardDeck.setProps({viewState:{latitude:46.73,longitude:-117.18,zoom:16}});
      }, isRun);
      await nativeTile;
      expect(requests.some(req => req.url().includes('/tile/16/'))).toBe(false);
      if (definitions.length > 1) {
        const second = boxes.nth(1);
        const secondPattern = '**/overlay-acceptance-fixture/tile/**';
        const png = await page.evaluate(() => {
          const tile = document.createElement('canvas');
          tile.width = tile.height = 256;
          const ctx = tile.getContext('2d');
          ctx.fillStyle = '#ff00ff';
          ctx.fillRect(0,0,256,256);
          return tile.toDataURL().split(',')[1];
        });
        await page.route(secondPattern, route => route.fulfill({status:200, contentType:'image/png', body:Buffer.from(png,'base64')}));
        await second.check();
        await first.uncheck();
        await first.check();
        await expect(legends.locator('section:visible h4')).toHaveText([definitions[1].label, definitions[0].label]);
        const changedBase = await page.evaluate(isRun => {
          const deck = isRun ? window.MapController.getInstance()._deck : window.glDashboardDeck;
          const previous = deck.props.layers[0].id;
          if (isRun) window.MapController.getInstance().setBaseLayer('googleSatellite');
          else window.glDashboardSetBasemap('osm');
          // The dashboard retains its base layer ID and changes its data template.
          return isRun ? previous !== deck.props.layers[0].id : deck.props.layers[0].props.data.includes('openstreetmap');
        }, isRun);
        expect(changedBase).toBe(true);
        await expect(first).toBeChecked();
        await expect(second).toBeChecked();
        const ids = await page.evaluate(isRun => (isRun ? window.MapController.getInstance()._deck : window.glDashboardDeck)
          .props.layers.filter(l => l?.id?.startsWith('reference-overlay-')).map(l => l.id.split(':')[0]), isRun);
        expect(ids).toEqual(definitions.map(d => 'reference-overlay-' + d.id));
        await page.waitForFunction(isRun => {
          const deck = isRun ? window.MapController.getInstance()._deck : window.glDashboardDeck;
          return deck.layerManager.getLayers().some(l => l.id.startsWith('reference-overlay-second:') && l.isLoaded);
        }, isRun);
        // Inspect rendered pixels: the opaque upper fixture must cover the CAF imagery.
        const frame = await canvas.screenshot();
        const painted = await page.evaluate(async encoded => {
          const image = new Image(); image.src = 'data:image/png;base64,' + encoded;
          await image.decode();
          const buffer = document.createElement('canvas');
          buffer.width = image.width; buffer.height = image.height;
          const ctx = buffer.getContext('2d'); ctx.drawImage(image,0,0);
          const pixels = ctx.getImageData(0,0,image.width,image.height).data;
          let count = 0;
          for(let i=0; i<pixels.length; i+=4) {
            if(pixels[i]>245 && pixels[i+1]<10 && pixels[i+2]>245) count++;
          }
          return count;
        }, frame.toString('base64'));
        expect(painted).toBeGreaterThan(1000);
        if (evidence) fs.writeFileSync(path.join(evidence,surface+'-stack.png'),frame);
        await page.route(tilePattern, route => route.fulfill({status:503, body:''}));
        await first.uncheck();
        await first.check();
        await expect(controls.getByText(/some tiles could not be loaded/)).toBeVisible();
        await first.uncheck();
        await expect(second).toBeChecked();
        await expect(legends.locator('section:visible h4')).toHaveText([definitions[1].label]);
        await page.unroute(tilePattern);
        let redirectedRequests = 0;
        const redirected = '**/redirected-reference-test';
        await page.route(redirected, route => { redirectedRequests++; return route.fulfill({status:204}); });
        await page.route(tilePattern, route => route.fulfill({
          status:302, headers:{Location:'https://tiles.arcgis.com/redirected-reference-test'}
        }));
        await first.check();
        await expect(controls.getByText(/some tiles could not be loaded/)).toBeVisible();
        expect(redirectedRequests).toBe(0);
        await first.uncheck();
        await page.unroute(redirected);
        await second.uncheck();
        await page.unroute(tilePattern);
      } else {
        await first.uncheck();
      }
      await expect(legends).toBeHidden();
      page.off('request',watch);
      await page.close();
      const reopened = await context.newPage();
      await reopened.goto(url.href, {waitUntil:'domcontentloaded'});
      await expect(reopened.locator('#reference-overlay-controls input').first()).not.toBeChecked();
      await reopened.close();
    }
  } finally {
    await supportRequest.delete('/tests/api/run/' + run.runid);
  }
});
