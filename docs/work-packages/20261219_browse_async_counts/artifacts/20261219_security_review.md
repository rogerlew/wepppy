# Security review

High impact because the public route reads filesystem metadata. Independent
reviewer counts_contract_security approved the correction at 19:02 UTC on
2026-12-19. Checked 654815500, preimplementation checkpoint c3fbdc088 and the
working tree on fix/browse-async-counts. See [correctness](20261219_correctness_review.md)
and [validation](../tracker.md#local-execution-2026-12-19-utc).

## Findings and verdict

The initial implementation inherited an unsafe choice of batch policy from a
configuration value. Closed the high finding by using the matched route in
Browse, counts and schema. Run ownership uses the same canonical Omni ID as
the run authorizer. This restores the existing route distinction in
docs/schemas/weppcloud-browse-auth-contract.md, including the route matrix,
group scope and root-only rules. No authentication policy was added.
Regressions distinguish ordinary config named batch, actual batch routes,
Omni ownership, sensitive aliases, hidden files and root access. No remaining
medium or high findings.

## Surface checks

- Valid states and authorization. Count GETs repeat existing run or group
  checks before page selection. The server alone chooses directories.
  Anonymous public, private redirect, owner and root cases were exercised.
- Credentials and logging. Same-origin GET, redirects rejected by client,
  private no-store NDJSON. Slow warnings use run, relative path, phase and
  elapsed time. Regression excludes query data and absolute paths.
- Input and output. Reuse existing selection, URL segmentation and escaping.
  The browser assigns integer counts through textContent on matching rows.
  Incomplete, negative and stale records cannot change unrelated rows.
- Filesystem. Check logical and resolved access, use a non-following
  directory open and verify the opened target before enumeration.
  Replacement links, sensitive descendants, recorder and escaping links
  have direct filesystem coverage. Missing descriptor access leaves a dash.
- Concurrency and integrity. One page per fetch, three threads per worker,
  no mutation or new lock. Confirmed a disconnected request stops refilling
  through Caddy and Chromium. Already executing system calls may finish.
- No queue, subprocess, external network destination, agent tooling, supply
  chain, secrets, deployment configuration or generated artifact changes.

## Residual risk

No production traffic or private run was used for the browser experiment.
The limit is per process. Verify real storage load separately at rollout.
