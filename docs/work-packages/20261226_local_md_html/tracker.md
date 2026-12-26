# Browser Markdown tracker

Opened 2026-12-26 17:00 UTC at `ef5fa09bcb5f9050331274dc59f9f7b14ed88259`. [Brief](package.md) · [Execution plan](prompts/completed/implementation.md) · [Contract decision](artifacts/20261226_contract_decision.md)

## Progress

Independent reviews passed. Contract checkpoint `ce2cfc6ce14b7e23900dd07ef3684d56e4ce2853` precedes implementation. Local verification complete. Cross-platform testing belongs to the operator before deployment.

## Local validation

2026-12-26 17:06 UTC. Production assets from a clean install passed [dependency readback](artifacts/dependency.md). Mounted the real Utilities blueprint, templates and static folder at /weppcloud in a temporary local Flask app. Used an anonymous session on port 8765 and a synthetic Flask-Login session on 8766. The latter exercised the signed-in shell, without production login or a heartbeat backend. Its startup heartbeat carried no document. No shared stack changes.

In wepppy/weppcloud/static-src ran `SMOKE_BASE_URL=http://127.0.0.1:8765 npm run smoke -- public-utilities.spec.js -g 'Markdown|copies the same conversion'` and repeated on 8766. Four passed per session in Linux Chromium. The new test had failed on the original page's missing credit. Verified zero requests during online and offline rendering and copy, no sentinel in local or session storage, console or URL, inert images and raw HTML suppression, clipboard readback and denial, stale output clearing, limits, recovery and blocked binary. Separately matched the exact HTML of six samples from wepppy.markdown_render in both sessions and widths. Covered Unicode and literal templates, task lists and strikethrough, a table, autolink, fenced Python, image and link. Confirmed offline source clipboard bytes. Inspected [light desktop](artifacts/1440.png) and [dark narrow](artifacts/390.png) captures. Citation wraps before input, controls remain visible and preview stacks without horizontal page overflow.

Candidate wctl run-npm lint and test passed (1,167 Jest and 11 Node tests). The isolated Python image lacked comrak and the host environment had an older Flask. With repository pins comrak-ext 0.2.8, Flask 3.1.3, Werkzeug 3.1.6 and Flask-WTF 1.2.1 in a temporary Python path, `python -m pytest tests/weppcloud/test_public_utilities.py -q` passed all 13. Broad preflight lacked container Chromium, both native shape parsers and Python comrak. No broad pytest result claimed.

## Closure

2026-12-26 17:08 UTC. Local implementation `43f19f4d020f2126daf11e7a30266d230b782bd1` followed the reviewed contract. [Correctness](artifacts/20261226_correctness_review.md) and [security](artifacts/20261226_security_review.md) passed. The initialized browser binding reported Comrak 0.59.0. Missing loader, disabled JavaScript and simulated rendering failure were also checked. Broad `wctl run-pytest tests --maxfail=1` stopped before collection at the prerequisites above. No changes to the shared environment, publication or deployment.
