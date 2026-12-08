# WEPP feature and fork lineage

Status: Open, 2026-12-08 UTC (started 2026-12-07 Pacific).

## Purpose and scope

Document WEPP computational variants, emphasizing WEPP-UI -> groundwater/baseflow -> WEPP-Forest. Track feature origins and incorporation, people and roles, institutions, dates, funding, and cited evidence. The agreed structure is scope/terminology, variant inventory, forest lineage, feature incorporation, diagrams, people/institutions/funding, USDA consolidation/open-science policy context, unresolved questions, and references, supported by an evidence ledger.

Completed bounded milestones include a detailed WEPP-WTM summary, an unchanged archived copy of the user-provided dissertation, and a cited section on USDA consolidation objectives and software/open-science policies. The full nine-section report draft, variant inventory, feature table, unified dated branch/merge figure, contributor/funding records, and evidence ledger are now complete. A direct source audit now provides a reproducible snapshot matrix, DEP patch attribution, and WQ fork/build ancestry. Exhaustive historical verification remains open for records explicitly marked unresolved. Durable documentation lives in `docs/wepp-feature-lineage/`; see its research brief for evidence rules and starting sources.

## Acceptance and complexity budget

Reuse Markdown, Mermaid, Git, and the repository's PDF Git LFS rule. No new dependencies, runtime changes, or infrastructure. A reader must be able to follow citations to the archived dissertation, understand the substantive hydrologic changes, and distinguish reported implementation from source verification. Validate the archive by SHA-256 and PDF readback, inspect critical scanned pages, check links and staged contents, and commit only task files.

Security impact: none. Dedicated security review: not required; documentation and archival source only. No production or parameterization change. Generated artifact validation is limited to the copied PDF and authored research documents; no runtime output claim applies.
