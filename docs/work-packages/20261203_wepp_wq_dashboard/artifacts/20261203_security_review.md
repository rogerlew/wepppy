# WEPP-WQ results security review

2026-12-03 UTC. The independent security reviewer inspected the discovery helper, dashboard route and template, browser query builder, and physical source validation in Query Engine. The implementation touches public read and file selection, which warrant dedicated review under the package standard.

| Surface | Disposition |
| --- | --- |
| Project discovery | Existing project authorization precedes discovery. The helper only returns existing run-local chemistry targets in baseline scope. An unreadable optional result is logged locally and other targets remain available. |
| Direct Omni child and legacy pup URLs | The requested child location must match the resolved active root. Regular and aliased child roots and missing or aliased files have explicit regression checks. The reviewer independently confirmed discovery for the directly opened agriculture_201 child. |
| Query execution | Query Engine authorizes the project and target independently. The chemistry path cannot point at a different physical dataset, even when the other path is readable in the parent project. The regression test uses an actual catalog and Parquet files. |
| Input and rendering | The six metric expressions are fixed. Numeric coordinate IDs are validated before composing the depth selector. New result and scenario text is rendered with DOM text nodes. |
| Shared results | An anonymous public reader completed the candidate browser workflow. Private child chemistry was also read through the existing authorized parent team cookie in an isolated HTTP test. The unauthenticated private request was denied. |

The reviewer rechecked the two discovery findings after repair and closed them. No medium or high finding remains. No project roles, feature grants, data files or membership records were changed for live validation.
