# Review of regression coverage

20 December 2026 UTC. Three reviewers inspected the scientific and operational tests. A second pass checked collection semantics, callers and runtime prerequisites. These findings concern test coverage only. No model or product behavior changes.

## Findings and dispositions

| Finding | Decision |
| --- | --- |
| 220 of 243 treatment soil tests use the same four-layer loam, two versions and two layouts. A grid sample misses an actual second-build Omni failure. | Retain the repeated build, 9002 thinning and 9005 mulch. Keep fast lookup and mutation checks. Full validation covers overrides, missed lookups, header combinations and Armored Bare. |
| Roads tests run one climate and pinned binary, verify inputs and nonempty native output, and leave numerical analysis to a separate step. | Keep the no-traffic single-segment regression, the reference template and remapped four-segment geometry. The full study and analysis remain necessary to discuss sensitivity. No hashed producer changes. |
| The 49 management grid cases repeat preparation on the same fixture. | Use six examples spanning three cover fields, endpoints, a partial value and three treatments. Keep all other 41 cases for retries, real workers, ordering and input validation. |
| Large-profile generation and lineage tests repeat real serialization work. | Retain actual multi-segment staging and rejection without clobbering prior bytes, ordinary and opted-in lineage, and missing-proof rejection. Retain all quick boundary tests. |
| The 68 M3 runtime cases skipped on the measured CI host. Two variants of a seven-by-seven basin repeat real source preparation locally. | Keep a fresh run and retry, a climate hard link recreated during publication, and rejection of changed legacy inputs. Keep the separate terrain, science, production and publication tests. Run the full file with WhiteboxTools on affected changes. |
| A mocked 35-second sleep checks only elapsed time. Deployment permutations use simulated CLI commands. | Run the full files for changes affecting these areas. Keep real climate contention, the entire lock suite, deployment plans and Compose checks. Leave domain assertions intact. |
| The PATH CE module skipped browser sweep validation on hosts without Quarto. | Move the CLI prerequisite to the test that actually invokes it. Keep the browser contract in broad discovery. |
| Blanket slow filtering removes unrelated checks and misses costly tests marked as units. | Scope selection to eleven named files. Keep authorization, privacy, archives, vector retention and both publication contracts. |
| A renamed parameter can silently eliminate an example. | Fail broad discovery on missing names within a collected group. Test this with a real subprocess. A new function in a mixed file defaults to full coverage. |
| Shard planning collects files while workers execute explicit file paths. Without intervention the plan could lose the deployment file and expand 912 examples from other files. Isolation repeats could also disagree with per-file runs. | Use full domain selection for the sharded inventory and serial fallback and for isolation repeats. Check both worker counts and isolation against a temporary suite with a fully deferred file. Keep native Disturbed separate. |
| A shard with both an explicit MOFE file and a directory-discovered Disturbed soil file dropped the latter in the parent implementation. | Append all remaining files assigned to the worker, preserving each requested node ID. Exercise the mixed case in a regression test. |

## Risk remaining

The broad command can miss treatment-specific, geometry-specific and operational edge cases. The [domain table](../../../../tests/README.md#when-to-run-each-complete-file) assigns those checks to relevant work, including consumers of shared components. Reviewers must identify affected domains. There is no automatic path classifier. Nightly coverage also exercises the deferred cases. The native Disturbed study keeps its original separate opt-in.

Of 20 recently failed master baselines, 19 had available first-failure records. Nine failures involved the fast publication checks, eight involved insufficient vector disk headroom, one involved a rejected restore and one involved batch deletion. These first failures represent six distinct test IDs. Earlier failures can mask later ones. These records cannot establish a regression escape probability.
