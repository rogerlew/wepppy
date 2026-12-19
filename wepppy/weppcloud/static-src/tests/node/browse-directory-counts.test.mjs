import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const template = new URL('../../../routes/browse/templates/browse/_directory_counts.htm', import.meta.url);
const script = readFileSync(template, 'utf8').split('<script>')[1].split('</script>')[0];
const href = 'https://app.test/weppcloud/batch/example/browse/runs/?sort=name&page=2';
function render(names) {
  const window = Object.assign(new EventTarget(), { location: { href }, TextDecoderStream });
  const cells = names.map(directoryCount => ({
    dataset: { directoryCount }, textContent: '—', removeAttribute() {}
  }));
  const requests = [];
  let stream;
  const body = new ReadableStream({ start(controller) { stream = controller; } });
  const done = vm.runInNewContext(script, {
    window, document: { querySelectorAll: () => cells }, URL, AbortController, TextDecoderStream,
    fetch(url, options) {
      requests.push({ url, options });
      return new Response(body, { headers: { 'Content-Type': 'application/x-ndjson' } });
    }
  });
  return { window, cells, requests, done, stream, write: s => stream.enqueue(new TextEncoder().encode(s)) };
}

test('one fetch preserves page selection and updates matching rows before EOF', async () => {
  const { cells, requests, done, stream, write } = render(['a%20b', 'slow', 'missing']);
  assert.equal(requests.length, 1);
  assert.equal(requests[0].url.href, href + '&_browse_counts=1');
  assert.equal(requests[0].options.mode, 'same-origin');
  assert.equal(requests[0].options.redirect, 'error');
  write('{"name":"old","count":5}\n{"name":"a%');
  write('20b","count":1}\n{"name":"missing","count":-3}\n');
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(cells.map(c => c.textContent.trim()), ['1 item', '—', '—']);
  write('{"name":"slow","count":0}\n{"name":"missing","count":6}');
  stream.close();
  await done;
  assert.deepEqual(cells.map(c => c.textContent.trim()), ['1 item', '0 items', '—']);
});

test('file-only pages skip fetching and leaving a directory aborts the fetch', async () => {
  const empty = render([]);
  await empty.done;
  assert.equal(empty.requests.length, 0);
  const active = render(['slow']);
  active.window.dispatchEvent(new Event('pagehide'));
  assert.equal(active.requests[0].options.signal.aborted, true);
  active.stream.close();
  await active.done;
});
