# Pure task submission panels

## Progress

Reviewed the contract, implemented the shared reset, wired dispatch paths and rebuilt the browser bundle. Checked rendered forms, JavaScript behavior and a browser button click.

## Surprises & Discoveries

Restoration uses the same job-ID setter as submission. The setter cannot distinguish the two. Climate and Landuse previously preserved reports explicitly.

## Decision Log

Clear on dispatch after local validation. Keep controls and saved input metadata. Use the submitting form and its bound body references.

## Outcomes & Retrospective

The shared reset clears custom and standard Summary bodies and Exceptions. Delayed error enrichment is discarded after clearing. See the package tracker for validation and the independently reproduced full-suite failure.
