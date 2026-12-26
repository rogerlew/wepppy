# Render Markdown privately in the browser

## Purpose and context

A visitor to /weppcloud/utilities/md-to-html/ should be able to disconnect after the converter is ready, convert Markdown and copy HTML. The starting page posted to Flask. Keep direct API clients working and remove the page's connection to the endpoint.

## Progress

- [x] 2026-12-26 17:00 UTC. Scoped the change and prepared the contract.
- [x] 2026-12-26 17:01 UTC. Committed the independent reviews and contract.
- [x] 2026-12-26 17:06 UTC. Wired the browser and validated the built distribution.
- [x] 2026-12-26 17:08 UTC. Recorded passing independent reviews and local results.

## Surprises & Discoveries

The similarly named npm comrak package uses an older parser. The selected comrak-wasm binding uses the same Rust version as Python.

## Decision Log

On 2026-12-26 Codex scoped privacy to document processing. Preserve existing image markup in clipboard HTML for compatibility. Avoid any upload fallback on load failure.

## Plan of work and milestones

First amend docs/ui-docs/contracts/interfaces-utilities.md and commit the reviewed decision alone. Then change the Markdown assertions in wepppy/weppcloud/static-src/tests/smoke/public-utilities.spec.js, pin the browser dependency in that frontend's package files and copy the module, binary and license through scripts/build.mjs. In wepppy/weppcloud/templates/utilities/md-to-html.htm remove form submission and label local processing. In wepppy/weppcloud/static/js/utilities/md-to-html.js initialize the module on page load, guard byte limits and reuse the inert preview and copy actions. Finally verify the rendered page against the generated files and review the actual results.

## Concrete steps and acceptance

From wepppy/weppcloud/static-src run npm ci --legacy-peer-deps and npm run build. Serve the Utilities blueprint with the built vendor directory under /weppcloud/static. Run SMOKE_BASE_URL=http://127.0.0.1:8765 npm run smoke -- public-utilities.spec.js -g 'Markdown|copies the same conversion'. Verify a real local conversion of formatted Markdown, inspect clipboard bytes, disconnect and check request counts, edit and retry. Confirm missing WebAssembly leaves the editor available. Retain the commands and evidence under this package's artifacts.

## Interfaces, idempotence and recovery

WebAssembly runs compiled Rust in the browser. Initialize comrak-wasm 0.0.13 with its default initializer and call markdownToHtml(text, options) for HTML. Rebuilding replaces dist and leaves project data untouched. Restore the matching static assets if loading fails. Keep the document available for manual copy.

## Outcomes & Retrospective

The implementation at 43f19f4d0 passed four browser cases in each local session, six exact comparisons against Python at both widths, the frontend suite and 13 API cases. The shared test image lacked prerequisites for broad pytest. See the [tracker](../../tracker.md) for evidence and limitations. No deployment.

Created 2026-12-26 UTC to separate browser processing from API compatibility.

Updated 2026-12-26 17:08 UTC to record local outcomes and close the plan.
