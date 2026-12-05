# Configured overlays security review

2026-12-05 00:54 UTC. Independent read-only security reviewer examined project creation, snapshot trust, browser egress, evidence retention and the proposed contract on branch `docs/config-map-overlays`. Triage is high because the browser contacts a configurable external service. See the [correctness review](20261204_correctness_review.md) for valid-state coverage.

| Severity | Finding | Design disposition and implementation gate |
| --- | --- | --- |
| High | Legacy create fields and embedded config-token overrides can alter sections. ArcGIS also hosts multiple publishers on one origin. | Resolve only trusted preset/default values. Reject overlay overrides before allocation, including DEFAULT inheritance paths. Verify writer-on/off, ordinary Builder, fork/restore and unrelated allowed overrides. Enforce approved origins independently before browser fetch. |
| Medium | A tile redirect or referrer can disclose run context. | Fetch with credentials omitted, no referrer and redirects rejected. Credit links also suppress referrers. Disclose IP and viewport exposure when imagery is requested. Verify a normal CAF response, a refused redirect, credential/referrer omission and safe text/links. |
| Medium | Full page contexts or network traces could expose unrelated project data. | Use disposable projects. Retain overlay-only extracts, sanitized request metadata and cropped images. Exclude private run identifiers, tokens, cookies and full browser traces. |

Design findings incorporated. The reviewer observed a first-hop CAF HTTP 200 PNG and CORS for the WEPPcloud origin on the Pullman tile. Implementation security sign-off is pending direct valid/hostile request tests, safe rendering tests, authorization parity and browser/network evidence. No server proxy, filesystem fetching, new mutation endpoint or worker is in scope. Close all medium/high implementation findings before release.

2026-12-05 00:56 UTC — The independent security reviewer re-read the contract, plan and this disposition and confirmed all three findings closed at the design level.

## Implementation verdict

2026-12-05 UTC — The independent security reviewer signed off on the implementation at 2a567f4a7. Validated empty snapshots now reach Ron directly. Unsafe credit/legend values are isolated per entry, reference and destination URLs are checked, and the real browser refused redirects and omitted credentials and referrer information. The low-severity null-entry robustness observation was also fixed and tested in 406af2158. No medium or high security findings remain. [Forest evidence](implementation_validation.md)
