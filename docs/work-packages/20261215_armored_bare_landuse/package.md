# Armored Bare and the selected land use

Completed locally on 15 December 2026 at 19:16 UTC. This [contract amendment](../../ui-docs/contracts/armored-bare.md#assignment-boundary) supersedes the earth-cover recommendation in the [previous study](../20261215_armored_bare_validation/package.md). Scope is validation and design for modelers and developers. Security impact is none for this read-only study. No dedicated security review is required. The complexity budget is existing local tools and retained data. No runtime, management file, default or scientific parameter changed.

## Who decides

Soils identifies outcrop from soil evidence. Disturbed decides whether to apply Armored Bare from the current land-use selection at the hillslope or overland flow element. Two segments can share the same soil while one stays Shrub and the other receives Armored Bare. A selected Bare class remains eligible even when SSURGO reports shrubs. Changing the selection to forest removes any automatic armor on rebuild. Preserve the underlying selection. Survey cover supplies no vote in either decision.

The [map and locale contract](../../ui-docs/contracts/armored-bare.md#management-maps-and-locale-scope) requires Armored Bare in all bundled maps. Limit automatic detection, assignment and the Soils advanced option to the **Continental United States** base profile with Disturbed enabled. Keep the [configurable default](../../ui-docs/contracts/armored-bare.md#default-saved-preference-and-effective-state) subordinate to that scope.

## Recheck of soil evidence

Retain the earlier experimental requirements for a consociation with complete component percentages totaling 100, all major flags known and only one major component. Require that major component itself to exceed 50%, have the normalized name Rock outcrop and kind Miscellaneous area, and have R, representative BR or lithic bedrock at zero depth. Keep the earlier extraction and disturbance name exclusions. Allow alternative map names. This remains a research screen. The service queries still lack major flags, unit and component kinds, representative texture status and restriction depth. Earth cover can be omitted from future queries.

Using the previous October 2026 national release and paired build evidence, the [recheck](artifacts/recheck.py) reproduced the earlier 193 units without the map-name prefix requirement, including all 172 prefix matches and 21 other names. The earlier cover requirement retained only 60 of these 193. Replacing every component's survey cover with missing values, then shrubs, then barren rock gave exactly the same 193 map and component key pairs. The [individual results](artifacts/outcrops.csv) keep cover for comparison only.

| Survey sample | Outcrop candidates | Matching base component | Different component | No valid soil |
| --- | ---: | ---: | ---: | ---: |
| National | 193 | 157 | 5 | 31 |
| Continental state survey prefixes | 182 | 151 | 5 | 26 |
| Shrub cover on the qualifying component, national | 6 | 5 | 0 | 1 |

The rows overlap. The continental estimate excludes four AK, five HI and two PR survey area symbols. A project's resolved locale governs eligibility. No assignment counts or field accuracy can be inferred from these data.

All four formerly flagged shrub records qualify on soil evidence. MUKEYs 80854, 81806 and 82662 have matching builds. Unit 1406248 has lithic bedrock at zero but no usable base soil. Two more shrub records, 79943 and 80027, have alternative map names and matching builds. These six records provide no evidence of a false alarm from shrub cover alone. Blackwood 1652136 still qualifies. The mixed Blackwood controls, three quarry units and two buried-rock controls remain excluded.

## Management and locale checks

The [inventory](artifacts/maps.csv) covers all 16 JSON maps in wepppy/wepp/management/data through managements.load_map. Seven have an ordinary bare class. None currently declares the proposed armored bare class. A future change must add a distinct target to each map, including both Palouse catalogs, while preserving ordinary classes and existing treatments. User-owned files stay intact.

The locale resolver returned continental-us for us alone and with each Lake Tahoe, Portland and Seattle overlay. Alaska, Hawaii, US Virgin Islands, Australia and Europe resolved separately. This checks the registry only. The host NoDb import logged unavailable local Redis connections. No live project, web request or worker was exercised. See the [tracker](tracker.md) and [completed plan](prompts/completed/reconciliation.md).

## Reproduction

Use the [previous reproduction instructions](../20261215_armored_bare_validation/package.md#reproduction) through survey.py to populate the scratch directory with source.csv, surface.csv and restrictions.csv. The recheck uses the prior committed case list and paired builds. Run from the repository root with normal Python assertions enabled.

```bash
set -euo pipefail
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1
py=/workdir/wepppy/.venv/bin/python
a=docs/work-packages/20261215_armored_bare_landuse/artifacts
"$py" "$a/recheck.py" "$work" "$work/outcrops.csv"
"$py" "$a/catalog.py" "$work/maps.csv"
cmp "$a/outcrops.csv" "$work/outcrops.csv"
cmp "$a/maps.csv" "$work/maps.csv"
```

Both comparisons should be silent on the study revision. The map inventory is a baseline for the future addition. Implementation acceptance still requires testing real project edits, management selection, generated inputs and the physical parameters.
